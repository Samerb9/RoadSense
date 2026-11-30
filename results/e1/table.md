# E1: which model is best, and does ML beat the threshold rules? (C4, C6)

**Answer:** the best ML model by pooled macro-F1 is M2 Logistic regression (0.502); by the selection rule (Section 8) the candidate is **M2 Logistic regression (0.502)**. The proposal's rule B1 scores 0.484. Gains over the rule are small: see the McNemar and fold-win columns before calling any model better.

All numbers are out-of-fold: every window was predicted by a model that never saw its fold (nested leave-one-fold-out, 4,751 windows). Counts in brackets. "gap" = mean training-fold macro-F1 − mean test-fold macro-F1 (bias–variance, C6). McNemar: windows the model gets right and B1 wrong vs the reverse; p < 0.05 means a real difference, but windows overlap, so p is too small and fold wins (≥ 4/5 needed) are the stricter check.

| ID | model | macro-F1 | fold mean ± std | train macro-F1 | gap | pothole recall | pothole precision | bump recall | false alarms / min | macro AUC | hit AP | precision @80 % recall | vs B1: McNemar | vs B1: fold wins |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 | never | 0.307 | 0.306 ± 0.006 | 0.307 | 0.001 | 0.00 (0/254) | – (0/0) | 0.00 (0/436) | 0.0 | – | 0.145 | – (recall –) |  |  |
| B1 | Z-THRESH v_absmax | 0.484 | 0.480 ± 0.028 | 0.514 | 0.034 | 0.31 (80/254) | 0.20 (80/397) | 0.50 (216/436) | 22.4 | – | 0.450 | 0.38 (recall 0.80) |  |  |
| B2 | Z-DIFF v_jerk_max | 0.412 | 0.410 ± 0.030 | 0.440 | 0.030 | 0.03 (7/254) | 0.05 (7/134) | 0.50 (216/436) | 19.8 | – | 0.329 | 0.21 (recall 0.80) | 219 vs 205, p = 0.528 | 1/5 |
| B3 | STDEV(Z) v_std | 0.454 | 0.453 ± 0.026 | 0.480 | 0.028 | 0.21 (53/254) | 0.14 (53/387) | 0.47 (207/436) | 22.6 | – | 0.426 | 0.29 (recall 0.79) | 160 vs 203, p = 0.0275 | 0/5 |
| B4 | G-ZERO v_min | 0.468 | 0.469 ± 0.028 | 0.497 | 0.029 | 0.27 (69/254) | 0.18 (69/384) | 0.45 (195/436) | 21.8 | – | 0.417 | 0.34 (recall 0.81) | 131 vs 142, p = 0.545 | 2/5 |
| M1 | Gaussian Naive Bayes | 0.485 | 0.479 ± 0.030 | 0.497 | 0.018 | 0.43 (108/254) | 0.17 (108/619) | 0.36 (156/436) | 19.7 | 0.833 | 0.447 | 0.42 (recall 0.80) | 239 vs 179, p = 0.0039 | 3/5 |
| M2 | Logistic regression | 0.502 | 0.499 ± 0.021 | 0.524 | 0.025 | 0.54 (136/254) | 0.22 (136/620) | 0.43 (186/436) | 23.5 | 0.857 | 0.484 | 0.42 (recall 0.80) | 264 vs 275, p = 0.667 | 5/5 |
| M3 | K-nearest neighbours | 0.447 | 0.445 ± 0.027 | 0.991 | 0.546 | 0.14 (36/254) | 0.16 (36/224) | 0.27 (116/436) | 10.0 | 0.691 | 0.349 | 0.15 (recall 1.00) | 550 vs 273, p = 6.53e-22 | 0/5 |
| M4 | SVM (RBF) | 0.491 | 0.488 ± 0.043 | 0.519 | 0.031 | 0.61 (154/254) | 0.21 (154/735) | 0.47 (207/436) | 29.7 | 0.836 | 0.461 | 0.43 (recall 0.80) | 173 vs 354, p = 4.47e-15 | 3/5 |
| M5 | Decision tree | 0.458 | 0.436 ± 0.042 | 0.599 | 0.164 | 0.52 (131/254) | 0.16 (131/809) | 0.42 (182/436) | 31.1 | 0.743 | 0.331 | 0.22 (recall 0.88) | 281 vs 558, p = 1.59e-21 | 1/5 |
| M6 | Random forest | 0.484 | 0.479 ± 0.058 | 0.750 | 0.270 | 0.36 (91/254) | 0.20 (91/457) | 0.49 (214/436) | 23.6 | 0.846 | 0.455 | 0.41 (recall 0.82) | 231 vs 264, p = 0.15 | 3/5 |
| M7 | Gradient boosting | 0.476 | 0.472 ± 0.041 | 0.939 | 0.467 | 0.29 (73/254) | 0.20 (73/373) | 0.42 (182/436) | 19.1 | 0.843 | 0.463 | 0.38 (recall 0.84) | 369 vs 298, p = 0.00672 | 2/5 |
| M8 | Neural network (MLP) | 0.500 | 0.496 ± 0.045 | 0.528 | 0.032 | 0.52 (131/254) | 0.20 (131/646) | 0.55 (240/436) | 28.5 | 0.851 | 0.438 | 0.42 (recall 0.82) | 221 vs 353, p = 4.56e-08 | 3/5 |


## Macro-F1 per test fold
|    |     6 |     7 |     8 |     9 |    10 |
|:---|------:|------:|------:|------:|------:|
| B0 | 0.305 | 0.303 | 0.31  | 0.299 | 0.314 |
| B1 | 0.5   | 0.496 | 0.477 | 0.434 | 0.495 |
| B2 | 0.387 | 0.38  | 0.441 | 0.442 | 0.402 |
| B3 | 0.466 | 0.475 | 0.447 | 0.41  | 0.465 |
| B4 | 0.472 | 0.48  | 0.447 | 0.436 | 0.509 |
| M1 | 0.488 | 0.442 | 0.493 | 0.455 | 0.518 |
| M2 | 0.502 | 0.515 | 0.478 | 0.477 | 0.521 |
| M3 | 0.488 | 0.435 | 0.419 | 0.428 | 0.454 |
| M4 | 0.531 | 0.508 | 0.464 | 0.426 | 0.511 |
| M5 | 0.458 | 0.394 | 0.406 | 0.423 | 0.497 |
| M6 | 0.517 | 0.431 | 0.477 | 0.417 | 0.554 |
| M7 | 0.512 | 0.45  | 0.463 | 0.42  | 0.513 |
| M8 | 0.531 | 0.49  | 0.456 | 0.45  | 0.554 |

## M2 Logistic regression vs B1, more tests (C6)
- McNemar on hit windows only: 97 hit windows right only with the model, 71 only with B1, p = 0.0538.
- McNemar on all windows: p = 0.667; fold wins 5/5.
- Pothole recall Z-test: 136/254 vs 80/254, z = 5.03 (|z| > 1.96 is significant at 5 %).
- Block bootstrap over the 88 segments (2,000 resamples): macro-F1 difference 95 % interval [-0.017, +0.057]; the model is ahead in 83 % of resamples.
- **Selection rule 3 (beat B1 by McNemar on all windows, p < 0.05, and in ≥ 4 of 5 folds): NOT passed.**

## Chosen hyperparameters per outer fold (inner search)
- **M1**: fold 6: {"var_smoothing": 0.001, "priors": "uniform"}; fold 7: {"var_smoothing": 0.001, "priors": "empirical"}; fold 8: {"var_smoothing": 0.001, "priors": "uniform"}; fold 9: {"var_smoothing": 0.001, "priors": "empirical"}; fold 10: {"var_smoothing": 0.001, "priors": "uniform"}
- **M2**: fold 6: {"C": 0.01, "l1_ratio": 1}; fold 7: {"C": 10, "l1_ratio": 0}; fold 8: {"C": 0.01, "l1_ratio": 0}; fold 9: {"C": 0.01, "l1_ratio": 1}; fold 10: {"C": 0.01, "l1_ratio": 0}
- **M3**: fold 6: {"n_neighbors": 3, "weights": "distance", "metric": "euclidean"}; fold 7: {"n_neighbors": 3, "weights": "distance", "metric": "euclidean"}; fold 8: {"n_neighbors": 3, "weights": "distance", "metric": "euclidean"}; fold 9: {"n_neighbors": 3, "weights": "distance", "metric": "manhattan"}; fold 10: {"n_neighbors": 3, "weights": "distance", "metric": "euclidean"}
- **M4**: fold 6: {"C": 0.1, "gamma": 0.03}; fold 7: {"C": 0.1, "gamma": 0.03}; fold 8: {"C": 0.1, "gamma": 0.03}; fold 9: {"C": 0.1, "gamma": 0.03}; fold 10: {"C": 0.1, "gamma": 0.03}
- **M5**: fold 6: {"max_depth": null, "min_samples_leaf": 5, "criterion": "gini"}; fold 7: {"max_depth": 3, "min_samples_leaf": 5, "criterion": "entropy"}; fold 8: {"max_depth": null, "min_samples_leaf": 5, "criterion": "gini"}; fold 9: {"max_depth": 3, "min_samples_leaf": 20, "criterion": "entropy"}; fold 10: {"max_depth": 5, "min_samples_leaf": 5, "criterion": "entropy"}
- **M6**: fold 6: {"max_depth": 8, "min_samples_leaf": 5, "max_features": 0.5}; fold 7: {"max_depth": 8, "min_samples_leaf": 5, "max_features": "sqrt"}; fold 8: {"max_depth": 8, "min_samples_leaf": 5, "max_features": "sqrt"}; fold 9: {"max_depth": 8, "min_samples_leaf": 1, "max_features": 0.5}; fold 10: {"max_depth": 8, "min_samples_leaf": 5, "max_features": "sqrt"}
- **M7**: fold 6: {"learning_rate": 0.05, "max_depth": null, "l2_regularization": 1}; fold 7: {"learning_rate": 0.05, "max_depth": null, "l2_regularization": 1}; fold 8: {"learning_rate": 0.05, "max_depth": null, "l2_regularization": 1}; fold 9: {"learning_rate": 0.1, "max_depth": 3, "l2_regularization": 1}; fold 10: {"learning_rate": 0.05, "max_depth": null, "l2_regularization": 1}
- **M8**: fold 6: {"hidden": [64, 32], "alpha": 0.001}; fold 7: {"hidden": [32], "alpha": 0.001}; fold 8: {"hidden": [64, 32], "alpha": 0.0001}; fold 9: {"hidden": [64, 32], "alpha": 0.001}; fold 10: {"hidden": [64, 32], "alpha": 0.0001}

## What the rules learned (training folds only)
- **B1**: fold 6: hit if score ≥ 2.17; then pothole if v_jerk_max ≤ 154, else bump; fold 7: hit if score ≥ 2.35; then pothole if v_e_10_25 ≤ 14.3, else bump; fold 8: hit if score ≥ 2.22; then pothole if v_jerk_max ≤ 163, else bump; fold 9: hit if score ≥ 2.17; then pothole if v_e_10_25 ≤ 13.6, else bump; fold 10: hit if score ≥ 2.21; then pothole if v_jerk_max ≤ 154, else bump
- **B2**: fold 6: hit if score ≥ 153; then pothole if v_jerk_max ≤ 154, else bump; fold 7: hit if score ≥ 153; then pothole if v_e_10_25 ≤ 14.3, else bump; fold 8: hit if score ≥ 134; then pothole if v_jerk_max ≤ 163, else bump; fold 9: hit if score ≥ 153; then pothole if v_e_10_25 ≤ 13.6, else bump; fold 10: hit if score ≥ 153; then pothole if v_jerk_max ≤ 154, else bump
- **B3**: fold 6: hit if score ≥ 0.696; then pothole if v_jerk_max ≤ 154, else bump; fold 7: hit if score ≥ 0.738; then pothole if v_e_10_25 ≤ 14.3, else bump; fold 8: hit if score ≥ 0.732; then pothole if v_jerk_max ≤ 163, else bump; fold 9: hit if score ≥ 0.72; then pothole if v_e_10_25 ≤ 13.6, else bump; fold 10: hit if score ≥ 0.738; then pothole if v_jerk_max ≤ 154, else bump
- **B4**: fold 6: hit if score ≥ 2.1; then pothole if v_jerk_max ≤ 154, else bump; fold 7: hit if score ≥ 2.12; then pothole if v_e_10_25 ≤ 14.3, else bump; fold 8: hit if score ≥ 1.95; then pothole if v_jerk_max ≤ 163, else bump; fold 9: hit if score ≥ 2.12; then pothole if v_e_10_25 ≤ 13.6, else bump; fold 10: hit if score ≥ 2.12; then pothole if v_jerk_max ≤ 154, else bump
