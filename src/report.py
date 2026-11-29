"""
Phase 7: the final tables and figures for the report, built from the saved results (run after run_all).

    python -m src.report

Writes results/final_tables.md and results/figures/fig1_... .png. Only the grouped feature importance is computed
here (out-of-fold: each outer fold's model, refit with the hyperparameters E1 chose for that fold, is scored on its
own test fold with each feature group shuffled); everything else is read from results/.
"""
import json
import re
import shutil

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.config import CLASSES, RESULTS, SEED
from src.experiments.e1_main import METHODS, load_run
from src.metrics import alert_events, class_report, false_alarms_per_minute, macro_f1, markdown_table, metrics_at_threshold
from src.plots import (FEATURE_GROUPS, INK, MUTED, SERIES, _save, _style, plot_confusion, plot_importance,
                       plot_per_fold, plot_pr_curves, plot_pr_panels)
from src.prepare import folds, load

FIG = RESULTS / "figures"
FINAL, BASE = "m7_hgb", "b3_stdev_z"


# ---------------------------------------------------------------- reading results
def md_section(path, title_start):
    """Body of the first '## <title...>' section of a results markdown file."""
    text = (RESULTS / path).read_text()
    m = re.search(rf"^## {re.escape(title_start)}.*?\n\n(.*?)(?=\n## |\Z)", text, re.S | re.M)
    return m.group(1).strip() if m else ""


def md_answer(path):
    return re.search(r"\*\*Answer:\*\* (.*)", (RESULTS / path).read_text()).group(1)


def parse_md_table(md):
    lines = [l for l in md.splitlines() if l.startswith("|")]
    head = [c.strip() for c in lines[0].strip("|").split("|")]
    return [dict(zip(head, [c.strip() for c in l.strip("|").split("|")])) for l in lines[2:]]


def rate(d):
    lo, hi = d["recall_ci"]
    return f"{d['recall']:.2f} ({d['tp']}/{d['n_true']}; {lo:.2f}-{hi:.2f})"


# ---------------------------------------------------------------- feature importance (out-of-fold)
def grouped_importance_oof(df, key=FINAL, n_repeats=5):
    """Drop in pooled macro-F1 when a feature group is shuffled inside every test fold. Returns {group: (mean, std)}."""
    name, make, feats, _, prep = METHODS[key]
    params = {f["fold"]: f["params"] for f in load_run(key)["config"]["folds"]}
    fold_models = []
    for f, tr, te in folds(df):
        train = prep(df.loc[tr]) if prep else df.loc[tr]
        fold_models.append((make(**params[f]).fit(train[feats], train.label.values), df.loc[te]))
    y = np.concatenate([t.label.values for _, t in fold_models])
    base = macro_f1(y, np.concatenate([m.predict(t[feats]) for m, t in fold_models]))
    rng = np.random.default_rng(SEED)
    out = {}
    for g, cols in FEATURE_GROUPS.items():
        drops = []
        for _ in range(n_repeats):
            preds = []
            for m, t in fold_models:
                X = t[feats].copy()
                X[cols] = X[cols].values[rng.permutation(len(X))]
                preds.append(m.predict(X))
            drops.append(base - macro_f1(y, np.concatenate(preds)))
        out[g] = (float(np.mean(drops)), float(np.std(drops)))
    return out, base


# ---------------------------------------------------------------- figures not drawn by the experiments
def plot_cross_setup(path):
    """macro-F1 per method: tested on a setup seen in training vs on an unseen setup (E1 split and E4)."""
    e1 = {r["method"]: r for r in parse_md_table(md_section("e1_main/table.md", "The same predictions split by setup"))}
    e4 = {r["method"]: r for r in parse_md_table(md_section("e4_cross_setup/table.md", "Train on Setup 2"))}
    keys = [BASE, "m4_knn", "m5_random_forest", "m6_logreg", FINAL]
    names = [METHODS[k][0] for k in keys]
    bars = [("Setup 1, setup seen in training (E1)", [float(e1[n]["Setup 1 macro-F1"]) for n in names], SERIES[0]),
            ("Setup 1, trained on Setup 2 only (E4)", [float(e4[n]["macro-F1"]) for n in names], SERIES[3]),
            ("Setup 2, trained on Setup 1 only (E1)", [float(e1[n]["Setup 2 macro-F1"]) for n in names], SERIES[1])]
    x = np.arange(len(names))
    w = 0.26
    fig, ax = plt.subplots(figsize=(7.6, 3.8))
    for i, (lab, vals, col) in enumerate(bars):
        xs = x + (i - 1) * (w + 0.02)
        ax.bar(xs, vals, width=w, color=col, label=lab)
        for xi, v in zip(xs, vals):
            ax.text(xi, v + 0.01, f"{v:.2f}", ha="center", fontsize=7, color=INK)
    ax.set_xticks(x, [n.replace(" (", "\n(").replace("M7 gradient boosting", "M7 gradient\nboosting")
                      .replace("M5 random forest", "M5 random\nforest").replace("M6 logistic regression", "M6 logistic\nregression")
                      for n in names], fontsize=8)
    ax.set_ylim(0, 0.75)
    ax.set_ylabel("macro-F1")
    ax.set_title("Seen vs unseen car and phone", loc="left", fontsize=11, color=INK, pad=24)
    _style(ax)
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, fontsize=8, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3)
    return _save(fig, path)


def plot_leakage(path):
    rows = parse_md_table(md_section("e6_leakage/table.md", "M7"))
    labels = ["correct\n(our protocol)", "random split", "synthetic rows\nalso tested", "random split +\nsynthetic tested"]
    vals = [float(r["macro-F1"]) for r in rows]
    pot = [r["pothole recall"].split(" ")[1].strip("()") for r in rows]
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    cols = [SERIES[0]] + [SERIES[1]] * 3
    ax.bar(range(4), vals, width=0.6, color=cols)
    for i, (v, p) in enumerate(zip(vals, pot)):
        ax.text(i, v + 0.015, f"{v:.2f}\npotholes {p}", ha="center", fontsize=8, color=INK)
    ax.set_xticks(range(4), labels, fontsize=8)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("macro-F1 (same model, same data)")
    ax.set_title("What evaluation mistakes would report (E6)", loc="left", fontsize=11, color=INK)
    _style(ax)
    ax.grid(axis="x", visible=False)
    return _save(fig, path)


def make_figures(df):
    FIG.mkdir(parents=True, exist_ok=True)
    m7, b3 = load_run(FINAL), load_run(BASE)
    n7, nb = METHODS[FINAL][0], METHODS[BASE][0]
    plot_confusion(m7["metrics"]["classes"]["confusion"], f"{n7}: pooled out-of-fold (2,821 real windows)",
                   FIG / "fig1_confusion_final_model.png")
    pts = {}
    for k, nm in [(FINAL, n7), (BASE, nb)]:
        o = load_run(k)["oof"]
        a = metrics_at_threshold(o.label, o.score, o.thr80)
        pts[nm] = (a["hit_recall"], a["precision"], f"{nm.split()[0]} at its learned 80% threshold:\n"
                                                    f"{a['hits_caught']}/{a['n_hits']} hits, precision {a['precision']:.2f}")
    curves = lambda m: {nb: (b3["oof"].label[m(b3["oof"])], b3["oof"].score[m(b3["oof"])]),
                        n7: (m7["oof"].label[m(m7["oof"])], m7["oof"].score[m(m7["oof"])])}
    plot_pr_curves(curves(lambda o: o.fold > 0), FIG / "fig2_pr_final_vs_b3.png", baseline=nb,
                   title=f"{n7} vs {nb}: precision-recall, pooled", points=pts)
    plot_pr_panels({"Setup 1 (folds 1-5)": curves(lambda o: o.fold != 6),
                    "Setup 2 (fold 6, unseen car and phone)": curves(lambda o: o.fold == 6)},
                   FIG / "fig3_pr_by_setup.png", baseline=nb,
                   title=f"{n7} vs {nb}: precision-recall by setup (same out-of-fold predictions)")
    plot_per_fold(m7["metrics"]["per_fold"], f"{n7}: recall per test fold", FIG / "fig4_per_fold_final_model.png")
    plot_cross_setup(FIG / "fig5_cross_setup.png")
    imp, base = grouped_importance_oof(df)
    plot_importance(imp, f"{n7}: grouped feature importance (out-of-fold, macro-F1 {base:.3f})",
                    FIG / "fig6_feature_importance.png")
    (RESULTS / "figures" / "feature_importance.json").write_text(json.dumps(
        {"pooled_macro_f1": base, "drop_when_shuffled": {g: {"mean": m, "std": s} for g, (m, s) in imp.items()}},
        indent=2))
    for src, dst in [(RESULTS / "e1_main" / "m1_tree_depth3" / "tree.png", "fig7_tree_m1.png"),
                     (RESULTS / "error_analysis" / "buckets.png", "fig8_error_buckets.png"),
                     (RESULTS / "error_analysis" / "traces_false_alarms_setup1.png", "fig9_false_alarm_traces.png")]:
        if src.exists():
            shutil.copy(src, FIG / dst)
    plot_leakage(FIG / "fig10_leakage.png")
    return imp, base


# ---------------------------------------------------------------- tables
def main_table():
    rows = []
    diffs = {r["model"]: r for r in parse_md_table(md_section("e1_main/table.md", "Models vs B3"))}
    for k in METHODS:
        r = load_run(k)
        if r is None:
            continue
        m = r["metrics"]
        pc = m["classes"]["per_class"]
        a = m.get("at_80_recall", {})
        rows.append({"method": METHODS[k][0], "macro-F1": f"{m['classes']['macro_f1']:.3f}",
                     "vs B3 [95%]": (f"{diffs[METHODS[k][0]]['macro-F1 minus B3']} {diffs[METHODS[k][0]]['95% interval']}"
                                     if METHODS[k][0] in diffs else "—"),
                     "bump recall (count; 95%)": rate(pc["speed_bump"]), "pothole recall (count; 95%)": rate(pc["pothole"]),
                     "false alarms": f"{pc['normal']['n_true'] - pc['normal']['tp']}/{pc['normal']['n_true']}",
                     "hit AP": f"{m['hit']['ap']:.3f}",
                     "@80: hits caught, precision": f"{a['hits_caught']}/{a['n_hits']}, {a['precision']:.2f}" if a else ""})
    return rows


def setup_table():
    rows = parse_md_table(md_section("e1_main/table.md", "The same predictions split by setup"))
    keep = ["method", "Setup 1 macro-F1", "Setup 1 minus B3 [95%]", "Setup 1 bumps", "Setup 1 potholes",
            "Setup 1 false alarms", "Setup 2 macro-F1", "Setup 2 minus B3 [95%]", "Setup 2 bumps", "Setup 2 potholes",
            "Setup 2 false alarms"]
    return [{k: (r.get(k) or "—") for k in keep} for r in rows]


def e7_table():
    rows = parse_md_table(md_section("e7_constraint/table.md", "Measured on"))
    keep = ["method", "macro-F1 (pooled)", "size (KB)", "what it stores", "model time ms / window (batch)",
            "single call ms: median", "within budget"]
    return [{k: r[k] for k in keep} for r in rows]


def driver_table():
    """What a driver in the Setup-1 car would experience with each method's class decisions (not the 80% threshold)."""
    rows = []
    for k in [BASE, "m4_knn", "m5_random_forest", FINAL]:
        o = load_run(k)["oof"]
        s1 = o[o.fold != 6]
        normal = s1.label == "normal"
        fa = int((normal & (s1.pred != "normal")).sum())
        ev, summ = alert_events(o, o.pred != "normal")
        hits = s1[s1.label != "normal"]
        rows.append({"method": METHODS[k][0], "hit windows caught": f"{int((hits.pred != 'normal').sum())}/{len(hits)}",
                     "false-alarm windows": f"{fa}/{int(normal.sum())}",
                     "false-alarm windows per minute": f"{false_alarms_per_minute(fa, int(normal.sum())):.2f}",
                     "alerts (merged windows)": summ["events"], "false alerts": summ["false_events"],
                     "false alerts per minute": f"{summ['false_events_per_min']:.2f}",
                     "minutes of driving": f"{summ['drive_minutes']:.1f}"})
    return rows


def write_tables(imp, base):
    n7 = METHODS[FINAL][0]
    T = ["# Final tables", "",
         "All numbers are read from `results/` (written by code). Pooled out-of-fold over the 2,821 real windows "
         "(2,714 normal, 81 speed bumps, 26 potholes) unless stated. Recall is written as recall (caught/total; 95% "
         "Wilson interval). Bootstrap intervals are paired over test windows and too narrow, because windows overlap "
         "in time. Setup 1 = folds 1-5; Setup 2 = fold 6.", "",
         "## Table 1. E1: baselines and models (leave-one-fold-out, nested tuning)", "", markdown_table(main_table()), "",
         "`@80` = at the threshold learned on the training folds to catch 80% of hits; for the models it collapses to "
         "about 0 (see `results/e1_main/table.md`).", "",
         "## Table 2. E1 split by setup (same predictions)", "",
         "Setup 1 rows: the training folds include other Setup-1 folds (seen car and phone). Setup 2 rows: the model "
         "has only seen Setup 1 (unseen car and phone).", "", markdown_table(setup_table()), "",
         "## Table 3. E4: train on one setup, test on the other", "",
         f"**Answer:** {md_answer('e4_cross_setup/table.md')}", "",
         "### Setup 1 → Setup 2", "", md_section("e4_cross_setup/table.md", "Train on Setup 1"), "",
         "### Setup 2 → Setup 1", "", md_section("e4_cross_setup/table.md", "Train on Setup 2"), "",
         "## Table 4. Ablations", "",
         "### E2: synthetic pothole rows", "", f"**Answer:** {md_answer('e2_synthetic/table.md')}", "",
         md_section("e2_synthetic/table.md", "Paired bootstrap"), "",
         f"### E5: feature sets ({n7})", "", f"**Answer:** {md_answer('e5_features/table.md')}", "",
         md_section("e5_features/table.md", "Paired bootstrap"), "",
         "### E8: per-setup normalization", "", f"**Answer:** {md_answer('e8_normalization/table.md')}", "",
         md_section("e8_normalization/table.md", "Paired bootstrap"), "",
         "## Table 5. E6: what evaluation mistakes would report", "", f"**Answer:** {md_answer('e6_leakage/table.md')}", "",
         md_section("e6_leakage/table.md", "M7"), "",
         "## Table 6. E7: size and speed (budget < 1 MB, < 1 ms of model time per window)", "",
         f"**Answer:** {md_answer('e7_constraint/table.md')}", "", markdown_table(e7_table()), "",
         f"## Table 7. Grouped feature importance of {n7} (out-of-fold)", "",
         f"Drop in pooled macro-F1 ({base:.3f}) when a group is shuffled inside each test fold (5 repeats).", "",
         markdown_table([{"feature group": g, "features": ", ".join(FEATURE_GROUPS[g]), "macro-F1 drop": f"{m:.3f}",
                          "std": f"{s:.3f}"} for g, (m, s) in sorted(imp.items(), key=lambda t: -t[1][0])]), "",
         f"## Table 8. Error analysis of {n7}", "", md_section("error_analysis/summary.md", "Error buckets"), "",
         "## Table 9. What a driver would experience (Setup 1, class decisions, E1 out-of-fold)", "",
         "Consecutive flagged windows of one recording are merged into one alert; an alert is false if none of its "
         "windows is a labeled hit. Setup 2 is left out: its separate recordings cannot be lined up in time.", "",
         markdown_table(driver_table()), "",
         "## Figures (`results/figures/`)", "",
         "| file | shows |", "|---|---|",
         "| fig1_confusion_final_model.png | pooled confusion matrix of the final model |",
         "| fig2_pr_final_vs_b3.png | precision-recall of the final model vs B3, with the learned 80% thresholds |",
         "| fig3_pr_by_setup.png | the same curves for Setup 1 and Setup 2 separately |",
         "| fig4_per_fold_final_model.png | recall per test fold with counts |",
         "| fig5_cross_setup.png | macro-F1 on a seen vs an unseen car and phone |",
         "| fig6_feature_importance.png | grouped feature importance (out-of-fold) |",
         "| fig7_tree_m1.png | the depth-3 decision tree (explanation) |",
         "| fig8_error_buckets.png | errors by type and setup |",
         "| fig9_false_alarm_traces.png | raw signal at the most confident false alarms |",
         "| fig10_leakage.png | scores that evaluation mistakes would report |", ""]
    (RESULTS / "final_tables.md").write_text("\n".join(T))


def main():
    df = load()
    imp, base = make_figures(df)
    write_tables(imp, base)
    print(f"written {RESULTS / 'final_tables.md'} and {FIG}")


if __name__ == "__main__":
    main()
