# RoadSense: detecting potholes and speed bumps with phone motion sensors (ML part)

EECE 490, Fall 2026–27, Path A. This repository holds the machine-learning workstream: data preparation, baselines, models, evaluation and the final model. The mobile app and serving are a separate part of the project.

**Task:** classify each 2.5-second window of driving (phone accelerometer, gravity and gyroscope at 50 Hz) as `normal`, `speed_bump` or `pothole`, and test whether ML beats simple threshold rules used in earlier phone-based systems.

## Install
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pytest -q                                              # safety tests for loading and splitting
```

## Repository structure
```
data/pothole_dataset.csv   the cleaned dataset (one row per 2.5 s window: 16 features + label), never edited
eda/                       exploratory data analysis report (PDF)
src/prepare.py             loading, feature lists, leak-free cross-validation folds
src/config.py              constants (seed, classes, paths)
tests/                     safety tests for loading and splitting
```

## Reproduce
Coming with the experiments: `python -m src.run_all` will regenerate every result table and figure into `results/`.

## Data
`data/pothole_dataset.csv` is the cleaned dataset (2,873 windows): 78 potentially mislabeled normal windows, one redundant feature and the speed column were removed after the exploratory analysis (see the EDA report). The real data comes from two recording setups, each with a different car and phone:
- **Setup 1:** folds 1–5.
- **Setup 2:** fold 6.

**Synthetic rows:** 52 augmented copies of real pothole windows (time-stretch, amplitude change, small noise), used for training only and never for testing.

See `eda/EDA_pothole_dataset.pdf` for the full data analysis.
