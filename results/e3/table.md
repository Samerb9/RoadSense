# E3: which features and which scaling? (C3, C5, C6), logistic regression

**Answer:** every variant lands between 0.486 and 0.519 macro-F1. The best is "no log1p" (0.519), only 0.017 above the E1 model, which is within the fold-to-fold spread (std about 0.02–0.04). Preprocessing is not what limits the model; the information in the features is. The E1 model is kept: changing it now, after comparing many variants on the same folds, would be choosing on test results.

| variant | macro-F1 | fold mean ± std | pothole recall | bump recall | false alarms / min |
|---|---|---|---|---|---|
| E1 model: ALL 16, log1p + standard | 0.502 | 0.499 ± 0.021 | 136/254 | 186/436 | 23.5 |
| LDA (2 axes) | 0.495 | 0.496 ± 0.032 | 141/254 | 163/436 | 22.7 |
| PCA (95 % variance) | 0.515 | 0.513 ± 0.038 | 144/254 | 192/436 | 23.0 |
| Yeo-Johnson instead of log1p + standard | 0.506 | 0.506 ± 0.042 | 140/254 | 208/436 | 25.7 |
| compact (13) | 0.509 | 0.506 ± 0.029 | 150/254 | 186/436 | 23.6 |
| degree-2 polynomial features (L2 only, L-BFGS solver: SAGA is too slow on 152 inputs) | 0.486 | 0.483 ± 0.038 | 140/254 | 180/436 | 26.3 |
| min-max instead of standard | 0.492 | 0.495 ± 0.035 | 126/254 | 179/436 | 23.1 |
| no log1p | 0.519 | 0.517 ± 0.021 | 150/254 | 166/436 | 20.4 |


## Grouped permutation importance (E1 model, mean drop in test-fold macro-F1 when a group is shuffled, 20 repeats × 5 folds)
Correlated features are shuffled together, so their shared information is not split between them.

| group                                         |    mean |     min |    max |
|:----------------------------------------------|--------:|--------:|-------:|
| vertical energy bands (v_e_*)                 |  0.0731 |  0.0391 | 0.1131 |
| vertical size (v_std, v_max, v_min, v_absmax) |  0.0603 |  0.0069 | 0.1162 |
| horizontal (h_std, h_max)                     |  0.0362 |  0.012  | 0.0556 |
| v_jerk_max                                    |  0.0267 |  0.0019 | 0.0876 |
| rotation (gyro_std, gyro_max)                 |  0.0188 |  0.0055 | 0.0357 |
| shape (v_kurt, v_skew)                        |  0.0106 | -0.019  | 0.0261 |
| peak_gap_s                                    | -0.0006 | -0.0075 | 0.0023 |
| v_first_sign                                  | -0.001  | -0.0116 | 0.0053 |
