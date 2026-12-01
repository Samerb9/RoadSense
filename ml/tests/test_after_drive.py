"""after_drive.py runs end to end on a made-up drive built from the sample recording."""
import os
import shutil
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import after_drive  # noqa: E402


def test_after_drive_report(tmp_path):
    rec = tmp_path / "rec"; shutil.copytree(os.path.join(ROOT, "examples", "sample_drive"), rec)
    d = pd.read_csv(rec / "data.csv")
    taps = d.t_ms.iloc[[500, 1500, 2500, 3500]].to_numpy() + 800
    pd.DataFrame({"t_ms": taps, "label": "pothole", "lat": "", "lon": ""}).to_csv(rec / "labels.csv", index=False)
    auto = tmp_path / "auto"; auto.mkdir()
    pd.DataFrame({"t_ms": d.t_ms.iloc[[500, 1500, 2000]], "label": "pothole", "lat": "", "lon": ""}).to_csv(auto / "labels_raw.csv", index=False)
    pd.DataFrame({"t_ms": d.t_ms.iloc[[500, 1500]], "label": "pothole", "lat": "", "lon": ""}).to_csv(auto / "labels.csv", index=False)
    log = tmp_path / "trip.csv"
    log.write_text("started_at,ended_at,source,detector,minutes,hz,windows,detections,skipped_no_gps,latency_mean_ms,latency_p95_ms,latency_max_ms,battery_start_pct,battery_end_pct,battery_per_hour,charging,app_version\n"
                   "a,b,auto,roadsense,40,50,4800,12,0,0.5,0.6,1,80,74,9,False,1.0.0\n")
    s, tp, t0 = after_drive.recording_section(str(rec), 0.8)
    text = "\n".join(s + after_drive.auto_section(str(auto), tp, t0, 2.5) + after_drive.triplog_section(str(log)))
    assert "RoadSense model" in text and "threshold rule" in text
    assert "Precision as judged in Review: 0.67 (2 of 3)" in text
    assert "Battery per hour (runs over 10 minutes while not charging): 9 %" in text
