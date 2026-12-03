"""Merge detections of the same defect across drives with DBSCAN (haversine)."""
from collections import defaultdict
from typing import Dict, List

import numpy as np
from sklearn.cluster import DBSCAN

from .models import CLASSES, MAX_T_MS
from .ranking import combined_confidence, rank

EARTH_RADIUS_M = 6371008.8
EPS_M = 15.0
MIN_SAMPLES = 2
MIN_DRIVES = 2


def _iso(t_ms: int) -> str:
    from datetime import datetime, timezone

    return datetime.fromtimestamp(t_ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def cluster_detections(rows: List[dict], eps_m: float = EPS_M) -> List[dict]:
    """rows: dicts with id, drive_id, t_ms, lat, lon, class, confidence.

    Returns clusters (without ids) as dicts with member_ids and the aggregates.
    A cluster needs detections from at least MIN_DRIVES distinct drives to be listed;
    DBSCAN noise and single-drive clusters are dropped.
    """
    # Rows stored before the upper bound existed must not break the list.
    rows = [r for r in rows if 0 <= r["t_ms"] <= MAX_T_MS]
    if len(rows) < MIN_SAMPLES:
        return []
    coords = np.radians(np.array([[r["lat"], r["lon"]] for r in rows], dtype=float))
    labels = DBSCAN(
        eps=eps_m / EARTH_RADIUS_M, min_samples=MIN_SAMPLES, metric="haversine", algorithm="ball_tree"
    ).fit(coords).labels_

    groups: Dict[int, List[dict]] = defaultdict(list)
    for label, row in zip(labels, rows):
        if label >= 0:
            groups[int(label)].append(row)

    clusters = []
    for members in groups.values():
        best_per_drive: Dict[str, dict] = {}
        for m in members:
            cur = best_per_drive.get(m["drive_id"])
            if cur is None or (m["confidence"], m["id"]) > (cur["confidence"], cur["id"]):
                best_per_drive[m["drive_id"]] = m
        if len(best_per_drive) < MIN_DRIVES:
            continue
        best = list(best_per_drive.values())

        weights: Dict[str, float] = defaultdict(float)
        for b in best:
            weights[b["class"]] += b["confidence"]
        # ties go to the class listed first in the contract
        cls = max(CLASSES, key=lambda c: (weights.get(c, 0.0), -CLASSES.index(c)))

        w = np.array([b["confidence"] for b in best]) + 1e-9
        lat = float(np.average([b["lat"] for b in best], weights=w))
        lon = float(np.average([b["lon"] for b in best], weights=w))
        conf = combined_confidence(b["confidence"] for b in best)
        n = len(best)
        clusters.append(
            {
                "member_ids": sorted(m["id"] for m in members),
                "lat": lat,
                "lon": lon,
                "class": cls,
                "confidence": conf,
                "confirmations": n,
                "first_seen": _iso(min(m["t_ms"] for m in members)),
                "last_seen": _iso(max(m["t_ms"] for m in members)),
                "rank": rank(conf, n),
            }
        )
    return clusters
