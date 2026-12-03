"""
Score a drive recorded by the RoadSense app against its passenger labels: the model versus the threshold rule,
on the same 2.5 s windows.

    python score_drive.py <drive_folder> [--reaction 0.8] [--k 3.0]

<drive_folder> holds the app's data.csv (needs the rotation-rate columns wx, wy, wz) and labels.csv.
A window counts as a real hit when a passenger tap (moved back by --reaction seconds, because taps come late)
falls inside it. Only windows while the car moves (GPS speed >= 2 km/h, or unknown) are scored.

Prints, for the model and the threshold rule: windows flagged, hit recall, precision, and false alerts per minute
of driving (neighbouring flagged windows merged into one alert).
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "inference"))
from features import STEP, WIN, FS, signals, window_features, FEATURES  # noqa: E402
from predict import Model  # noqa: E402

HITS = ("pothole", "speed_bump")


def load(folder):
    d = pd.read_csv(os.path.join(folder, "data.csv"))
    need = ["wx", "wy", "wz"]
    if not all(c in d.columns for c in need):
        sys.exit("data.csv has no wx, wy, wz columns: this drive was recorded before rotation rate was added, "
                 "so the model cannot score it. Record a new drive with the current build.")
    lp = os.path.join(folder, "labels.csv")
    lab = pd.read_csv(lp) if os.path.exists(lp) else pd.DataFrame({"t_ms": [], "label": []})
    return d, lab


def windows_table(d):
    t = (d.t_ms.to_numpy(float) - d.t_ms.iloc[0]) / 1000.0
    acc = d[["ax", "ay", "az"]].to_numpy(float)
    grav = d[["gx", "gy", "gz"]].to_numpy(float)
    gyro = d[["wx", "wy", "wz"]].to_numpy(float)
    # The app stores acceleration including gravity; the model wants user acceleration (without gravity).
    sig = signals(t, acc - grav, grav, gyro)
    speed = d.speed_mps.to_numpy(float)
    rows = []
    tt = sig.t.to_numpy(); v, h, g = sig.vert.to_numpy(), sig.horiz.to_numpy(), sig.gyro.to_numpy()
    for s in range(0, len(sig) - WIN, STEP):
        e = s + WIN
        i0, i1 = np.searchsorted(t, tt[s]), np.searchsorted(t, tt[e - 1])
        sp = speed[i0:i1 + 1]
        sp = sp[np.isfinite(sp)]
        rows.append({"t_start": tt[s], "t_end": tt[e - 1], "speed": sp.mean() if len(sp) else np.nan,
                     **window_features(v[s:e], h[s:e], g[s:e])})
    return pd.DataFrame(rows), t


def merge_alerts(times, gap=1.5):
    n, last = 0, -1e9
    for x in sorted(times):
        if x - last > gap:
            n += 1
        last = x
    return n


def report(name, flagged, truth, w, minutes):
    tp = int((flagged & truth).sum())
    fp = int((flagged & ~truth).sum())
    fn = int((~flagged & truth).sum())
    rec = tp / max(tp + fn, 1)
    prec = tp / max(tp + fp, 1)
    alerts = merge_alerts(w.t_start[flagged & ~truth].to_numpy())
    print(f"{name:<22} flagged {int(flagged.sum()):4d}   hit recall {rec:5.2f} ({tp}/{tp + fn})   precision {prec:5.2f}   "
          f"false alerts/min {alerts / max(minutes, 1e-9):5.2f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--reaction", type=float, default=0.8, help="seconds a tap comes after the event")
    ap.add_argument("--k", type=float, default=3.0, help="threshold rule: flag when |vertical| peak exceeds this (m/s2)")
    ap.add_argument("--swap", default=None, help="re-label one tap type as another in memory, e.g. manhole=pothole (a tap pressed on the wrong button)")
    a = ap.parse_args()

    d, lab = load(a.folder)
    if a.swap:
        old, new = a.swap.split("=")
        lab["label"] = lab["label"].replace(old, new)
    w, t = windows_table(d)
    moving = ~(w.speed < 2 / 3.6)  # unknown speed counts as moving
    w = w[moving].reset_index(drop=True)
    t0 = d.t_ms.iloc[0]
    taps = ((lab[lab.label.isin(HITS)].t_ms.to_numpy(float) - t0) / 1000.0) - a.reaction
    truth = np.array([((taps >= r.t_start) & (taps <= r.t_end)).any() for r in w.itertuples()])
    minutes = len(w) * 0.5 / 60.0

    print(f"{len(w)} moving windows ({minutes:.1f} min), {int(truth.sum())} contain a labelled hit ({len(taps)} taps)")
    if len(taps) == 0:
        print("no labelled hits (no labels.csv or no taps): only the number of flagged windows is meaningful below")
    pred = Model().predict_features(w)
    report("RoadSense model (most likely class, not the app's 0.70 cut-off)", (pred.label != "normal").to_numpy(), truth, w, minutes)
    report("model, 80% recall mode", pred.flag_80pct_recall.to_numpy(), truth, w, minutes)
    report(f"threshold {a.k:g} m/s2", (w.v_absmax > a.k).to_numpy(), truth, w, minutes)


if __name__ == "__main__":
    main()
