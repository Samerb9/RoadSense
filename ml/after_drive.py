"""
Turn a test drive into the numbers the report is waiting for, in one run.

    python after_drive.py --record <recording_folder> [--auto <auto_drive_folder>] [--triplog <trip_log.csv>]
                          [--reaction 0.8] [--match 2.5] [-o after_drive.md]

Inputs (all exported from the app, see docs/DRIVE_PLAN.md):
  --record   a Record drive: data.csv (with wx, wy, wz) and labels.csv with the passenger's taps.
  --auto     an Auto drive after you reviewed it in the app: labels.csv (the alerts you kept) and labels_raw.csv
             (the alerts as the app made them, saved the first time you edit in Review).
  --triplog  the trip log CSV shared from the Performance screen.

Prints a markdown report with: the model against the threshold rule on the recording (same windows, same taps), how many
of Auto's alerts you kept in Review (the app's precision), how Auto's alerts line up with the passenger's taps (precision
and recall against taps, within --match seconds), and the trip log (battery per hour, latency, Hz).
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "inference"))
from dedupe_detections import merge  # noqa: E402
from mitigation import runs  # noqa: E402
from predict import Model  # noqa: E402
from score_drive import HITS, load, windows_table  # noqa: E402


def merge_alerts(gap=1.5, times=None):
    return runs(np.ones(len(times), bool), np.asarray(times, float), np.zeros(len(times))) if len(times) else []


def window_metrics(flag, truth, w, minutes):
    tp = int((flag & truth).sum()); fp = int((flag & ~truth).sum()); fn = int((~flag & truth).sum())
    t = w.t_start.to_numpy()
    false_runs = [r for r in runs(flag, t, np.zeros(len(t))) if not truth[r].any()]
    return {"flagged": int(flag.sum()), "recall": tp / max(tp + fn, 1), "tp": tp, "hits": tp + fn,
            "precision": tp / max(tp + fp, 1), "false_alerts_per_min": len(false_runs) / max(minutes, 1e-9)}


def recording_section(folder, reaction, k=3.0):
    d, lab = load(folder)
    w, _ = windows_table(d)
    w = w[~(w.speed < 2 / 3.6)].reset_index(drop=True)
    t0 = d.t_ms.iloc[0]
    taps = ((lab[lab.label.isin(HITS)].t_ms.to_numpy(float) - t0) / 1000.0) - reaction
    truth = np.array([((taps >= r.t_start) & (taps <= r.t_end)).any() for r in w.itertuples()]) if len(taps) else np.zeros(len(w), bool)
    minutes = len(w) * 0.5 / 60
    pred = Model().predict_features(w)
    rows = [("RoadSense model (cut-off 0.5)", (pred.label != "normal").to_numpy()),
            ("RoadSense model (cut-off 0.65)", ((pred.p_pothole + pred.p_speed_bump) >= 0.65).to_numpy()),
            (f"threshold rule |vertical| > {k:g} m/s2", (w.v_absmax > k).to_numpy())]
    L = ["## Recording: model against the threshold rule, same windows", "",
         f"{len(w)} moving windows ({minutes:.1f} min), {int(truth.sum())} windows contain a passenger tap ({len(taps)} taps of pothole or speed bump, moved back {reaction:g} s).", ""]
    if not len(taps):
        L += ["No taps in labels.csv, so recall and precision cannot be computed.", ""]
        return L, taps, t0
    L += ["| detector | windows flagged | hit recall | precision | false alerts per minute |", "|---|---|---|---|---|"]
    for name, flag in rows:
        m = window_metrics(flag, truth, w, minutes)
        L.append(f"| {name} | {m['flagged']} | {m['recall']:.2f} ({m['tp']}/{m['hits']}) | {m['precision']:.2f} | {m['false_alerts_per_min']:.2f} |")
    L.append("")
    return L, taps, t0


def auto_section(folder, taps, t0, match):
    cur = pd.read_csv(os.path.join(folder, "labels.csv"))
    rawp = os.path.join(folder, "labels_raw.csv")
    L = ["## Auto drive", ""]
    if os.path.exists(rawp):
        raw = pd.read_csv(rawp)
        kept = len(cur)
        L += [f"Reviewed in the app: {len(raw)} alerts as the app made them, {kept} kept, {len(raw) - kept} rejected. **Precision as judged in Review: {kept / max(len(raw), 1):.2f} ({kept} of {len(raw)}).**", ""]
    else:
        L += [f"Not reviewed yet: {len(cur)} alerts, no labels_raw.csv (it appears the first time you edit in Review), so no precision from Review.", ""]
    if len(taps):
        a = ((cur.t_ms.to_numpy(float) - t0) / 1000.0)
        ok = np.array([np.any(np.abs(taps - x) <= match) for x in a]) if len(a) else np.array([], bool)
        found = np.array([np.any(np.abs(a - x) <= match) for x in taps]) if len(a) else np.zeros(len(taps), bool)
        L += [f"Against the passenger's taps (within {match:g} s): **{int(ok.sum())} of {len(a)} alerts have a tap near them (precision {ok.mean() if len(a) else 0:.2f}); {int(found.sum())} of {len(taps)} taps have an alert near them (recall {found.mean():.2f}).**", ""]
    return L


def triplog_section(path):
    t = pd.read_csv(path)
    L = ["## Trip log", "", "| started | source | detector | minutes | Hz | windows | detections | latency mean ms | p95 ms | battery start | end | per hour |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in t.itertuples():
        L.append(f"| {r.started_at} | {r.source} | {r.detector} | {r.minutes} | {r.hz} | {r.windows} | {r.detections} | {r.latency_mean_ms} | {r.latency_p95_ms} | {r.battery_start_pct} | {r.battery_end_pct} | {'' if pd.isna(r.battery_per_hour) else str(r.battery_per_hour) + ' %'} |")
    long = t[t.battery_per_hour.notna()]
    L += ["", f"Battery per hour (runs over 10 minutes while not charging): {', '.join(f'{x} %' for x in long.battery_per_hour) if len(long) else 'none in this log'}.", ""]
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--record")
    ap.add_argument("--auto")
    ap.add_argument("--triplog")
    ap.add_argument("--reaction", type=float, default=0.8)
    ap.add_argument("--match", type=float, default=2.5)
    ap.add_argument("-o", "--out")
    a = ap.parse_args()
    L = ["# After the drive", ""]
    taps, t0 = np.array([]), 0.0
    if a.record:
        s, taps, t0 = recording_section(a.record, a.reaction)
        L += s
    if a.auto:
        L += auto_section(a.auto, taps, t0, a.match)
    if a.triplog:
        L += triplog_section(a.triplog)
    text = "\n".join(L) + "\n"
    print(text)
    if a.out:
        open(a.out, "w").write(text)


if __name__ == "__main__":
    main()
