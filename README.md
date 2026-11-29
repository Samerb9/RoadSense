# RoadSense: detecting potholes and speed bumps with phone motion sensors (ML part)

EECE 490, Fall 2026–27, Path A. This repository holds the machine-learning workstream: data preparation, baselines, models, evaluation and the final model. The mobile app and serving are a separate part of the project.

**Task:** classify each 2.5-second window of driving (phone accelerometer, gravity and gyroscope at 50 Hz) as `normal`, `speed_bump` or `pothole`, and test whether ML beats simple threshold rules used in earlier phone-based systems.

## Install
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q                                    # safety, metric, model and report tests
```
The results in `results/` were produced with Python 3.13 and scikit-learn 1.9.1 (exact versions in `requirements.txt`). The error analysis needs the raw phone recordings, which are not in the repository because they contain GPS traces; without them, `run_all` keeps the committed error analysis.

## Repository structure
```
data/pothole_dataset.csv   the cleaned dataset (one row per 2.5 s window: 16 features + label), never edited
eda/                       exploratory data analysis report (PDF)
src/prepare.py             loading, feature lists, leak-free cross-validation folds
src/models.py              the ML models M1–M8 (decision trees, SVM, KNN, random forest, logistic regression, gradient boosting, small neural network)
src/baselines.py           the non-ML threshold rules B0–B4 (Z-THRESH, Z-DIFF, STDEV(Z), G-ZERO)
src/experiments/           one script per experiment: e1 main comparison, e2 synthetic rows, e4 other car and phone,
                           e5 features, e6 evaluation mistakes, e7 size and speed, e8 per-setup normalization
src/error_analysis.py      sorts the chosen model's mistakes into groups, with likely causes
src/train_final.py         applies the selection rule, trains the final model on all data, writes the model card
src/predict.py             load_model() and predict(features) for the final model
src/features.py            reference code for the 16 window features from raw phone signals (for the app)
src/report.py              builds results/final_tables.md and results/figures/ from the saved results
src/run_all.py             runs every experiment, the error analysis and the final training in order
REPORT_ML.md               the machine-learning sections of the report (data, methods, results, limits, recommendation)
models/                    final_model.joblib, feature_spec.json (inputs, units), model_card.md (use and limits)
src/cv.py                  leave-one-fold-out evaluation with nested tuning; writes results/<experiment>/
src/metrics.py             macro-F1, per-class recall with counts and 95% intervals, precision at 80% hit recall, false alarms
src/plots.py               confusion matrix, precision-recall curves, per-fold recall, grouped feature importance
src/config.py              constants (seed, classes, paths)
tests/                     safety tests for loading and splitting, and checks of the metrics and the evaluation loop
```

## Reproduce
```bash
python -m src.run_all                          # every experiment, error analysis, final model, report tables (~1 h on 2 CPU cores)
python -m src.experiments.e4_cross_setup       # or one experiment (E1 must exist first)
python -m src.predict                          # smoke test of the final model
```
Each experiment writes `results/<experiment>/table.md` (question, answer, tables) plus predictions and figures. Every number in `results/` is written by code, and a test checks that every number in `REPORT_ML.md` appears there.

## Data
`data/pothole_dataset.csv` is the cleaned dataset (2,873 windows): 78 potentially mislabeled normal windows, one redundant feature and the speed column were removed after the exploratory analysis (see the EDA report). The real data comes from two recording setups, each with a different car and phone:
- **Setup 1:** folds 1–5.
- **Setup 2:** fold 6.

**Synthetic rows:** 52 augmented copies of real pothole windows (time-stretch, amplitude change, small noise), used for training only and never for testing.

See `eda/EDA_pothole_dataset.pdf` for the full data analysis.

## Results
Full write-up: `REPORT_ML.md`. All tables: `results/final_tables.md`. Figures: `results/figures/`. Model card: `models/model_card.md`.

Pooled over the 2,821 real windows (leave-one-fold-out, nested tuning, macro-F1):

| | all real windows | Setup 1 (seen car and phone) | Setup 2 (unseen car and phone) |
|---|---|---|---|
| B3 STDEV(Z) rule | 0.484 | 0.495 | 0.423 (potholes 10/20) |
| M7 gradient boosting (final model) | 0.482 | 0.582 | 0.346 (potholes 0/20) |
| M5 random forest | 0.470 | 0.601 | 0.333 (potholes 0/20) |

- On the car and phone it was trained with, machine learning beats the simple rule with about half its false alarms.
- On an unseen car and phone every model finds almost nothing, while the rule still finds half the potholes; a label-free calibration does not fix this.
- A random train/test split would have reported macro-F1 0.857 instead of 0.493 for the same model.
- The final model is 989.7 KB and needs about 0.01 ms per window on a laptop (a new window arrives every 500 ms).

