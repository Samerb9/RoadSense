"""
Reruns the merged-versus-single test from position-free inputs (docs/evidence/fourth_drive_inputs.csv): for every tap
and alert, only its distance along the road and its offset across it, in metres.

    python merged_from_csv.py [--tol 25] [--merge 15]

Merging is the API's rule in that flat frame: DBSCAN with radius --merge, a place needs two different passes, its
position is the mean of one alert per pass. This approximates the run on real coordinates (merged_vs_single.py).
"""
import argparse
import csv
import math
import os

import numpy as np
from sklearn.cluster import DBSCAN

CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "evidence", "fourth_drive_inputs.csv")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tol", type=float, default=25)
    ap.add_argument("--merge", type=float, default=15)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(CSV)))
    single, merged = [0, 0], [0, 0]
    near_single = near_merged = n_taps = 0
    for road in sorted({r["road"] for r in rows}):
        pts = lambda kind: [(float(r["along_m"]), float(r["across_m"]), r["pass"]) for r in rows if r["road"] == road and r["kind"] == kind]
        taps, alerts = pts("tap"), pts("alert")
        right = lambda p: any(math.hypot(p[0] - t[0], p[1] - t[1]) <= a.tol for t in taps)
        single[0] += sum(right(p) for p in alerts)
        single[1] += len(alerts)
        lab = DBSCAN(eps=a.merge, min_samples=2).fit(np.array([p[:2] for p in alerts])).labels_
        for c in set(lab) - {-1}:
            per = {}
            for p, l in zip(alerts, lab):
                if l == c:
                    per.setdefault(p[2], p)
            if len(per) < 2:
                continue
            merged[0] += right((np.mean([p[0] for p in per.values()]), np.mean([p[1] for p in per.values()])))
            merged[1] += 1
        places = []
        for c in set(lab) - {-1}:
            per = {}
            for p, l in zip(alerts, lab):
                if l == c:
                    per.setdefault(p[2], p)
            if len(per) >= 2:
                places.append((np.mean([p[0] for p in per.values()]), np.mean([p[1] for p in per.values()])))
        near = lambda t, pts_: any(math.hypot(p[0] - t[0], p[1] - t[1]) <= a.tol for p in pts_)
        near_single += sum(near(t, alerts) for t in taps)
        near_merged += sum(near(t, places) for t in taps)
        n_taps += len(taps)
    s, m = single[0] / single[1], merged[0] / merged[1]
    print(f"single alerts {single[0]}/{single[1]} = {s:.2f}; merged places {merged[0]}/{merged[1]} = {m:.2f}; ratio {m / s:.2f}")

    print(f"taps near a single-pass alert {near_single}/{n_taps}; near a merged place {near_merged}/{n_taps}")


if __name__ == "__main__":
    main()
