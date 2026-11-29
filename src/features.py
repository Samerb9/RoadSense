"""
Reference implementation of the 16 window features, for the app (parity) and for checks.
It reproduces how the Setup-1 windows in data/pothole_dataset.csv were computed from the phone recordings.

    sig = phone_signals(t, acc_xyz, grav_xyz, gyro_xyz)          # 50 Hz vertical / horizontal / rotation
    feats = window_features(sig.vert[i:i+125], sig.horiz[i:i+125], sig.gyro[i:i+125])

Inputs (phone sensor app, e.g. Sensor Logger): time in seconds; acceleration WITHOUT gravity (m/s²), gravity vector
(m/s²) and rotation rate (rad/s), each with x, y, z. A window is 2.5 s = 125 samples at 50 Hz; a new one every 0.5 s.
"""
import numpy as np
import pandas as pd
from scipy.stats import kurtosis, skew

FS = 50                 # Hz after resampling
WINDOW = 125            # samples = 2.5 s
STEP = 25               # samples = 0.5 s


def phone_signals(t, acc, grav, gyro, t_grav=None, t_gyro=None):
    """
    Resample to a uniform 100 Hz grid (linear interpolation), project acceleration on the unit gravity vector
    (vertical, positive = up), take the rest as horizontal magnitude, the rotation-rate magnitude as gyro,
    then average pairs of samples to get 50 Hz.
    """
    t = np.asarray(t, float)
    t_grav = t if t_grav is None else np.asarray(t_grav, float)
    t_gyro = t if t_gyro is None else np.asarray(t_gyro, float)
    grid = np.arange(np.ceil(t[0] * 100) / 100, t[-1], 0.01)
    interp = lambda tt, x: np.column_stack([np.interp(grid, tt, np.asarray(x)[:, k]) for k in range(3)])
    a, g, w = interp(t, acc), interp(t_grav, grav), interp(t_gyro, gyro)
    gu = g / np.linalg.norm(g, axis=1, keepdims=True)
    vert = (a * gu).sum(1)
    horiz = np.linalg.norm(a - vert[:, None] * gu, axis=1)
    rot = np.linalg.norm(w, axis=1)
    n = len(grid) // 2 * 2
    half = lambda x: x[:n].reshape(-1, 2).mean(1)
    return pd.DataFrame({"t": half(grid), "vert": half(vert), "horiz": half(horiz), "gyro": half(rot)})


def load_recording(folder):
    """phone_signals() from a Sensor Logger export folder (Accelerometer.csv, Gravity.csv, Gyroscope.csv)."""
    acc = pd.read_csv(f"{folder}/Accelerometer.csv")
    grav = pd.read_csv(f"{folder}/Gravity.csv")
    gyr = pd.read_csv(f"{folder}/Gyroscope.csv")
    xyz = lambda d: d[["x", "y", "z"]].to_numpy()
    return phone_signals(acc.seconds_elapsed, xyz(acc), xyz(grav), xyz(gyr), grav.seconds_elapsed, gyr.seconds_elapsed)


def window_features(vert, horiz, gyro, fs=FS):
    """The 16 model features of one window (arrays of equal length, normally 125 samples at 50 Hz)."""
    v, h, g = np.asarray(vert, float), np.asarray(horiz, float), np.asarray(gyro, float)
    jerk = np.diff(v) * fs
    spec = np.abs(np.fft.rfft(v - v.mean())) ** 2
    f = np.fft.rfftfreq(len(v), 1 / fs)
    band = lambda lo, hi: spec[(f >= lo) & (f < hi)].sum() / len(v)
    order = np.argsort(-np.abs(v))
    p1 = order[0]
    far = order[np.abs(order - p1) > int(0.25 * fs)]
    first_big = np.flatnonzero(np.abs(v) > 0.5 * np.abs(v).max())[0]
    return {
        "v_std": v.std(), "v_max": v.max(), "v_min": v.min(), "v_absmax": np.abs(v).max(),
        "v_kurt": kurtosis(v), "v_skew": skew(v), "v_jerk_max": np.abs(jerk).max(),
        "v_first_sign": float(np.sign(v[first_big])),
        "v_e_0_3": band(0.3, 3), "v_e_3_10": band(3, 10), "v_e_10_25": band(10, 25.1),
        "peak_gap_s": abs(far[0] - p1) / fs if len(far) else 0.0,
        "h_std": h.std(), "h_max": h.max(), "gyro_std": g.std(), "gyro_max": g.max(),
    }


# units and definitions, written into models/feature_spec.json
FEATURE_DOC = {
    "v_std": ("m/s²", "standard deviation of vertical acceleration"),
    "v_max": ("m/s²", "largest vertical acceleration (up)"),
    "v_min": ("m/s²", "smallest vertical acceleration (down, negative)"),
    "v_absmax": ("m/s²", "largest |vertical acceleration|"),
    "v_kurt": ("-", "excess kurtosis of vertical acceleration (peakedness)"),
    "v_skew": ("-", "skewness of vertical acceleration"),
    "v_jerk_max": ("m/s³", "largest |change of vertical acceleration| between samples x 50"),
    "v_first_sign": ("-1 or +1", "sign of the first sample above half the largest |vertical acceleration|"),
    "v_e_0_3": ("(m/s²)²", "vertical energy 0.3-3 Hz: sum of |FFT|² of the mean-removed window / 125"),
    "v_e_3_10": ("(m/s²)²", "vertical energy 3-10 Hz (same definition)"),
    "v_e_10_25": ("(m/s²)²", "vertical energy 10-25 Hz (same definition)"),
    "peak_gap_s": ("s", "time between the largest |vertical| peak and the next largest more than 0.25 s away"),
    "h_std": ("m/s²", "standard deviation of horizontal acceleration magnitude"),
    "h_max": ("m/s²", "largest horizontal acceleration magnitude"),
    "gyro_std": ("rad/s", "standard deviation of rotation-rate magnitude"),
    "gyro_max": ("rad/s", "largest rotation-rate magnitude"),
}
