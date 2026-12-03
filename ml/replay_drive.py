"""
Replay a recorded drive through the whole chain: sensor rows -> 2.5 s windows -> model -> detections -> API -> merged potholes.
This is what the phone does live, run offline on a saved drive so it can be checked without a phone.

    python replay_drive.py examples/sample_drive --url http://localhost:8000 [--drive-id a] [--again b]

--again sends the same detections a second time under another drive id, so the API sees two drives at the same
place and lists one merged pothole (one drive alone is never listed). With the sample drive the second drive is a copy,
so this checks the pipeline, it is not evidence about the road. The positions in the sample drive are synthetic.
"""
import argparse
import json
import os
import sys
import urllib.request

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "inference"))
from predict import Model  # noqa: E402
from score_drive import load, windows_table  # noqa: E402

HIT_CUTOFF = 0.70   # the app's default (Medium) cut-off on P(pothole) + P(speed bump), detector.ts
RUN_GAP_S = 3.0   # as in the app (detection/runs.ts): flagged windows less than the window length plus one step (2.5 s + 0.5 s) apart are one run, reported once


def detections(folder, drive_id):
    d, _ = load(folder)
    w, t = windows_table(d)
    pred = Model().predict_features(w)
    t0_ms = float(d.t_ms.iloc[0])
    lat = d.lat.to_numpy(float); lon = d.lon.to_numpy(float)
    out, last_flag = [], -1e9
    for i in np.flatnonzero((pred.p_pothole + pred.p_speed_bump >= HIT_CUTOFF).to_numpy()):
        centre = (w.t_start.iloc[i] + w.t_end.iloc[i]) / 2
        starts_run = centre - last_flag >= RUN_GAP_S
        last_flag = centre
        if not starts_run:
            continue
        j = int(np.searchsorted(t, centre))
        j = min(j, len(t) - 1)
        if not (np.isfinite(lat[j]) and np.isfinite(lon[j])):
            continue
        cls = "pothole" if pred.p_pothole.iloc[i] >= pred.p_speed_bump.iloc[i] else "speed_bump"
        out.append({"id": f"{drive_id}-{int(round(t0_ms + centre * 1000))}", "drive_id": drive_id,
                    "t_ms": int(round(t0_ms + centre * 1000)), "lat": float(lat[j]), "lon": float(lon[j]),
                    "class": cls, "confidence": round(float(pred[f"p_{cls}"].iloc[i]), 3)})
    return out


def call(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"}, method="POST" if body is not None else "GET")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--drive-id", default="replay-a")
    ap.add_argument("--again", default=None, help="also send a copy under this second drive id")
    a = ap.parse_args()
    ids = [a.drive_id] + ([a.again] if a.again else [])
    for did in ids:
        dets = detections(a.folder, did)
        print(f"drive {did}: {len(dets)} detections ({sum(x['class'] == 'pothole' for x in dets)} pothole, {sum(x['class'] == 'speed_bump' for x in dets)} speed bump)")
        if dets:
            print("  API:", call(a.url.rstrip("/") + "/detections", {"detections": dets}))
    pots = call(a.url.rstrip("/") + "/potholes")["potholes"]
    print(f"merged list: {len(pots)} places")
    for p in pots[:5]:
        print(f"  {p['id']} {p['class']} confidence {p['confidence']} confirmations {p['confirmations']} rank {p['rank']}")


if __name__ == "__main__":
    main()
