"""
E1, main comparison. Question: do the models beat the threshold rules, and by how much at the same 80% hit recall?

Phase 2: the baselines B0-B4. Phase 3 adds the models M1-M7.
    python -m src.experiments.e1_main
Writes results/e1_main/<id>/ (oof_predictions.csv, config.json, metrics.json, confusion.png, per_fold.png),
results/e1_main/table.md and results/e1_main/pr_curves.png.
"""
from src.baselines import BASELINES
from src.config import RESULTS
from src.cv import run_lofo, save_run
from src.metrics import headline_row, markdown_table, summarize
from src.plots import plot_confusion, plot_per_fold, plot_pr_curves
from src.prepare import load

OUT = RESULTS / "e1_main"
MAIN_BASELINE = "B3 STDEV(Z)"


def run_one(df, key, name, factory, feats, grid=None, prep_train=None):
    """One method through the leave-one-fold-out loop; saves its folder and figures. Returns (oof, info, summary)."""
    print(f"{name}")
    oof, info = run_lofo(df, factory, feats, grid=grid, prep_train=prep_train)
    s = summarize(oof)
    out = save_run(f"e1_main/{key}", oof, info, s,
                   {"experiment": "e1_main", "method": name, "features": feats, "grid": grid})
    plot_confusion(s["classes"]["confusion"], f"{name}: pooled out-of-fold (2,821 real windows)", out / "confusion.png")
    plot_per_fold(s["per_fold"], f"{name}: recall per test fold", out / "per_fold.png")
    return oof, info, s


def rule_table(info):
    """Per-fold cut-offs a baseline learned on its training folds."""
    return markdown_table([{"test fold": i["fold"], "learned rule": i["learned"]["rule"],
                            "pothole if h_max >=": f"{i['learned']['tau2_h_max']:.3g}",
                            "80%-recall threshold": f"{i['thr80']:.4g}"} for i in info])


def main():
    df = load()
    rows, curves, rules = [], {}, {}
    for key, (name, factory, feats) in BASELINES.items():
        oof, info, s = run_one(df, key, name, factory, feats)
        rows.append(headline_row(name, s))
        if key != "b0_never":                         # a constant score has no curve
            curves[name] = (oof.label, oof.score)
            rules[name] = rule_table(info)

    plot_pr_curves(curves, OUT / "pr_curves.png", baseline=MAIN_BASELINE)
    text = [
        "# E1: main comparison",
        "",
        "**Question:** do the models beat the threshold rules, and by how much at the same 80% hit recall?",
        "",
        "**Answer:** (filled in after Phase 3, when the models are added)",
        "",
        "Pooled out-of-fold results on the 2,821 real windows (2,714 normal, 81 speed bumps, 26 potholes). "
        "Recall is written as recall (caught/total). Pothole recall by setup: Setup 1 = folds 1-5 (6 potholes), "
        "Setup 2 = fold 6 (20 potholes). `@80` = at the threshold learned on the training folds to catch 80% of hits.",
        "",
        "## Baselines",
        "",
        markdown_table(rows),
        "",
        "## Cut-offs learned by each rule (training folds only)",
    ]
    for name, t in rules.items():
        text += ["", f"### {name}", "", t]
    (OUT / "table.md").write_text("\n".join(text) + "\n")
    print("\n" + markdown_table(rows))
    print(f"\nwritten to {OUT}")


if __name__ == "__main__":
    main()
