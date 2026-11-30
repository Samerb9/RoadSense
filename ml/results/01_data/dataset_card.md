# Dataset card (Phase 1, C2)

**Question:** what is in the main dataset, and what do we clean?
**Answer:** 4,857 rows × 20 columns, 0 missing values; 106 exact duplicate rows are removed in code, leaving **4,751 windows**.

## Cleaning
- Missing values: 0 (no imputation needed, C3).
- Exact duplicates removed: 106 (by fold {7: 19, 9: 87}; by label {'normal': 91, 'pothole': 9, 'speed_bump': 6}). All copies are inside one fold, so they never cross between training and test folds.
- Never used as features: `fold` (cross-validation groups), `t_start`, `t_end` (time inside a recording).
- Target encoding (LabelEncoder): {'normal': 0, 'pothole': 1, 'speed_bump': 2}. No categorical inputs, so no one-hot or target encoding of features.

## Classes after cleaning
| label | windows | share |
|---|---|---|
| normal | 4,061 | 85.5 % |
| speed_bump | 436 | 9.2 % |
| pothole | 254 | 5.3 % |

## Per fold (the cross-validation groups)
| fold | normal | speed_bump | pothole | total |
|---|---|---|---|---|
| 6 | 763 | 76 | 65 | 904 |
| 7 | 658 | 66 | 66 | 790 |
| 8 | 924 | 95 | 46 | 1,065 |
| 9 | 586 | 95 | 40 | 721 |
| 10 | 1,130 | 104 | 37 | 1,271 |

## Feature sets
- ALL (16): v_std, v_max, v_min, v_absmax, v_kurt, v_skew, v_jerk_max, v_first_sign, v_e_0_3, v_e_3_10, v_e_10_25, peak_gap_s, h_std, h_max, gyro_std, gyro_max
- COMPACT (13): ALL without h_max, gyro_max, v_max (highly correlated partners, C3). `v_absmax` = max(`v_max`, −`v_min`) in every row: True.
- log1p (11): v_std, v_max, v_absmax, v_jerk_max, v_e_0_3, v_e_3_10, v_e_10_25, h_std, h_max, gyro_std, gyro_max (all > 0; smallest value 0.0061). `v_kurt` excluded: its minimum is -1.058, where log1p is undefined.

## Reference numbers
- Always "normal": accuracy 0.855, macro-F1 0.307. Accuracy cannot be the main metric.
- `v_std` alone, hit vs normal: ROC AUC 0.817, average precision 0.426 (chance 0.145); per fold 0.749–0.855.
- File-order segments (for the block bootstrap only): 88.

