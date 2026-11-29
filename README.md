# RoadSense: detecting potholes and speed bumps with phone motion sensors (ML part)

EECE 490, Fall 2026–27, Path A. This repository holds the machine-learning workstream: data preparation, baselines, models, evaluation and the final model. The mobile app and serving are a separate part of the project.

**Task:** classify each 2.5-second window of driving (phone accelerometer, gravity and gyroscope at 50 Hz) as `normal`, `speed_bump` or `pothole`, and test whether ML beats simple threshold rules used in earlier phone-based systems.

## Install
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -q                                    # safety and metric tests
```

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
src/run_all.py             runs every experiment, the error analysis and the final training in order
models/                    final_model.joblib, feature_spec.json (inputs, units), model_card.md (use and limits)
src/cv.py                  leave-one-fold-out evaluation with nested tuning; writes results/<experiment>/
src/metrics.py             macro-F1, per-class recall with counts and 95% intervals, precision at 80% hit recall, false alarms
src/plots.py               confusion matrix, precision-recall curves, per-fold recall, grouped feature importance
src/config.py              constants (seed, classes, paths)
tests/                     safety tests for loading and splitting, and checks of the metrics and the evaluation loop
```

## Reproduce
```bash
python -m src.run_all                          # every experiment, in order (~1 h on 2 CPU cores)
python -m src.experiments.e4_cross_setup       # or one experiment (E1 must exist first)
python -m src.predict                          # smoke test of the final model
```
Each experiment writes `results/<experiment>/table.md` (question, answer, tables) plus predictions and figures. Every number in `results/` is written by code.

## Data
`data/pothole_dataset.csv` is the cleaned dataset (2,873 windows): 78 potentially mislabeled normal windows, one redundant feature and the speed column were removed after the exploratory analysis (see the EDA report). The real data comes from two recording setups, each with a different car and phone:
- **Setup 1:** folds 1–5.
- **Setup 2:** fold 6.

**Synthetic rows:** 52 augmented copies of real pothole windows (time-stretch, amplitude change, small noise), used for training only and never for testing.

See `eda/EDA_pothole_dataset.pdf` for the full data analysis.
