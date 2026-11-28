"""
E2, synthetic ablation. Question: do the 52 synthetic pothole rows help on real test windows?

    python -m src.experiments.e2_synthetic

The 3 best models of E1 (pooled macro-F1) are rerun exactly as in E1 (nested tuning, same folds), except that
synthetic rows are removed from every training step. Test rows are real in both cases, so the comparison is paired.
"""
from src.cv import run_lofo, save_run
from src.experiments.common import e1_run, paired_diff, summary, write_table
from src.experiments.e1_main import METHODS
from src.metrics import summarize
from src.prepare import load

EXP = "e2_synthetic"
KEYS = ["m7_hgb", "m5_random_forest", "m4_knn"]    # best 3 models of E1 by pooled macro-F1


def real_only(train_df):
    return train_df[train_df.source == "real"]


def main():
    df = load()
    rows, diffs = [], []
    for key in KEYS:
        name, make, feats, grid, prep = METHODS[key]
        print(name)
        prep_ns = (lambda d, p=prep: p(real_only(d))) if prep else real_only
        oof, info = run_lofo(df, make, feats, grid=grid, prep_train=prep_ns)
        save_run(f"{EXP}/{key}_no_synthetic", oof, info, summarize(oof),
                 {"experiment": EXP, "method": name, "training": "real rows only", "grid": grid})
        with_syn = e1_run(key)["oof"]
        rows += [summary(f"{name}, with synthetic (E1)", with_syn), summary(f"{name}, real rows only", oof)]
        diffs.append({"model": name, "macro-F1 (real only) minus (with synthetic)": paired_diff(oof, with_syn),
                      "pothole recall with": summary("", with_syn)["S1 potholes"] + " + " + summary("", with_syn)["S2 potholes"],
                      "pothole recall without": summary("", oof)["S1 potholes"] + " + " + summary("", oof)["S2 potholes"]})
    lower = [d for d in diffs if d["macro-F1 (real only) minus (with synthetic)"].split()[0].startswith("-")]
    answer = (f"Removing the synthetic rows lowers pooled macro-F1 for {len(lower)} of {len(diffs)} models: "
              + "; ".join(f"{d['model']} {d['macro-F1 (real only) minus (with synthetic)']}" for d in diffs)
              + ". Pothole recall (Setup 1 + Setup 2) with / without synthetic: "
              + "; ".join(f"{d['model']} {d['pothole recall with']} / {d['pothole recall without']}" for d in diffs) + ".")
    write_table(EXP, "Do the 52 synthetic pothole rows help on real test windows?", answer, [
        ("Same protocol as E1, with and without synthetic rows in training", rows),
        ("Paired bootstrap of the difference (2,000 resamples; too narrow because windows overlap)", diffs)])


if __name__ == "__main__":
    main()
