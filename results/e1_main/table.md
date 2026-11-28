# E1: main comparison

**Question:** do the models beat the threshold rules, and by how much at the same 80% hit recall?

**Answer:** (filled in after Phase 3, when the models are added)

Pooled out-of-fold results on the 2,821 real windows (2,714 normal, 81 speed bumps, 26 potholes). Recall is written as recall (caught/total). Pothole recall by setup: Setup 1 = folds 1-5 (6 potholes), Setup 2 = fold 6 (20 potholes). `@80` = at the threshold learned on the training folds to catch 80% of hits.

## Baselines

| model | macro_f1 | normal_recall | bump_recall | pothole_recall | pothole_s1 | pothole_s2 | hit_ap | recall@80 | precision@80 | false_alarms@80 | fa_per_min@80 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 never | 0.327 | 1.00 (2714/2714) | 0.00 (0/81) | 0.00 (0/26) | 0/6 | 0/20 | 0.038 | 1.00 (107/107) | 0.04 | 2714/2714 | 120.0 |
| B1 Z-THRESH | 0.419 | 0.92 (2502/2714) | 0.22 (18/81) | 0.35 (9/26) | 2/6 | 7/20 | 0.236 | 0.69 (74/107) | 0.16 | 382/2714 | 16.89 |
| B2 Z-DIFF | 0.279 | 0.65 (1760/2714) | 0.02 (2/81) | 0.65 (17/26) | 0/6 | 17/20 | 0.121 | 0.77 (82/107) | 0.05 | 1430/2714 | 63.23 |
| B3 STDEV(Z) | 0.484 | 0.95 (2586/2714) | 0.28 (23/81) | 0.46 (12/26) | 2/6 | 10/20 | 0.406 | 0.76 (81/107) | 0.21 | 305/2714 | 13.49 |
| B4 G-ZERO | 0.408 | 0.89 (2404/2714) | 0.21 (17/81) | 0.58 (15/26) | 2/6 | 13/20 | 0.202 | 0.80 (86/107) | 0.12 | 614/2714 | 27.15 |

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
