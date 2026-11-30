"""
Raw phone sensors -> the 16 window features the model was trained on.  Self-contained (numpy, pandas, scipy).

Exactly the steps used to build the training data (CLAUDE.md 2.2):
 1. Inputs: accelerometer WITHOUT gravity (m/s², "user acceleration"), gravity vector (m/s²), gyroscope (rad/s),
    each with timestamps in seconds. Rows with a missing value are dropped.
 2. Interpolate every axis onto a 100 Hz grid that starts at ceil(first time * 100) / 100.
 3. vertical   = acceleration projected on the gravity direction  (a · g/|g|)
    horizontal = length of the rest of the acceleration            |a − vertical · g/|g||
    gyro       = length of the rotation-rate vector                |w|
 4. Average consecutive pairs of samples -> 50 Hz.
 5. Windows of 125 samples (2.5 s), a new one every 25 samples (0.5 s).
 6. 16 features per window (below).
Do not change any constant: the model only understands features computed exactly this way.
"""
import numpy as np
import pandas as pd
from scipy.stats import kurtosis, skew

FS = 50                 # Hz after resampling
WIN = 125               # samples per window (2.5 s)
STEP = 25               # samples between windows (0.5 s)
FEATURES = ["v_std", "v_max", "v_min", "v_absmax", "v_kurt", "v_skew", "v_jerk_max", "v_first_sign",
            "v_e_0_3", "v_e_3_10", "v_e_10_25", "peak_gap_s", "h_std", "h_max", "gyro_std", "gyro_max"]
COMBINED_COLUMNS = {"t": "seconds_elapsed",
                    "acc": ["accelerometer_x", "accelerometer_y", "accelerometer_z"],
                    "grav": ["gravity_x", "gravity_y", "gravity_z"],
                    "gyro": ["gyroscope_x", "gyroscope_y", "gyroscope_z"]}


def signals(t, acc, grav, gyro):
    """t: (n,) seconds; acc, grav, gyro: (n, 3) arrays sampled at the times t (one shared clock).
    Returns a DataFrame with t, vert, horiz, gyro at 50 Hz."""
    t = np.asarray(t, float); acc, grav, gyro = (np.asarray(x, float) for x in (acc, grav, gyro))
    ok = np.isfinite(t) & np.isfinite(acc).all(1) & np.isfinite(grav).all(1) & np.isfinite(gyro).all(1)
    t, acc, grav, gyro = t[ok], acc[ok], grav[ok], gyro[ok]
    grid = np.arange(np.ceil(t[0] * 100) / 100, t[-1], 0.01)
    I = lambda X: np.c_[[np.interp(grid, t, X[:, k]) for k in range(3)]].T
    a, g, w = I(acc), I(grav), I(gyro)
    gu = g / np.linalg.norm(g, axis=1, keepdims=True)
    vert = (a * gu).sum(1)
    horiz = np.linalg.norm(a - vert[:, None] * gu, axis=1)
    rot = np.linalg.norm(w, axis=1)
    down = lambda x: x[: len(x) // 2 * 2].reshape(-1, 2).mean(1)
    return pd.DataFrame({"t": down(grid), "vert": down(vert), "horiz": down(horiz), "gyro": down(rot)})


def signals_from_separate(t_acc, acc, t_grav, grav, t_gyro, gyro):
    """Same as signals() when each sensor has its own timestamps (e.g. separate Sensor Logger files):
    gravity and gyroscope are first interpolated onto the accelerometer's timestamps."""
    t_acc = np.asarray(t_acc, float)
    on = lambda ts, X: np.c_[[np.interp(t_acc, np.asarray(ts, float), np.asarray(X, float)[:, k]) for k in range(3)]].T
    return signals(t_acc, acc, on(t_grav, grav), on(t_gyro, gyro))


def window_features(v, h, g):
    """The 16 features of one window (arrays of 125 samples at 50 Hz)."""
    v, h, g = (np.asarray(x, float) for x in (v, h, g))
    jerk = np.diff(v) * FS
    spec = np.abs(np.fft.rfft(v - v.mean())) ** 2
    f = np.fft.rfftfreq(len(v), 1 / FS)
    band = lambda lo, hi: spec[(f >= lo) & (f < hi)].sum() / len(v)
    order = np.argsort(-np.abs(v)); p1 = order[0]
    far = order[np.abs(order - p1) > int(0.25 * FS)]
    gap = abs(far[0] - p1) / FS if len(far) else 0.0
    first_big = np.flatnonzero(np.abs(v) > 0.5 * np.abs(v).max())[0]
    return {"v_std": v.std(), "v_max": v.max(), "v_min": v.min(), "v_absmax": np.abs(v).max(),
            "v_kurt": kurtosis(v), "v_skew": skew(v), "v_jerk_max": np.abs(jerk).max(),
            "v_first_sign": float(np.sign(v[first_big])), "v_e_0_3": band(0.3, 3), "v_e_3_10": band(3, 10),
            "v_e_10_25": band(10, 25.1), "peak_gap_s": gap, "h_std": h.std(), "h_max": h.max(),
            "gyro_std": g.std(), "gyro_max": g.max()}


def windows(sig):
    """All windows of a 50 Hz signal table -> DataFrame with t_start, t_end and the 16 features."""
    tt = sig.t.to_numpy(); v, h, g = sig.vert.to_numpy(), sig.horiz.to_numpy(), sig.gyro.to_numpy()
    rows = []
    for s in range(0, len(sig) - WIN, STEP):
        e = s + WIN
        rows.append({"t_start": round(tt[s], 2), "t_end": round(tt[e - 1], 2), **window_features(v[s:e], h[s:e], g[s:e])})
    return pd.DataFrame(rows, columns=["t_start", "t_end"] + FEATURES)


def features_from_combined_csv(path):
    """A recording in the combined format (seconds_elapsed, accelerometer_*, gravity_*, gyroscope_* columns)."""
    d = pd.read_csv(path, low_memory=False)
    c = COMBINED_COLUMNS
    return windows(signals(d[c["t"]], d[c["acc"]].to_numpy(), d[c["grav"]].to_numpy(), d[c["gyro"]].to_numpy()))
