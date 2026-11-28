"""
E4, cross-setup generalization (the proposal's research question).
Question: does a detector trained on one car and phone work on the other?

    python -m src.experiments.e4_cross_setup

Two directions, every method, one fit each:
  Setup 1 -> Setup 2: train on all rows of folds 1-5, test on the real rows of fold 6;
  Setup 2 -> Setup 1: train on all rows of fold 6, test on the real rows of folds 1-5.
With only one training setup there are no folds left to tune on, so every model uses the first (simplest) point
of its grid in both directions. The "E1" columns repeat the leave-one-fold-out results on the same test rows.
"""
import numpy as np
import pandas as pd

from src.config import CLASSES
from src.cv import save_run
from src.experiments.common import e1_run, first_params, summary, write_table
from src.experiments.e1_main import METHODS
from src.metrics import class_report, summarize
from src.prepare import load

EXP = "e4_cross_setup"
KEYS = ["b3_stdev_z", "m1_tree_depth3", "m2_tree_tuned", "m3_svm_rbf", "m4_knn", "m5_random_forest",
        "m6_logreg", "m7_hgb", "m8_mlp"]


def fit_predict(df, key, train_mask, test_mask, params=None):
    """One fit on train rows, predictions on the real test rows, in the OOF format."""
    name, make, feats, grid, prep = METHODS[key]
    train = df[train_mask]
    test = df[test_mask & (df.source == "real")]
    if prep is not None:
        train = prep(train)
    model = make(**(first_params(grid) if params is None else params)).fit(train[feats], train.label.values)
    p = model.predict_proba(test[feats])
    out = test[["row_id", "fold", "recording", "t_start", "label"]].copy()
    for c in CLASSES:
        out[f"p_{c}"] = p[:, list(model.classes_).index(c)] if c in model.classes_ else 0.0
    out["pred"] = model.predict(test[feats])
    out["p_hit"] = out.p_speed_bump + out.p_pothole
    out["score"] = model.hit_score(test[feats]) if hasattr(model, "hit_score") else out.p_hit
    out["thr80"] = np.nan
    return out.reset_index(drop=True)


def run(df, exp=EXP, keys=KEYS, label="raw features"):
    rows, s1s2, s2s1 = [], [], []
    for key in keys:
        name = METHODS[key][0]
        print(name)
        a = fit_predict(df, key, df.fold != 6, df.fold == 6)
        b = fit_predict(df, key, df.fold == 6, df.fold != 6)
        save_run(f"{exp}/{key}_s1_to_s2", a, metrics=summarize(a), config={"experiment": exp, "direction": "S1->S2"})
        save_run(f"{exp}/{key}_s2_to_s1", b, metrics=summarize(b), config={"experiment": exp, "direction": "S2->S1"})
        ra, rb = summary(name, a), summary(name, b)
        s1s2.append({"method": name, "macro-F1": ra["S2 macro-F1"], "bumps": ra["S2 bumps"],
                     "potholes": ra["S2 potholes"], "false alarms": ra["S2 false alarms"], "hit AP": ra["hit AP"]})
        s2s1.append({"method": name, "macro-F1": rb["S1 macro-F1"], "bumps": rb["S1 bumps"],
                     "potholes": rb["S1 potholes"], "false alarms": rb["S1 false alarms"], "hit AP": rb["hit AP"]})
        e1 = e1_run(key)
        if e1 is not None:
            e = summary(name, e1["oof"])
            rows.append({"method": name, "S1->S2 macro-F1": ra["S2 macro-F1"], "E1 on Setup 2 rows": e["S2 macro-F1"],
                         "S2->S1 macro-F1": rb["S1 macro-F1"], "E1 on Setup 1 rows": e["S1 macro-F1"]})
    return s1s2, s2s1, rows


def main():
    df = load()
    s1s2, s2s1, rows = run(df)
    b3a = next(r for r in s1s2 if r["method"].startswith("B3"))
    b3b = next(r for r in s2s1 if r["method"].startswith("B3"))
    best_a = max((r for r in s1s2 if not r["method"].startswith("B")), key=lambda r: float(r["macro-F1"]))
    best_b = max((r for r in s2s1 if not r["method"].startswith("B")), key=lambda r: float(r["macro-F1"]))
    answer = (f"Setup 1 -> Setup 2: best model {best_a['method']} macro-F1 {best_a['macro-F1']} "
              f"(potholes {best_a['potholes']}, bumps {best_a['bumps']}) vs B3 {b3a['macro-F1']} (potholes "
              f"{b3a['potholes']}). Setup 2 -> Setup 1: best model {best_b['method']} {best_b['macro-F1']} "
              f"(potholes {best_b['potholes']}, bumps {best_b['bumps']}) vs B3 {b3b['macro-F1']}.")
    note = ("Each direction is one fit with the first (simplest) grid point, because one setup leaves no folds to tune "
            "on. Setup 1 has 6 real potholes, Setup 2 has 20, so pothole numbers are small.")
    write_table(EXP, "Does a detector trained on one car and phone work on the other?", answer, [
        ("Train on Setup 1 (folds 1-5), test on Setup 2 (fold 6: 858 normal, 51 bumps, 20 potholes)", s1s2),
        ("Train on Setup 2 (fold 6), test on Setup 1 (folds 1-5: 1,856 normal, 30 bumps, 6 potholes)", s2s1),
        ("Compared with E1 (leave-one-fold-out, tuned) on the same test rows", rows),
        ("Notes", note)])


if __name__ == "__main__":
    main()
