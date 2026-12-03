"""
Reruns the real-drive match (docs/evidence/third_drive.md) from the published CSV, which holds only times in seconds
from each Record drive's start (no positions): Auto's alerts against the taps, with the match window and the tap delay
as parameters.

    python real_drive_from_csv.py [--window 2.5] [--reaction 0.8] [--as-tapped]

--as-tapped counts drive A's manhole-button taps as manholes instead of potholes (the default is the corrected reading).
"""
import argparse
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "..", "docs", "evidence", "third_drive_taps_alerts.csv")


def run(window, reaction, as_tapped, potholes_only=False):
    wanted = ("pothole",) if potholes_only else ("pothole", "speed_bump")
    tot = dict(alerts=0, right=0, hit_taps=0, found=0, explained=0, none=0, minutes=0.0)
    for drive in ("A", "B"):
        rows = [r for r in csv.DictReader(open(CSV)) if r["drive"] == drive]
        lo = float(next(r for r in rows if r["kind"] == "overlap_start")["seconds_from_record_start"])
        hi = float(next(r for r in rows if r["kind"] == "overlap_end")["seconds_from_record_start"])
        taps = []
        for r in rows:
            if r["kind"] == "tap":
                t = float(r["seconds_from_record_start"]) - reaction
                c = r["as_tapped_or_alert_class"] if as_tapped else r["corrected_label"]
                if lo <= t <= hi:
                    taps.append((t, c))
        alerts = [float(r["seconds_from_record_start"]) for r in rows if r["kind"] == "alert" and lo <= float(r["seconds_from_record_start"]) <= hi]
        hit = [t for t in taps if t[1] in wanted]
        oth = [t for t in taps if t[1] not in wanted]
        near = lambda x, L: any(abs(x - y[0]) <= window for y in L)
        right = [a for a in alerts if near(a, hit)]
        expl = [a for a in alerts if not near(a, hit) and near(a, oth)]
        tot["alerts"] += len(alerts); tot["right"] += len(right); tot["hit_taps"] += len(hit)
        tot["found"] += sum(1 for t in hit if any(abs(t[0] - a) <= window for a in alerts))
        tot["explained"] += len(expl); tot["none"] += len(alerts) - len(right) - len(expl); tot["minutes"] += (hi - lo) / 60
    return tot


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--window", type=float, default=2.5); ap.add_argument("--reaction", type=float, default=0.8)
    ap.add_argument("--as-tapped", action="store_true")
    ap.add_argument("--potholes-only", action="store_true", help="count only pothole taps as right (a recount made after the results were seen)")
    a = ap.parse_args()
    t = run(a.window, a.reaction, a.as_tapped, a.potholes_only)
    print(f"window {a.window} s, reaction {a.reaction} s, {'as tapped' if a.as_tapped else 'corrected'}: "
          f"alerts {t['alerts']}, precision {t['right']}/{t['alerts']} = {t['right'] / t['alerts']:.2f}; "
          f"hit taps found {t['found']}/{t['hit_taps']} = {t['found'] / t['hit_taps']:.2f}; "
          f"near other taps {t['explained']}, near no tap {t['none']} ({t['none'] / t['minutes']:.2f} per minute)")


if __name__ == "__main__":
    main()
