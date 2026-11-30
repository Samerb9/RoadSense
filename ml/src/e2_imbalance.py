"""
E2 (C6, C7): how should class imbalance be handled?
The 3 best models of E1 x {class weights (E1), no weights, random oversampling of pothole and bump,
random undersampling of normal (5 per hit), light jitter augmentation (+10 % synthetic minority rows, training only)}.
All resampling happens on the training folds only; test folds stay untouched and real.
"""
import json, os, sys
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC

from common import (FEATURES_ALL, FEATURES_COMPACT, RESULTS, SEED, load_clean, make_pipe, nested_cv, save_run,
                    summarize, undersample_normals, md_table, fmt)
from models import SPECS, EarlyStopMLP

OUT = os.path.join(RESULTS, "e2"); os.makedirs(OUT, exist_ok=True)
TOP = ["M2", "M8", "M4"]


def oversample(X, y, rng):
    """Random oversampling (C6): copy pothole and bump windows at random until each matches the normal count."""
    y = np.asarray(y); idx = [np.flatnonzero(y == "normal")]
    n = len(idx[0])
    for c in ["pothole", "speed_bump"]:
        i = np.flatnonzero(y == c); idx += [i, rng.choice(i, n - len(i), replace=True)]
    keep = np.concatenate(idx)
    return X.iloc[keep], y[keep]


def jitter(X, y, rng, share=0.10, noise=0.10):
    """Light augmentation (C7 'randomly modified versions of existing vectors'): add synthetic copies of pothole and
    bump windows, each feature moved by Gaussian noise of 10 % of its training std (v_first_sign kept).
    Synthetic rows = 10 % of the training rows, half pothole and half bump. Training only."""
    y = np.asarray(y); n_new = int(share * len(y)); feats = [f for f in FEATURES_ALL if f != "v_first_sign"]
    sd = X[feats].std()
    parts_X, parts_y = [X], [y]
    for c in ["pothole", "speed_bump"]:
        src = rng.choice(np.flatnonzero(y == c), n_new // 2, replace=True)
        new = X.iloc[src].copy()
        new[feats] = new[feats].to_numpy() + rng.normal(0, 1, (len(src), len(feats))) * (noise * sd.to_numpy())
        pos = [f for f in feats if (X[f] > 0).all()]                       # keep positive features positive
        new[pos] = new[pos].clip(lower=X[pos].min(), axis=1)
        parts_X.append(new); parts_y.append(np.array([c] * len(src)))
    return pd.concat(parts_X), np.concatenate(parts_y)


def maker(mid, cw):
    if mid == "M2":
        return lambda C, l1_ratio: make_pipe(LogisticRegression(C=C, l1_ratio=l1_ratio, solver="saga", max_iter=5000,
                                                                class_weight=cw, random_state=SEED), FEATURES_ALL)
    if mid == "M4":
        return lambda C, gamma: make_pipe(SVC(C=C, gamma=gamma, kernel="rbf", class_weight=cw), FEATURES_COMPACT)
    if mid == "M8":
        return lambda hidden, alpha: make_pipe(EarlyStopMLP(hidden=hidden, alpha=alpha, weighted=cw is not None), FEATURES_ALL)


VARIANTS = {"none": (None, None), "oversample": (None, oversample),
            "undersample": (None, undersample_normals), "jitter+weights": ("balanced", jitter)}

if __name__ == "__main__":
    d = load_clean()
    for mid in TOP:
        for v, (cw, rs) in VARIANTS.items():
            folder = os.path.join(OUT, f"{mid}_{v}")
            if os.path.exists(os.path.join(folder, "metrics.json")):
                continue
            spec = dict(SPECS[mid]); spec.update(name=f"{mid} {v}", make=maker(mid, cw), resample=rs)
            oof, info = nested_cv(d, spec, verbose=False)
            m = summarize(oof); save_run(folder, oof, info, m)
            print(f"{mid} {v}: macro-F1 {m['macro_f1']:.3f} pothole {m['pothole_recall_counts']} ({info['seconds']} s)", flush=True)
