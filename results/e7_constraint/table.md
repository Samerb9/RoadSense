# e7_constraint

**Question:** Which models are small and fast enough for real-time use on a phone?

**Answer:** 9 of 10 methods fit the budget (< 1 MB file, < 1 ms of model time per window on this laptop). The chosen model, M7, is 989.7 KB and 0.0116 ms per window (within budget); a smaller M7 is 169.5 KB with macro-F1 0.432 (vs 0.482). Over budget: M5 random forest (4,267.8 KB).

## Measured on Intel(R) Xeon(R) Processor @ 2.10GHz, 2 cores, Python 3.13.18

| method | macro-F1 (pooled) | size (KB) | what it stores | features | model time ms / window (batch) | single call ms: median | single call ms: 95th pct | timed calls | within budget |
|---|---|---|---|---|---|---|---|---|---|
| B3 STDEV(Z) | 0.484 | 0.7 | 2 cut-offs | 2 | 0.0001 | 0.027 | 0.059 | 10000 | yes |
| M1 decision tree (depth 3) | 0.369 | 3.2 | 15 nodes (depth 3) | 16 | 0.0005 | 0.528 | 1.025 | 10000 | yes |
| M2 decision tree (tuned) | 0.356 | 3.2 | 15 nodes (depth 3) | 16 | 0.0011 | 0.485 | 0.874 | 10000 | yes |
| M3 SVM (RBF) | 0.393 | 117.9 | 881 support vectors | 12 | 0.0418 | 2.003 | 2.990 | 1000 | yes |
| M4 KNN | 0.453 | 204.7 | 954 stored training windows | 12 | 0.0126 | 2.297 | 3.310 | 1000 | yes |
| M5 random forest | 0.470 | 4,267.8 | 300 trees, 48,246 nodes | 16 | 0.0228 | 12.689 | 17.942 | 1000 | no |
| M6 logistic regression | 0.398 | 3.8 | 39 weights | 12 | 0.0020 | 1.905 | 2.855 | 10000 | yes |
| M7 gradient boosting | 0.482 | 989.7 | 100 rounds x 3 trees, 16,466 nodes | 16 | 0.0116 | 2.733 | 4.052 | 1000 | yes |
| M8 small neural network (MLP) | 0.402 | 24.6 | layers (32,), 515 weights | 12 | 0.0021 | 1.944 | 2.960 | 10000 | yes |
| M7 small (depth 3, 50 rounds) | 0.432 | 169.5 | 50 rounds x 3 trees, 2,004 nodes | 16 | 0.0049 | 1.671 | 2.543 | 10000 | yes |

## How to read it

Size = the fitted pipeline saved with joblib. Model time = predict_proba on 1,000 windows in one call, divided by 1,000: the model's own computation, used for the budget. Single call = one window per predict_proba call through scikit-learn: an upper bound that is mostly scikit-learn's fixed per-call overhead (about 0.5-2 ms even for a 39-weight logistic regression), which an on-phone implementation would not have. The plan first defined the budget on single calls; it was switched to model time because the single-call number measures the library, not the model. A window arrives every 0.5 s (500 ms), so both are far below the real-time limit. Hyperparameters: the ones E1's nested tuning chose most often; M7 small is evaluated with the same leave-one-fold-out protocol (no tuning).
