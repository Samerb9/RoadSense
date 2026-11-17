import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import create_app  # noqa: E402


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(str(tmp_path / "t.db"), api_key="")) as c:
        yield c


def det(i, drive, lat=33.9, lon=35.5, cls="pothole", conf=0.8, t_ms=1_731_830_400_000):
    return {"id": i, "drive_id": drive, "t_ms": t_ms, "lat": lat, "lon": lon, "class": cls, "confidence": conf}


def post(client, *dets):
    r = client.post("/detections", json={"detections": list(dets)})
    assert r.status_code == 200, r.text
    return r.json()
