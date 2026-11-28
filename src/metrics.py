"""
Metrics for the pooled out-of-fold (OOF) predictions (CLAUDE.md section 6).

Everything takes plain arrays or the OOF DataFrame written by src.cv.run_lofo, with columns
    row_id, fold, recording, t_start, label, pred, p_normal, p_speed_bump, p_pothole, p_hit, score, thr80
`score` is the hit-vs-normal ranking score: p_hit for models, the rule's feature value for threshold baselines.
Plain accuracy is never a headline number: always predicting "normal" already scores ~96%.
"""
import math

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score

try:
    from src.config import CLASSES, RECALL_TARGET, SEED, STEP_S
except ImportError:
    from config import CLASSES, RECALL_TARGET, SEED, STEP_S

Z = 1.96   # 95% intervals


def wilson(k, n, z=Z):
    """95% Wilson interval for k successes out of n. Returns (low, high); (nan, nan) if n == 0."""
    if n == 0:
        return (float("nan"), float("nan"))
    centre = (k + z * z / 2) / (n + z * z)
    half = z * math.sqrt(k * (n - k) / n + z * z / 4) / (n + z * z)
    return (max(0.0, centre - half), min(1.0, centre + half))


def _ratio(k, n):
    return k / n if n else float("nan")


def is_hit(y):
    """True for speed_bump or pothole."""
    return np.asarray(y) != "normal"


# ---------------------------------------------------------------- 3-class report
def class_report(y, pred, classes=CLASSES):
    """
    Per-class precision / recall / F1 with counts and Wilson intervals, macro-F1 and the confusion matrix
    (rows = true class, columns = predicted class, in CLASSES order).
    """
    y, pred = np.asarray(y), np.asarray(pred)
    cm = confusion_matrix(y, pred, labels=classes)
    per_class = {}
    for i, c in enumerate(classes):
        tp, n_true, n_pred = int(cm[i, i]), int(cm[i].sum()), int(cm[:, i].sum())
        p, r = _ratio(tp, n_pred), _ratio(tp, n_true)
        f1 = 2 * tp / (n_true + n_pred) if (n_true + n_pred) else float("nan")
        per_class[c] = {"precision": p, "precision_ci": wilson(tp, n_pred), "recall": r, "recall_ci": wilson(tp, n_true),
                        "f1": f1, "tp": tp, "n_true": n_true, "n_pred": n_pred}
    i_b, i_p = classes.index("speed_bump"), classes.index("pothole")
    return {
        "macro_f1": float(np.nanmean([per_class[c]["f1"] for c in classes])),
        "per_class": per_class,
        "confusion": cm.tolist(),
        "bump_as_pothole": int(cm[i_b, i_p]),
        "pothole_as_bump": int(cm[i_p, i_b]),
        "n": int(len(y)),
    }


def macro_f1(y, pred, classes=CLASSES):
    return class_report(y, pred, classes)["macro_f1"]


# ---------------------------------------------------------------- hit vs normal (ranking)
def hit_metrics(y, score):
    """Hit-vs-normal ranking quality from a score (p_hit for models, the feature for baselines)."""
    h = is_hit(y)
    return {"ap": float(average_precision_score(h, score)), "roc_auc": float(roc_auc_score(h, score)),
            "chance_ap": float(h.mean()), "n_hits": int(h.sum()), "n_normal": int((~h).sum())}


def threshold_for_recall(y_train, score_train, target=RECALL_TARGET):
    """
    Highest threshold t such that 'score >= t' catches at least `target` of the hits in the TRAINING rows.
    Learned on training predictions only, then applied unchanged to the test fold.
    """
    s = np.sort(np.asarray(score_train)[is_hit(y_train)])[::-1]
    if len(s) == 0:
        return float("inf")
    k = math.ceil(target * len(s))
    return float(s[k - 1])


def metrics_at_threshold(y, score, thr):
    """
    Hit-vs-normal results when 'score >= thr' raises an alert. `thr` can be one number or one per row
    (each fold uses the threshold learned on its own training rows).
    """
    h = is_hit(y)
    alert = np.asarray(score) >= np.asarray(thr)
    tp, n_hits = int((alert & h).sum()), int(h.sum())
    fa, n_normal, n_alert = int((alert & ~h).sum()), int((~h).sum()), int(alert.sum())
    return {"hit_recall": _ratio(tp, n_hits), "hit_recall_ci": wilson(tp, n_hits), "hits_caught": tp, "n_hits": n_hits,
            "precision": _ratio(tp, n_alert), "precision_ci": wilson(tp, n_alert), "n_alerts": n_alert,
            "false_alarms": fa, "n_normal": n_normal, "false_alarm_rate": _ratio(fa, n_normal),
            "false_alarms_per_min": false_alarms_per_minute(fa, n_normal)}


def false_alarms_per_minute(n_false_alarms, n_normal_windows, step_s=STEP_S):
    """Normal windows flagged as a hit per minute of normal driving (a new window every `step_s` seconds)."""
    minutes = n_normal_windows * step_s / 60
    return _ratio(n_false_alarms, minutes)


# ---------------------------------------------------------------- what a driver would experience
def alert_events(oof, alert, step_s=STEP_S):
    """
    Merge consecutive alerted windows of the same Setup-1 recording (rec_A, rec_B) into alert events.
    Consecutive = t_start gap <= step_s. An event is false if none of its windows is a labeled hit.
    Fold 6 is skipped: its separate recordings can't be told apart.
    Note: where the 78 ambiguous windows were removed there is a gap, so an alert spanning it counts twice.
    Returns (events DataFrame, summary dict).
    """
    d = oof.assign(alert=np.asarray(alert), hit=is_hit(oof.label))
    d = d[d.recording.isin(["rec_A", "rec_B"])].sort_values(["recording", "t_start"])
    events = []
    for rec, g in d.groupby("recording"):
        a = g[g.alert]
        if a.empty:
            continue
        new = (a.t_start.diff() > step_s + 1e-6) | (a.t_start.diff().isna())
        for _, e in a.groupby(new.cumsum()):
            events.append({"recording": rec, "t_start": e.t_start.min(), "t_end": e.t_start.max() + 2.5,
                           "n_windows": len(e), "true_alert": bool(e.hit.any())})
    ev = pd.DataFrame(events, columns=["recording", "t_start", "t_end", "n_windows", "true_alert"])
    minutes = len(d) * step_s / 60
    n_false = int((~ev.true_alert).sum()) if len(ev) else 0
    return ev, {"events": len(ev), "false_events": n_false, "drive_minutes": minutes,
                "false_events_per_min": _ratio(n_false, minutes)}


def pothole_recall_by_setup(oof):
    """Pothole recall as 'x/20' for fold 6 (Setup 2) and 'y/6' for folds 1-5 (Setup 1)."""
    out = {}
    for name, mask in [("setup1", oof.fold != 6), ("setup2", oof.fold == 6)]:
        g = oof[mask & (oof.label == "pothole")]
        k, n = int((g.pred == "pothole").sum()), len(g)
        out[name] = {"caught": k, "n": n, "text": f"{k}/{n}", "recall": _ratio(k, n), "ci": wilson(k, n)}
    return out


# ---------------------------------------------------------------- comparing two models
def bootstrap_diff(y, pred_a, pred_b, n_boot=2000, seed=SEED, metric=macro_f1):
    """
    Paired bootstrap over test windows of metric(a) - metric(b). Windows overlap in time, so this interval
    is too narrow: say so whenever it is reported. Claim "better" only if the interval excludes 0.
    """
    y, a, b = np.asarray(y), np.asarray(pred_a), np.asarray(pred_b)
    rng = np.random.default_rng(seed)
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        idx = rng.integers(0, len(y), len(y))
        diffs[i] = metric(y[idx], a[idx]) - metric(y[idx], b[idx])
    return {"diff": float(metric(y, a) - metric(y, b)),
            "ci": (float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))), "n_boot": n_boot}


# ---------------------------------------------------------------- feature importance
def grouped_permutation_importance(model, X, y, groups, n_repeats=5, seed=SEED, metric=macro_f1):
    """
    Drop in `metric` when all features of a group are shuffled together (rows permuted jointly, so the group
    keeps its internal correlation). Grouping avoids splitting importance between near-copies
    (e.g. v_std and v_absmax). Returns {group: (mean drop, std)} for the groups present in X.
    """
    rng = np.random.default_rng(seed)
    y = np.asarray(y)
    base = metric(y, model.predict(X))
    out = {}
    for g, cols in groups.items():
        cols = [c for c in cols if c in X.columns]
        if not cols:
            continue
        drops = []
        for _ in range(n_repeats):
            Xp = X.copy()
            Xp[cols] = X[cols].values[rng.permutation(len(X))]
            drops.append(base - metric(y, model.predict(Xp)))
        out[g] = (float(np.mean(drops)), float(np.std(drops)))
    return out


# ---------------------------------------------------------------- everything at once
def summarize(oof, score_col="score", thr_col="thr80"):
    """All section-6 metrics for one OOF DataFrame (real rows of all 6 folds)."""
    out = {"classes": class_report(oof.label, oof.pred),
           "hit": hit_metrics(oof.label, oof[score_col]),
           "pothole_by_setup": pothole_recall_by_setup(oof)}
    if thr_col in oof and oof[thr_col].notna().all():
        out["at_80_recall"] = metrics_at_threshold(oof.label, oof[score_col], oof[thr_col])
        out["alert_events_80"] = alert_events(oof, oof[score_col] >= oof[thr_col])[1]
    out["per_fold"] = per_fold(oof)
    return out


def per_fold(oof):
    """Secondary table: per-fold counts and recall (pooled numbers are the headline)."""
    rows = []
    for f, g in oof.groupby("fold"):
        r = {"fold": int(f), "n": len(g), "macro_f1": macro_f1(g.label, g.pred)}
        for c in CLASSES:
            m = g.label == c
            r[f"{c}_caught"], r[f"{c}_n"] = int((g.pred[m] == c).sum()), int(m.sum())
        rows.append(r)
    return rows


def headline_row(name, s):
    """One flat row for a comparison table (table.md)."""
    pc, p80 = s["classes"]["per_class"], s.get("at_80_recall", {})
    fmt = lambda d: f"{d['recall']:.2f} ({d['tp']}/{d['n_true']})"
    row = {"model": name, "macro_f1": round(s["classes"]["macro_f1"], 3),
           "normal_recall": fmt(pc["normal"]), "bump_recall": fmt(pc["speed_bump"]), "pothole_recall": fmt(pc["pothole"]),
           "pothole_s1": s["pothole_by_setup"]["setup1"]["text"], "pothole_s2": s["pothole_by_setup"]["setup2"]["text"],
           "hit_ap": round(s["hit"]["ap"], 3)}
    if p80:
        row.update({"recall@80": f"{p80['hit_recall']:.2f} ({p80['hits_caught']}/{p80['n_hits']})",
                    "precision@80": f"{p80['precision']:.2f}", "false_alarms@80": f"{p80['false_alarms']}/{p80['n_normal']}",
                    "fa_per_min@80": round(p80["false_alarms_per_min"], 2)})
    return row


def markdown_table(rows):
    """List of dicts -> markdown table string."""
    if not rows:
        return ""
    cols = list(dict.fromkeys(c for r in rows for c in r))     # every column, in first-seen order
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(str(r.get(c, "")) for c in cols) + " |" for r in rows]
    return "\n".join(lines)
