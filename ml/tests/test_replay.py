"""The replay of the sample drive must keep producing the same detections (a regression check, not ground truth)."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from replay_drive import detections  # noqa: E402


def test_sample_drive_detections_match_the_golden_file():
    folder = os.path.join(ROOT, "examples", "sample_drive")
    want = json.load(open(os.path.join(folder, "expected_detections.json")))
    got = detections(folder, "golden")
    assert len(got) == want["n"]
    for g, w in zip(got, want["detections"]):
        assert g["t_ms"] == w["t_ms"] and g["class"] == w["class"] and abs(g["confidence"] - w["confidence"]) < 1e-3
