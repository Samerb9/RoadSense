"""E2 table: class-imbalance handling for the 3 best E1 models."""
import json, os
from common import RESULTS, md_table
rows = []
for mid in ["M2", "M8", "M4"]:
    for v, folder in [("class weights (E1)", os.path.join(RESULTS, "e1", mid))] + [(v, os.path.join(RESULTS, "e2", f"{mid}_{v}")) for v in ["none", "oversample", "undersample", "jitter+weights"]]:
        m = json.load(open(os.path.join(folder, "metrics.json"))); name = json.load(open(os.path.join(folder, "info.json")))["name"]
        rows.append({"model": {"M2": "Logistic regression", "M8": "MLP", "M4": "SVM"}[mid], "imbalance handling": v,
                     "macro-F1": f"{m['macro_f1']:.3f}", "fold mean ± std": f"{m['fold_mean']:.3f} ± {m['fold_std']:.3f}",
                     "pothole recall": m["pothole_recall_counts"], "bump recall": m["speed_bump_recall_counts"],
                     "normal recall": m["normal_recall_counts"], "false alarms / min": f"{m['false_alarms_per_min']:.1f}"})
md = f"""# E2: how should class imbalance be handled? (C6, C7)

**Answer:** some correction is essential: without it, or with a mild 5:1 undersampling, the models almost stop predicting potholes (e.g. logistic regression finds 13/254). Class weights, random oversampling and weights + light jitter augmentation all work and are within about 0.015 of each other; oversampling gives logistic regression its best score (0.516 vs 0.502 with weights), but the gain is within fold-to-fold noise. We keep class weights (no copied rows, no synthetic rows, simplest to explain).

Variants: **none** = plain loss; **oversample** = copy pothole and bump windows at random until each class matches normal; **undersample** = keep at most 5 normal windows per hit window (no weights); **jitter+weights** = class weights plus synthetic copies of pothole/bump windows with 10 % Gaussian noise, 10 % of the training rows, training folds only. Test folds are always the untouched real windows.

{md_table(rows, list(rows[0]))}
"""
open(os.path.join(RESULTS, "e2", "table.md"), "w").write(md); print(md)
