# e8_normalization

**Question:** Does a label-free per-setup normalization make the methods transfer between setups?

**Answer:** Leave-one-fold-out, pooled macro-F1 raw -> normalized: B3 STDEV(Z) 0.484 -> 0.342; M7 gradient boosting 0.482 -> 0.503; M5 random forest 0.470 -> 0.417; M4 KNN 0.453 -> 0.427; M6 logistic regression 0.398 -> 0.385. Setup 2 potholes found raw -> normalized: B3 10/20 -> 0/20; M7 0/20 -> 0/20; M5 0/20 -> 0/20; M4 0/20 -> 1/20; M6 1/20 -> 7/20.

## Leave-one-fold-out (E1 protocol), raw vs normalized features

| method | macro-F1 | hit AP | S1 macro-F1 | S1 bumps | S1 potholes | S1 false alarms | S2 macro-F1 | S2 bumps | S2 potholes | S2 false alarms |
|---|---|---|---|---|---|---|---|---|---|---|
| B3 STDEV(Z), raw (E1) | 0.484 | 0.406 | 0.495 | 23/30 | 2/6 | 106/1856 | 0.423 | 0/51 | 10/20 | 22/858 |
| B3 STDEV(Z), normalized | 0.342 | 0.253 | 0.335 | 22/30 | 2/6 | 551/1856 | 0.320 | 0/51 | 0/20 | 0/858 |
| M7 gradient boosting, raw (E1) | 0.482 | 0.262 | 0.582 | 21/30 | 3/6 | 59/1856 | 0.346 | 2/51 | 0/20 | 0/858 |
| M7 gradient boosting, normalized | 0.503 | 0.307 | 0.608 | 24/30 | 3/6 | 50/1856 | 0.358 | 3/51 | 0/20 | 0/858 |
| M5 random forest, raw (E1) | 0.470 | 0.180 | 0.601 | 18/30 | 2/6 | 41/1856 | 0.333 | 1/51 | 0/20 | 0/858 |
| M5 random forest, normalized | 0.417 | 0.153 | 0.476 | 15/30 | 2/6 | 86/1856 | 0.320 | 0/51 | 0/20 | 0/858 |
| M4 KNN, raw (E1) | 0.453 | 0.169 | 0.552 | 17/30 | 3/6 | 70/1856 | 0.334 | 1/51 | 0/20 | 0/858 |
| M4 KNN, normalized | 0.427 | 0.187 | 0.493 | 13/30 | 2/6 | 63/1856 | 0.350 | 0/51 | 1/20 | 0/858 |
| M6 logistic regression, raw (E1) | 0.398 | 0.245 | 0.406 | 24/30 | 5/6 | 295/1856 | 0.361 | 1/51 | 1/20 | 0/858 |
| M6 logistic regression, normalized | 0.385 | 0.148 | 0.358 | 20/30 | 3/6 | 362/1856 | 0.449 | 4/51 | 7/20 | 20/858 |

## Paired bootstrap, normalized minus raw (2,000 resamples; too narrow because windows overlap)

| method | macro-F1 normalized minus raw | Setup 1 only | Setup 2 only |
|---|---|---|---|
| B3 STDEV(Z) | -0.141 [-0.180, -0.101] | -0.159 [-0.203, -0.116] | -0.102 [-0.152, -0.051] |
| M7 gradient boosting | +0.021 [+0.001, +0.043] | +0.026 [-0.018, +0.069] | +0.012 [+0.000, +0.038] |
| M5 random forest | -0.053 [-0.078, -0.031] | -0.125 [-0.166, -0.088] | -0.013 [-0.042, +0.000] |
| M4 KNN | -0.025 [-0.061, +0.009] | -0.059 [-0.112, -0.011] | +0.016 [-0.033, +0.080] |
| M6 logistic regression | -0.012 [-0.036, +0.013] | -0.048 [-0.068, -0.030] | +0.088 [+0.012, +0.158] |

## Normalized, train on Setup 1, test on Setup 2 (compare with E4)

| method | macro-F1 | bumps | potholes | false alarms | hit AP |
|---|---|---|---|---|---|
| B3 STDEV(Z) | 0.320 | 0/51 | 0/20 | 0/858 | 0.425 |
| M7 gradient boosting | 0.388 | 3/51 | 1/20 | 0/858 | 0.347 |
| M5 random forest | 0.320 | 0/51 | 0/20 | 0/858 | 0.473 |
| M4 KNN | 0.350 | 0/51 | 1/20 | 0/858 | 0.376 |
| M6 logistic regression | 0.449 | 4/51 | 7/20 | 20/858 | 0.422 |

## Normalized, train on Setup 2, test on Setup 1 (compare with E4)

| method | macro-F1 | bumps | potholes | false alarms | hit AP |
|---|---|---|---|---|---|
| B3 STDEV(Z) | 0.316 | 30/30 | 1/6 | 584/1856 | 0.465 |
| M7 gradient boosting | 0.344 | 20/30 | 1/6 | 391/1856 | 0.135 |
| M5 random forest | 0.341 | 24/30 | 1/6 | 422/1856 | 0.055 |
| M4 KNN | 0.405 | 8/30 | 3/6 | 214/1856 | 0.205 |
| M6 logistic regression | 0.297 | 30/30 | 0/6 | 638/1856 | 0.225 |

## Caveat

The per-setup medians use all real windows of that setup, including the unlabeled test windows, as an app would after a calibration drive. No labels are used.
