# RoadSense: machine-learning part of the report

Draft of the ML sections. Every number comes from a file in `results/` or `models/`; the source is given at the end
of each section. Tables: `results/final_tables.md`. Figures: `results/figures/`.

---

## 1. Data

**Task.** Each 2.5 s window of driving (a new window every 0.5 s, phone sensors at 50 Hz) is classified as
`normal`, `speed_bump` or `pothole`. The phone is mounted in the car (in Setup 1, a dashboard holder) and records
acceleration, gravity and rotation rate. From each window we compute 16 features: the vertical acceleration's spread, extremes, shape, jerk and energy
in three frequency bands; the horizontal acceleration's spread and maximum; the rotation rate's spread and maximum;
and the time between the two largest vertical peaks (`models/feature_spec.json` lists units and definitions).

**Real data.** Two recording setups, each with a different car and a different phone:

| | folds | normal | speed bump | pothole |
|---|---|---|---|---|
| Setup 1 | 1-5 | 1,856 | 30 | 6 |
| Setup 2 | 6 | 858 | 51 | 20 |
| total | | 2,714 | 81 | 26 |

That is 2,821 real windows, of which only 107 contain a hit (3.8%). Folds 2-5 are consecutive sections of one
recording; fold 1 is a separate recording; fold 6 is the whole of Setup 2.

**Synthetic data.** 52 augmented copies of real pothole windows (time-stretch, amplitude change, small noise),
two per real pothole window, each kept in the same fold as its parent. They are used for training only, never
scored.

**Cleaning (from the exploratory analysis).** 78 potentially mislabeled normal windows right after a hit were
removed; one redundant feature (exactly the difference of two others) was removed; and the speed column was removed,
because it was missing for every Setup-2 normal window ("missing = normal") and, in Setup 1, every hit was crossed
slowly ("slow = hit"). A model would have learned those shortcuts instead of the road.

*Sources: `results/final_tables.md` (header), `models/model_card.md`, `README.md`, EDA report.*

---

## 2. Methods

### 2.1 Evaluation protocol
- **Leave one fold out** over the 6 folds: train on 5, test on the 6th, rotate, then pool the out-of-fold
  predictions of all 2,821 real windows. Pooling is necessary: some folds contain one pothole or none.
- **Folds are road sections.** Every crossing of the same bump or pothole (several passes over a route) falls in
  the same fold, checked with the phone's GPS, so a physical bump in a test fold is never in training.
- **Purging.** Windows overlap by 2 s, and folds 2-5 come from one recording, so training windows that overlap a
  test window in time are removed.
- **Real test windows only.** Synthetic copies never reach a test set, and a copy is in the same fold as its parent.
- **Nested tuning.** Hyperparameters are chosen by a second leave-one-fold-out inside the training folds only
  (pooled inner macro-F1; the simplest setting wins ties). The test fold never influences any choice.
- **Seed 490** everywhere; a model is selected by a rule fixed before the experiments: highest pooled macro-F1;
  a decision tree or logistic regression within 0.02 is preferred; it must fit the size and speed budget.

Because fold 6 is the whole of Setup 2, testing it means training on Setup 1 only. The pooled result therefore mixes
two situations: a **seen** car and phone (folds 1-5) and an **unseen** one (fold 6). We report both.

### 2.2 Metrics and why
- **Macro-F1** (main): the average of the three per-class F1 scores, so the rare classes count as much as `normal`.
  Accuracy is misleading here: always answering "normal" is 96% accurate and finds nothing (macro-F1 0.327).
- **Per-class recall with counts and 95% Wilson intervals**, e.g. 0.12 (3/26), because a rate based on 26 potholes
  is uncertain.
- **Hit average precision (AP)**: how well a score ranks hits above normal windows, without a threshold
  (chance = 0.038).
- **Precision at 80% hit recall**, with the threshold learned on the training folds only.
- **False alarms per minute** and **false alerts per minute** (consecutive flagged windows merged into one alert):
  what a driver would experience.
- **Paired bootstrap** (2,000 resamples) of the macro-F1 difference between two methods. Overlapping windows make
  these intervals too narrow, so "better" is claimed only when the interval excludes 0, and even then cautiously.

### 2.3 Baselines (no machine learning)
The classic phone rules, mapped onto our features. Each learns its cut-off on the training folds (best hit-vs-normal
F1), and a hit is called a pothole if the horizontal maximum `h_max` is above a second learned cut-off.
B0 always says "normal"; B1 Z-THRESH uses `v_absmax`; B2 Z-DIFF `v_jerk_max`; **B3 STDEV(Z) `v_std` (the main
baseline)**; B4 G-ZERO `v_min`.

### 2.4 Models
M1 decision tree of depth 3 (readable); M2 tuned decision tree; M3 SVM with RBF kernel; M4 k-nearest neighbours
(normal windows undersampled, no class weights); M5 random forest; M6 logistic regression; M7 gradient boosting;
M8 a small neural network (added after the first results, to answer whether a neural network helps). Rare classes
get higher weights in training. M3, M4, M6 and M8 use 12 features, log-scaled and standardized inside the pipeline.

*Sources: `results/e1_main/table.md`, `results/e1_main/*/config.json`, `results/final_tables.md` (Table 1).*

---

## 3. Results

### 3.1 Main comparison (E1)
Pooled over all 2,821 real windows, **no model beats the simple STDEV(Z) rule** (Table 1, Figure 2):

| | macro-F1 | vs B3 [95%] | bumps found | potholes found | false alarms | hit AP |
|---|---|---|---|---|---|---|
| B3 STDEV(Z) | 0.484 | — | 23/81 | 12/26 | 128/2714 | 0.406 |
| M7 gradient boosting | 0.482 | -0.001 [-0.044, +0.041] | 23/81 | 3/26 | 59/2714 | 0.262 |
| M5 random forest | 0.470 | -0.013 [-0.055, +0.025] | 19/81 | 2/26 | 41/2714 | 0.180 |
| M4 KNN | 0.453 | -0.031 [-0.075, +0.015] | 18/81 | 3/26 | 70/2714 | 0.169 |

The other models (M1, M2, M3, M6, M8) are clearly below B3; their intervals exclude 0. M7 has the highest
macro-F1 among the models and is the selected model.

**Split by setup (Table 2, Figure 3), the picture changes:**

| | Setup 1 (seen car and phone) | Setup 2 (unseen car and phone) |
|---|---|---|
| B3 STDEV(Z) | 0.495, 106/1856 false alarms | 0.423, potholes 10/20 |
| M5 random forest | 0.601, +0.106 [+0.058, +0.155] vs B3, 41/1856 false alarms | 0.333, -0.089 [-0.143, -0.030], potholes 0/20 |
| M7 gradient boosting | 0.582, +0.087 [+0.042, +0.133] vs B3, 59/1856 false alarms | 0.346, -0.077 [-0.138, -0.013], potholes 0/20 |

On the car and phone it has seen, ML is clearly better than the rule, with about half its false alarms. On the
unseen car and phone every model finds almost nothing (0 to 2 of 20 potholes, at most 6 of 51 bumps), while the
rule still finds 10 of 20 potholes. Averaged, the two effects cancel.

The precision-recall curves show the same thing (Figure 3): in Setup 1, M7's AP is 0.568 vs 0.465 for B3; in Setup 2
the two rank windows about equally (0.435 vs 0.425), but M7's decision boundary sits in the wrong place for the new
phone, so it flags almost nothing. Pooled, M7's AP (0.262) is lower than in either setup, because each fold has its
own model and fold 6's scores are on a much lower scale.

**The 80%-recall operating point does not work for the models.** Their thresholds, learned on the training folds,
fall to about 0: the inner folds include the unseen setup, where most hits get a probability near 0. M7 at its
learned threshold catches 47/107 hits with precision 0.04, B3 catches 81/107 with precision 0.21 (Figure 2). We kept
this comparison exactly as planned and report it; it measures the setup problem, not ranking quality.

### 3.2 Other car and phone (E4)
Training on one setup and testing on the other (one fit, simplest settings; Table 3, Figure 5):
- Setup 1 → Setup 2: best model M6 logistic regression 0.478 (potholes 6/20); B3 0.423 (potholes 10/20); M7 0.345
  (potholes 0/20).
- Setup 2 → Setup 1: best model M8 small neural network (MLP) 0.414; B3 0.426; the models raise 151 to 943 false
  alarms out of 1,856 normal windows.

Neither direction transfers well, and the simple rule degrades least.

### 3.3 Ablations
- **Synthetic potholes (E2).** Removing them lowers macro-F1 for all 3 best models (M7 -0.014 [-0.048, +0.016],
  M5 -0.023 [-0.054, +0.003], M4 -0.021 [-0.056, +0.012]) and Setup-1 pothole recall (M7 3/6 → 1/6, M5 2/6 → 0/6,
  M4 3/6 → 0/6). A small, consistent help, not proven.
- **Features (E5).** Five features chosen inside each training set do as well as all 16 (0.482 vs 0.482); the 12
  compact features give 0.476. `v_first_sign` is a trap in Setup 1 (perfect there, random in Setup 2), but removing
  it does not fix the unseen setup (Setup 2 0.376 vs 0.346, still almost no hits).
- **Per-setup normalization (E8).** Dividing each movement feature by its setup's median (a label-free
  "calibration") does not make the methods transfer: Setup-2 potholes found stay at 0/20 for M7 and M5, and B3 drops
  from 0.484 to 0.342. Only M6 gains on Setup 2 (+0.088 [+0.012, +0.158], potholes 1/20 → 7/20).

### 3.4 What evaluation mistakes would have reported (E6)
Same model, same data, only the evaluation changes (Table 5, Figure 10): our protocol gives macro-F1 0.493 and
pothole recall 0.12 (3/26). A random 5-fold split reports **0.857 (+0.363)** and 0.88 (23/26): neighbouring windows
share 2 s of signal and synthetic copies of a test pothole sit in training, so the model recognizes events it has
already seen. Scoring synthetic rows as well would triple the pothole count (78 instead of 26).

### 3.5 What the model uses
Grouped permutation importance of M7, out-of-fold (Table 7, Figure 6): shuffling the vertical frequency-band
energies lowers macro-F1 by 0.120, the vertical amplitude features by 0.074 and the rotation features by 0.054;
the other groups matter little. The depth-3 tree M1 (Figure 7) gives readable rules but scores only 0.369.

*Sources: `results/final_tables.md` Tables 1-7; `results/e1_main`, `e2_synthetic`, `e4_cross_setup`, `e5_features`,
`e6_leakage`, `e8_normalization` (`table.md` in each); figures 2, 3, 5, 6, 7, 10.*

---

## 4. Error analysis (final model, M7)

140 wrong windows out of 2821 (Table 8, Figure 8):
- **Missed hits in Setup 2: 68 of the 80 missed hits** (20 potholes, 48 bumps). The unseen phone records far more
  high-frequency vibration, so its hits look like no Setup-1 hit.
- **Missed hits in Setup 1: 12.** Every "small" speed-bump window was missed, and the missed bumps were crossed
  slower (median 6.3 vs 8.7 km/h); the jolt is visible, but at walking pace it looks like an ordinary dip in the road.
  The 3 missed potholes have the weakest jolts (peak 1.62 vs 2.80 m/s²).
- **59 false alarms, all in Setup 1, at only 14 places** (grouped with the phone's GPS, about 19 separate alerts).
  Three places raised an alarm on every pass over them. Their jolts are much larger than normal road (median peak
  2.41 vs 1.09 m/s²) and only 1 of the 59 is within 3 s of a labeled hit (Figure 9). They are most likely real road
  features (drain covers, joints, patches) that were never labeled: label noise as much as model error.
- No pothole was called a bump; one bump was called a pothole (Setup 2).

What would help: labeled drives from more cars and phones; more small bumps at several speeds; more real potholes
(only 6 in Setup 1); and labeling the recurring jolt spots.

*Sources: `results/error_analysis/summary.md`, `errors.csv`, figures 8 and 9.*

---

## 5. On-device constraint (E7)

Budget on a laptop: a model file under 1 MB and under 1 ms of computation per window (a window arrives every 500 ms).
9 of 10 methods fit (Table 6). M7 is 989.7 KB and needs 0.0116 ms per window; the random forest is over budget
(4,267.8 KB). A smaller M7 (depth 3, 50 rounds) is 169.5 KB but scores 0.432 instead of 0.482.

We changed one measurement rule from the plan: one prediction call through scikit-learn costs about 2 ms even for a
39-weight logistic regression (1.905 ms), which is the library's fixed overhead, not the model. The budget is
therefore judged on model time per window in a batch of 1,000; the single-call times are reported as an upper bound.

*Source: `results/e7_constraint/table.md`.*

---

## 6. Limitations

- **Two setups only.** "Seen vs unseen car and phone" rests on one pair of setups; we cannot separate the effect
  of the car from that of the phone, or of the roads.
- **Few hits.** 26 real potholes (6 in Setup 1) and 81 bumps: wide intervals, unstable hyperparameters across
  folds, and per-fold numbers that are close to meaningless.
- **Overlapping windows** make the bootstrap intervals too narrow.
- **Labels.** Setup-1 hit times were noted by hand while driving, or marked afterwards from the signal and checked
  by the driver; the error analysis suggests some real jolts were never labeled, which counts against every method
  as false alarms.
- **Slow crossings.** The Setup-1 hits were crossed slowly (median under 9 km/h for the bumps the model caught);
  behaviour at higher speeds is untested.
- **Synthetic rows** are copies of only 26 real potholes; they add no new events.
- **Changes made after seeing results** (stated openly): M8 was added after E1; the E7 budget is judged on model
  time instead of single-call time.

---

## 7. Responsible ML

- **Data leakage.** Three leaks were found and blocked: the speed column ("missing = normal", "slow = hit"),
  overlapping windows (purging) and synthetic copies of test potholes (training only, same fold as the parent).
  E6 shows what ignoring them would report: 0.857 instead of 0.493.
- **Robustness and distribution shift.** The central finding: trained models do not transfer to an unseen car and
  phone (E1 Setup 2, E4), and a simple calibration does not fix it (E8). Results are reported per setup, not only
  pooled.
- **Explainability.** A readable depth-3 tree (M1), grouped feature importance of the final model, and the
  `v_first_sign` trap: a feature that looked perfect in one setup and was random in the other (E5).
- **Consequences of errors and human oversight.** A missed pothole can damage a car; a false alarm wastes a crew's
  time or annoys a driver. In Setup 1, M7 raises 1.52 false alerts per minute of driving and B3 2.03 (Table 9):
  too many for unfiltered driver warnings. The output should be a ranked list of places for people to inspect,
  never an automatic repair or routing decision.
- **Privacy.** The model uses no location; GPS is not a feature. It was used only in the offline error analysis to
  group mistakes by place, and no coordinates are stored in the results.
- **Unsafe use.** The model card (`models/model_card.md`) lists when not to use the model: on a car or phone it was
  not trained on, with a loose phone, on other vehicle types, or as an automatic decision.

---

## 8. Recommendation: is ML worth it over STDEV(Z)?

**Yes, but only for a car and phone it has been trained on.** There, M7 and M5 beat the rule by +0.087 and +0.106
macro-F1 with about half its false alarms (59 and 41 vs 106 out of 1,856 normal windows). **For an unknown car or
phone, use the simple STDEV(Z) rule:** it is the only method that still finds potholes there (10/20 vs 0/20 for M7),
needs no training data, and costs nothing to run.

- **For a crowd-sourcing app** (many unknown cars and phones): ship B3 as the default detector; offer the trained
  model only after a user has recorded and labeled drives with their own car and phone.
- **For a fleet** (same vehicles and phones every day, e.g. buses or municipal cars): collect labeled drives from
  that fleet and use M7; it fits the phone budget (989.7 KB, 0.0116 ms per window).
- **Not at all** for automatic repair decisions, other vehicle types, or a loose phone.

What would change this conclusion: labeled drives from several more cars and phones. Neither more model complexity
(the neural network M8 scored 0.402) nor a label-free calibration (E8) closed the gap.

*Sources: `results/final_tables.md` Tables 1, 2, 6 and 9; `models/model_card.md`.*
