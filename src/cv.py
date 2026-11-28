"""
Leave-one-fold-out evaluation with nested tuning (CLAUDE.md section 5).

    from src.cv import run_lofo, save_run
    oof, info = run_lofo(df, make_model, FEATURES, grid={"max_depth": [3, 5]})
    save_run("e1_main/m2_tree", oof, info, metrics.summarize(oof))

make_model(**params) must return a fresh scikit-learn-style classifier (usually a Pipeline) with
fit(X, y), predict(X), predict_proba(X) and classes_. X is a DataFrame with the `feats` columns, y the label strings.
If the classifier also has hit_score(X), that score ranks hit vs normal (threshold baselines);
otherwise the score is p_hit = p_speed_bump + p_pothole.

For every outer fold:
  1. inner leave-one-fold-out on the outer training rows only -> pooled inner OOF macro-F1 per grid point;
  2. pick the best grid point (first one on ties, so list the simplest values first);
  3. learn the 80%-recall threshold from the inner OOF scores of that grid point (training data only);
  4. refit on the whole outer training set and predict the outer test fold (real rows).
"""
import json
import subprocess
import time

import numpy as np
import pandas as pd
from sklearn.model_selection import ParameterGrid

try:
    from src.config import CLASSES, RECALL_TARGET, RESULTS, SEED
    from src.metrics import macro_f1, threshold_for_recall
    from src.prepare import folds
except ImportError:
    from config import CLASSES, RECALL_TARGET, RESULTS, SEED
    from metrics import macro_f1, threshold_for_recall
    from prepare import folds

OOF_COLUMNS = ["row_id", "fold", "recording", "t_start", "label", "pred",
               "p_normal", "p_speed_bump", "p_pothole", "p_hit", "score", "thr80"]


def _fit_predict(make_model, params, train, test, feats, prep_train):
    """Fit on `train` (after prep_train, e.g. undersampling) and predict `test`. Returns a DataFrame aligned to test."""
    if prep_train is not None:
        train = prep_train(train)
    model = make_model(**params)
    model.fit(train[feats], train.label.values)
    X = test[feats]
    proba = np.zeros((len(test), len(CLASSES)))
    p = model.predict_proba(X)
    for j, c in enumerate(model.classes_):
        proba[:, CLASSES.index(c)] = p[:, j]           # a class missing from training keeps probability 0
    out = pd.DataFrame(proba, index=test.index, columns=[f"p_{c}" for c in CLASSES])
    out["pred"] = model.predict(X)
    out["p_hit"] = out.p_speed_bump + out.p_pothole
    out["score"] = model.hit_score(X) if hasattr(model, "hit_score") else out.p_hit
    return out, model


def _inner_oof(make_model, params, train_df, feats, prep_train, purge):
    """Inner leave-one-fold-out predictions on the real rows of an outer training set."""
    parts = [_fit_predict(make_model, params, train_df.loc[tr], train_df.loc[te], feats, prep_train)[0]
             for _, tr, te in folds(train_df, purge)]
    pred = pd.concat(parts)
    pred["label"] = train_df.loc[pred.index, "label"]
    return pred


def run_lofo(df, make_model, feats, grid=None, inner=True, prep_train=None, purge=True, verbose=True):
    """
    Outer leave-one-fold-out over the 6 folds. Returns (oof, info):
      oof  - one row per real row (2,821), columns OOF_COLUMNS;
      info - per outer fold: chosen params, inner macro-F1 per grid point, the 80%-recall threshold,
             train/test sizes and fit time.
    inner=False skips the inner loop: only allowed without a grid, and then thr80 is NaN.
    """
    points = list(ParameterGrid(grid)) if grid else [{}]
    if not inner and len(points) > 1:
        raise ValueError("a grid needs inner=True (tuning on the test fold is not allowed)")
    parts, info = [], []
    for f, tr_idx, te_idx in folds(df, purge):
        t0 = time.time()
        train, test = df.loc[tr_idx], df.loc[te_idx]
        best, thr, scores = points[0], float("nan"), []
        if inner:
            inner_preds = []
            for p in points:
                ip = _inner_oof(make_model, p, train, feats, prep_train, purge)
                scores.append(macro_f1(ip.label, ip.pred))
                inner_preds.append(ip)
            b = int(np.argmax(scores))                 # first best on ties
            best = points[b]
            thr = threshold_for_recall(inner_preds[b].label, inner_preds[b].score, RECALL_TARGET)
        pred, model = _fit_predict(make_model, best, train, test, feats, prep_train)
        pred["thr80"] = thr
        parts.append(pred)
        info.append({"fold": int(f), "params": best, "inner_macro_f1": [round(s, 4) for s in scores],
                     "thr80": thr, "learned": getattr(model, "learned_", None),   # e.g. a baseline's cut-offs
                     "n_train": len(train), "n_test": len(test), "seconds": round(time.time() - t0, 1)})
        if verbose:
            inner_txt = f"inner macro-F1 {max(scores):.3f}, " if scores else ""
            print(f"  fold {f}: {inner_txt}params {best}, test macro-F1 {macro_f1(test.label, pred.pred):.3f}")
    pred = pd.concat(parts)
    oof = df.loc[pred.index, ["row_id", "fold", "recording", "t_start", "label"]].join(pred)
    oof = oof.sort_values("row_id").reset_index(drop=True)[OOF_COLUMNS]
    return oof, info


# ---------------------------------------------------------------- writing results
def git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              cwd=RESULTS.parent).stdout.strip() or "unknown"
    except OSError:
        return "unknown"


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def save_run(name, oof, info=None, metrics=None, config=None):
    """
    Write results/<name>/: oof_predictions.csv, config.json (with seed and git commit) and metrics.json.
    Results are written by code only, never edited by hand.
    """
    out = RESULTS / name
    out.mkdir(parents=True, exist_ok=True)
    oof.to_csv(out / "oof_predictions.csv", index=False)
    cfg = {"seed": SEED, "git_commit": git_commit(), **(config or {}), "folds": info or []}
    (out / "config.json").write_text(json.dumps(cfg, indent=2, default=_json_default))
    if metrics is not None:
        (out / "metrics.json").write_text(json.dumps(metrics, indent=2, default=_json_default))
    return out
