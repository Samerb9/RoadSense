"""
Phase 7: error analysis of the chosen model's out-of-fold predictions (E1).
Buckets: missed pothole, missed bump, pothole -> bump, bump -> pothole, false alarm (normal -> hit).
For each: count per fold, median features vs the correctly classified windows of the same true class,
and the most confident mistakes.
"""
import os
import numpy as np
import pandas as pd

from common import FEATURES_ALL, RESULTS, load_clean
from e1_table import OOF, INFO, chosen

OUT = os.path.join(RESULTS, "07_errors"); os.makedirs(OUT, exist_ok=True)
d = load_clean(); o = OOF[chosen].set_index("row").join(d[FEATURES_ALL])
o["conf"] = o[["p_normal", "p_pothole", "p_speed_bump"]].max(axis=1)
B = {"missed pothole (pothole → normal)": (o.label == "pothole") & (o.pred == "normal"),
     "missed bump (bump → normal)": (o.label == "speed_bump") & (o.pred == "normal"),
     "pothole → bump": (o.label == "pothole") & (o.pred == "speed_bump"),
     "bump → pothole": (o.label == "speed_bump") & (o.pred == "pothole"),
     "false alarm (normal → pothole or bump)": (o.label == "normal") & (o.pred != "normal")}
correct = {c: (o.label == c) & (o.pred == c) for c in ["normal", "pothole", "speed_bump"]}
true_of = {k: ("pothole" if k.startswith(("missed pothole", "pothole →")) else "speed_bump" if k.startswith(("missed bump", "bump →")) else "normal") for k in B}
KEY = ["v_absmax", "v_std", "h_std", "gyro_std", "v_e_0_3", "v_e_10_25", "v_jerk_max", "peak_gap_s"]

counts = pd.DataFrame({k: o[m].groupby("fold").size() for k, m in B.items()}).fillna(0).astype(int).T
counts["total"] = counts.sum(axis=1)
med = pd.DataFrame({f"correct {c}": o[m][KEY].median() for c, m in correct.items()} | {k: o[m][KEY].median() for k, m in B.items()}).T.round(3)
# false alarms by strength of the jolt
fa = B["false alarm (normal → pothole or bump)"]
q = pd.qcut(o.loc[o.label == "normal", "v_absmax"], 5)
fa_by_q = (o.loc[o.label == "normal"].assign(q=q, fa=fa[o.label == "normal"]).groupby("q", observed=True).fa.agg(["mean", "sum", "size"]))
fa_by_q.index = [f"{iv.left:.2f}–{iv.right:.2f}" for iv in fa_by_q.index]
# misses vs found potholes
pot = o.label == "pothole"
found = pot & (o.pred == "pothole")
conf_mis = o[o.pred != o.label].sort_values("conf", ascending=False).head(10)[["fold", "t_start", "label", "pred", "conf"] + KEY[:4]].round(3)

md = f"""# Error analysis of {INFO[chosen]['name']} (Phase 7)

**Question:** what does the model get wrong, and why?

## Error buckets per test fold
{counts.to_markdown()}

## Median features: mistakes vs correctly classified windows
{med.to_markdown()}

## False alarms by how strong the normal window's jolt is (`v_absmax` quintiles of normal windows)
| v_absmax range (m/s²) | false-alarm share | false alarms | normal windows |
|---|---|---|---|
""" + "".join(f"| {i} | {r['mean']:.2f} | {int(r['sum'])} | {int(r['size'])} |\n" for i, r in fa_by_q.iterrows()) + f"""
## The 10 most confident mistakes
{conf_mis.to_markdown()}

## Reading
1. **Missed potholes** ({int(B['missed pothole (pothole → normal)'].sum())}) are weak jolts: median `v_absmax` {med.loc['missed pothole (pothole → normal)', 'v_absmax']:.2f} vs {med.loc['correct pothole', 'v_absmax']:.2f} for potholes found. Likely cause: shallow potholes, slow crossings, or a labelled window whose jolt is mild. Fix: more labelled data, speed information.
2. **False alarms** ({int(fa.sum())}) are mostly the strongest normal windows: {fa_by_q['mean'].iloc[-1]:.0%} of the top fifth by `v_absmax` are flagged vs {fa_by_q['mean'].iloc[0]:.0%} of the bottom fifth. They look like real jolts (median `v_absmax` {med.loc['false alarm (normal → pothole or bump)', 'v_absmax']:.2f}): probably manholes, joints, rough patches or unlabelled potholes, which the data puts in `normal` (no "other event" class). The most confident false alarms come in runs of consecutive windows around one strong jolt (e.g. fold 10 at 108.6–110.6 s, `v_absmax` 5.0 m/s², stronger than the median bump), which points to unlabelled bumps or potholes rather than model mistakes. Fix: an "other event" label; better labels.
3. **Pothole ↔ bump** ({int(B['pothole → bump'].sum())} + {int(B['bump → pothole'].sum())}) is the main confusion between the two hit classes: the two classes have almost the same medians on every feature (EDA: best single-feature AUC 0.622). The features summarize *how strong* a jolt is, not its *shape over time* (down-then-up for a pothole, up-then-down for a bump), and `v_first_sign` was meant to capture this but carries almost no signal here. Fix: shape features from the raw signal (e.g. the order of the minimum and maximum, a 1-D CNN on the raw window).
"""
open(os.path.join(OUT, "summary.md"), "w").write(md); print(md)
