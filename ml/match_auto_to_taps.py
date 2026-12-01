"""
How Auto's alerts line up with the taps made on a Record drive that ran at the same time (same phone, same road).

    python match_auto_to_taps.py <record_folder> <auto_folder> [--reaction 0.8] [--window 2.5] [--swap manhole=pothole]

Only the stretch where both were running is used. A tap is moved back by --reaction seconds (taps come late). An alert
counts as right when a pothole or speed-bump tap lies within --window seconds of it; as explained when only a manhole,
rough-patch or other tap does; otherwise unexplained. Prints counts only (no positions). --swap re-labels one tap type
as another in memory (for a tap made on the wrong button); the folder is not changed.
"""
import argparse
import csv
import datetime as dt
import json


def ms(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() * 1000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("record"); ap.add_argument("auto")
    ap.add_argument("--reaction", type=float, default=0.8)
    ap.add_argument("--window", type=float, default=2.5)
    ap.add_argument("--swap", default=None, help="old=new, e.g. manhole=pothole")
    a = ap.parse_args()
    swap = dict([a.swap.split("=")]) if a.swap else {}
    meta = lambda f: json.load(open(f + "/meta.json"))
    rs, re_ = ms(meta(a.record)["started_at"]), ms(meta(a.record)["ended_at"])
    a0, a1 = ms(meta(a.auto)["started_at"]), ms(meta(a.auto)["ended_at"])
    lo, hi = max(rs, a0), min(re_, a1)
    lab = lambda f: list(csv.DictReader(open(f + "/labels.csv")))
    taps = [(float(r["t_ms"]) - a.reaction * 1000, swap.get(r["label"], r["label"])) for r in lab(a.record)]
    taps = [t for t in taps if lo <= t[0] <= hi]
    alerts = [float(r["t_ms"]) for r in lab(a.auto) if lo <= float(r["t_ms"]) <= hi]
    hit = [t for t in taps if t[1] in ("pothole", "speed_bump")]
    other = [t for t in taps if t[1] not in ("pothole", "speed_bump")]
    W = a.window * 1000
    near = lambda t, L: any(abs(t - x[0]) <= W for x in L)
    tp = [x for x in alerts if near(x, hit)]
    ex = [x for x in alerts if not near(x, hit) and near(x, other)]
    un = [x for x in alerts if not near(x, hit) and not near(x, other)]
    found = [t for t in hit if any(abs(t[0] - x) <= W for x in alerts)]
    m = (hi - lo) / 60000
    print(f"overlap {m:.1f} min; alerts {len(alerts)}; hit taps {len(hit)}, other taps {len(other)}")
    print(f"hit taps with an alert near: {len(found)} of {len(hit)} ({len(found) / max(len(hit), 1):.2f})")
    print(f"alerts near a pothole or speed-bump tap: {len(tp)} of {len(alerts)} ({len(tp) / max(len(alerts), 1):.2f})")
    print(f"alerts explained only by a manhole, rough-patch or other tap: {len(ex)}")
    print(f"alerts near no tap: {len(un)} ({len(un) / m:.2f} per minute)")


if __name__ == "__main__":
    main()
