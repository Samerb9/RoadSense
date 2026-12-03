"""
The acceptance test: is the merged list more precise than single-drive detections on the same roads?

    python merged_vs_single.py --new <auto_folder> --road <record_folder>,<old_auto_folder> [--road ...]
                               [--tol 25] [--swap manhole=pothole --swap-road 1]

For each labelled road: the stretch is the part of the record drive's track that the new Auto drive also covered
(within 30 m). Truth is the pothole and speed-bump taps on that stretch. A single-pass alert, or a merged place, is
right when it lies within --tol metres of such a tap. Merging uses the API's own code (api/app/cluster.py: DBSCAN 15 m,
two distinct drives). Needs the API's Python packages. The drive folders carry positions, so they are not in this
repository; docs/evidence/fourth_drive.md gives the result on the drives of 1 and 3 December 2026.
"""
import argparse
import csv
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "api"))
from app.cluster import cluster_detections  # noqa: E402

HIT = ("pothole", "speed_bump")


def hav(a, b):
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


def near(p, points, t):
    return any(abs(p[0] - q[0]) < 6e-4 and abs(p[1] - q[1]) < 7e-4 and hav(p, q) <= t for q in points)


def track(folder):
    out = []
    for r in csv.DictReader(open(os.path.join(folder, "data.csv"))):
        if r["lat"] not in ("", "nan"):
            p = (float(r["lat"]), float(r["lon"]))
            if not out or hav(out[-1], p) >= 8:
                out.append(p)
    return out


def labels(folder):
    return [((float(r["lat"]), float(r["lon"])), r["label"]) for r in csv.DictReader(open(os.path.join(folder, "labels.csv")))
            if r["lat"] not in ("", "nan")]


def along_line(points):
    """The road as a local flat polyline in metres, with the distance run so far; no coordinates survive."""
    lat0, lon0 = points[0]
    k = 111320 * math.cos(math.radians(lat0))
    xy = [((lon - lon0) * k, (lat - lat0) * 111320) for lat, lon in points]
    run = [0.0]
    for (x0, y0), (x1, y1) in zip(xy, xy[1:]):
        run.append(run[-1] + math.hypot(x1 - x0, y1 - y0))
    return xy, run, (lat0, lon0, k)


def along(line, q):
    """(metres along the road, metres to its left or right) of point q."""
    xy, run, (lat0, lon0, k) = line
    px, py = (q[1] - lon0) * k, (q[0] - lat0) * 111320
    best = None
    for n, ((x0, y0), (x1, y1)) in enumerate(zip(xy, xy[1:])):
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        if L == 0:
            continue
        t = min(max(((px - x0) * dx + (py - y0) * dy) / (L * L), 0), 1)
        d = math.hypot(px - x0 - t * dx, py - y0 - t * dy)
        if best is None or d < best[0]:
            side = 1 if dx * (py - y0) - dy * (px - x0) >= 0 else -1
            best = (d, run[n] + t * L, side * d)
    return round(best[1], 1), round(best[2], 1)


def ratio_interval(flags, draws=4000, seed=0):
    """Rough 95% interval of merged precision over pooled single precision. Treats places and alerts as independent
    draws (they are not quite), so read it as a lower bound on the real uncertainty."""
    rng = random.Random(seed)
    m = [f[2] for f in flags if f[1] == "merged"]
    s = [f[2] for f in flags if f[1] != "merged"]
    r = sorted((sum(rng.choices(m, k=len(m))) / len(m)) / max(sum(rng.choices(s, k=len(s))) / len(s), 1e-9) for _ in range(draws))
    return r[int(0.025 * draws)], r[int(0.975 * draws)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--new", required=True)
    ap.add_argument("--road", action="append", required=True, help="record_folder,old_auto_folder")
    ap.add_argument("--also", action="append", default=[], help="N,auto_folder: a further pass for --road number N")
    ap.add_argument("--flags", default=None, help="write position-free right/wrong flags (road, pass or merged, 0/1) to this CSV")
    ap.add_argument("--export", default=None, help="write position-free inputs (metres along and across each road) for merged_from_csv.py")
    ap.add_argument("--tol", type=float, default=25)
    ap.add_argument("--swap", default=None)
    ap.add_argument("--swap-road", type=int, default=0, help="which --road (1-based) the --swap applies to; 0 = none")
    ap.add_argument("--potholes-only", action="store_true", help="truth is pothole taps only")
    a = ap.parse_args()
    wanted = ("pothole",) if a.potholes_only else HIT
    new_track = track(a.new)
    single, merged, found, chance = {}, [0, 0], [0, 0], [0.0, 0]
    flags, found_single = [], 0
    export = []
    for i, spec in enumerate(a.road, 1):
        record, old = spec.split(",")
        stretch = [p for p in track(record) if near(p, new_track, 30)]
        swap = dict([a.swap.split("=")]) if a.swap and a.swap_road == i else {}
        taps = [p for p, c in labels(record) if swap.get(c, c) in wanted and near(p, stretch, 30)]
        detections = []
        if a.export:
            line = along_line(track(record))
            export += [(i, "stretch", "") + along(line, q) for q in stretch]
            export += [(i, "tap", "") + along(line, q) for q in taps]
        passes = [("first pass", old), ("new pass", a.new)] + [("extra pass", x.split(",")[1]) for x in a.also if int(x.split(",")[0]) == i]
        alert_points = []
        for name, folder in passes:
            alerts = [(p, c) for p, c in labels(folder) if c in HIT and near(p, stretch, 30)]
            s = single.setdefault(name, [0, 0])
            s[0] += sum(near(p, taps, a.tol) for p, _ in alerts)
            s[1] += len(alerts)
            flags += [(i, name, int(near(p, taps, a.tol))) for p, _ in alerts]
            alert_points += [p for p, _ in alerts]
            if a.export:
                export += [(i, "alert", name) + along(line, q) for q, _ in alerts]
            detections += [{"id": f"{name}-{i}-{j}", "drive_id": name, "t_ms": j, "lat": p[0], "lon": p[1], "class": c, "confidence": 0.8}
                           for j, (p, c) in enumerate(alerts)]
        places = [(c["lat"], c["lon"]) for c in cluster_detections(detections)]
        merged[0] += sum(near(p, taps, a.tol) for p in places)
        merged[1] += len(places)
        flags += [(i, "merged", int(near(p, taps, a.tol))) for p in places]
        found_single += sum(near(t, alert_points, a.tol) for t in taps)
        found[0] += sum(near(t, places, a.tol) for t in taps)
        found[1] += len(taps)
        random.seed(1)
        spots = [random.choice(stretch) for _ in range(4000)]
        chance[0] += sum(near(s, taps, a.tol) for s in spots) / 4000 * len(places)
        chance[1] += len(places)
    sk, sn = sum(v[0] for v in single.values()), sum(v[1] for v in single.values())
    for name, (k, n) in single.items():
        print(f"{name}: {k}/{n} right = {k / max(n, 1):.2f}")
    mp = merged[0] / max(merged[1], 1)
    print(f"all single alerts: {sk}/{sn} = {sk / max(sn, 1):.2f}")
    print(f"merged places: {merged[0]}/{merged[1]} = {mp:.2f}; ratio to single {mp / max(sk / max(sn, 1), 1e-9):.2f}")
    if a.export:
        with open(a.export, "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["road", "kind", "pass", "along_m", "across_m"]); w.writerows(export)
    if a.flags:
        with open(a.flags, "w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["road", "kind", "right"]); w.writerows(flags)
    lo, hi = ratio_interval(flags)
    print(f"95% interval of the ratio (bootstrap, places and alerts resampled independently): {lo:.2f} to {hi:.2f}")
    print(f"hit taps near any single-pass alert: {found_single}/{found[1]}")
    print(f"hit taps near a merged place: {found[0]}/{found[1]}; chance a random spot counts as right: {chance[0] / max(chance[1], 1):.2f}")


if __name__ == "__main__":
    main()
