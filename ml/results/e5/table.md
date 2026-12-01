# E5: what would a wrong evaluation report? (C6)

**Answer:** a random split makes the flexible random forest look far better than it is (0.410 → 0.659), because overlapping windows from the same stretch of road land on both sides of the split and the forest memorizes them. Logistic regression is too simple to memorize, so its score barely moves. Our fold split (whole recordings held out; places are not tagged, so shared roads between folds could not be checked, see `ml/results/e15_crossfold_neighbours.md`) gives the honest number. Duplicates change little under the fold split because the copies stay inside one fold.

Pooled macro-F1, fixed settings, no tuning:

| model | fold split, without duplicates | random split, without duplicates | fold split, with duplicates | random split, with duplicates |
|---|---|---|---|---|
| Logistic regression (C = 0.01) | 0.513 | 0.506 | 0.517 | 0.521 |
| Random forest (300 trees, no depth limit) | 0.410 | 0.659 | 0.410 | 0.663 |

