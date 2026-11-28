# E1: main comparison

**Question:** do the models beat the threshold rules, and by how much at the same 80% hit recall?

**Answer:** chosen model so far: **M7 gradient boosting** (highest pooled macro-F1 (0.482); the E7 size and latency check is still to come). Macro-F1 0.482 vs 0.484 for B3 STDEV(Z). At the 80% threshold it catches 47/107 hits with precision 0.04 and 1032 false alarms, vs 81/107, 0.21 and 305 for B3.

Pooled out-of-fold results on the 2,821 real windows (2,714 normal, 81 speed bumps, 26 potholes). Recall is written as recall (caught/total). Pothole recall by setup: Setup 1 = folds 1-5 (6 potholes), Setup 2 = fold 6 (20 potholes). `@80` = at the threshold learned on the training folds to catch 80% of hits; on the test folds recall can land above or below 80%.

| model | macro_f1 | normal_recall | bump_recall | pothole_recall | pothole_s1 | pothole_s2 | hit_ap | recall@80 | precision@80 | false_alarms@80 | fa_per_min@80 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 never | 0.327 | 1.00 (2714/2714) | 0.00 (0/81) | 0.00 (0/26) | 0/6 | 0/20 | 0.038 | 1.00 (107/107) | 0.04 | 2714/2714 | 120.0 |
| B1 Z-THRESH | 0.419 | 0.92 (2502/2714) | 0.22 (18/81) | 0.35 (9/26) | 2/6 | 7/20 | 0.236 | 0.69 (74/107) | 0.16 | 382/2714 | 16.89 |
| B2 Z-DIFF | 0.279 | 0.65 (1760/2714) | 0.02 (2/81) | 0.65 (17/26) | 0/6 | 17/20 | 0.121 | 0.77 (82/107) | 0.05 | 1430/2714 | 63.23 |
| B3 STDEV(Z) | 0.484 | 0.95 (2586/2714) | 0.28 (23/81) | 0.46 (12/26) | 2/6 | 10/20 | 0.406 | 0.76 (81/107) | 0.21 | 305/2714 | 13.49 |
| B4 G-ZERO | 0.408 | 0.89 (2404/2714) | 0.21 (17/81) | 0.58 (15/26) | 2/6 | 13/20 | 0.202 | 0.80 (86/107) | 0.12 | 614/2714 | 27.15 |
| M1 decision tree (depth 3) | 0.369 | 0.82 (2229/2714) | 0.35 (28/81) | 0.19 (5/26) | 3/6 | 2/20 | 0.176 | 0.48 (51/107) | 0.03 | 1862/2714 | 82.33 |
| M2 decision tree (tuned) | 0.356 | 0.87 (2367/2714) | 0.19 (15/81) | 0.04 (1/26) | 0/6 | 1/20 | 0.085 | 1.00 (107/107) | 0.04 | 2714/2714 | 120.0 |
| M3 SVM (RBF) | 0.393 | 0.92 (2499/2714) | 0.25 (20/81) | 0.12 (3/26) | 3/6 | 0/20 | 0.154 | 0.59 (63/107) | 0.05 | 1237/2714 | 54.69 |
| M4 KNN | 0.453 | 0.97 (2644/2714) | 0.22 (18/81) | 0.12 (3/26) | 3/6 | 0/20 | 0.169 | 1.00 (107/107) | 0.05 | 1895/2714 | 83.79 |
| M5 random forest | 0.47 | 0.98 (2673/2714) | 0.23 (19/81) | 0.08 (2/26) | 2/6 | 0/20 | 0.18 | 0.46 (49/107) | 0.04 | 1143/2714 | 50.54 |
| M6 logistic regression | 0.398 | 0.89 (2419/2714) | 0.31 (25/81) | 0.23 (6/26) | 5/6 | 1/20 | 0.245 | 0.49 (52/107) | 0.06 | 815/2714 | 36.04 |
| M7 gradient boosting | 0.482 | 0.98 (2655/2714) | 0.28 (23/81) | 0.12 (3/26) | 3/6 | 0/20 | 0.262 | 0.44 (47/107) | 0.04 | 1032/2714 | 45.63 |
| M8 small neural network (MLP) | 0.402 | 0.97 (2643/2714) | 0.11 (9/81) | 0.12 (3/26) | 2/6 | 1/20 | 0.073 | 0.36 (39/107) | 0.06 | 608/2714 | 26.88 |

**Why the `@80` columns look broken for the models.** Each method learns its 80% threshold from predictions on its own training folds. For test folds 1-5 those training predictions include fold 6, where a model trained only on Setup 1 gives most hits a probability near 0, and fold 6 holds about 70% of the training hits. To still reach 80% the threshold falls to about 0, so the model flags almost every window. The `@80` numbers of the models therefore show the cross-setup problem, not their ranking quality (see hit AP and the Setup 1 / Setup 2 table). Kept as pre-specified; no extra threshold-free column was added (decision 2026-11-28).

## Models vs B3 STDEV(Z): paired bootstrap of the macro-F1 difference

2,000 resamples of the test windows (seed 490). Windows overlap in time, so these intervals are too narrow: treat "yes" as "likely better on this small dataset", not as proof.

| model | macro-F1 minus B3 | 95% interval | interval excludes 0 |
|---|---|---|---|
| M1 decision tree (depth 3) | -0.114 | [-0.156, -0.071] | yes |
| M2 decision tree (tuned) | -0.128 | [-0.170, -0.088] | yes |
| M3 SVM (RBF) | -0.091 | [-0.128, -0.056] | yes |
| M4 KNN | -0.031 | [-0.075, +0.015] | no |
| M5 random forest | -0.013 | [-0.055, +0.025] | no |
| M6 logistic regression | -0.086 | [-0.123, -0.049] | yes |
| M7 gradient boosting | -0.001 | [-0.044, +0.041] | no |
| M8 small neural network (MLP) | -0.082 | [-0.130, -0.034] | yes |

## The same predictions split by setup

Setup 1 = folds 1-5: when one of them is tested, the training rows include the other Setup-1 folds and all of Setup 2 (the model has seen this car and phone). Setup 2 = fold 6: when it is tested, the model has only seen Setup 1 (a new car and phone). Same out-of-fold predictions as above, nothing refit.

| method | Setup 1 macro-F1 | Setup 1 AP | Setup 1 bumps | Setup 1 potholes | Setup 1 false alarms | Setup 2 macro-F1 | Setup 2 AP | Setup 2 bumps | Setup 2 potholes | Setup 2 false alarms | Setup 1 minus B3 [95%] | Setup 2 minus B3 [95%] |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 never | 0.330 | 0.019 | 0/30 | 0/6 | 0/1856 | 0.320 | 0.076 | 0/51 | 0/20 | 0/858 |  |  |
| B1 Z-THRESH | 0.426 | 0.145 | 18/30 | 2/6 | 197/1856 | 0.403 | 0.427 | 0/51 | 7/20 | 15/858 |  |  |
| B2 Z-DIFF | 0.321 | 0.023 | 0/30 | 0/6 | 104/1856 | 0.028 | 0.304 | 2/51 | 17/20 | 850/858 |  |  |
| B3 STDEV(Z) | 0.495 | 0.465 | 23/30 | 2/6 | 106/1856 | 0.423 | 0.425 | 0/51 | 10/20 | 22/858 |  |  |
| B4 G-ZERO | 0.417 | 0.099 | 17/30 | 2/6 | 191/1856 | 0.350 | 0.366 | 0/51 | 13/20 | 119/858 |  |  |
| M1 decision tree (depth 3) | 0.353 | 0.204 | 22/30 | 3/6 | 479/1856 | 0.434 | 0.197 | 6/51 | 2/20 | 6/858 | -0.142 [-0.189, -0.097] | +0.011 [-0.083, +0.116] |
| M2 decision tree (tuned) | 0.352 | 0.098 | 13/30 | 0/6 | 347/1856 | 0.374 | 0.154 | 2/51 | 1/20 | 0/858 | -0.142 [-0.187, -0.100] | -0.048 [-0.123, +0.041] |
| M3 SVM (RBF) | 0.409 | 0.289 | 19/30 | 3/6 | 215/1856 | 0.334 | 0.364 | 1/51 | 0/20 | 0/858 | -0.085 [-0.118, -0.053] | -0.089 [-0.143, -0.030] |
| M4 KNN | 0.552 | 0.314 | 17/30 | 3/6 | 70/1856 | 0.334 | 0.204 | 1/51 | 0/20 | 0/858 | +0.057 [-0.002, +0.113] | -0.089 [-0.143, -0.031] |
| M5 random forest | 0.601 | 0.340 | 18/30 | 2/6 | 41/1856 | 0.333 | 0.401 | 1/51 | 0/20 | 0/858 | +0.106 [+0.058, +0.155] | -0.089 [-0.143, -0.030] |
| M6 logistic regression | 0.406 | 0.486 | 24/30 | 5/6 | 295/1856 | 0.361 | 0.253 | 1/51 | 1/20 | 0/858 | -0.089 [-0.122, -0.054] | -0.061 [-0.134, +0.030] |
| M7 gradient boosting | 0.582 | 0.568 | 21/30 | 3/6 | 59/1856 | 0.346 | 0.435 | 2/51 | 0/20 | 0/858 | +0.087 [+0.042, +0.133] | -0.077 [-0.138, -0.013] |
| M8 small neural network (MLP) | 0.434 | 0.096 | 8/30 | 2/6 | 71/1856 | 0.365 | 0.186 | 1/51 | 1/20 | 0/858 | -0.061 [-0.112, -0.007] | -0.057 [-0.135, +0.034] |

## Hyperparameters chosen in each outer fold (nested tuning)

| model | fold 1 | fold 2 | fold 3 | fold 4 | fold 5 | fold 6 |
|---|---|---|---|---|---|---|
| M1 decision tree (depth 3) | min_samples_leaf=5 | min_samples_leaf=10 | min_samples_leaf=5 | min_samples_leaf=10 | min_samples_leaf=10 | min_samples_leaf=20 |
| M2 decision tree (tuned) | max_depth=3, min_samples_leaf=5 | max_depth=None, min_samples_leaf=5 | max_depth=3, min_samples_leaf=5 | max_depth=None, min_samples_leaf=1 | max_depth=None, min_samples_leaf=1 | max_depth=None, min_samples_leaf=5 |
| M3 SVM (RBF) | C=3, gamma=0.03 | C=1, gamma=scale | C=3, gamma=0.03 | C=10, gamma=scale | C=10, gamma=0.03 | C=10, gamma=scale |
| M4 KNN | n_neighbors=9, weights=distance | n_neighbors=5, weights=uniform | n_neighbors=15, weights=uniform | n_neighbors=9, weights=distance | n_neighbors=3, weights=uniform | n_neighbors=9, weights=uniform |
| M5 random forest | max_depth=None, max_features=0.5, min_samples_leaf=3 | max_depth=None, max_features=sqrt, min_samples_leaf=5 | max_depth=None, max_features=sqrt, min_samples_leaf=3 | max_depth=None, max_features=sqrt, min_samples_leaf=3 | max_depth=None, max_features=sqrt, min_samples_leaf=1 | max_depth=8, max_features=sqrt, min_samples_leaf=3 |
| M6 logistic regression | C=0.01 | C=0.01 | C=0.01 | C=0.01 | C=0.01 | C=10 |
| M7 gradient boosting | learning_rate=0.1, max_depth=None | learning_rate=0.1, max_depth=3 | learning_rate=0.05, max_depth=None | learning_rate=0.1, max_depth=None | learning_rate=0.1, max_depth=None | learning_rate=0.1, max_depth=None |
| M8 small neural network (MLP) | alpha=0.1, hidden_layer_sizes=[32] | alpha=0.01, hidden_layer_sizes=[32, 16] | alpha=0.1, hidden_layer_sizes=[16] | alpha=0.1, hidden_layer_sizes=[32] | alpha=0.01, hidden_layer_sizes=[32] | alpha=0.1, hidden_layer_sizes=[32, 16] |

## Cut-offs learned by each rule (training folds only)

### B1 Z-THRESH

| test fold | learned rule | pothole if h_max >= | 80%-recall threshold |
|---|---|---|---|
| 1 | v_absmax >= 2.55 | 3.23 | 1.932 |
| 2 | v_absmax >= 2.55 | 3.23 | 1.932 |
| 3 | v_absmax >= 2.223 | 3.23 | 1.991 |
| 4 | v_absmax >= 2.177 | 3.23 | 1.991 |
| 5 | v_absmax >= 2.07 | 3.23 | 1.991 |
| 6 | v_absmax >= 2.718 | 2.49 | 2.177 |

### B2 Z-DIFF

| test fold | learned rule | pothole if h_max >= | 80%-recall threshold |
|---|---|---|---|
| 1 | v_jerk_max >= 164.2 | 3.23 | 79.71 |
| 2 | v_jerk_max >= 164.2 | 3.23 | 79.71 |
| 3 | v_jerk_max >= 164.2 | 3.23 | 72.65 |
| 4 | v_jerk_max >= 164.2 | 3.23 | 68.11 |
| 5 | v_jerk_max >= 164.2 | 3.23 | 67.85 |
| 6 | v_jerk_max >= 56.16 | 2.49 | 52.09 |

### B3 STDEV(Z)

| test fold | learned rule | pothole if h_max >= | 80%-recall threshold |
|---|---|---|---|
| 1 | v_std >= 0.7336 | 3.23 | 0.6382 |
| 2 | v_std >= 0.7375 | 3.23 | 0.6382 |
| 3 | v_std >= 0.7336 | 3.23 | 0.6435 |
| 4 | v_std >= 0.7336 | 3.23 | 0.6442 |
| 5 | v_std >= 0.7336 | 3.23 | 0.6435 |
| 6 | v_std >= 0.8569 | 2.49 | 0.678 |

### B4 G-ZERO

| test fold | learned rule | pothole if h_max >= | 80%-recall threshold |
|---|---|---|---|
| 1 | v_min <= -1.984 | 3.23 | 1.675 |
| 2 | v_min <= -1.829 | 3.23 | 1.627 |
| 3 | v_min <= -1.829 | 3.23 | 1.631 |
| 4 | v_min <= -1.822 | 3.23 | 1.64 |
| 5 | v_min <= -1.829 | 3.23 | 1.627 |
| 6 | v_min <= -1.822 | 2.49 | 1.542 |
