"""
Phase 1: data preparation (C2). Question: what exactly is in the data, and what do we clean?
Loads Dataset.csv, checks missing values, removes exact duplicates in code, encodes the target,
defines the feature sets and writes results/01_data/dataset_card.md + reference numbers.
"""
# %%
import json, os
import numpy as np
import pandas as pd
from scipy.stats import skew
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score
from sklearn.preprocessing import LabelEncoder

from common import (CLASSES, DATA, FEATURES_ALL, FEATURES_COMPACT, LOG_FEATURES, RESULTS,
                    load_clean, load_raw)

OUT = os.path.join(RESULTS, "01_data"); os.makedirs(OUT, exist_ok=True)
raw = load_raw(); d = load_clean()
R = {}
R["raw_shape"] = list(raw.shape); R["missing_values"] = int(raw.isna().sum().sum())
dups = raw[raw.duplicated()]
R["duplicates_removed"] = len(dups)
R["duplicates_by_fold"] = {int(k): int(v) for k, v in dups.fold.value_counts().sort_index().items()}
R["duplicates_by_label"] = dups.label.value_counts().to_dict()
R["clean_rows"] = len(d)
R["labels_raw"] = raw.label.value_counts().to_dict(); R["labels_clean"] = d.label.value_counts().to_dict()
R["label_share_clean"] = {k: round(v, 4) for k, v in d.label.value_counts(normalize=True).items()}
per_fold = pd.crosstab(d.fold, d.label)[["normal", "speed_bump", "pothole"]]; per_fold["total"] = per_fold.sum(axis=1)
R["segments"] = int(d.segment.max())

# %% target encoding (C2): LabelEncoder, alphabetical
le = LabelEncoder().fit(d.label); R["label_encoding"] = {c: int(i) for i, c in enumerate(le.classes_)}
assert list(le.classes_) == CLASSES

# %% reference numbers (the project spec 2.5)
R["always_normal_accuracy"] = round(float((d.label == "normal").mean()), 4)
R["always_normal_macro_f1"] = round(float(f1_score(d.label, ["normal"] * len(d), average="macro")), 4)
hit = d.label != "normal"
R["v_std_hit_auc"] = round(roc_auc_score(hit, d.v_std), 4); R["v_std_hit_ap"] = round(average_precision_score(hit, d.v_std), 4)
R["hit_share"] = round(float(hit.mean()), 4)
R["v_std_hit_auc_per_fold"] = {int(f): round(roc_auc_score(g.label != "normal", g.v_std), 4) for f, g in d.groupby("fold")}
R["v_absmax_equals_max_vmax_minus_vmin"] = bool(np.allclose(d.v_absmax, np.maximum(d.v_max, -d.v_min)))
R["log_features_min"] = {f: round(float(d[f].min()), 4) for f in LOG_FEATURES}
R["v_kurt_min"] = round(float(d.v_kurt.min()), 3)
R["n_features_all"], R["n_features_compact"], R["n_log_features"] = len(FEATURES_ALL), len(FEATURES_COMPACT), len(LOG_FEATURES)
json.dump(R, open(os.path.join(OUT, "reference_numbers.json"), "w"), indent=1)
per_fold.to_csv(os.path.join(OUT, "per_fold_counts.csv"))

# %% dataset card
card = f"""# Dataset card (Phase 1, C2)

**Question:** what is in the main dataset, and what do we clean?
**Answer:** {R['raw_shape'][0]:,} rows × {R['raw_shape'][1]} columns, {R['missing_values']} missing values; {R['duplicates_removed']} exact duplicate rows are removed in code, leaving **{R['clean_rows']:,} windows**.

## Cleaning
- Missing values: {R['missing_values']} (no imputation needed, C3).
- Exact duplicates removed: {R['duplicates_removed']} (by fold {R['duplicates_by_fold']}; by label {R['duplicates_by_label']}). All copies are inside one fold, so they never cross between training and test folds.
- Never used as features: `fold` (cross-validation groups), `t_start`, `t_end` (time inside a recording).
- Target encoding (LabelEncoder): {R['label_encoding']}. No categorical inputs, so no one-hot or target encoding of features.

## Classes after cleaning
| label | windows | share |
|---|---|---|
""" + "".join(f"| {c} | {R['labels_clean'][c]:,} | {100*R['label_share_clean'][c]:.1f} % |\n" for c in ["normal", "speed_bump", "pothole"]) + f"""
## Per fold (the cross-validation groups)
| fold | normal | speed_bump | pothole | total |
|---|---|---|---|---|
""" + "".join(f"| {f} | {r.normal:,} | {r.speed_bump} | {r.pothole} | {r.total:,} |\n" for f, r in per_fold.iterrows()) + f"""
## Feature sets
- ALL ({R['n_features_all']}): {', '.join(FEATURES_ALL)}
- COMPACT ({R['n_features_compact']}): ALL without h_max, gyro_max, v_max (highly correlated partners, C3). `v_absmax` = max(`v_max`, −`v_min`) in every row: {R['v_absmax_equals_max_vmax_minus_vmin']}.
- log1p ({R['n_log_features']}): {', '.join(LOG_FEATURES)} (all > 0; smallest value {min(R['log_features_min'].values())}). `v_kurt` excluded: its minimum is {R['v_kurt_min']}, where log1p is undefined.

## Reference numbers
- Always "normal": accuracy {R['always_normal_accuracy']:.3f}, macro-F1 {R['always_normal_macro_f1']:.3f}. Accuracy cannot be the main metric.
- `v_std` alone, hit vs normal: ROC AUC {R['v_std_hit_auc']:.3f}, average precision {R['v_std_hit_ap']:.3f} (chance {R['hit_share']:.3f}); per fold {min(R['v_std_hit_auc_per_fold'].values()):.3f}–{max(R['v_std_hit_auc_per_fold'].values()):.3f}.
- File-order segments (for the block bootstrap only): {R['segments']}.

"""
open(os.path.join(OUT, "dataset_card.md"), "w").write(card)
print(card)
print("What we learned: the data is complete; only duplicates need removing; 85.5 % normal makes accuracy useless.")
