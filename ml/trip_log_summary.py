"""
Recompute the figures quoted from the trip log (docs/evidence/trip_log_1dec.csv, shared from the app's Performance screen).

    python trip_log_summary.py [trip_log.csv]

Prints, for each trip: minutes, windows per minute (120 means one window every 0.5 s, none dropped), latency, battery and
the bound on battery per hour. A trip with the phone charging gives no battery figure. Battery levels are read in 5% steps on iOS (every logged value is a multiple of 5),
so a trip with no change is only known to have used less than one step: that is at most 300 / minutes percent per hour.
"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "docs", "evidence", "trip_log_1dec.csv")
t = pd.read_csv(path)
print(f"{len(t)} trips from {os.path.basename(path)}")
for r in t.itertuples():
    wpm = r.windows / r.minutes
    line = (f"{r.started_at[:16]}Z {r.source} {r.minutes:.2f} min: {r.windows} windows = {wpm:.1f} a minute (120 expected), {r.hz:g} Hz, "
            f"{r.detections} detections ({r.detections / r.minutes:.2f} a minute), latency mean {r.latency_mean_ms} / p95 {r.latency_p95_ms} / max {r.latency_max_ms} ms "
            f"= {100 * r.latency_p95_ms / 500:.2f}% of 500 ms at p95, battery {r.battery_start_pct}% to {r.battery_end_pct}%")
    if r.charging:
        line += " (charging: no battery figure)"
    elif r.battery_start_pct == r.battery_end_pct:
        line += f", no 5% step seen: at most about {5 * 60 / r.minutes:.0f}% per hour"
    else:
        line += f", {(r.battery_start_pct - r.battery_end_pct) * 60 / r.minutes:.1f}% per hour"
    print(line)
print(f"latency mean range {t.latency_mean_ms.min()} to {t.latency_mean_ms.max()} ms, p95 range {t.latency_p95_ms.min()} to {t.latency_p95_ms.max()} ms, max {t.latency_max_ms.max()} ms")
print(f"app_version recorded: {sorted(t.app_version.unique())} (the build number is recorded from the next version of the app on)")
