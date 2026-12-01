"""
Agreement between separate Auto trips over the same road: for each alert, is there an alert from another trip within
15 m, compared with the same count after moving every alert to a random point on its own trip's route.

    python repeat_pass_agreement.py <auto_drive_folder> <auto_drive_folder> ...

Each folder holds the app's labels.csv (the alerts, with lat and lon) and either route.json or data.csv (for the route).
The folders carry positions, so they are not in this repository: docs/evidence/third_drive.md gives the counts from the
five Auto trips of 1 December 2026 (194 alerts, 72 on a road another trip also drove, 14 confirmed, chance 0.18).
"""
import csv
import json
import math
import os
import random
import sys


def hav(a, b):
    R = 6371000
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dl, dp = math.radians(b[1] - a[1]), p2 - p1
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


def load(folder):
    alerts = [(float(r["lat"]), float(r["lon"])) for r in csv.DictReader(open(os.path.join(folder, "labels.csv")))
              if r["lat"] not in ("", "nan") and r["label"] in ("pothole", "speed_bump")]
    rj = os.path.join(folder, "route.json")
    if os.path.exists(rj):
        route = [tuple(p) for p in json.load(open(rj))]
    else:
        route = [(float(r["lat"]), float(r["lon"])) for i, r in enumerate(csv.DictReader(open(os.path.join(folder, "data.csv"))))
                 if i % 25 == 0 and r["lat"] not in ("", "nan")]
    return alerts, route


def share(D, shuffle=False, rng=None):
    on_road = confirmed = 0
    for k, (alerts, route) in D.items():
        for a in alerts:
            p = rng.choice(route) if shuffle else a
            others = [o for o in D if o != k and any(hav(p, q) <= 30 for q in D[o][1])]
            if others:
                on_road += 1
                confirmed += any(any(hav(p, b) <= 15 for b in D[o][0]) for o in others)
    return on_road, confirmed


def main():
    D = {f: load(f) for f in sys.argv[1:]}
    n = sum(len(v[0]) for v in D.values())
    on_road, conf = share(D)
    rng = random.Random(1)
    sims = [(lambda r: r[1] / max(r[0], 1))(share(D, True, rng)) for _ in range(20)]
    print(f"alerts {n}; on a road another trip also drove {on_road}; confirmed by an alert within 15 m {conf} ({conf / max(on_road, 1):.2f}); "
          f"chance (alerts moved along their own route, mean of 20) {sum(sims) / len(sims):.2f}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main()
