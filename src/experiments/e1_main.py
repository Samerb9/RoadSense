"""
E1, main comparison. Question: do the models beat the threshold rules, and by how much at the same 80% hit recall?

    python -m src.experiments.e1_main                 # every baseline and model
    python -m src.experiments.e1_main m5_random_forest b3_stdev_z    # only these (the table uses all saved runs)

Writes results/e1_main/<id>/ (oof_predictions.csv, config.json, metrics.json, confusion.png, per_fold.png),
and results/e1_main/table.md, pr_curves.png (models vs B3), pr_curves_baselines.png,
m1_tree_depth3/tree_rules.txt and tree.png.
"""
import json
import sys
from collections import Counter

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.tree import export_text, plot_tree

from src.baselines import BASELINES
from src.config import RESULTS
from src.cv import run_lofo, save_run
from src.metrics import bootstrap_diff, class_report, headline_row, hit_metrics, markdown_table, summarize
from src.models import MODELS
from src.plots import plot_confusion, plot_per_fold, plot_pr_curves
from src.prepare import load

OUT = RESULTS / "e1_main"
MAIN_BASELINE = "b3_stdev_z"
SIMPLE_MODELS = {"m1_tree_depth3", "m2_tree_tuned", "m6_logreg"}    # preferred if within 0.02 macro-F1
# id -> (name, make_model, features, grid, prep_train)
METHODS = {**{k: (n, f, feats, None, None) for k, (n, f, feats) in BASELINES.items()}, **MODELS}


def run_one(df, key):
    """One method through the leave-one-fold-out loop; saves its folder and figures."""
    name, make, feats, grid, prep = METHODS[key]
    print(f"\n{name}")
    oof, info = run_lofo(df, make, feats, grid=grid, prep_train=prep)
    s = summarize(oof)
    out = save_run(f"e1_main/{key}", oof, info, s, {"experiment": "e1_main", "method": name, "features": feats,
                                                     "grid": grid, "prep_train": getattr(prep, "__name__", None)})
    plot_confusion(s["classes"]["confusion"], f"{name}: pooled out-of-fold (2,821 real windows)", out / "confusion.png")
    plot_per_fold(s["per_fold"], f"{name}: recall per test fold", out / "per_fold.png")


def load_run(key):
    d = OUT / key
    if not (d / "metrics.json").exists():
        return None
    return {"oof": pd.read_csv(d / "oof_predictions.csv"), "metrics": json.loads((d / "metrics.json").read_text()),
            "config": json.loads((d / "config.json").read_text())}


def export_m1_tree(df):
    """
    M1's rules for the report: refit on all rows with the min_samples_leaf chosen most often across the outer folds.
    For explanation only; the reported scores come from the out-of-fold runs.
    """
    run = load_run("m1_tree_depth3")
    if run is None:
        return
    name, make, feats, _, _ = METHODS["m1_tree_depth3"]
    leaf = Counter(f["params"]["min_samples_leaf"] for f in run["config"]["folds"]).most_common(1)[0][0]
    tree = make(min_samples_leaf=leaf).fit(df[feats], df.label).named_steps["clf"]
    d = OUT / "m1_tree_depth3"
    (d / "tree_rules.txt").write_text(
        f"M1 decision tree, depth 3, min_samples_leaf={leaf}, fit on all rows (for explanation only).\n"
        f"Class order in 'value' and 'class': {list(tree.classes_)}\n\n"
        + export_text(tree, feature_names=feats, decimals=3, show_weights=True))
    fig, ax = plt.subplots(figsize=(15, 6.5))
    plot_tree(tree, feature_names=feats, class_names=list(tree.classes_), filled=False, impurity=False,
              proportion=True, rounded=True, fontsize=8, ax=ax)
    ax.set_title(f"M1 decision tree (depth 3, min_samples_leaf={leaf}), fit on all rows: explanation only",
                 loc="left", fontsize=11)
    fig.savefig(d / "tree.png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def choose_model(runs):
    """The selection rule fixed before running E1 (NOTES.md, Decisions). E7's size/latency check comes later."""
    models = {k: r for k, r in runs.items() if k in MODELS}
    f1 = {k: r["metrics"]["classes"]["macro_f1"] for k, r in models.items()}
    pot = {k: r["metrics"]["classes"]["per_class"]["pothole"]["recall"] for k, r in models.items()}
    best = max(f1, key=lambda k: (f1[k], pot[k]))
    simple = [k for k in f1 if k in SIMPLE_MODELS and f1[best] - f1[k] <= 0.02]
    pick = max(simple, key=lambda k: (f1[k], pot[k])) if simple and best not in SIMPLE_MODELS else best
    why = (f"highest pooled macro-F1 ({f1[best]:.3f})" if pick == best else
           f"within 0.02 of the best ({METHODS[best][0]}, {f1[best]:.3f}) and simpler")
    return pick, why


def write_table(df):
    runs = {k: r for k in METHODS if (r := load_run(k)) is not None}
    rows = [headline_row(METHODS[k][0], r["metrics"]) for k, r in runs.items()]
    text = ["# E1: main comparison", "",
            "**Question:** do the models beat the threshold rules, and by how much at the same 80% hit recall?", ""]

    b3 = runs.get(MAIN_BASELINE)
    if b3 is not None and any(k in MODELS for k in runs):
        pick, why = choose_model(runs)
        pm, bm = runs[pick]["metrics"], b3["metrics"]
        a, b = pm["at_80_recall"], bm["at_80_recall"]
        text += [f"**Answer:** chosen model so far: **{METHODS[pick][0]}** ({why}; the E7 size and latency check is "
                 f"still to come). Macro-F1 {pm['classes']['macro_f1']:.3f} vs {bm['classes']['macro_f1']:.3f} for "
                 f"B3 STDEV(Z). At the 80% threshold it catches {a['hits_caught']}/{a['n_hits']} hits with precision "
                 f"{a['precision']:.2f} and {a['false_alarms']} false alarms, vs {b['hits_caught']}/{b['n_hits']}, "
                 f"{b['precision']:.2f} and {b['false_alarms']} for B3.", ""]
    text += ["Pooled out-of-fold results on the 2,821 real windows (2,714 normal, 81 speed bumps, 26 potholes). "
             "Recall is written as recall (caught/total). Pothole recall by setup: Setup 1 = folds 1-5 (6 potholes), "
             "Setup 2 = fold 6 (20 potholes). `@80` = at the threshold learned on the training folds to catch 80% "
             "of hits; on the test folds recall can land above or below 80%.", "", markdown_table(rows), "",
             "**Why the `@80` columns look broken for the models.** Each method learns its 80% threshold from "
             "predictions on its own training folds. For test folds 1-5 those training predictions include fold 6, "
             "where a model trained only on Setup 1 gives most hits a probability near 0, and fold 6 holds about 70% "
             "of the training hits. To still reach 80% the threshold falls to about 0, so the model flags almost every "
             "window. The `@80` numbers of the models therefore show the cross-setup problem, not their ranking "
             "quality (see hit AP and the Setup 1 / Setup 2 table). Kept as pre-specified; no extra threshold-free "
             "column was added (decision 2026-11-28).", ""]

    if b3 is not None:
        comp = []
        for k, r in runs.items():
            if k not in MODELS:
                continue
            o = r["oof"].merge(b3["oof"][["row_id", "pred"]], on="row_id", suffixes=("", "_b3"))
            d = bootstrap_diff(o.label, o.pred, o.pred_b3)
            comp.append({"model": METHODS[k][0], "macro-F1 minus B3": f"{d['diff']:+.3f}",
                         "95% interval": f"[{d['ci'][0]:+.3f}, {d['ci'][1]:+.3f}]",
                         "interval excludes 0": "yes" if d["ci"][0] > 0 or d["ci"][1] < 0 else "no"})
        if comp:
            text += ["## Models vs B3 STDEV(Z): paired bootstrap of the macro-F1 difference", "",
                     "2,000 resamples of the test windows (seed 490). Windows overlap in time, so these intervals are "
                     "too narrow: treat \"yes\" as \"likely better on this small dataset\", not as proof.", "",
                     markdown_table(comp), ""]

    split = []
    for k, r in runs.items():
        o, row = r["oof"], {"method": METHODS[k][0]}
        for tag, m in [("Setup 1", o.fold != 6), ("Setup 2", o.fold == 6)]:
            g = o[m]
            c = class_report(g.label, g.pred)
            pc = c["per_class"]
            row.update({f"{tag} macro-F1": f"{c['macro_f1']:.3f}", f"{tag} AP": f"{hit_metrics(g.label, g.score)['ap']:.3f}",
                        f"{tag} bumps": f"{pc['speed_bump']['tp']}/{pc['speed_bump']['n_true']}",
                        f"{tag} potholes": f"{pc['pothole']['tp']}/{pc['pothole']['n_true']}",
                        f"{tag} false alarms": f"{pc['normal']['n_true'] - pc['normal']['tp']}/{pc['normal']['n_true']}"})
            if b3 is not None and k in MODELS:
                mb = o.merge(b3["oof"][["row_id", "pred"]], on="row_id", suffixes=("", "_b3"))
                mb = mb[(mb.fold != 6) if tag == "Setup 1" else (mb.fold == 6)]
                d = bootstrap_diff(mb.label, mb.pred, mb.pred_b3)
                row[f"{tag} minus B3 [95%]"] = f"{d['diff']:+.3f} [{d['ci'][0]:+.3f}, {d['ci'][1]:+.3f}]"
        split.append(row)
    text += ["## The same predictions split by setup", "",
             "Setup 1 = folds 1-5: when one of them is tested, the training rows include the other Setup-1 folds and "
             "all of Setup 2 (the model has seen this car and phone). Setup 2 = fold 6: when it is tested, the model "
             "has only seen Setup 1 (a new car and phone). Same out-of-fold predictions as above, nothing refit.", "",
             markdown_table(split), ""]

    params = []
    for k, r in runs.items():
        if k in MODELS:
            row = {"model": METHODS[k][0]}
            row.update({f"fold {f['fold']}": ", ".join(f"{p}={v}" for p, v in f["params"].items())
                        for f in r["config"]["folds"]})
            params.append(row)
    if params:
        text += ["## Hyperparameters chosen in each outer fold (nested tuning)", "", markdown_table(params), ""]

    text += ["## Cut-offs learned by each rule (training folds only)"]
    for k, r in runs.items():
        if k in BASELINES and k != "b0_never":
            text += ["", f"### {METHODS[k][0]}", "", markdown_table(
                [{"test fold": f["fold"], "learned rule": f["learned"]["rule"],
                  "pothole if h_max >=": f"{f['learned']['tau2_h_max']:.3g}", "80%-recall threshold": f"{f['thr80']:.4g}"}
                 for f in r["config"]["folds"]])]
    (OUT / "table.md").write_text("\n".join(text) + "\n")

    curves = lambda keys: {METHODS[k][0]: (runs[k]["oof"].label, runs[k]["oof"].score) for k in keys if k in runs}
    base_name = METHODS[MAIN_BASELINE][0]
    plot_pr_curves(curves([MAIN_BASELINE] + list(MODELS)), OUT / "pr_curves.png", baseline=base_name,
                   title="Models vs B3 STDEV(Z): precision-recall, hit vs normal (pooled out-of-fold)")
    plot_pr_curves(curves([k for k in BASELINES if k != "b0_never"]), OUT / "pr_curves_baselines.png",
                   baseline=base_name, title="Baselines: precision-recall, hit vs normal (pooled out-of-fold)")
    print("\n" + markdown_table(rows))
    print(f"\nwritten to {OUT}")


def main(keys=None):
    df = load()
    for k in keys or METHODS:
        run_one(df, k)
    export_m1_tree(df)
    write_table(df)


if __name__ == "__main__":
    main(sys.argv[1:] or None)
