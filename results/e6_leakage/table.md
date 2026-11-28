# e6_leakage

**Question:** How much would common evaluation mistakes inflate the scores?

**Answer:** With the correct protocol M7 gradient boosting scores macro-F1 0.493; the worst mistake ("mistake A: random 5-fold split (real test rows)") reports 0.857 (+0.363) and pothole recall 0.88 (23/26) instead of 0.12 (3/26).

## M7 gradient boosting, fixed hyperparameters {'learning_rate': 0.1, 'max_depth': None}

| evaluation | rows scored | macro-F1 | pothole recall | bump recall | hit AP | inflation vs correct |
|---|---|---|---|---|---|---|
| correct: leave-one-fold-out, purge, real test rows | 2821 | 0.493 | 0.12 (3/26) | 0.31 (25/81) | 0.311 | — |
| mistake A: random 5-fold split (real test rows) | 2821 | 0.857 | 0.88 (23/26) | 0.63 (51/81) | 0.880 | +0.363 |
| mistake B: our folds, synthetic rows also tested | 2873 | 0.500 | 0.09 (7/78) | 0.31 (25/81) | 0.279 | +0.006 |
| A + B: random split, synthetic rows also tested | 2873 | 0.839 | 0.69 (54/78) | 0.63 (51/81) | 0.897 | +0.346 |

## Why

Mistake A: windows start every 0.5 s and last 2.5 s, so a random split puts a test window's neighbours (sharing 2 s of the same signal) and the synthetic copies of a test pothole in training; the model recognizes the event it has already seen instead of generalizing, and fold 6 stops being a test on a new car and phone. Mistake B alone changes little here, because each synthetic copy sits in the same fold as its parent, so the parent is never in training when the copy is scored; it still triples the pothole count (78 instead of 26), so pothole recall would no longer describe real potholes. Combined with a random split (A + B) it reports pothole recall 0.69 (54/78).
