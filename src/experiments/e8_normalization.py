"""
E8, per-setup normalization. Question: does dividing each movement feature by its setup's typical value (a
label-free "calibration" an app could do in the first minutes of a drive) make the methods transfer between setups?

    python -m src.experiments.e8_normalization

Features: src.prepare.normalize_per_setup (12 movement features divided by the median over all real windows of the
same setup; shape features unchanged). Then exactly E1 (leave-one-fold-out, nested tuning) and E4 (train on one
setup, test on the other) for B3 and the models that matter most.
Caveat: the medians use the unlabeled windows of the test setup too, as the app would after calibrating.
"""
from src.cv import run_lofo, save_run
from src.experiments import e4_cross_setup
from src.experiments.common import e1_run, paired_diff, summary, write_table
from src.experiments.e1_main import METHODS
from src.metrics import summarize
from src.prepare import load, normalize_per_setup

EXP = "e8_normalization"
KEYS = ["b3_stdev_z", "m7_hgb", "m5_random_forest", "m4_knn", "m6_logreg"]


def main():
    df = normalize_per_setup(load())
    rows, diffs = [], []
    for key in KEYS:
        name, make, feats, grid, prep = METHODS[key]
        print(name)
        oof, info = run_lofo(df, make, feats, grid=grid, prep_train=prep)
        save_run(f"{EXP}/lofo_{key}", oof, info, summarize(oof), {"experiment": EXP, "method": name, "grid": grid})
        raw = e1_run(key)["oof"]
        rows += [summary(f"{name}, raw (E1)", raw), summary(f"{name}, normalized", oof)]
        diffs.append({"method": name, "macro-F1 normalized minus raw": paired_diff(oof, raw),
                      "Setup 1 only": paired_diff(oof, raw, lambda o: o.fold != 6),
                      "Setup 2 only": paired_diff(oof, raw, lambda o: o.fold == 6)})
    s1s2, s2s1, _ = e4_cross_setup.run(df, exp=f"{EXP}/cross", keys=KEYS)
    answer = (f"Leave-one-fold-out, pooled macro-F1 raw -> normalized: "
              + "; ".join(f"{rows[2 * i]['method'].split(',')[0]} {rows[2 * i]['macro-F1']} -> {rows[2 * i + 1]['macro-F1']}"
                          for i in range(len(KEYS)))
              + f". Setup 2 potholes found raw -> normalized: "
              + "; ".join(f"{rows[2 * i]['method'].split(' ')[0]} {rows[2 * i]['S2 potholes']} -> {rows[2 * i + 1]['S2 potholes']}"
                          for i in range(len(KEYS))) + ".")
    write_table(EXP, "Does a label-free per-setup normalization make the methods transfer between setups?", answer, [
        ("Leave-one-fold-out (E1 protocol), raw vs normalized features", rows),
        ("Paired bootstrap, normalized minus raw (2,000 resamples; too narrow because windows overlap)", diffs),
        ("Normalized, train on Setup 1, test on Setup 2 (compare with E4)", s1s2),
        ("Normalized, train on Setup 2, test on Setup 1 (compare with E4)", s2s1),
        ("Caveat", "The per-setup medians use all real windows of that setup, including the unlabeled test windows, "
         "as an app would after a calibration drive. No labels are used.")])


if __name__ == "__main__":
    main()
