"""Hostile values must be refused, and rows already stored must not break the list."""
import json

from fastapi.testclient import TestClient

from app.cluster import cluster_detections
from app.main import create_app

BASE = {"id": "a", "drive_id": "d", "t_ms": 1731830400000, "lat": 33.9, "lon": 35.5, "class": "pothole", "confidence": 0.8}


def test_nan_and_huge_values_are_refused(tmp_path):
    with TestClient(create_app(str(tmp_path / "x.db"), "")) as c:
        for bad in ({"lat": float("nan")}, {"confidence": float("nan")}, {"lon": float("inf")},
                    {"t_ms": 999999999999999999}, {"t_ms": 10**20}):
            body = json.dumps({"detections": [{**BASE, **bad}]})
            r = c.post("/detections", content=body, headers={"Content-Type": "application/json"})
            assert r.status_code == 422, (bad, r.status_code)
        assert c.get("/potholes").status_code == 200
        assert c.get("/stats").status_code == 200


def test_bad_stored_rows_are_ignored():
    rows = [{**BASE, "id": str(i), "drive_id": str(i), "t_ms": 999999999999999999} for i in range(2)]
    assert cluster_detections(rows) == []
