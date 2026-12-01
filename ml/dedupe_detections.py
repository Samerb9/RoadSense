"""
Merge detections that belong to the same jolt: consecutive detections in one drive whose gap is at most --gap seconds
(default 3.0, the 2.5 s window plus the 0.5 s step: flagged windows that far apart can contain the same jolt) become one alert, kept as the highest-confidence member.
Use it on detections saved before the app merged runs itself.

    python dedupe_detections.py detections.csv  [--gap 3.0] [-o merged.csv]
    python dedupe_detections.py labels.csv      (an Auto drive's labels.csv; no confidence column, so the first is kept)

Input columns: t_ms, and either `class` or `label`; optional drive_id, lat, lon, confidence.
Output: one row per alert, with the number of detections merged into it (`merged`).
"""
import argparse
import sys

import pandas as pd


def merge(df, gap_s=3.0):
    cls = "class" if "class" in df.columns else "label"
    if "drive_id" not in df.columns:
        df = df.assign(drive_id="drive")
    if "confidence" not in df.columns:
        df = df.assign(confidence=1.0)
    df = df.sort_values(["drive_id", "t_ms"]).reset_index(drop=True)
    new_run = (df.drive_id != df.drive_id.shift()) | ((df.t_ms - df.t_ms.shift()) / 1000.0 > gap_s)
    df["run"] = new_run.cumsum()
    best = df.loc[df.groupby("run").confidence.idxmax()].copy()
    best["merged"] = df.groupby("run").size().reindex(best.run).to_numpy()
    return best.drop(columns=["run"]).rename(columns={cls: "class"}).reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--gap", type=float, default=3.0)
    ap.add_argument("-o", "--out", default=None)
    a = ap.parse_args()
    df = pd.read_csv(a.csv)
    out = merge(df, a.gap)
    print(f"{len(df)} detections -> {len(out)} alerts (gaps up to {a.gap:g} s merged)")
    for d, g in out.groupby("drive_id"):
        print(f"  {d}: {len(df[df.drive_id == d]) if 'drive_id' in df.columns else len(df)} -> {len(g)}")
    if a.out:
        out.to_csv(a.out, index=False)
        print("wrote", a.out)


if __name__ == "__main__":
    sys.exit(main())
