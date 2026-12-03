"""
A scripted fresh-case check of the whole workflow against a running RoadSense API: two drives hit the same place and
one hits another place alone; the server must list the shared place with 2 confirmations and must not list the single
one; a third drive raises the shared place to 3. Prints expected versus observed. Uses a random position and fresh ids,
so it works on a container that already holds other data.

    python scripts/check_workflow.py [--url http://localhost:8000] [--key SECRET]

Exit code 1 if any case differs from what is expected.
"""
import argparse
import json
import random
import sys
import urllib.request
import uuid


def call(url, method="GET", body=None, key=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, method=method,
                                 headers={"Content-Type": "application/json"})
    if key:
        req.add_header("X-API-Key", key)
    with urllib.request.urlopen(req, timeout=10) as r:
        raw = r.read()
        return r.status, (json.loads(raw) if r.headers.get("content-type", "").startswith("application/json") else raw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--key", default=None)
    a = ap.parse_args()
    rng = random.Random()
    lat, lon = 30 + rng.random() * 3, 30 + rng.random() * 3      # a random place, far from anything already stored
    other = (lat + 0.01, lon + 0.01)                              # about 1.5 km away
    tag = uuid.uuid4().hex[:8]
    bad = 0

    def send(drive, where, conf=0.8):
        d = {"id": f"wf-{tag}-{drive}", "drive_id": f"wf-{tag}-{drive}", "t_ms": 1731830400000, "lat": where[0], "lon": where[1],
             "class": "pothole", "confidence": conf}
        return call(a.url + "/detections", "POST", {"detections": [d]}, a.key)

    def near(items, where):
        return [p for p in items if abs(p["lat"] - where[0]) < 1e-3 and abs(p["lon"] - where[1]) < 1e-3]

    def check(name, expected, observed):
        nonlocal bad
        ok = expected == observed
        bad += 0 if ok else 1
        print(f"{'ok  ' if ok else 'FAIL'} {name}: expected {expected}, observed {observed}")

    send("a", (lat, lon)); send("lone", other)
    _, resp = call(a.url + "/potholes?limit=5000", key=a.key); items = resp["potholes"]
    check("one drive alone is not listed", 0, len(near(items, other)))
    check("one drive at the shared place is not listed yet", 0, len(near(items, (lat, lon))))
    send("b", (lat, lon))
    _, resp = call(a.url + "/potholes?limit=5000", key=a.key); items = resp["potholes"]
    hit = near(items, (lat, lon))
    check("two drives at one place give one merged pothole", 1, len(hit))
    if hit:
        check("its confirmations", 2, hit[0]["confirmations"])
        check("its merged confidence (1 - 0.2 x 0.2)", 0.96, round(hit[0]["confidence"], 2))
    if hit:
        call(a.url + "/feedback", "POST", {"pothole_id": hit[0]["id"], "kind": "false_alarm"}, a.key)
    send("c", (lat, lon))
    _, resp = call(a.url + "/potholes?limit=5000", key=a.key); items = resp["potholes"]
    hit = near(items, (lat, lon))
    check("a third drive raises the confirmations", 3, hit[0]["confirmations"] if hit else None)
    check("a place marked false alarm stays marked when another drive reports it", "false_alarm", hit[0]["feedback"] if hit else None)
    status, page = call(a.url + "/")
    check("the dashboard page loads", 200, status)
    print("ALL OK" if not bad else f"{bad} CASE(S) DIFFER")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
