"""
Shared code for every phase (the project spec sections 2-4).

- load_clean(): the main dataset without exact duplicates, plus a `segment` column (file-order runs, E7 only)
- feature lists and the log1p + scaler preprocessing (C2, C3)
- nested leave-one-fold-out cross-validation (C2 train/validation/test, C6 K-fold)
- metrics (C6): macro-F1, per-class precision/recall with counts and Wilson intervals, confusion matrix,
  false alarms per minute, alert events, macro ROC AUC (one-vs-rest), hit average precision, precision at 80 % recall
"""
import json
import math
import os
import time

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin, TransformerMixin, clone
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "Dataset.csv")
RESULTS = os.path.join(ROOT, "results")
SEED = 490
CLASSES = ["normal", "pothole", "speed_bump"]          # LabelEncoder order (alphabetical)
HITS = ["pothole", "speed_bump"]
STEP_S = 0.5                                             # a new window every 0.5 s -> 120 windows per minute
RECALL_TARGET = 0.80
FOLDS = [6, 7, 8, 9, 10]

FEATURES_ALL = ["v_std", "v_max", "v_min", "v_absmax", "v_kurt", "v_skew", "v_jerk_max", "v_first_sign",
                "v_e_0_3", "v_e_3_10", "v_e_10_25", "peak_gap_s", "h_std", "h_max", "gyro_std", "gyro_max"]
DROPPED_IN_COMPACT = ["h_max", "gyro_max", "v_max"]      # r = 0.970, 0.967, 0.941 with their partner (C3 heatmap rule)
FEATURES_COMPACT = [f for f in FEATURES_ALL if f not in DROPPED_IN_COMPACT]
import sys as _sys
_sys.path.insert(0, os.path.join(ROOT, "inference"))
from rs_transforms import LOG_FEATURES, Log1p, Select  # noqa: E402  (shared with the inference code)


# ----------------------------------------------------------------------------------------------- data
def load_raw(path=DATA):
    return pd.read_csv(path)


def load_clean(path=DATA):
    """Main dataset without exact duplicate rows (4,857 -> 4,751), in file order, with a `segment` id."""
    d = load_raw(path).drop_duplicates().reset_index(drop=True)
    restart = (d.fold != d.fold.shift()) | (d.t_start.diff() < 0)
    d["segment"] = restart.cumsum().astype(int)
    return d


def consecutive(d):
    """True where a row directly follows the previous row in time (same segment, t_start + 0.5 s)."""
    return ((d.segment == d.segment.shift()) & np.isclose(d.t_start.diff(), STEP_S)).to_numpy()


# --------------------------------------------------------------------------------------- preprocessing
def make_pipe(model, features, log=True, scale=True, scaler=None):
    steps = [("select", Select(features))]
    if log:
        steps.append(("log", Log1p(features)))
    if scale:
        steps.append(("scale", scaler if scaler is not None else StandardScaler()))
    steps.append(("model", model))
    return Pipeline(steps)


def undersample_normals(X, y, rng, per_hit=5):
    """Keep all hit windows and at most `per_hit` normal windows per hit window (training rows only)."""
    y = np.asarray(y)
    hit = np.flatnonzero(y != "normal")
    nor = np.flatnonzero(y == "normal")
    keep_n = min(len(nor), per_hit * len(hit))
    keep = np.sort(np.r_[hit, rng.choice(nor, keep_n, replace=False)])
    return X.iloc[keep], y[keep]


def balanced_weights(y):
    """Sample weights n / (3 * n_class): the same as class_weight='balanced'."""
    y = np.asarray(y)
    cls, cnt = np.unique(y, return_counts=True)
    w = {c: len(y) / (len(cls) * n) for c, n in zip(cls, cnt)}
    return np.array([w[v] for v in y])


# ------------------------------------------------------------------------------------- model outputs
def predict_all(est, X):
    """Return (pred, proba (n x 3, CLASSES order) or None, hit score)."""
    pred = np.asarray(est.predict(X))
    proba = None
    model = est.steps[-1][1] if isinstance(est, Pipeline) else est
    if hasattr(model, "hit_score"):                     # threshold rules and the like
        Xt = est[:-1].transform(X) if isinstance(est, Pipeline) else X
        score = model.hit_score(Xt)
    elif hasattr(model, "predict_proba") and not getattr(model, "no_proba", False):
        p = est.predict_proba(X)
        order = [list(model.classes_).index(c) for c in CLASSES]
        proba = p[:, order]
        score = proba[:, 1] + proba[:, 2]
    else:                                               # SVM: one-vs-rest decision values
        dec = est.decision_function(X)
        order = [list(model.classes_).index(c) for c in CLASSES]
        dec = dec[:, order]
        proba = None
        score = -dec[:, 0]
        est._last_decision = dec
    return pred, proba, score


def threshold_for_recall(y_hit, score, target=RECALL_TARGET):
    """Largest threshold whose recall on these rows is >= target (hit if score >= thr)."""
    s = np.sort(np.asarray(score)[np.asarray(y_hit)])[::-1]
    if len(s) == 0:
        return float("nan")
    k = int(math.ceil(target * len(s))) - 1
    return float(s[k])


# ------------------------------------------------------------------------------------ nested LOFO CV
def _fit(spec, params, d_tr, rng):
    est = spec["make"](**params)
    X, y = d_tr, d_tr.label.to_numpy()
    kw = {}
    if spec.get("resample"):
        X, y = spec["resample"](X, y, rng)
    if spec.get("needs_groups"):
        kw["model__groups"] = X.fold.to_numpy()
    if spec.get("sample_weight"):
        kw["model__sample_weight"] = balanced_weights(y)
    est.fit(X, y, **kw)
    return est


def _inner(spec, params, d_tr):
    """Pooled inner leave-one-fold-out predictions for one setting."""
    preds, scores, ys = [], [], []
    for g in sorted(d_tr.fold.unique()):
        rng = np.random.default_rng(SEED)
        est = _fit(spec, params, d_tr[d_tr.fold != g], rng)
        te = d_tr[d_tr.fold == g]
        p, _, s = predict_all(est, te)
        preds.append(p); scores.append(s); ys.append(te.label.to_numpy())
    y = np.concatenate(ys); p = np.concatenate(preds); s = np.concatenate(scores)
    return f1_score(y, p, average="macro", labels=CLASSES), y, s


def nested_cv(d, spec, verbose=True):
    """spec: dict(name, make(**params) -> estimator, grid=[params,...] or None, resample, needs_groups, sample_weight).
    Returns (oof DataFrame, info dict)."""
    grid = spec.get("grid") or [{}]
    rows, info = [], {"name": spec["name"], "folds": {}}
    t0 = time.time()
    for f in FOLDS:
        d_tr, d_te = d[d.fold != f], d[d.fold == f]
        if len(grid) > 1 or spec.get("thr_from_inner", True):
            scored = []
            for params in grid:
                sc, y_in, s_in = _inner(spec, params, d_tr)
                scored.append((round(sc, 3), params, y_in, s_in))
            best = max(range(len(scored)), key=lambda i: (scored[i][0], -i))   # ties -> first listed
            best_score, params, y_in, s_in = scored[best]
            thr = threshold_for_recall(y_in != "normal", s_in)
            inner_table = [(json.dumps(p), s) for s, p, _, _ in scored]
        else:
            params, best_score, inner_table = grid[0], float("nan"), []
            thr = float("nan")
        est = _fit(spec, params, d_tr, np.random.default_rng(SEED))
        if spec.get("thr_on_train"):                      # rules: the score is a raw feature, set on training rows
            _, _, s_tr0 = predict_all(est, d_tr)
            thr = threshold_for_recall(d_tr.label.to_numpy() != "normal", s_tr0)
        p_tr, _, _ = predict_all(est, d_tr)
        train_f1 = f1_score(d_tr.label, p_tr, average="macro", labels=CLASSES)
        pred, proba, score = predict_all(est, d_te)
        out = pd.DataFrame({"row": d_te.index, "fold": f, "segment": d_te.segment.to_numpy(),
                            "t_start": d_te.t_start.to_numpy(), "label": d_te.label.to_numpy(), "pred": pred,
                            "score": score, "thr80": thr})
        for i, c in enumerate(CLASSES):
            out[f"p_{c}"] = proba[:, i] if proba is not None else np.nan
        if proba is None and hasattr(est, "_last_decision"):
            for i, c in enumerate(CLASSES):
                out[f"dec_{c}"] = est._last_decision[:, i]
        rows.append(out)
        test_f1 = f1_score(d_te.label, pred, average="macro", labels=CLASSES)
        info["folds"][f] = {"params": params, "inner_macro_f1": best_score, "train_macro_f1": round(train_f1, 4),
                            "test_macro_f1": round(test_f1, 4), "thr80": thr, "inner": inner_table,
                            "learned": getattr(est.steps[-1][1] if isinstance(est, Pipeline) else est, "learned_", None)}
        if verbose:
            print(f"  {spec['name']} fold {f}: {params} inner={best_score} train={train_f1:.3f} test={test_f1:.3f}", flush=True)
    info["seconds"] = round(time.time() - t0, 1)
    oof = pd.concat(rows, ignore_index=True)
    return oof, info


def save_run(folder, oof, info, metrics=None):
    os.makedirs(folder, exist_ok=True)
    oof.to_csv(os.path.join(folder, "oof.csv"), index=False)
    with open(os.path.join(folder, "info.json"), "w") as fh:
        json.dump(info, fh, indent=1, default=str)
    if metrics is not None:
        with open(os.path.join(folder, "metrics.json"), "w") as fh:
            json.dump(metrics, fh, indent=1, default=float)


# ------------------------------------------------------------------------------------------- metrics
def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    c = (k + z * z / 2) / (n + z * z)
    h = z * math.sqrt(k * (n - k) / n + z * z / 4) / (n + z * z)
    return (max(0.0, c - h), min(1.0, c + h))


def alert_events(oof):
    """False alerts: runs of consecutive normal windows predicted as a hit (in the same segment) count once."""
    o = oof.sort_values("row").reset_index(drop=True)
    fa = ((o.label == "normal") & (o.pred != "normal")).to_numpy()
    cons = ((o.segment == o.segment.shift()) & np.isclose(o.t_start.diff(), STEP_S)).to_numpy()
    starts = fa & ~(np.r_[False, fa[:-1]] & cons)
    return int(starts.sum())


def summarize(oof):
    y, p = oof.label.to_numpy(), oof.pred.to_numpy()
    m = {"n": len(y), "macro_f1": f1_score(y, p, average="macro", labels=CLASSES),
         "accuracy": float((y == p).mean())}
    for c in CLASSES:
        tp = int(((y == c) & (p == c)).sum()); n_true = int((y == c).sum()); n_pred = int((p == c).sum())
        lo, hi = wilson(tp, n_true)
        m[f"{c}_recall"] = tp / n_true if n_true else float("nan")
        m[f"{c}_recall_counts"] = f"{tp}/{n_true}"
        m[f"{c}_recall_ci"] = (lo, hi)
        m[f"{c}_precision"] = tp / n_pred if n_pred else float("nan")
        m[f"{c}_precision_counts"] = f"{tp}/{n_pred}"
        m[f"{c}_f1"] = f1_score(y == c, p == c) if n_true else float("nan")
    m["confusion"] = confusion_matrix(y, p, labels=CLASSES).tolist()     # rows = true, cols = predicted
    normal = y == "normal"
    fa = int((normal & (p != "normal")).sum())
    minutes = normal.sum() * STEP_S / 60
    m["false_alarms"] = f"{fa}/{int(normal.sum())}"
    m["false_alarm_rate"] = fa / normal.sum()
    m["false_alarms_per_min"] = fa / minutes
    m["false_alert_events_per_min"] = alert_events(oof) / minutes
    hit = ~normal
    m["hit_recall"] = float(((p != "normal") & hit).sum() / hit.sum())
    m["hit_ap"] = float(average_precision_score(hit, oof.score))
    m["hit_auc"] = float(roc_auc_score(hit, oof.score))
    if oof[[f"p_{c}" for c in CLASSES]].notna().all().all():
        m["macro_auc_ovr"] = float(np.mean([roc_auc_score(y == c, oof[f"p_{c}"]) for c in CLASSES]))
    elif "dec_normal" in oof:
        m["macro_auc_ovr"] = float(np.mean([roc_auc_score(y == c, oof[f"dec_{c}"]) for c in CLASSES]))
    else:
        m["macro_auc_ovr"] = float("nan")
    # precision at 80 % hit recall, threshold set on training folds (per fold)
    if oof.thr80.notna().all():
        flag = oof.score.to_numpy() >= oof.thr80.to_numpy()
        m["p80_precision"] = float((flag & hit).sum() / max(flag.sum(), 1))
        m["p80_recall"] = float((flag & hit).sum() / hit.sum())
        m["p80_flagged_counts"] = f"{int((flag & hit).sum())}/{int(flag.sum())}"
    else:
        m["p80_precision"] = m["p80_recall"] = float("nan")
    per_fold = oof.groupby("fold").apply(lambda g: f1_score(g.label, g.pred, average="macro", labels=CLASSES),
                                         include_groups=False)
    m["fold_macro_f1"] = {int(k): float(v) for k, v in per_fold.items()}
    m["fold_mean"], m["fold_std"] = float(per_fold.mean()), float(per_fold.std(ddof=1))
    return m


def fmt(x, nd=3):
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{nd}f}"


def md_table(rows, cols):
    head = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    return head + "".join("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |\n" for r in rows)
