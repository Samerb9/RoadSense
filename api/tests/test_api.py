import math

from fastapi.testclient import TestClient

from app.main import create_app
from conftest import det, post

DLAT = 1 / 111_320.0  # one metre of latitude in degrees


def potholes(client, **params):
    r = client.get("/potholes", params=params)
    assert r.status_code == 200, r.text
    return r.json()["potholes"]


def test_health_and_empty(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert potholes(client) == []
    assert client.get("/stats").json() == {"detections": 0, "drives": 0, "potholes": 0, "last_detection_at": None}


def test_repeats_from_different_drives_merge(client):
    post(client, det("a1", "d1", conf=0.8), det("b1", "d2", lat=33.9 + 5 * DLAT, conf=0.7),
         det("c1", "d3", lat=33.9 - 4 * DLAT, conf=0.6))
    ps = potholes(client)
    assert len(ps) == 1
    p = ps[0]
    assert p["confirmations"] == 3
    assert p["class"] == "pothole"
    assert math.isclose(p["confidence"], 1 - 0.2 * 0.3 * 0.4, abs_tol=1e-3)
    assert math.isclose(p["rank"], p["confidence"] * math.log(4), abs_tol=1e-3)
    assert p["feedback"] is None
    assert p["first_seen"].endswith("Z") and p["last_seen"].endswith("Z")


def test_far_apart_points_do_not_merge(client):
    post(client, det("a1", "d1"), det("b1", "d2", lat=33.9 + 60 * DLAT))
    assert potholes(client) == []


def test_singletons_are_noise(client):
    post(client, det("a1", "d1", lat=33.90), det("b1", "d2", lat=33.91), det("c1", "d3", lat=33.92))
    assert potholes(client) == []


def test_one_drive_counts_once(client):
    # two detections from the same drive next to each other are not enough
    post(client, det("a1", "d1"), det("a2", "d1", lat=33.9 + 2 * DLAT))
    assert potholes(client) == []
    # a second drive makes it a pothole, still 2 confirmations, best detection per drive used
    post(client, det("b1", "d2", conf=0.5))
    p = potholes(client)[0]
    assert p["confirmations"] == 2


def test_best_detection_per_drive_for_confidence(client):
    post(client, det("a1", "d1", conf=0.4), det("a2", "d1", conf=0.9), det("b1", "d2", conf=0.5))
    p = potholes(client)[0]
    assert math.isclose(p["confidence"], 1 - 0.1 * 0.5, abs_tol=1e-3)


def test_class_is_confidence_weighted_majority(client):
    post(client, det("a", "d1", cls="pothole", conf=0.5), det("b", "d2", cls="manhole", conf=0.9),
         det("c", "d3", cls="pothole", conf=0.3))
    assert potholes(client)[0]["class"] == "manhole"  # 0.9 beats 0.5 + 0.3


def test_idempotent_post(client):
    batch = [det("a1", "d1"), det("b1", "d2")]
    assert post(client, *batch) == {"accepted": 2, "duplicates": 0}
    assert post(client, *batch) == {"accepted": 0, "duplicates": 2}
    assert post(client, det("a1", "d1"), det("c1", "d3")) == {"accepted": 1, "duplicates": 1}
    assert client.get("/stats").json()["detections"] == 3
    # same id twice inside one batch
    assert post(client, det("z", "d9"), det("z", "d9")) == {"accepted": 1, "duplicates": 1}


def test_ranking_order(client):
    # A: 4 drives at ~0.6; B: 2 drives at 0.95; C: 3 drives at 0.9 on a different street
    for i in range(4):
        post(client, det(f"A{i}", f"dA{i}", lat=33.90, conf=0.6))
    for i in range(2):
        post(client, det(f"B{i}", f"dB{i}", lat=33.91, conf=0.95))
    for i in range(3):
        post(client, det(f"C{i}", f"dC{i}", lat=33.92, conf=0.9))
    ps = potholes(client)
    assert len(ps) == 3
    ranks = [p["rank"] for p in ps]
    assert ranks == sorted(ranks, reverse=True)
    for p in ps:
        assert math.isclose(p["rank"], p["confidence"] * math.log(1 + p["confirmations"]), abs_tol=1e-3)
    assert [p["confirmations"] for p in ps] == [4, 3, 2]


def test_ids_are_stable_when_cluster_grows_and_get_by_id(client):
    post(client, det("a1", "d1"), det("b1", "d2"))
    first = potholes(client)[0]
    post(client, det("c1", "d3", lat=33.9 + 3 * DLAT))
    again = potholes(client)
    assert len(again) == 1 and again[0]["id"] == first["id"] and again[0]["confirmations"] == 3
    one = client.get(f"/potholes/{first['id']}")
    assert one.status_code == 200 and one.json()["id"] == first["id"]
    assert client.get("/potholes/p-999").status_code == 404


def test_validation_rejects_extra_fields_and_bad_values(client):
    bad = det("a1", "d1")
    bad["samples"] = [[0.1, 0.2, 9.8]]
    r = client.post("/detections", json={"detections": [bad]})
    assert r.status_code == 422
    assert client.post("/detections", json={"detections": [det("a", "d")], "samples": []}).status_code == 422
    assert client.post("/detections", json={"detections": []}).status_code == 422
    assert client.post("/detections", json={"detections": [det(f"x{i}", "d") for i in range(501)]}).status_code == 422
    assert client.post("/detections", json={"detections": [det("a", "d", conf=1.5)]}).status_code == 422
    assert client.post("/detections", json={"detections": [det("a", "d", lat=91)]}).status_code == 422
    assert client.post("/detections", json={"detections": [det("a", "d", cls="tree")]}).status_code == 422
    assert client.get("/stats").json()["detections"] == 0


def test_feedback_stored_and_returned(client):
    post(client, det("a1", "d1"), det("b1", "d2"))
    pid = potholes(client)[0]["id"]
    assert client.post("/feedback", json={"pothole_id": pid, "kind": "false_alarm"}).json() == {"ok": True}
    assert potholes(client)[0]["feedback"] == "false_alarm"
    client.post("/feedback", json={"pothole_id": pid, "kind": "fixed"})
    assert client.get(f"/potholes/{pid}").json()["feedback"] == "fixed"
    # feedback survives re-clustering
    post(client, det("c1", "d3"))
    assert potholes(client)[0]["feedback"] == "fixed"
    client.post("/feedback", json={"pothole_id": pid, "kind": None})
    assert potholes(client)[0]["feedback"] is None
    assert client.post("/feedback", json={"pothole_id": "p-404", "kind": "fixed"}).status_code == 404
    assert client.post("/feedback", json={"pothole_id": pid, "kind": "meh"}).status_code == 422


def test_filters(client):
    post(client, det("a1", "d1", lat=33.90, cls="pothole"), det("a2", "d2", lat=33.90, cls="pothole"),
         det("a3", "d3", lat=33.90, cls="pothole"))
    post(client, det("m1", "d1", lat=33.95, lon=35.55, cls="manhole"), det("m2", "d2", lat=33.95, lon=35.55, cls="manhole"))
    assert len(potholes(client)) == 2
    assert [p["class"] for p in potholes(client, **{"class": "manhole"})] == ["manhole"]
    assert potholes(client, min_confirmations=3)[0]["class"] == "pothole"
    assert len(potholes(client, min_confirmations=3)) == 1
    assert len(potholes(client, min_confirmations=4)) == 0
    # bbox is min_lon,min_lat,max_lon,max_lat
    only_manhole = potholes(client, bbox="35.54,33.94,35.56,33.96")
    assert [p["class"] for p in only_manhole] == ["manhole"]
    assert potholes(client, bbox="0,0,1,1") == []
    assert len(potholes(client, limit=1)) == 1
    assert client.get("/potholes", params={"bbox": "nope"}).status_code == 422
    assert client.get("/potholes", params={"class": "tree"}).status_code == 422


def test_stats(client):
    post(client, det("a1", "d1", t_ms=1_731_830_400_000), det("b1", "d2", t_ms=1_731_830_500_000))
    s = client.get("/stats").json()
    assert s["detections"] == 2 and s["drives"] == 2 and s["potholes"] == 1
    assert s["last_detection_at"] == "2024-11-17T08:01:40Z"


def test_api_key(tmp_path):
    with TestClient(create_app(str(tmp_path / "k.db"), api_key="secret")) as c:
        assert c.get("/health").status_code == 200
        assert c.get("/potholes").status_code == 401
        assert c.get("/potholes", headers={"X-API-Key": "wrong"}).status_code == 401
        assert c.get("/potholes", headers={"X-API-Key": "secret"}).status_code == 200
        body = {"detections": [det("a", "d")]}
        assert c.post("/detections", json=body).status_code == 401
        assert c.post("/detections", json=body, headers={"X-API-Key": "secret"}).status_code == 200


def test_cors_header(client):
    r = client.get("/health", headers={"Origin": "http://example.com"})
    assert r.headers["access-control-allow-origin"] == "*"


def test_dashboard_served(client):
    r = client.get("/")
    assert r.status_code == 200 and "RoadSense" in r.text
