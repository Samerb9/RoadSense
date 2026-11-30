# RoadSense: detecting potholes and speed bumps with phone motion sensors (ML part)

EECE 490, Fall 2026–27, Path A. This repository holds the machine-learning workstream: data preparation, exploratory
analysis, baselines, models, evaluation, error analysis, the final model and the inference code used by the app.
The phone app, the API and the map are the system part of the project.

**Task.** Classify each 2.5-second window of driving (phone accelerometer, gravity and gyroscope, 50 Hz; a new window
every 0.5 s) as `normal`, `speed_bump` or `pothole`, and test whether machine learning is worth its added complexity
compared with the simple threshold rules used in earlier phone-based systems.

**Intended user.** Municipal road-maintenance teams, who get a ranked list of places to inspect.

## Install
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q tests                              # safety checks + inference parity test
```
Results were produced with Python 3.13 and the exact versions in `requirements.txt`. Use the same scikit-learn version
(1.9.1) to load `models/final_model.joblib`.

## Use the final model
```bash
cd inference
python predict.py examples/recording_example.csv       # a real 1.6-minute recording -> detections per window
python test_parity.py                                  # checks features, predictions and the exported model
```
`inference/HANDOFF.md` explains the input sensors, the Python interface and how to run the model on a phone
from `models/model_export.json` (48 weights, no Python needed).

## Reproduce every result
```bash
python run_all.py                    # all phases and experiments, about 1 hour on 2 CPU cores
cd src && python p3_run_model.py M2  # or one model / one script at a time
```
Every number in `results/` is written by code. Each experiment writes `results/<id>/table.md` (question, answer, table).
Reruns give identical predictions (seed 490).

## Repository structure
```
data/Dataset.csv          the dataset: one row per 2.5 s window, 16 features, label, fold, times. Never edited.
src/common.py             loading (+ duplicate removal), feature sets, nested leave-one-fold-out CV, metrics
src/baselines.py          non-ML threshold rules B0–B4 (never, Z-THRESH, Z-DIFF, STDEV(Z), G-ZERO)
src/models.py             ML models M1–M8 and their hyperparameter grids
src/p1_data_preparation.py   Phase 1: cleaning, encoding, feature sets, dataset card
src/p2_eda.py                Phase 2: exploratory data analysis (distributions, outliers, correlation, PCA/LDA)
src/p3_run_model.py          Phase 3 / E1: every baseline and model through the same nested evaluation
src/e1_table.py              E1 table, McNemar tests, block bootstrap, figures
src/e2_imbalance.py, e2_table.py   E2 class-imbalance handling
src/e3_features.py, e3_table.py    E3 feature sets, scaling, PCA/LDA, polynomial features, permutation importance
src/e4_bias_variance.py      E4 train-vs-test gaps, learning curves, validation curves, neural-network loss curve
src/e5_traps.py              E5 what a random split or duplicates would report
src/e6_unsupervised.py       E6 k-means, DBSCAN, hierarchical clustering, label-free detector
src/p7_error_analysis.py     error buckets and likely causes
src/p8_final.py              E7 significance tests, final model, E8 size and speed
inference/                features.py (raw sensors -> features), predict.py, model export, parity tests, HANDOFF.md
models/                   final_model.joblib, feature_spec.json, model_export.json, coefficients.csv, model_card.md
results/                  one folder per phase/experiment; SUMMARY.md = all answers on one page
tests/                    safety checks (counts, duplicates, folds, forbidden inputs, out-of-fold coverage, parity)
DECISIONS.md              every methodological decision, with date and reason
run_all.py                rebuilds everything
```

## Data
Real recordings of a phone mounted in a car (accelerometer without gravity, gravity and gyroscope), with potholes and
speed bumps marked by an observer pressing a button while passing them. No synthetic rows. The data source is
presented in the final presentation.

How the table was built (details in `results/01_data/dataset_card.md`):
1. Signals resampled to 50 Hz; *vertical* = acceleration along gravity, *horizontal* = the rest, *gyro* = rotation rate.
2. 2.5 s windows every 0.5 s (neighbours overlap by 2 s); 16 features per window.
3. The observer's marks (149 pothole and 199 bump presses, median 4.5 s long) are much longer than a wheel crossing, so
   the actual jolt inside each mark is found as a clear vertical peak; a window is labelled with the class of a jolt
   that falls 0.25–1.0 s after its start. 78 presses with no clear jolt give no labelled window. Windows near a mark
   without a centred jolt, and windows below 2 km/h, are dropped. All other windows are `normal`.
4. Folds 6–10 are groups of whole recordings; recordings passing the same place share a fold, so test places are unseen.
5. 106 exact duplicate rows (duplicated recordings, always inside one fold) are removed in code: 4,857 → 4,751 windows.

| | normal | speed_bump | pothole | total |
|---|---|---|---|---|
| windows used | 4,061 (85.5 %) | 436 (9.2 %) | 254 (5.3 %) | 4,751 |

## Method
- **Evaluation:** nested leave-one-fold-out cross-validation. Each fold is the test set once; hyperparameters are chosen
  by an inner leave-one-fold-out search on the other four folds; every fitted step (scaling, thresholds, resampling) sees
  training folds only. A random split is never used except to show how much it would inflate scores (E5).
- **Main metric: macro-F1**, the average F1 of the three classes. Accuracy is misleading here: always answering
  "normal" scores 0.855 accuracy but 0.307 macro-F1. Also reported: per-class precision and recall with counts and 95 %
  intervals, confusion matrices, false alarms per minute, ROC AUC, average precision, precision at 80 % hit recall.
- **Baselines:** B1 Z-THRESH (`v_absmax` ≥ τ), the rule from the proposal, is the main baseline; B2–B4 are other classic
  rules. Thresholds are learned on training folds only.
- **Models:** Naive Bayes, logistic regression, KNN, SVM, decision tree, random forest, gradient boosting, neural network
  (MLP with early stopping). Class weights handle the imbalance. `log1p` + standardization for distance and gradient models.
- **Selection rule (fixed before results):** best pooled macro-F1; it must beat B1 by McNemar (p < 0.05) and in ≥ 4 of 5 folds.

## Results
All numbers are out-of-fold over the 4,751 windows (`results/e1/table.md`).

| method | macro-F1 | accuracy | potholes found | bumps found | false alarms / min |
|---|---|---|---|---|---|
| B0 always "normal" | 0.307 | 0.855 | 0/254 | 0/436 | 0.0 |
| B1 Z-THRESH rule (main baseline) | 0.484 | 0.758 | 80/254 | 216/436 | 22.4 |
| M1 Naive Bayes | 0.485 | 0.770 | 108/254 | 156/436 | 19.7 |
| **M2 logistic regression (final model)** | **0.502** | 0.755 | **136/254** | 186/436 | 23.5 |
| M4 SVM | 0.491 | 0.719 | 154/254 | 207/436 | 29.7 |
| M6 random forest | 0.484 | 0.751 | 91/254 | 214/436 | 23.6 |
| M7 gradient boosting | 0.476 | 0.772 | 73/254 | 182/436 | 19.1 |
| M8 neural network | 0.500 | 0.730 | 131/254 | 240/436 | 28.5 |

**Main findings** (`results/SUMMARY.md`):
- Logistic regression finds clearly more potholes than the rule (136 vs 80 of 254, z = 5.03) and is better in all 5 test
  folds, but its overall gain is small and **not statistically established** (McNemar p = 0.667; block-bootstrap 95 %
  interval of the macro-F1 difference [−0.017, +0.057]). It did not pass our own pre-set test against the rule.
- The models that score best have small train–test gaps and choose their most regularized settings: they are limited by
  what the features capture, not by over-fitting. Flexible models (KNN, boosting, forest) over-fit.
- The main confusion is pothole vs speed bump. False alarms come from the strongest jolts on normal road, many of which
  look like real but unlabelled jolts (manholes, joints).
- A random split would make the random forest look far better than it is (0.659 instead of 0.410).
- The final model is 2.5 KB; computing the features takes about 0.8 ms per window on a laptop, the model about 0.04 ms.

**Recommendation.** For a maintenance team, logistic regression is worth its very small added complexity: it finds about
70 % more pothole windows than the rule at almost the same false-alarm rate, and every flagged place is checked by a
person. For warnings to drivers, neither method is reliable enough (about 4 separate false alerts per minute of driving).

## Limitations
- The labels come from a peak rule on the same vertical signal the threshold rule uses, so strong jolts are built into the
  hit labels; ambiguous windows near marks were dropped, so the hardest cases are missing.
- Unmarked road counts as `normal`, so some "false alarms" are probably real, unlabelled jolts.
- Results are per 2.5 s window, and neighbouring windows overlap, so the significance tests are optimistic.
- One data collection: other cars, phones and mounts are **not tested**. No speed data, so the proposal's
  speed-adjusted baseline could not be built.
- Band energies use an FFT without a window function (spectral leakage).

## Responsible ML
Data leakage is controlled and measured (E5); distribution shift is a stated limitation; outputs are a ranked list for
human inspection, never automatic decisions; no GPS, speed or identifiers are model inputs; the model is linear and
its weights are published (`models/coefficients.csv`). See `models/model_card.md`.

## Contributions
- **Samer Bannout:** the machine-learning part in this repository (data preparation, analysis, baselines, models,
  evaluation, final model, inference code for the app).
- **Christopher Ferzli:** the phone app, the API and the deployment.
