"""
E1 (C4, C6): which model is best, and does ML beat the threshold rules?
Reads results/e1/<ID>/ and writes results/e1/table.md, fig_e1_macro_f1.png, fig_e1_confusion.png.
"""
import json
import os

import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import binomtest, chi2
from sklearn.metrics import f1_score

from common import CLASSES, FOLDS, RESULTS, fmt, md_table

E1 = os.path.join(RESULTS, "e1")
IDS = [i for i in ["B0", "B1", "B2", "B3", "B4", "M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8"] if os.path.exists(os.path.join(E1, i, "metrics.json"))]
M = {i: json.load(open(os.path.join(E1, i, "metrics.json"))) for i in IDS}
INFO = {i: json.load(open(os.path.join(E1, i, "info.json"))) for i in IDS}
OOF = {i: pd.read_csv(os.path.join(E1, i, "oof.csv")).sort_values("row").reset_index(drop=True) for i in IDS}


def mcnemar(a, b, y):
    """McNemar test (C6) of models a vs b on the same rows. Returns (b_count, c_count, p)."""
    ra, rb = a == y, b == y
    n01, n10 = int((ra & ~rb).sum()), int((~ra & rb).sum())
    if n01 + n10 == 0:
        return n01, n10, 1.0
    if n01 + n10 < 25:
        return n01, n10, binomtest(n01, n01 + n10, 0.5).pvalue
    stat = (abs(n01 - n10) - 1) ** 2 / (n01 + n10)
    return n01, n10, float(chi2.sf(stat, 1))


def fold_wins(a, b):
    return sum(M[a]["fold_macro_f1"][str(f)] > M[b]["fold_macro_f1"][str(f)] for f in FOLDS)


y = OOF["B1"].label.to_numpy()
rows = []
for i in IDS:
    m, info = M[i], INFO[i]
    tr = np.mean([v["train_macro_f1"] for v in info["folds"].values()])
    row = {"ID": i, "model": info["name"].split(" ", 1)[1],
           "macro-F1": fmt(m["macro_f1"]), "fold mean ± std": f"{m['fold_mean']:.3f} ± {m['fold_std']:.3f}",
           "train macro-F1": fmt(tr), "gap": fmt(tr - m["fold_mean"]),
           "pothole recall": f"{m['pothole_recall']:.2f} ({m['pothole_recall_counts']})",
           "pothole precision": f"{fmt(m['pothole_precision'], 2)} ({m['pothole_precision_counts']})",
           "bump recall": f"{m['speed_bump_recall']:.2f} ({m['speed_bump_recall_counts']})",
           "false alarms / min": fmt(m["false_alarms_per_min"], 1),
           "macro AUC": fmt(m["macro_auc_ovr"]), "hit AP": fmt(m["hit_ap"]),
           "precision @80 % recall": f"{fmt(m['p80_precision'], 2)} (recall {fmt(m['p80_recall'], 2)})"}
    if i not in ("B0", "B1"):
        n01, n10, p = mcnemar(OOF[i].pred.to_numpy(), OOF["B1"].pred.to_numpy(), y)
        row["vs B1: McNemar"] = f"{n01} vs {n10}, p = {p:.3g}"
        row["vs B1: fold wins"] = f"{fold_wins(i, 'B1')}/5"
    rows.append(row)

ml = [i for i in IDS if i.startswith("M")]
best = max(ml, key=lambda i: M[i]["macro_f1"])
# selection rule (the project spec 8): a simple model within 0.02 of the best wins
# rule 2 only applies when the best model is not already one of the simple models (NB, logistic regression, tree)
SIMPLE = ["M1", "M2", "M5"]
if best in SIMPLE:
    chosen = best
else:
    simple = [i for i in SIMPLE if i in M and M[best]["macro_f1"] - M[i]["macro_f1"] <= 0.02]
    chosen = max(simple, key=lambda i: M[i]["macro_f1"]) if simple else best
# per-class confusion for chosen + B1
cols = ["ID", "model", "macro-F1", "fold mean ± std", "train macro-F1", "gap", "pothole recall", "pothole precision",
        "bump recall", "false alarms / min", "macro AUC", "hit AP", "precision @80 % recall", "vs B1: McNemar", "vs B1: fold wins"]
params = "\n".join(f"- **{i}**: " + "; ".join(f"fold {f}: {json.dumps(v['params'])}" for f, v in INFO[i]["folds"].items())
                   for i in ml)
def rule_txt(v):
    L = v["learned"]; op = "≥" if L["split_direction"] > 0 else "≤"
    return f"hit if score ≥ {L['tau']:.3g}; then pothole if {L['split_feature']} {op} {L['split_direction'] * L['tau2']:.3g}, else bump"
learned = "\n".join(f"- **{i}**: " + "; ".join(f"fold {f}: {rule_txt(v)}"
                                            for f, v in INFO[i]["folds"].items()) for i in ["B1", "B2", "B3", "B4"] if i in INFO)
mf = pd.DataFrame({i: M[i]["fold_macro_f1"] for i in IDS}).T.round(3)

# McNemar on hit windows only and pothole-recall Z-test, chosen vs B1
hitmask = y != "normal"
n01h, n10h, ph = mcnemar(OOF[chosen].pred.to_numpy()[hitmask], OOF["B1"].pred.to_numpy()[hitmask], y[hitmask])
pot = y == "pothole"
k1, k2, n = int((OOF[chosen].pred.to_numpy()[pot] == "pothole").sum()), int((OOF["B1"].pred.to_numpy()[pot] == "pothole").sum()), int(pot.sum())
pp = (k1 + k2) / (2 * n); zval = (k1 / n - k2 / n) / np.sqrt(pp * (1 - pp) * 2 / n)

def block_bootstrap(a, b, n=2000, seed=490):
    """Paired bootstrap of macro-F1(a) - macro-F1(b), resampling the file-order segments (whole recordings)."""
    o = OOF[a]; seg = o.segment.to_numpy(); ids = np.unique(seg); rng = np.random.default_rng(seed)
    idx = {g: np.flatnonzero(seg == g) for g in ids}
    pa, pb, yy = OOF[a].pred.to_numpy(), OOF[b].pred.to_numpy(), o.label.to_numpy()
    diffs = []
    for _ in range(n):
        r = np.concatenate([idx[g] for g in rng.choice(ids, len(ids))])
        diffs.append(f1_score(yy[r], pa[r], average="macro", labels=CLASSES) - f1_score(yy[r], pb[r], average="macro", labels=CLASSES))
    diffs = np.array(diffs)
    return float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5)), float((diffs > 0).mean())

lo, hi, share = block_bootstrap(chosen, "B1")
passes = (min(p_all := mcnemar(OOF[chosen].pred.to_numpy(), OOF["B1"].pred.to_numpy(), y)[2], 1) < 0.05) and fold_wins(chosen, "B1") >= 4

md = f"""# E1: which model is best, and does ML beat the threshold rules? (C4, C6)

**Answer:** the best ML model by pooled macro-F1 is {INFO[best]['name']} ({M[best]['macro_f1']:.3f}); by the selection rule (Section 8) the candidate is **{INFO[chosen]['name']} ({M[chosen]['macro_f1']:.3f})**. The proposal's rule B1 scores {M['B1']['macro_f1']:.3f}. Gains over the rule are small: see the McNemar and fold-win columns before calling any model better.

All numbers are out-of-fold: every window was predicted by a model that never saw its fold (nested leave-one-fold-out, 4,751 windows). Counts in brackets. "gap" = mean training-fold macro-F1 − mean test-fold macro-F1 (bias–variance, C6). McNemar: windows the model gets right and B1 wrong vs the reverse; p < 0.05 means a real difference, but windows overlap, so p is too small and fold wins (≥ 4/5 needed) are the stricter check.

{md_table(rows, cols)}

## Macro-F1 per test fold
{mf.to_markdown()}

## {INFO[chosen]['name']} vs B1, more tests (C6)
- McNemar on hit windows only: {n01h} hit windows right only with the model, {n10h} only with B1, p = {ph:.3g}.
- McNemar on all windows: p = {p_all:.3g}; fold wins {fold_wins(chosen, 'B1')}/5.
- Pothole recall Z-test: {k1}/{n} vs {k2}/{n}, z = {zval:.2f} (|z| > 1.96 is significant at 5 %).
- Block bootstrap over the 88 segments (2,000 resamples): macro-F1 difference 95 % interval [{lo:+.3f}, {hi:+.3f}]; the model is ahead in {100*share:.0f} % of resamples.
- **Selection rule 3 (beat B1 by McNemar on all windows, p < 0.05, and in ≥ 4 of 5 folds): {"passed" if passes else "NOT passed"}.**

## Chosen hyperparameters per outer fold (inner search)
{params}

## What the rules learned (training folds only)
{learned}
"""
open(os.path.join(E1, "table.md"), "w").write(md)

# figure: pooled macro-F1 with fold values
PAL_RULE, PAL_ML = "#9b9a94", "#2a78d6"
fig, ax = plt.subplots(figsize=(9, 4.2))
order = IDS
for k, i in enumerate(order):
    c = PAL_RULE if i.startswith("B") else PAL_ML
    ax.bar(k, M[i]["macro_f1"], 0.6, color=c)
    ax.scatter([k] * 5, [M[i]["fold_macro_f1"][str(f)] for f in FOLDS], s=10, color="#333", zorder=3, linewidths=0)
    ax.text(k, M[i]["macro_f1"] + 0.01, f"{M[i]['macro_f1']:.3f}", ha="center", va="bottom", fontsize=7)
ax.axhline(M["B1"]["macro_f1"], color="#eb6834", lw=1, ls="--"); ax.text(-0.4, M["B1"]["macro_f1"] + 0.06, "dashed line = B1 (proposal's rule)", color="#eb6834", ha="left", fontsize=8)
ax.set_xticks(range(len(order)), [INFO[i]["name"] for i in order], fontsize=7, rotation=35, ha="right")
ax.set_ylabel("macro-F1 (bar = pooled, dots = folds)"); ax.set_ylim(0, 0.7)
ax.set_title("E1: grey = threshold rules, blue = ML models")
plt.tight_layout(); plt.savefig(os.path.join(E1, "fig_e1_macro_f1.png"), dpi=150); plt.close()

# figure: confusion matrices (row-normalized, counts annotated)
show = ["B1", chosen] + ([best] if best != chosen else [])
fig, axs = plt.subplots(1, len(show), figsize=(3.6 * len(show), 3.3))
for a, i in zip(np.atleast_1d(axs), show):
    cm = np.array(M[i]["confusion"]); rn = cm / cm.sum(1, keepdims=True)
    a.imshow(rn, cmap="Blues", vmin=0, vmax=1)
    for r in range(3):
        for c in range(3):
            a.text(c, r, f"{cm[r, c]}\n{100*rn[r, c]:.0f} %", ha="center", va="center", fontsize=8, color="white" if rn[r, c] > 0.55 else "#222")
    a.set_xticks(range(3), CLASSES, fontsize=8); a.set_yticks(range(3), CLASSES, fontsize=8)
    a.set_xlabel("predicted"); a.set_ylabel("true"); a.set_title(INFO[i]["name"], fontsize=9); a.grid(False)
plt.tight_layout(); plt.savefig(os.path.join(E1, "fig_e1_confusion.png"), dpi=150); plt.close()
print(md)
