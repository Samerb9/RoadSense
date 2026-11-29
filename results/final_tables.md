# Final tables

All numbers are read from `results/` (written by code). Pooled out-of-fold over the 2,821 real windows (2,714 normal, 81 speed bumps, 26 potholes) unless stated. Recall is written as recall (caught/total; 95% Wilson interval). Bootstrap intervals are paired over test windows and too narrow, because windows overlap in time. Setup 1 = folds 1-5; Setup 2 = fold 6.

## Table 1. E1: baselines and models (leave-one-fold-out, nested tuning)

| method | macro-F1 | vs B3 [95%] | bump recall (count; 95%) | pothole recall (count; 95%) | false alarms | hit AP | @80: hits caught, precision |
|---|---|---|---|---|---|---|---|
| B0 never | 0.327 | — | 0.00 (0/81; 0.00-0.05) | 0.00 (0/26; 0.00-0.13) | 0/2714 | 0.038 | 107/107, 0.04 |
| B1 Z-THRESH | 0.419 | — | 0.22 (18/81; 0.15-0.32) | 0.35 (9/26; 0.19-0.54) | 212/2714 | 0.236 | 74/107, 0.16 |
| B2 Z-DIFF | 0.279 | — | 0.02 (2/81; 0.01-0.09) | 0.65 (17/26; 0.46-0.81) | 954/2714 | 0.121 | 82/107, 0.05 |
| B3 STDEV(Z) | 0.484 | — | 0.28 (23/81; 0.20-0.39) | 0.46 (12/26; 0.29-0.65) | 128/2714 | 0.406 | 81/107, 0.21 |
| B4 G-ZERO | 0.408 | — | 0.21 (17/81; 0.14-0.31) | 0.58 (15/26; 0.39-0.74) | 310/2714 | 0.202 | 86/107, 0.12 |
| M1 decision tree (depth 3) | 0.369 | -0.114 [-0.156, -0.071] | 0.35 (28/81; 0.25-0.45) | 0.19 (5/26; 0.09-0.38) | 485/2714 | 0.176 | 51/107, 0.03 |
| M2 decision tree (tuned) | 0.356 | -0.128 [-0.170, -0.088] | 0.19 (15/81; 0.12-0.28) | 0.04 (1/26; 0.01-0.19) | 347/2714 | 0.085 | 107/107, 0.04 |
| M3 SVM (RBF) | 0.393 | -0.091 [-0.128, -0.056] | 0.25 (20/81; 0.17-0.35) | 0.12 (3/26; 0.04-0.29) | 215/2714 | 0.154 | 63/107, 0.05 |
| M4 KNN | 0.453 | -0.031 [-0.075, +0.015] | 0.22 (18/81; 0.15-0.32) | 0.12 (3/26; 0.04-0.29) | 70/2714 | 0.169 | 107/107, 0.05 |
| M5 random forest | 0.470 | -0.013 [-0.055, +0.025] | 0.23 (19/81; 0.16-0.34) | 0.08 (2/26; 0.02-0.24) | 41/2714 | 0.180 | 49/107, 0.04 |
| M6 logistic regression | 0.398 | -0.086 [-0.123, -0.049] | 0.31 (25/81; 0.22-0.42) | 0.23 (6/26; 0.11-0.42) | 295/2714 | 0.245 | 52/107, 0.06 |
| M7 gradient boosting | 0.482 | -0.001 [-0.044, +0.041] | 0.28 (23/81; 0.20-0.39) | 0.12 (3/26; 0.04-0.29) | 59/2714 | 0.262 | 47/107, 0.04 |
| M8 small neural network (MLP) | 0.402 | -0.082 [-0.130, -0.034] | 0.11 (9/81; 0.06-0.20) | 0.12 (3/26; 0.04-0.29) | 71/2714 | 0.073 | 39/107, 0.06 |

`@80` = at the threshold learned on the training folds to catch 80% of hits; for the models it collapses to about 0 (see `results/e1_main/table.md`).

## Table 2. E1 split by setup (same predictions)

Setup 1 rows: the training folds include other Setup-1 folds (seen car and phone). Setup 2 rows: the model has only seen Setup 1 (unseen car and phone).

| method | Setup 1 macro-F1 | Setup 1 minus B3 [95%] | Setup 1 bumps | Setup 1 potholes | Setup 1 false alarms | Setup 2 macro-F1 | Setup 2 minus B3 [95%] | Setup 2 bumps | Setup 2 potholes | Setup 2 false alarms |
|---|---|---|---|---|---|---|---|---|---|---|
| B0 never | 0.330 | — | 0/30 | 0/6 | 0/1856 | 0.320 | — | 0/51 | 0/20 | 0/858 |
| B1 Z-THRESH | 0.426 | — | 18/30 | 2/6 | 197/1856 | 0.403 | — | 0/51 | 7/20 | 15/858 |
| B2 Z-DIFF | 0.321 | — | 0/30 | 0/6 | 104/1856 | 0.028 | — | 2/51 | 17/20 | 850/858 |
| B3 STDEV(Z) | 0.495 | — | 23/30 | 2/6 | 106/1856 | 0.423 | — | 0/51 | 10/20 | 22/858 |
| B4 G-ZERO | 0.417 | — | 17/30 | 2/6 | 191/1856 | 0.350 | — | 0/51 | 13/20 | 119/858 |
| M1 decision tree (depth 3) | 0.353 | -0.142 [-0.189, -0.097] | 22/30 | 3/6 | 479/1856 | 0.434 | +0.011 [-0.083, +0.116] | 6/51 | 2/20 | 6/858 |
| M2 decision tree (tuned) | 0.352 | -0.142 [-0.187, -0.100] | 13/30 | 0/6 | 347/1856 | 0.374 | -0.048 [-0.123, +0.041] | 2/51 | 1/20 | 0/858 |
| M3 SVM (RBF) | 0.409 | -0.085 [-0.118, -0.053] | 19/30 | 3/6 | 215/1856 | 0.334 | -0.089 [-0.143, -0.030] | 1/51 | 0/20 | 0/858 |
| M4 KNN | 0.552 | +0.057 [-0.002, +0.113] | 17/30 | 3/6 | 70/1856 | 0.334 | -0.089 [-0.143, -0.031] | 1/51 | 0/20 | 0/858 |
| M5 random forest | 0.601 | +0.106 [+0.058, +0.155] | 18/30 | 2/6 | 41/1856 | 0.333 | -0.089 [-0.143, -0.030] | 1/51 | 0/20 | 0/858 |
| M6 logistic regression | 0.406 | -0.089 [-0.122, -0.054] | 24/30 | 5/6 | 295/1856 | 0.361 | -0.061 [-0.134, +0.030] | 1/51 | 1/20 | 0/858 |
| M7 gradient boosting | 0.582 | +0.087 [+0.042, +0.133] | 21/30 | 3/6 | 59/1856 | 0.346 | -0.077 [-0.138, -0.013] | 2/51 | 0/20 | 0/858 |
| M8 small neural network (MLP) | 0.434 | -0.061 [-0.112, -0.007] | 8/30 | 2/6 | 71/1856 | 0.365 | -0.057 [-0.135, +0.034] | 1/51 | 1/20 | 0/858 |

## Table 3. E4: train on one setup, test on the other

**Answer:** Setup 1 -> Setup 2: best model M6 logistic regression macro-F1 0.478 (potholes 6/20, bumps 4/51) vs B3 0.423 (potholes 10/20). Setup 2 -> Setup 1: best model M8 small neural network (MLP) 0.414 (potholes 2/6, bumps 13/30) vs B3 0.426.

### Setup 1 → Setup 2

| method | macro-F1 | bumps | potholes | false alarms | hit AP |
|---|---|---|---|---|---|
| B3 STDEV(Z) | 0.423 | 0/51 | 10/20 | 22/858 | 0.425 |
| M1 decision tree (depth 3) | 0.434 | 6/51 | 2/20 | 6/858 | 0.197 |
| M2 decision tree (tuned) | 0.434 | 6/51 | 2/20 | 6/858 | 0.197 |
| M3 SVM (RBF) | 0.385 | 1/51 | 2/20 | 1/858 | 0.383 |
| M4 KNN | 0.334 | 1/51 | 0/20 | 0/858 | 0.229 |
| M5 random forest | 0.333 | 1/51 | 0/20 | 0/858 | 0.386 |
| M6 logistic regression | 0.478 | 4/51 | 6/20 | 4/858 | 0.490 |
| M7 gradient boosting | 0.345 | 2/51 | 0/20 | 0/858 | 0.430 |
| M8 small neural network (MLP) | 0.332 | 1/51 | 0/20 | 7/858 | 0.083 |

### Setup 2 → Setup 1

| method | macro-F1 | bumps | potholes | false alarms | hit AP |
|---|---|---|---|---|---|
| B3 STDEV(Z) | 0.426 | 23/30 | 0/6 | 120/1856 | 0.465 |
| M1 decision tree (depth 3) | 0.273 | 8/30 | 0/6 | 681/1856 | 0.024 |
| M2 decision tree (tuned) | 0.273 | 8/30 | 0/6 | 681/1856 | 0.024 |
| M3 SVM (RBF) | 0.244 | 25/30 | 0/6 | 943/1856 | 0.057 |
| M4 KNN | 0.389 | 5/30 | 4/6 | 151/1856 | 0.504 |
| M5 random forest | 0.370 | 19/30 | 1/6 | 268/1856 | 0.062 |
| M6 logistic regression | 0.330 | 23/30 | 5/6 | 598/1856 | 0.161 |
| M7 gradient boosting | 0.381 | 27/30 | 3/6 | 355/1856 | 0.090 |
| M8 small neural network (MLP) | 0.414 | 13/30 | 2/6 | 236/1856 | 0.412 |

## Table 4. Ablations

### E2: synthetic pothole rows

**Answer:** Removing the synthetic rows lowers pooled macro-F1 for 3 of 3 models: M7 gradient boosting -0.014 [-0.048, +0.016]; M5 random forest -0.023 [-0.054, +0.003]; M4 KNN -0.021 [-0.056, +0.012]. Pothole recall (Setup 1 + Setup 2) with / without synthetic: M7 gradient boosting 3/6 + 0/20 / 1/6 + 0/20; M5 random forest 2/6 + 0/20 / 0/6 + 0/20; M4 KNN 3/6 + 0/20 / 0/6 + 0/20.

| model | macro-F1 (real only) minus (with synthetic) | pothole recall with | pothole recall without |
|---|---|---|---|
| M7 gradient boosting | -0.014 [-0.048, +0.016] | 3/6 + 0/20 | 1/6 + 0/20 |
| M5 random forest | -0.023 [-0.054, +0.003] | 2/6 + 0/20 | 0/6 + 0/20 |
| M4 KNN | -0.021 [-0.056, +0.012] | 3/6 + 0/20 | 0/6 + 0/20 |

### E5: feature sets (M7 gradient boosting)

**Answer:** M7 gradient boosting pooled macro-F1: all 16 features (E1) 0.482; 12 compact features 0.476; all but v_first_sign (15) 0.486; top 5, chosen inside each training set 0.482. Without v_first_sign: Setup 1 0.569 (vs 0.582), Setup 2 0.376 (vs 0.346).

| feature set | macro-F1 minus all 16 | Setup 1 only | Setup 2 only |
|---|---|---|---|
| 12 compact features | -0.007 [-0.018, +0.004] | -0.016 [-0.045, +0.012] | +0.000 [+0.000, +0.000] |
| all but v_first_sign (15) | +0.004 [-0.017, +0.029] | -0.013 [-0.046, +0.019] | +0.030 [+0.000, +0.091] |
| top 5, chosen inside each training set | -0.000 [-0.024, +0.025] | -0.017 [-0.057, +0.024] | +0.012 [-0.001, +0.038] |

### E8: per-setup normalization

**Answer:** Leave-one-fold-out, pooled macro-F1 raw -> normalized: B3 STDEV(Z) 0.484 -> 0.342; M7 gradient boosting 0.482 -> 0.503; M5 random forest 0.470 -> 0.417; M4 KNN 0.453 -> 0.427; M6 logistic regression 0.398 -> 0.385. Setup 2 potholes found raw -> normalized: B3 10/20 -> 0/20; M7 0/20 -> 0/20; M5 0/20 -> 0/20; M4 0/20 -> 1/20; M6 1/20 -> 7/20.

| method | macro-F1 normalized minus raw | Setup 1 only | Setup 2 only |
|---|---|---|---|
| B3 STDEV(Z) | -0.141 [-0.180, -0.101] | -0.159 [-0.203, -0.116] | -0.102 [-0.152, -0.051] |
| M7 gradient boosting | +0.021 [+0.001, +0.043] | +0.026 [-0.018, +0.069] | +0.012 [+0.000, +0.038] |
| M5 random forest | -0.053 [-0.078, -0.031] | -0.125 [-0.166, -0.088] | -0.013 [-0.042, +0.000] |
| M4 KNN | -0.025 [-0.061, +0.009] | -0.059 [-0.112, -0.011] | +0.016 [-0.033, +0.080] |
| M6 logistic regression | -0.012 [-0.036, +0.013] | -0.048 [-0.068, -0.030] | +0.088 [+0.012, +0.158] |

## Table 5. E6: what evaluation mistakes would report

**Answer:** With the correct protocol M7 gradient boosting scores macro-F1 0.493; the worst mistake ("mistake A: random 5-fold split (real test rows)") reports 0.857 (+0.363) and pothole recall 0.88 (23/26) instead of 0.12 (3/26).

| evaluation | rows scored | macro-F1 | pothole recall | bump recall | hit AP | inflation vs correct |
|---|---|---|---|---|---|---|
| correct: leave-one-fold-out, purge, real test rows | 2821 | 0.493 | 0.12 (3/26) | 0.31 (25/81) | 0.311 | — |
| mistake A: random 5-fold split (real test rows) | 2821 | 0.857 | 0.88 (23/26) | 0.63 (51/81) | 0.880 | +0.363 |
| mistake B: our folds, synthetic rows also tested | 2873 | 0.500 | 0.09 (7/78) | 0.31 (25/81) | 0.279 | +0.006 |
| A + B: random split, synthetic rows also tested | 2873 | 0.839 | 0.69 (54/78) | 0.63 (51/81) | 0.897 | +0.346 |

## Table 6. E7: size and speed (budget < 1 MB, < 1 ms of model time per window)

**Answer:** 9 of 10 methods fit the budget (< 1 MB file, < 1 ms of model time per window on this laptop). The chosen model, M7, is 989.7 KB and 0.0116 ms per window (within budget); a smaller M7 is 169.5 KB with macro-F1 0.432 (vs 0.482). Over budget: M5 random forest (4,267.8 KB).

| method | macro-F1 (pooled) | size (KB) | what it stores | model time ms / window (batch) | single call ms: median | within budget |
|---|---|---|---|---|---|---|
| B3 STDEV(Z) | 0.484 | 0.7 | 2 cut-offs | 0.0001 | 0.027 | yes |
| M1 decision tree (depth 3) | 0.369 | 3.2 | 15 nodes (depth 3) | 0.0005 | 0.528 | yes |
| M2 decision tree (tuned) | 0.356 | 3.2 | 15 nodes (depth 3) | 0.0011 | 0.485 | yes |
| M3 SVM (RBF) | 0.393 | 117.9 | 881 support vectors | 0.0418 | 2.003 | yes |
| M4 KNN | 0.453 | 204.7 | 954 stored training windows | 0.0126 | 2.297 | yes |
| M5 random forest | 0.470 | 4,267.8 | 300 trees, 48,246 nodes | 0.0228 | 12.689 | no |
| M6 logistic regression | 0.398 | 3.8 | 39 weights | 0.0020 | 1.905 | yes |
| M7 gradient boosting | 0.482 | 989.7 | 100 rounds x 3 trees, 16,466 nodes | 0.0116 | 2.733 | yes |
| M8 small neural network (MLP) | 0.402 | 24.6 | layers (32,), 515 weights | 0.0021 | 1.944 | yes |
| M7 small (depth 3, 50 rounds) | 0.432 | 169.5 | 50 rounds x 3 trees, 2,004 nodes | 0.0049 | 1.671 | yes |

## Table 7. Grouped feature importance of M7 gradient boosting (out-of-fold)

Drop in pooled macro-F1 (0.482) when a group is shuffled inside each test fold (5 repeats).

| feature group | features | macro-F1 drop | std |
|---|---|---|---|
| vertical frequency bands | v_e_0_3, v_e_3_10, v_e_10_25 | 0.120 | 0.008 |
| vertical amplitude | v_std, v_max, v_min, v_absmax | 0.074 | 0.007 |
| rotation (gyro) | gyro_std, gyro_max | 0.054 | 0.005 |
| peak timing | peak_gap_s | 0.002 | 0.006 |
| horizontal | h_std, h_max | 0.002 | 0.003 |
| vertical jerk | v_jerk_max | -0.001 | 0.004 |
| vertical shape | v_kurt, v_skew, v_first_sign | -0.011 | 0.011 |

## Table 8. Error analysis of M7 gradient boosting

| bucket | setup | count | folds | typical example (row_id, t_start, p_hit) | likely cause | what would fix it |
|---|---|---|---|---|---|---|
| missed pothole | 1 | 3 | 2: 1, 4: 1, 5: 1 | 159, 518.56 s, 0.00 | the weakest jolts of the 6 Setup-1 potholes (one barely visible, one inside rough road at 14 km/h); the third is a clear jolt scored just below the cut-off | more real potholes: Setup 1 has only 6 |
| missed pothole | 2 | 20 | 6: 20 | 593, 29.09 s, 0.00 | new car and phone: when fold 6 is tested the model has only seen Setup 1. Setup-2 hits carry far more high-frequency vibration (v_e_10_25, v_jerk_max several times higher), so they look like no Setup-1 hit | labeled data from this car and phone (E4; the label-free calibration of E8 does not fix it) |
| missed bump | 1 | 9 | 2: 7, 4: 2 | 2273, 100.56 s, 0.01 | small bumps and slow crossings: every 'small' bump window was missed and the missed ones were crossed slower; the jolt is visible but at walking pace it looks like a road undulation, and two are buried in rough road | more examples of small bumps at several speeds; or a lower alert threshold (more false alarms) |
| missed bump | 2 | 48 | 6: 48 | 270, 5.59 s, 0.00 | new car and phone (same as missed potholes, Setup 2) | labeled data from this car and phone |
| bump called pothole | 2 | 1 | 6: 1 | 269, 78.09 s, 1.00 | new car and phone | labeled data from this car and phone |
| false alarm | 1 | 59 | 1: 31, 2: 4, 3: 7, 5: 17 | 1935, 302.57 s, 0.95 | unlabeled road features: the false alarms sit at a few places (phone GPS), three places alarm on every pass over them, and their jolts are as strong as labeled hits. Likely real jolts (drain covers, joints, patches) that were never labeled, i.e. label noise as much as model error | check these spots on the route and label them (or add an 'other jolt' class); the data file itself is not edited |

## Table 9. What a driver would experience (Setup 1, class decisions, E1 out-of-fold)

Consecutive flagged windows of one recording are merged into one alert; an alert is false if none of its windows is a labeled hit. Setup 2 is left out: its separate recordings cannot be lined up in time.

| method | hit windows caught | false-alarm windows | false-alarm windows per minute | alerts (merged windows) | false alerts | false alerts per minute | minutes of driving |
|---|---|---|---|---|---|---|---|
| B3 STDEV(Z) | 25/36 | 106/1856 | 6.85 | 47 | 32 | 2.03 | 15.8 |
| M4 KNN | 26/36 | 70/1856 | 4.53 | 43 | 27 | 1.71 | 15.8 |
| M5 random forest | 20/36 | 41/1856 | 2.65 | 25 | 12 | 0.76 | 15.8 |
| M7 gradient boosting | 24/36 | 59/1856 | 3.81 | 39 | 24 | 1.52 | 15.8 |

## Figures (`results/figures/`)

| file | shows |
|---|---|
| fig1_confusion_final_model.png | pooled confusion matrix of the final model |
| fig2_pr_final_vs_b3.png | precision-recall of the final model vs B3, with the learned 80% thresholds |
| fig3_pr_by_setup.png | the same curves for Setup 1 and Setup 2 separately |
| fig4_per_fold_final_model.png | recall per test fold with counts |
| fig5_cross_setup.png | macro-F1 on a seen vs an unseen car and phone |
| fig6_feature_importance.png | grouped feature importance (out-of-fold) |
| fig7_tree_m1.png | the depth-3 decision tree (explanation) |
| fig8_error_buckets.png | errors by type and setup |
| fig9_false_alarm_traces.png | raw signal at the most confident false alarms |
| fig10_leakage.png | scores that evaluation mistakes would report |
