#!/usr/bin/env python3
"""Reference implementation of the RoadSense window features (see docs/FEATURE_SPEC.md).

The phone app computes exactly these features on-device, and its unit test checks the app
against spec/test_vectors.json, which this script generates. Needs numpy only.

    python3 spec/features_ref.py            # (re)write spec/test_vectors.json
    python3 spec/features_ref.py --check    # fail if the file is out of date

Use `window_features(samples)` from your own code to get the same features for training.
"""
import json
import math
import os
import sys

import numpy as np

SPEC_VERSION = 1
FS = 50          # samples per second
N = 50           # samples per window (1.0 s)
STRIDE = 25      # samples between window starts (0.5 s)

FEATURE_NAMES = [
    "mean",
    "std",
    "min",
    "max",
    "ptp",
    "rms",
    "abs_max",
    "zero_crossings",
    "max_jerk",
    "energy",
    "skew",
    "kurtosis",
    "mean_speed",
]

HERE = os.path.dirname(os.path.abspath(__file__))
VECTORS = os.path.join(HERE, "test_vectors.json")


def vertical(samples):
    """Vertical acceleration per sample, m/s^2, gravity removed.

    samples: array (n, 7) of [ax, ay, az, gx, gy, gz, speed]. a is acceleration including gravity,
    g is the gravity estimate. v = (a . g) / |g| - |g|, so a phone at rest gives 0 whatever its
    orientation. Positive means pushed along the gravity estimate direction as the phone reads it.
    """
    s = np.asarray(samples, dtype=np.float64)
    a, g = s[:, 0:3], s[:, 3:6]
    gn = np.sqrt((g * g).sum(axis=1))
    safe = np.where(gn > 0.0, gn, 1.0)
    v = (a * g).sum(axis=1) / safe - gn
    return np.where(gn > 0.0, v, 0.0)


def window_features(samples):
    """The 13 features of one window, in FEATURE_NAMES order. samples: (N, 7), speed may be NaN."""
    s = np.asarray(samples, dtype=np.float64)
    v = vertical(s)
    n = len(v)
    mean = v.mean()
    d = v - mean
    m2 = (d ** 2).mean()
    m3 = (d ** 3).mean()
    m4 = (d ** 4).mean()
    std = math.sqrt(m2)
    skew = m3 / (m2 ** 1.5) if m2 > 1e-12 else 0.0
    kurt = m4 / (m2 ** 2) if m2 > 1e-12 else 0.0
    zc = int(((v[:-1] * v[1:]) < 0).sum())
    jerk = float(np.abs(np.diff(v)).max() * FS) if n > 1 else 0.0
    sp = s[:, 6]
    sp = sp[~np.isnan(sp)]
    mean_speed = float(sp.mean()) if len(sp) else 0.0
    return [
        float(mean),
        float(std),
        float(v.min()),
        float(v.max()),
        float(v.max() - v.min()),
        float(math.sqrt((v ** 2).mean())),
        float(np.abs(v).max()),
        float(zc),
        jerk,
        float((v ** 2).sum() / FS),
        float(skew),
        float(kurt),
        mean_speed,
    ]


def _rotation(rng):
    """A random rotation matrix, so test windows come from many phone orientations."""
    q = rng.normal(size=4)
    q /= np.linalg.norm(q)
    w, x, y, z = q
    return np.array(
        [
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
        ]
    )


def _synthetic_window(rng, kind):
    t = np.arange(N) / FS
    vert = rng.normal(0.0, 0.15, N)
    centre = rng.integers(15, 35)
    if kind == "pothole":
        amp = rng.uniform(4.0, 9.0)
        vert[centre] += amp
        vert[centre + 1] -= amp * rng.uniform(0.6, 1.0)
        vert[centre + 2] += amp * 0.4
    elif kind == "speed_bump":
        width = rng.integers(10, 18)
        bump = np.zeros(N)
        idx = np.arange(width)
        bump[centre - width // 2: centre - width // 2 + width] = rng.uniform(2.0, 4.5) * np.sin(np.pi * idx / width)
        vert += bump
    elif kind == "manhole":
        vert[centre] += rng.uniform(1.5, 3.0)
        vert[centre + 1] -= rng.uniform(1.0, 2.5)
    elif kind == "rough":
        vert += rng.normal(0.0, 1.3, N)
    g_mag = 9.80665 + rng.normal(0.0, 0.01)
    rot = _rotation(rng)
    g_dir = rot @ np.array([0.0, 0.0, 1.0])
    g = np.tile(g_dir * g_mag, (N, 1))
    a = g + vert[:, None] * g_dir[None, :] + rng.normal(0.0, 0.02, (N, 3))
    speed = np.full(N, np.nan) if rng.random() < 0.2 else np.clip(rng.normal(rng.uniform(2, 22), 0.5, N), 0, None)
    rows = np.column_stack([a, g, speed])
    return np.round(rows, 6)


def build_vectors():
    rng = np.random.default_rng(490)
    kinds = ["normal"] * 6 + ["pothole"] * 9 + ["speed_bump"] * 6 + ["manhole"] * 5 + ["rough"] * 4
    windows = []
    for kind in kinds:
        rows = _synthetic_window(rng, kind)
        feats = window_features(rows)
        windows.append(
            {
                "kind": kind,
                "samples": [[None if (isinstance(x, float) and math.isnan(x)) else float(x) for x in r] for r in rows],
                "features": [float(f) for f in feats],
            }
        )
    return {"spec_version": SPEC_VERSION, "fs": FS, "n": N, "stride": STRIDE, "feature_names": FEATURE_NAMES, "windows": windows}


def _dump(obj):
    return json.dumps(obj, indent=1) + "\n"


def main():
    text = _dump(build_vectors())
    if "--check" in sys.argv:
        with open(VECTORS) as f:
            if f.read() != text:
                print("spec/test_vectors.json is out of date, run: python3 spec/features_ref.py")
                sys.exit(1)
        print("spec/test_vectors.json is up to date")
        return
    with open(VECTORS, "w") as f:
        f.write(text)
    print("wrote", os.path.relpath(VECTORS))


if __name__ == "__main__":
    main()
