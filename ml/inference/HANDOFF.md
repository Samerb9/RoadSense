# Handoff to the app / API (from the ML side)

Everything needed to run the final model on new phone data. The model is a **multinomial logistic regression**:
16 numbers per 2.5 s window in, three probabilities out (normal, pothole, speed_bump).

## Files
| file | what it is |
|---|---|
| `features.py` | raw sensors → 16 features, exactly as in training (checked: all 4,857 training windows reproduced, largest difference 6e-14) |
| `predict.py` | `Model()` class: features, single window or whole recording → label + probabilities |
| `rs_transforms.py` | two small preprocessing classes the saved model needs to load; keep next to `predict.py` |
| `../models/final_model.joblib` | the trained pipeline (log1p → standard scaling → logistic regression), 2.5 KB |
| `../models/feature_spec.json` | feature order, transforms, classes, threshold, library versions |
| `../models/model_export.json` | the same model as plain numbers (means, scales, 48 weights, 3 biases), for the phone, no Python |
| `export_model.py` | writes `model_export.json` and shows the 4 steps to compute the probabilities by hand |
| `examples/recording_example.csv` | a 1.6-minute real recording (combined format) |
| `examples/recording_example_expected.csv` | expected features and predictions for its 186 windows |
| `examples/windows_50hz.json` | 20 single windows (125 samples of vert/horiz/gyro each) with expected features, probabilities and label |
| `test_parity.py` | checks all of the above; must print `ALL PARITY TESTS PASSED` |

## Input the model expects
- **Accelerometer without gravity** (user acceleration, m/s²), **gravity vector** (m/s²) and **gyroscope** (rad/s), x/y/z,
  with timestamps in seconds. In Sensor Logger these are *Accelerometer*, *Gravity* and *Gyroscope*
  (not *TotalAcceleration*). Phone mounted in the car. Sample at 50 Hz or more (training data: about 100 Hz).
- Windows: 2.5 s, a new one every 0.5 s. `features.signals()` and `features.windows()` do the resampling and cutting.
  If the sensors have separate timestamps, use `features.signals_from_separate()`.
- **Only while the car moves:** training excluded windows below 2 km/h. If GPS speed is available, skip slower windows.

## Use from Python (e.g. inside the FastAPI service)
```python
from predict import Model
model = Model()                                   # loads ../models/final_model.joblib
model.predict_window(vert, horiz, gyro)           # one window of 125 samples at 50 Hz -> dict
model.predict_recording("drive.csv")              # whole combined-format recording -> DataFrame per window
model.predict_features(df)                        # DataFrame with the 16 feature columns -> DataFrame
```
Output columns: `label`, `p_normal`, `p_pothole`, `p_speed_bump`, `hit_score` (= p_pothole + p_speed_bump),
`flag_80pct_recall` (hit_score ≥ the threshold that caught 80 % of hits in validation: a looser "inspection list" mode).

Install with the **same scikit-learn version** as training (`scikit-learn==1.9.1`, plus numpy, pandas, scipy, joblib):
pickled models can fail to load in other versions. `model_export.json` has no such dependency.

## On the phone (no Python)
1. Compute the 16 features per window as in `features.py` (vertical = acceleration · gravity/|gravity|, etc.).
2. Apply `model_export.json`: log1p on the listed features → (x − mean) / scale → 3 weighted sums + bias → softmax.
3. Check against `examples/windows_50hz.json`: features within 1e-6, probabilities within 1e-6, same label.

## What to tell users (from the evaluation, `results/SUMMARY.md`)
Finds about half of pothole windows (136/254) and often confuses potholes with speed bumps. About 4 false alerts
per minute of driving. Fine for a ranked inspection list checked by people; not reliable enough for driver warnings.
Not tested on other cars and phones.
