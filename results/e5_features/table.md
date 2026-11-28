# e5_features

**Question:** Does the chosen model need all 16 features, and is v_first_sign a trap?

**Answer:** M7 gradient boosting pooled macro-F1: all 16 features (E1) 0.482; 12 compact features 0.476; all but v_first_sign (15) 0.486; top 5, chosen inside each training set 0.482. Without v_first_sign: Setup 1 0.569 (vs 0.582), Setup 2 0.376 (vs 0.346).

## M7 gradient boosting, E1 protocol (nested tuning), four feature sets

| method | macro-F1 | hit AP | S1 macro-F1 | S1 bumps | S1 potholes | S1 false alarms | S2 macro-F1 | S2 bumps | S2 potholes | S2 false alarms |
|---|---|---|---|---|---|---|---|---|---|---|
| all 16 features (E1) | 0.482 | 0.262 | 0.582 | 21/30 | 3/6 | 59/1856 | 0.346 | 2/51 | 0/20 | 0/858 |
| 12 compact features | 0.476 | 0.238 | 0.566 | 21/30 | 3/6 | 70/1856 | 0.346 | 2/51 | 0/20 | 0/858 |
| all but v_first_sign (15) | 0.486 | 0.265 | 0.569 | 22/30 | 3/6 | 72/1856 | 0.376 | 2/51 | 1/20 | 0/858 |
| top 5, chosen inside each training set | 0.482 | 0.285 | 0.565 | 23/30 | 3/6 | 77/1856 | 0.357 | 3/51 | 0/20 | 0/858 |

## Paired bootstrap vs all 16 features (2,000 resamples; too narrow because windows overlap)

| feature set | macro-F1 minus all 16 | Setup 1 only | Setup 2 only |
|---|---|---|---|
| 12 compact features | -0.007 [-0.018, +0.004] | -0.016 [-0.045, +0.012] | +0.000 [+0.000, +0.000] |
| all but v_first_sign (15) | +0.004 [-0.017, +0.029] | -0.013 [-0.046, +0.019] | +0.030 [+0.000, +0.091] |
| top 5, chosen inside each training set | -0.000 [-0.024, +0.025] | -0.017 [-0.057, +0.024] | +0.012 [-0.001, +0.038] |

## Top 5 features chosen in each outer training set

| test fold | top 5 features (chosen on its training rows) |
|---|---|
| 1 | v_e_0_3, h_std, gyro_std, v_kurt, v_std |
| 2 | v_e_0_3, v_kurt, h_std, gyro_std, h_max |
| 3 | v_e_0_3, h_std, v_kurt, gyro_std, v_jerk_max |
| 4 | h_std, v_e_0_3, gyro_std, v_kurt, v_absmax |
| 5 | v_e_0_3, v_kurt, h_std, h_max, gyro_std |
| 6 | v_e_0_3, v_first_sign, v_e_10_25, v_kurt, v_skew |
