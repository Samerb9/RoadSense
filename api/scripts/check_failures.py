"""
Failure and recovery checks against a running RoadSense API. Prints expected versus observed for each case.

    python scripts/check_failures.py [--url http://localhost:8000] [--key SECRET]

Run it on a server started with a key to include the 401 cases (docker run ... -e ROADSENSE_API_KEY=SECRET). The key is read from --key or from the ROADSENSE_API_KEY environment variable.
Exit code 1 if any case differs from what is expected.
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request


def call(url, method="GET", body=None, key=None, raw=None):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(url, data=data, method=method, headers={"Content-Type": "application/json"})
    if key:
        req.add_header("X-API-Key", key)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, None


def det(i, **kw):
    d = {"id": f"fail-check-{i}", "drive_id": "fail-check", "t_ms": 1731830400000 + i, "lat": 33.9, "lon": 35.48,
         "class": "pothole", "confidence": 0.8}
    d.update(kw)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8000")
    ap.add_argument("--key", default=os.environ.get("ROADSENSE_API_KEY"))
    a = ap.parse_args()
    u, k = a.url.rstrip("/"), a.key
    post = lambda body=None, raw=None, key=k: call(u + "/detections", "POST", body, key, raw)

    cases = [
        ("normal detection is accepted", lambda: post({"detections": [det(1)]}), 200),
        ("same id sent again is a duplicate, not an error", lambda: post({"detections": [det(1)]}), 200),
        ("raw sensor samples are refused (privacy)", lambda: post({"detections": [det(2, samples=[[0, 0, 9.8]])]}), 422),
        ("latitude out of range", lambda: post({"detections": [det(3, lat=123.0)]}), 422),
        ("confidence above 1", lambda: post({"detections": [det(4, confidence=1.5)]}), 422),
        ("latitude is not a number", lambda: post({"detections": [det(8, lat=float("nan"))]}), 422),
        ("confidence is not a number", lambda: post({"detections": [det(9, confidence=float("nan"))]}), 422),
        ("timestamp far in the future", lambda: post({"detections": [det(10, t_ms=999999999999999999)]}), 422),
        ("timestamp too large to store", lambda: post({"detections": [det(11, t_ms=10**20)]}), 422),
        ("the list still loads after bad input", lambda: call(u + "/potholes", key=k), 200),
        ("unknown class", lambda: post({"detections": [det(5, **{"class": "crater"})]}), 422),
        ("empty batch", lambda: post({"detections": []}), 422),
        ("batch of 501", lambda: post({"detections": [det(100 + i) for i in range(501)]}), 422),
        ("body is not JSON", lambda: post(raw=b"not json"), 422),
        ("unknown pothole id", lambda: call(u + "/potholes/p-does-not-exist", key=k), 404),
        ("health needs no key", lambda: call(u + "/health"), 200),
    ]
    if k:
        cases += [
            ("missing key is refused", lambda: post({"detections": [det(6)]}, key=None), 401),
            ("wrong key is refused", lambda: post({"detections": [det(7)]}, key="wrong"), 401),
        ]
    bad = 0
    for name, run, want in cases:
        got, body = run()
        ok = got == want
        bad += not ok
        extra = f"  {body}" if name.startswith("same id") and body else ""
        print(f"{'ok  ' if ok else 'FAIL'} expected {want} observed {got}  {name}{extra}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
