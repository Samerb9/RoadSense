# e4_cross_setup

**Question:** Does a detector trained on one car and phone work on the other?

**Answer:** Setup 1 -> Setup 2: best model M6 logistic regression macro-F1 0.478 (potholes 6/20, bumps 4/51) vs B3 0.423 (potholes 10/20). Setup 2 -> Setup 1: best model M8 small neural network (MLP) 0.414 (potholes 2/6, bumps 13/30) vs B3 0.426.

## Train on Setup 1 (folds 1-5), test on Setup 2 (fold 6: 858 normal, 51 bumps, 20 potholes)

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

## Train on Setup 2 (fold 6), test on Setup 1 (folds 1-5: 1,856 normal, 30 bumps, 6 potholes)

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

## Compared with E1 (leave-one-fold-out, tuned) on the same test rows

| method | S1->S2 macro-F1 | E1 on Setup 2 rows | S2->S1 macro-F1 | E1 on Setup 1 rows |
|---|---|---|---|---|
| B3 STDEV(Z) | 0.423 | 0.423 | 0.426 | 0.495 |
| M1 decision tree (depth 3) | 0.434 | 0.434 | 0.273 | 0.353 |
| M2 decision tree (tuned) | 0.434 | 0.374 | 0.273 | 0.352 |
| M3 SVM (RBF) | 0.385 | 0.334 | 0.244 | 0.409 |
| M4 KNN | 0.334 | 0.334 | 0.389 | 0.552 |
| M5 random forest | 0.333 | 0.333 | 0.370 | 0.601 |
| M6 logistic regression | 0.478 | 0.361 | 0.330 | 0.406 |
| M7 gradient boosting | 0.345 | 0.346 | 0.381 | 0.582 |
| M8 small neural network (MLP) | 0.332 | 0.365 | 0.414 | 0.434 |

## Notes

Each direction is one fit with the first (simplest) grid point, because one setup leaves no folds to tune on. Setup 1 has 6 real potholes, Setup 2 has 20, so pothole numbers are small.
