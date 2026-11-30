"""E3 table: feature sets and scaling for logistic regression, plus grouped permutation importance."""
import json, os
import pandas as pd
from common import RESULTS, md_table
E3 = os.path.join(RESULTS, "e3")
rows = []
base = json.load(open(os.path.join(RESULTS, "e1", "M2", "metrics.json")))
rows.append({"variant": "E1 model: ALL 16, log1p + standard", "macro-F1": f"{base['macro_f1']:.3f}", "fold mean ± std": f"{base['fold_mean']:.3f} ± {base['fold_std']:.3f}",
             "pothole recall": base["pothole_recall_counts"], "bump recall": base["speed_bump_recall_counts"], "false alarms / min": f"{base['false_alarms_per_min']:.1f}"})
for sub in sorted(os.listdir(E3)):
    f = os.path.join(E3, sub, "metrics.json")
    if not os.path.exists(f): continue
    m = json.load(open(f)); v = json.load(open(os.path.join(E3, sub, "variant.json")))["variant"]
    rows.append({"variant": v, "macro-F1": f"{m['macro_f1']:.3f}", "fold mean ± std": f"{m['fold_mean']:.3f} ± {m['fold_std']:.3f}",
                 "pothole recall": m["pothole_recall_counts"], "bump recall": m["speed_bump_recall_counts"], "false alarms / min": f"{m['false_alarms_per_min']:.1f}"})
imp = pd.read_csv(os.path.join(E3, "permutation_importance.csv"), index_col=0) if os.path.exists(os.path.join(E3, "permutation_importance.csv")) else None
best = max(rows, key=lambda r: float(r["macro-F1"]))
md = f"""# E3: which features and which scaling? (C3, C5, C6), logistic regression

**Answer:** every variant lands between {min(float(r['macro-F1']) for r in rows):.3f} and {max(float(r['macro-F1']) for r in rows):.3f} macro-F1. The best is "{best['variant']}" ({best['macro-F1']}), only {float(best['macro-F1']) - base['macro_f1']:.3f} above the E1 model, which is within the fold-to-fold spread (std about 0.02–0.04). Preprocessing is not what limits the model; the information in the features is. The E1 model is kept: changing it now, after comparing many variants on the same folds, would be choosing on test results.

{md_table(rows, list(rows[0]))}

## Grouped permutation importance (E1 model, mean drop in test-fold macro-F1 when a group is shuffled, 20 repeats × 5 folds)
Correlated features are shuffled together, so their shared information is not split between them.

{imp.to_markdown() if imp is not None else "TBD"}
"""
open(os.path.join(E3, "table.md"), "w").write(md); print(md)
