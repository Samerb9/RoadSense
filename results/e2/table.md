# E2: how should class imbalance be handled? (C6, C7)

**Answer:** some correction is essential: without it, or with a mild 5:1 undersampling, the models almost stop predicting potholes (e.g. logistic regression finds 13/254). Class weights, random oversampling and weights + light jitter augmentation all work and are within about 0.015 of each other; oversampling gives logistic regression its best score (0.516 vs 0.502 with weights), but the gain is within fold-to-fold noise. We keep class weights (no copied rows, no synthetic rows, simplest to explain).

Variants: **none** = plain loss; **oversample** = copy pothole and bump windows at random until each class matches normal; **undersample** = keep at most 5 normal windows per hit window (no weights); **jitter+weights** = class weights plus synthetic copies of pothole/bump windows with 10 % Gaussian noise, 10 % of the training rows, training folds only. Test folds are always the untouched real windows.

| model | imbalance handling | macro-F1 | fold mean ± std | pothole recall | bump recall | normal recall | false alarms / min |
|---|---|---|---|---|---|---|---|
| Logistic regression | class weights (E1) | 0.502 | 0.499 ± 0.021 | 136/254 | 186/436 | 3266/4061 | 23.5 |
| Logistic regression | none | 0.409 | 0.405 ± 0.049 | 13/254 | 73/436 | 3926/4061 | 4.0 |
| Logistic regression | oversample | 0.516 | 0.514 ± 0.034 | 142/254 | 199/436 | 3278/4061 | 23.1 |
| Logistic regression | undersample | 0.413 | 0.409 ± 0.052 | 14/254 | 85/436 | 3878/4061 | 5.4 |
| Logistic regression | jitter+weights | 0.512 | 0.512 ± 0.041 | 136/254 | 197/436 | 3277/4061 | 23.2 |
| MLP | class weights (E1) | 0.500 | 0.496 ± 0.045 | 131/254 | 240/436 | 3096/4061 | 28.5 |
| MLP | none | 0.436 | 0.432 ± 0.045 | 28/254 | 84/436 | 3875/4061 | 5.5 |
| MLP | oversample | 0.493 | 0.492 ± 0.046 | 117/254 | 246/436 | 3094/4061 | 28.6 |
| MLP | undersample | 0.439 | 0.433 ± 0.050 | 28/254 | 89/436 | 3865/4061 | 5.8 |
| MLP | jitter+weights | 0.490 | 0.488 ± 0.053 | 123/254 | 231/436 | 3099/4061 | 28.4 |
| SVM | class weights (E1) | 0.491 | 0.488 ± 0.043 | 154/254 | 207/436 | 3057/4061 | 29.7 |
| SVM | none | 0.447 | 0.444 ± 0.011 | 44/254 | 89/436 | 3781/4061 | 8.3 |
| SVM | oversample | 0.491 | 0.487 ± 0.043 | 161/254 | 200/436 | 3052/4061 | 29.8 |
| SVM | undersample | 0.453 | 0.450 ± 0.007 | 43/254 | 107/436 | 3741/4061 | 9.5 |
| SVM | jitter+weights | 0.487 | 0.480 ± 0.042 | 150/254 | 203/436 | 3051/4061 | 29.8 |

