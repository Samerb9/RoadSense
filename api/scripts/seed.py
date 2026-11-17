"""Seed a running RoadSense server with synthetic drives along the Beirut corridors.

Usage: python scripts/seed.py [--url http://localhost:8000] [--key KEY] [--seed 490]

Uses only the standard library. Deterministic for a given --seed.
"""
import argparse
import json
import math
import random
import urllib.request
from datetime import datetime, timezone

# Same corridors as app/src/data/mockMerged.ts: (lat0, lon0, lat1, lon1)
CORRIDORS = [
    (33.8999, 35.4781, 33.8938, 35.5018),  # Bliss St, Hamra, Clemenceau
    (33.8886, 35.4944, 33.8722, 35.5136),  # Verdun to Cola
    (33.8962, 35.5052, 33.8869, 35.5313),  # downtown to Achrafieh
    (33.8790, 35.4870, 33.8530, 35.4930),  # Corniche to Ramlet al-Baida
]
CLASS_WEIGHTS = [("pothole", 0.55), ("speed_bump", 0.25), ("manhole", 0.12), ("rough", 0.08)]
M_PER_DEG_LAT = 111_320.0


def _pick_class(r):
    x = r.random()
    for c, w in CLASS_WEIGHTS:
        x -= w
        if x <= 0:
            return c
    return "pothole"


def _jitter(r, lat, lon, sigma_m):
    dlat = r.gauss(0, sigma_m) / M_PER_DEG_LAT
    dlon = r.gauss(0, sigma_m) / (M_PER_DEG_LAT * math.cos(math.radians(lat)))
    return lat + dlat, lon + dlon


def _on_corridor(corridor, t):
    a, b, c, d = corridor
    return a + (c - a) * t, b + (d - b) * t


def generate(seed: int = 490, n_drives: int = 12, defects_per_corridor: int = 8):
    """Return a list of detection dicts (contract shape)."""
    r = random.Random(seed)
    base = datetime(2026, 11, 3, 7, 30, tzinfo=timezone.utc).timestamp() * 1000

    defects = []  # (corridor index, lat, lon, class)
    for ci, cor in enumerate(CORRIDORS):
        ts = []
        while len(ts) < defects_per_corridor:
            t = r.random()
            if all(abs(t - u) > 0.06 for u in ts):  # at least ~100 m apart
                ts.append(t)
        for t in sorted(ts):
            lat, lon = _on_corridor(cor, t)
            defects.append((ci, lat, lon, _pick_class(r)))

    out = []
    n = 0
    for k in range(n_drives):
        t0 = base + k * 86_400_000 + r.randint(0, 3_600_000)
        drive_id = "det-" + datetime.fromtimestamp(t0 / 1000, tz=timezone.utc).strftime("%Y%m%d-%H%M%S")
        if k % 2:
            drive_id += f"-{k}"
        corridors = set(r.sample(range(len(CORRIDORS)), r.choice([2, 3, 4])))
        for ci, lat, lon, cls in defects:
            if ci not in corridors or r.random() > 0.72:
                continue
            t_ms = int(t0 + r.randint(0, 1_200_000))
            detect_cls = cls if r.random() > 0.12 else _pick_class(r)  # occasional misclassification
            count = 2 if r.random() < 0.08 else 1  # a double trigger inside one drive
            for _ in range(count):
                la, lo = _jitter(r, lat, lon, 4.0)
                out.append(_det(drive_id, t_ms + r.randint(0, 800), la, lo, detect_cls, r))
                n += 1
        # false alarms: isolated points anywhere along the corridors
        for _ in range(r.randint(2, 5)):
            ci = r.choice(sorted(corridors))
            la, lo = _jitter(r, *_on_corridor(CORRIDORS[ci], r.random()), 30.0)
            out.append(_det(drive_id, int(t0 + r.randint(0, 1_200_000)), la, lo, _pick_class(r), r, low=True))
    return out


def _det(drive_id, t_ms, lat, lon, cls, r, low=False):
    conf = r.uniform(0.35, 0.65) if low else r.uniform(0.55, 0.95)
    return {
        "id": f"{drive_id}-{t_ms}-{r.randint(0, 999999):06d}",
        "drive_id": drive_id,
        "t_ms": t_ms,
        "lat": round(lat, 7),
        "lon": round(lon, 7),
        "class": cls,
        "confidence": round(conf, 2),
    }


def post(url, dets, key=None):
    req = urllib.request.Request(
        url.rstrip("/") + "/detections",
        data=json.dumps({"detections": dets}).encode(),
        headers={"Content-Type": "application/json", **({"X-API-Key": key} if key else {})},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--key", default=None)
    ap.add_argument("--seed", type=int, default=490)
    args = ap.parse_args()
    dets = generate(args.seed)
    accepted = duplicates = 0
    for i in range(0, len(dets), 500):
        res = post(args.url, dets[i : i + 500], args.key)
        accepted += res["accepted"]
        duplicates += res["duplicates"]
    print(f"sent {len(dets)} detections: accepted {accepted}, duplicates {duplicates}")


if __name__ == "__main__":
    main()
