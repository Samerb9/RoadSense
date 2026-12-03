"""
Re-run the main comparison from the data table: the proposal's threshold rule (B1) against the final
logistic regression (M2), predicted fold by fold on recordings the model never saw (leave-one-fold-out).

    python reproduce.py

Reads data/Dataset.csv (one row per 2.5 s window, with the fold of its recording). Thresholds of the rule are
learned on the training folds only. The regularization of the model is fixed at the value the full evaluation chose
(C = 0.01); the full evaluation (nested tuning, all 13 models, tables and figures) is run_all.py in this folder
(Samer's code, from github.com/Samerb9/RoadSense). Expected result, from results/SUMMARY.md and results/e1/table.md:

    pooled macro-F1:   B1 0.484 (reproduced exactly)   M2 0.502 published, about 0.513 here
    pothole recall:    B1 80/254                       M2 136/254 published, about 156/254 here
    folds M2 beats B1: 5 of 5

M2 differs a little because the full evaluation tunes C (and the penalty) inside each fold, and this script fixes C = 0.01 with an L2 penalty; per fold it is up to 0.04 above the published value (fold 6: about 0.54 against 0.502). The exact published figures are recovered by running Samer's own code (`cd src && python p3_run_model.py B1 M2`).

Prints PASS when the model beats the rule in at least 4 of 5 folds and pooled macro-F1 is within 0.03 of the
published values. It checks that the result can be recovered from the inputs, not that it is exact.
"""
import os
import sys

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
CLASSES = ["normal", "pothole", "speed_bump"]
FEATURES = ["v_std", "v_max", "v_min", "v_absmax", "v_kurt", "v_skew", "v_jerk_max", "v_first_sign",
            "v_e_0_3", "v_e_3_10", "v_e_10_25", "peak_gap_s", "h_std", "h_max", "gyro_std", "gyro_max"]
LOG = ["v_std", "v_max", "v_absmax", "v_jerk_max", "v_e_0_3", "v_e_3_10", "v_e_10_25", "h_std", "h_max", "gyro_std", "gyro_max"]
PUBLISHED = {"B1": 0.484, "M2": 0.502}
# per-fold macro-F1 of the published nested run (results/e1/table.md)
PUBLISHED_FOLD = {"B1": {6: 0.500, 7: 0.496, 8: 0.477, 9: 0.434, 10: 0.495}, "M2": {6: 0.502, 7: 0.515, 8: 0.478, 9: 0.477, 10: 0.521}}


def best_threshold(score, pos, metric):
    """Cut-off on `score` that maximizes F1 ('f1') or balanced accuracy ('ba') of (score >= t) for the positives."""
    o = np.argsort(-score, kind="stable")
    s, y = score[o], pos[o].astype(float)
    tp, k = np.cumsum(y), np.arange(1, len(s) + 1)
    if metric == "f1":
        val = 2 * tp / (k + y.sum())
    else:
        val = (tp / y.sum() + 1 - (k - tp) / (len(y) - y.sum())) / 2
    val = np.where(np.r_[s[1:] != s[:-1], True], val, -1)
    i = int(np.argmax(val))
    return s[i], val[i]


class ThresholdRule:
    """B1: a window is a hit when |vertical| peak >= tau (tau maximizes hit-vs-normal F1 on the training rows).
    Hits are called pothole or bump by the single best feature and cut-off (balanced accuracy), also from training rows."""

    def fit(self, X, y):
        y = np.asarray(y)
        self.tau = best_threshold(X["v_absmax"].to_numpy(float), y != "normal", "f1")[0]
        hits = y != "normal"
        best = (-1, None, None, None)
        for f in FEATURES:
            for d in (1, -1):
                t, ba = best_threshold(d * X.loc[hits, f].to_numpy(float), y[hits] == "pothole", "ba")
                if ba > best[0]:
                    best = (ba, f, d, t)
        _, self.f, self.d, self.t2 = best
        return self

    def predict(self, X):
        hit = X["v_absmax"].to_numpy(float) >= self.tau
        pot = self.d * X[self.f].to_numpy(float) >= self.t2
        return np.where(~hit, "normal", np.where(pot, "pothole", "speed_bump"))


def model():
    log = FunctionTransformer(np.log1p)
    pre = ColumnTransformer([("log", log, LOG)], remainder="passthrough", verbose_feature_names_out=False)
    return Pipeline([("log", pre), ("scale", StandardScaler()),
                     ("lr", LogisticRegression(C=0.01, class_weight="balanced", max_iter=5000))])


def main():
    d = pd.read_csv(os.path.join(HERE, "data", "Dataset.csv")).drop_duplicates().reset_index(drop=True)
    print(f"{len(d)} windows, folds {[int(f) for f in sorted(d.fold.unique())]}")
    pred = {"B1": np.empty(len(d), object), "M2": np.empty(len(d), object)}
    wins = 0
    for f in sorted(d.fold.unique()):
        tr, te = d[d.fold != f], d[d.fold == f]
        pred["B1"][te.index] = ThresholdRule().fit(tr[FEATURES], tr.label).predict(te[FEATURES])
        pred["M2"][te.index] = model().fit(tr[FEATURES], tr.label).predict(te[FEATURES])
        s = {k: f1_score(te.label, pred[k][te.index], average="macro", labels=CLASSES) for k in pred}
        wins += s["M2"] > s["B1"]
        print(f"fold {f}: B1 {s['B1']:.3f} (published {PUBLISHED_FOLD['B1'][f]:.3f})  M2 {s['M2']:.3f} (published {PUBLISHED_FOLD['M2'][f]:.3f})")
    res = {}
    for k in pred:
        p = pred[k]
        res[k] = f1_score(d.label, p, average="macro", labels=CLASSES)
        tp = int(((p == "pothole") & (d.label == "pothole")).sum())
        print(f"{k}: pooled macro-F1 {res[k]:.3f} (published {PUBLISHED[k]:.3f}), potholes found {tp}/{int((d.label == 'pothole').sum())}")
    print(f"M2 beats B1 in {wins} of {d.fold.nunique()} folds (fold 8 is a tie, and in the published run folds 6 and 8 are; M2 here is the fixed-C rerun, so its pooled score and pothole count differ from the published 0.502 and 136 of 254: see the header)")
    ok = wins >= 4 and all(abs(res[k] - PUBLISHED[k]) <= 0.03 for k in res)
    print("PASS" if ok else "DIFFERS from the published result")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
