# E4: over- or under-fitting? (C6, C7)

**Answer:** the models that score best (logistic regression, SVM, Naive Bayes, MLP) have small train–test gaps and mostly pick strongly regularized settings: they are limited by bias, i.e. by what the 16 features can tell, not by over-fitting. Flexible models (KNN, boosting, forest, deep trees) learn the training folds almost perfectly but gain nothing on unseen folds: high variance.

## 1. Train vs test macro-F1 (E1, nested CV)
| model | train macro-F1 | test macro-F1 | gap | reading |
|---|---|---|---|---|
| M1 Gaussian Naive Bayes | 0.497 | 0.479 | 0.018 | small gap: limited by bias / by the features |
| M2 Logistic regression | 0.524 | 0.499 | 0.025 | small gap: limited by bias / by the features |
| M3 K-nearest neighbours | 0.991 | 0.445 | 0.546 | over-fits (high variance) |
| M4 SVM (RBF) | 0.519 | 0.488 | 0.031 | small gap: limited by bias / by the features |
| M5 Decision tree | 0.599 | 0.436 | 0.164 | over-fits (high variance) |
| M6 Random forest | 0.750 | 0.479 | 0.270 | over-fits (high variance) |
| M7 Gradient boosting | 0.939 | 0.472 | 0.467 | over-fits (high variance) |
| M8 Neural network (MLP) | 0.528 | 0.496 | 0.032 | small gap: limited by bias / by the features |


## 2. Learning curves (fig_learning_curves.png)
| training share | LR train | LR test | RF train | RF test |
|---|---|---|---|---|
| 10% | 0.555 | 0.484 | 0.863 | 0.460 |
| 20% | 0.542 | 0.490 | 0.860 | 0.438 |
| 40% | 0.536 | 0.506 | 0.803 | 0.478 |
| 60% | 0.530 | 0.512 | 0.777 | 0.479 |
| 80% | 0.525 | 0.509 | 0.759 | 0.485 |
| 100% | 0.523 | 0.510 | 0.745 | 0.484 |

## 3. Validation curves (fig_validation_curves.png): best test value
- Tree depth: best at 15 (test 0.443); depth 3 is almost as good (test 0.438, train 0.476); unlimited depth: train 0.792, test 0.441.
- KNN K: best at 3 (test 0.438); K = 1: train 0.987, test 0.435.
- SVM C: best at 0.03 (test 0.491).
- Logistic C: best at 0.001 (test 0.519); the curve is almost flat from C = 0.003 up.

## 4. MLP loss per epoch (fig_mlp_loss.png)
Held-out loss is lowest at epoch 1 (0.921) and 3.673 after 150 epochs, while training loss falls from 0.847 to 0.089: the gap after the best epoch is over-fitting, which early stopping (C7) prevents.
