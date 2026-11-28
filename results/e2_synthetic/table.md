# e2_synthetic

**Question:** Do the 52 synthetic pothole rows help on real test windows?

**Answer:** Removing the synthetic rows lowers pooled macro-F1 for 3 of 3 models: M7 gradient boosting -0.014 [-0.048, +0.016]; M5 random forest -0.023 [-0.054, +0.003]; M4 KNN -0.021 [-0.056, +0.012]. Pothole recall (Setup 1 + Setup 2) with / without synthetic: M7 gradient boosting 3/6 + 0/20 / 1/6 + 0/20; M5 random forest 2/6 + 0/20 / 0/6 + 0/20; M4 KNN 3/6 + 0/20 / 0/6 + 0/20.

## Same protocol as E1, with and without synthetic rows in training

| method | macro-F1 | hit AP | S1 macro-F1 | S1 bumps | S1 potholes | S1 false alarms | S2 macro-F1 | S2 bumps | S2 potholes | S2 false alarms |
|---|---|---|---|---|---|---|---|---|---|---|
| M7 gradient boosting, with synthetic (E1) | 0.482 | 0.262 | 0.582 | 21/30 | 3/6 | 59/1856 | 0.346 | 2/51 | 0/20 | 0/858 |
| M7 gradient boosting, real rows only | 0.468 | 0.267 | 0.553 | 21/30 | 1/6 | 37/1856 | 0.358 | 3/51 | 0/20 | 0/858 |
| M5 random forest, with synthetic (E1) | 0.470 | 0.180 | 0.601 | 18/30 | 2/6 | 41/1856 | 0.333 | 1/51 | 0/20 | 0/858 |
| M5 random forest, real rows only | 0.447 | 0.264 | 0.545 | 19/30 | 0/6 | 19/1856 | 0.333 | 1/51 | 0/20 | 0/858 |
| M4 KNN, with synthetic (E1) | 0.453 | 0.169 | 0.552 | 17/30 | 3/6 | 70/1856 | 0.334 | 1/51 | 0/20 | 0/858 |
| M4 KNN, real rows only | 0.432 | 0.255 | 0.503 | 19/30 | 0/6 | 26/1856 | 0.333 | 1/51 | 0/20 | 0/858 |

## Paired bootstrap of the difference (2,000 resamples; too narrow because windows overlap)

| model | macro-F1 (real only) minus (with synthetic) | pothole recall with | pothole recall without |
|---|---|---|---|
| M7 gradient boosting | -0.014 [-0.048, +0.016] | 3/6 + 0/20 | 1/6 + 0/20 |
| M5 random forest | -0.023 [-0.054, +0.003] | 2/6 + 0/20 | 0/6 + 0/20 |
| M4 KNN | -0.021 [-0.056, +0.012] | 3/6 + 0/20 | 0/6 + 0/20 |
