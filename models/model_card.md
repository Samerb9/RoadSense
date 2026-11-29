# Model card: RoadSense road-hit classifier

**Model:** M7 gradient boosting (scikit-learn `HistGradientBoostingClassifier`), hyperparameters {'learning_rate': 0.1, 'max_depth': None}, class weights
"balanced", seed 490. File `models/final_model.joblib` (989.7 KB), inputs and units in
`models/feature_spec.json`, feature code in `src/features.py`, usage in `src/predict.py`.
Selected by the rule fixed before the experiments: highest pooled macro-F1 (0.482); within the size and speed budget (E7).

## What it does
Classifies each 2.5 s window of driving (a new window every 0.5 s; phone accelerometer, gravity and gyroscope at
50 Hz, phone fixed in a holder) as `normal`, `speed_bump` or `pothole`, from 16 numbers computed from the window.
It outputs a class and a probability per class; `p_hit` = p(speed bump) + p(pothole) ranks windows.

## Intended use
- **A ranked list of places for people to inspect** (e.g. municipal road crews), never an automatic repair decision.
- **Driver warnings in a car whose own labeled drives were used for training** (see Limits).

## Data
- 2,873 windows: 2,821 real and 52 synthetic
  (augmented copies of real pothole windows, training only).
- Real data: two recording setups, each with a different car and phone. Setup 1 = folds 1-5 (1,856 normal,
  30 speed-bump and 6 pothole windows); Setup 2 = fold 6 (858 normal,
  51 speed-bump and 20 pothole windows).
- Cleaned before modeling (EDA report): 78 doubtful normal windows, one duplicate feature and the speed column removed.
- No location data is used by the model.

## How it was evaluated
Leave-one-fold-out over the 6 folds, hyperparameters tuned inside the training folds only (nested), training
windows overlapping a test window removed, test windows real only, all out-of-fold predictions pooled. A random
split would have inflated the score (E6): With the correct protocol M7 gradient boosting scores macro-F1 0.493; the worst mistake ("mistake A: random 5-fold split (real test rows)") reports 0.857 (+0.363) and pothole recall 0.88 (23/26) instead of 0.12 (3/26).

## Performance (pooled out-of-fold, 2,821 real windows)

| | M7 gradient boosting | B3 STDEV(Z) rule |
|---|---|---|
| macro-F1 | 0.482 | 0.484 |
| speed-bump recall | 0.28 (23/81; 95% 0.20-0.39) | 0.28 (23/81; 95% 0.20-0.39) |
| pothole recall | 0.12 (3/26; 95% 0.04-0.29) | 0.46 (12/26; 95% 0.29-0.65) |
| pothole precision | 0.06 (3/50; 95% 0.02-0.16) | 0.11 (12/105; 95% 0.07-0.19) |
| false alarms (normal windows flagged) | 59/2714 | 128/2714 |
| hit average precision | 0.262 | 0.406 |

Overall it ties with the one-feature rule (difference -0.001, bootstrap
interval includes 0): it raises fewer false alarms, but **the rule finds more potholes** (12/26 vs
3/26), almost all of the difference on the unseen setup. **By setup:**

| setup | macro-F1 | speed-bump recall | pothole recall | false alarms |
|---|---|---|---|---|
| Setup 1 | 0.582 | 0.70 (21/30; 95% 0.52-0.83) | 0.50 (3/6; 95% 0.19-0.81) | 59/1856 |
| Setup 2 | 0.346 | 0.04 (2/51; 95% 0.01-0.13) | 0.00 (0/20; 95% 0.00-0.16) | 0/858 |

- **Setup 1** (the model had seen this car and phone): +0.087 macro-F1 vs the rule (bootstrap 95% +0.042 to +0.133), with fewer false alarms.
- **Setup 2** (the model had only seen Setup 1): -0.077 macro-F1 vs the rule (bootstrap 95% -0.138 to -0.013); it finds almost no hits. Cross-setup test (E4): Setup 1 -> Setup 2: best model M6 logistic regression macro-F1 0.478 (potholes 6/20, bumps 4/51) vs B3 0.423 (potholes 10/20). Setup 2 -> Setup 1: best model M8 small neural network (MLP) 0.414 (potholes 2/6, bumps 13/30) vs B3 0.426.
  A label-free per-setup calibration does not fix it (E8): Leave-one-fold-out, pooled macro-F1 raw -> normalized: B3 STDEV(Z) 0.484 -> 0.342; M7 gradient boosting 0.482 -> 0.503; M5 random forest 0.470 -> 0.417; M4 KNN 0.453 -> 0.427; M6 logistic regression 0.398 -> 0.385. Setup 2 potholes found raw -> normalized: B3 10/20 -> 0/20; M7 0/20 -> 0/20; M5 0/20 -> 0/20; M4 0/20 -> 1/20; M6 1/20 -> 7/20.

**Alert threshold.** The planned 80%-recall threshold, learned on out-of-fold predictions, is
2.673e-07: it would flag 1411 of 2821 windows. It is not usable; use the class
prediction instead.

## Size and speed (E7)
989.7 KB; 0.0116 ms of model time per window and 2.733 ms for one
scikit-learn call on a laptop (100 rounds x 3 trees, 16,466 nodes). A window arrives every 500 ms.

## Known failure modes (error analysis)
**140 wrong windows** out of 2821 (E1 out-of-fold predictions). Of the 107 real hit windows, 80 were missed: 68 of them in Setup 2, where the model had only seen Setup 1. All 59 false alarms are in Setup 1; only 1 of them is within 3 s of a labeled hit, so they are not label-boundary windows.

Details: `results/error_analysis/summary.md` (missed small bumps and slow crossings in Setup 1; false alarms at a few
places that jolt the car on every pass and are probably unlabeled road features).

## When NOT to use it
- **On a car or phone it was not trained on** without first collecting and labeling drives from that car and phone:
  on the unseen setup it found almost no hits (above).
- Other vehicle types (trucks, motorbikes, buses), very different speeds, or roads unlike the training drives
  (the Setup-1 potholes were crossed slowly; Setup 1 has only 6 real pothole windows).
- With the phone loose, in a pocket or in a hand: the features assume a phone fixed in a holder.
- As an automatic decision to repair, close or reroute: it misses most potholes on an unseen setup and raises false
  alarms at unlabeled jolts; a person must check.
- To estimate pothole depth or damage: it was never trained for that.

## Responsible use
- **Privacy:** the model needs no location; the app decides whether to attach GPS to an alert.
- **Errors have costs:** missed potholes can damage cars; false alarms waste crews' time and annoy drivers. Report
  both with counts, never accuracy alone (always predicting "normal" is 96% accurate).
- **Human oversight:** the output is a ranked suggestion list.

Reproduce: `python -m src.run_all` then `python -m src.train_final` (seed 490, scikit-learn 1.9.1).
