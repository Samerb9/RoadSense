# Feature spec

The contract between the phone app and the Python training code. The app computes exactly these features on the phone. `spec/features_ref.py` is the reference implementation, and `spec/test_vectors.json` holds 30 windows with their expected features. The app's unit test (`app/src/__tests__/features.test.ts`) fails if the app and the vectors disagree. Change this spec only by bumping `SPEC_VERSION` in `features_ref.py`, regenerating the vectors, and updating both sides.

## Windows

- Sample rate 50 Hz (`FS`). A window is 50 samples, 1.0 s (`N`).
- Windows start every 25 samples, 0.5 s (`STRIDE`), so consecutive windows overlap by half.
- A window needs all 50 samples. The first window is ready after 1 s of driving.

## Input per sample

From `data.csv`: `ax, ay, az` (acceleration including gravity), `gx, gy, gz` (gravity estimate), both in m/s² in phone axes, and `speed_mps` from the latest GPS fix (may be missing).

## Vertical acceleration

For each sample: `v = (a · g) / |g| − |g|`. It removes gravity and gives the acceleration along the vertical, so a phone at rest reads 0 in any orientation and the mount does not matter. If `|g| = 0` then `v = 0`. Positive means pushed along the gravity estimate direction as the phone reads it.

## Features (13, in this order)

Let `v_1..v_N` be the window's vertical acceleration, `mean` its mean, `d_i = v_i − mean`, and `m_k = mean(d^k)`.

| # | Name | Definition |
|---|---|---|
| 0 | `mean` | mean of v |
| 1 | `std` | sqrt(m2), population (divide by N) |
| 2 | `min` | min of v |
| 3 | `max` | max of v |
| 4 | `ptp` | max − min |
| 5 | `rms` | sqrt(mean(v²)) |
| 6 | `abs_max` | max of abs(v) |
| 7 | `zero_crossings` | count of i where v_i · v_(i+1) < 0 (strict) |
| 8 | `max_jerk` | max of abs(v_(i+1) − v_i), times FS (m/s³) |
| 9 | `energy` | sum(v²) / FS |
| 10 | `skew` | m3 / m2^1.5, or 0 if m2 ≤ 1e-12 |
| 11 | `kurtosis` | m4 / m2² (not excess), or 0 if m2 ≤ 1e-12 |
| 12 | `mean_speed` | mean of the available `speed_mps` values, 0 if none |

Standardisation is done by the model, not by the spec. Features are plain float64 numbers. Agreement is checked within 1e-6.

## Using the reference

```python
from spec.features_ref import window_features, FEATURE_NAMES
# samples: numpy array (50, 7) of [ax, ay, az, gx, gy, gz, speed] with NaN for a missing speed
x = window_features(samples)   # list of 13 floats
```

To train, cut each drive's `data.csv` into windows (50 samples, stride 25), label a window by the passenger taps in `labels.csv` (taps come late, so shift by the reaction time you measure), and call `window_features` on each.

## Exported model (for on-device use)

The app can evaluate a random forest dumped as plain JSON in scikit-learn's own tree arrays (`app/src/detection/detectors/forest.ts`):

```json
{
  "classes": ["normal", "pothole", "speed_bump", "manhole", "rough"],
  "mean": [0.0, "... one per feature, StandardScaler.mean_"],
  "scale": [1.0, "... one per feature, StandardScaler.scale_"],
  "trees": [
    {
      "children_left": [], "children_right": [], "feature": [], "threshold": [],
      "value": [[]]
    }
  ]
}
```

- `classes` is the column order of `value`, and must include `normal`.
- Each tree's arrays come straight from `estimator.tree_` (`children_left`, `children_right`, `feature`, `threshold`, `value`), with `value` as class counts or probabilities per node. Leaves have `children_left = -1`.
- Features are standardised first: `(x − mean) / scale`.
- The prediction is the class with the highest summed probability over trees, and its confidence is that sum divided by the number of trees.

Keep the forest small (for example 50 trees, depth 8 or less) so it evaluates quickly on the phone. The app measures latency per window on the Performance screen.

## Auto drives

Drives made by Auto mode (`meta.json` has `"auto": true`, and the folder starts with `auto-`) are not continuous. They contain only short raw clips (about 5 s before and 5 s after each detection), and `labels.csv` holds the model's own labels, so they are pseudo-labels to be confirmed in the app's Review screen, not passenger taps. **Windows must not span a jump in `t_ms` of more than 100 ms**: split on every gap before cutting windows.

## Baseline

The threshold baseline flags a window when `abs_max` passes `k` (default 3.0 m/s²). The speed-adjusted version uses `k · clamp(mean_speed / 8.33, 0.5, 2)`, and the plain `k` when no speed is available. Tune `k` on training drives only.
