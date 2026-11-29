"""
Phase 5: error analysis of the chosen model (M7, gradient boosting) on its E1 out-of-fold predictions.

    python -m src.error_analysis

Writes results/error_analysis/:
  errors.csv          every wrong window: bucket, setup, time, probabilities, key features and context
  summary.md          one table of buckets (count, where, typical features vs correct windows, example, cause, fix)
  buckets.png         error counts per bucket and setup
  traces_*.png        raw vertical acceleration around Setup-1 errors (only if data/raw/ holds the recordings)

The raw recordings are optional and not in git: data/raw/rec_A and data/raw/rec_B with the phone app's
Accelerometer.csv, Gravity.csv, Location.csv and an events.csv (event_id, class, size, t_event) of the labeled hits.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.config import COLORS, RAW, RESULTS
from src.metrics import markdown_table
from src.prepare import load

OUT = RESULTS / "error_analysis"
OOF = RESULTS / "e1_main" / "m7_hgb" / "oof_predictions.csv"
MODEL = "M7 gradient boosting"
KEY_FEATURES = ["v_std", "v_absmax", "v_jerk_max", "v_e_10_25", "h_max", "gyro_max", "v_first_sign"]
BUCKETS = ["missed pothole", "missed bump", "pothole called bump", "bump called pothole", "false alarm"]

# Written after looking at the numbers and the raw traces (see summary.md); counts and examples come from the data.
CAUSES = {
    ("missed pothole", 2): ("new car and phone: when fold 6 is tested the model has only seen Setup 1. Setup-2 hits "
                            "carry far more high-frequency vibration (v_e_10_25, v_jerk_max several times higher), so "
                            "they look like no Setup-1 hit",
                            "labeled data from this car and phone (E4; the label-free calibration of E8 does not fix it)"),
    ("missed pothole", 1): ("the weakest jolts of the 6 Setup-1 potholes (one barely visible, one inside rough road "
                            "at 14 km/h); the third is a clear jolt scored just below the cut-off",
                            "more real potholes: Setup 1 has only 6"),
    ("missed bump", 2): ("new car and phone (same as missed potholes, Setup 2)", "labeled data from this car and phone"),
    ("missed bump", 1): ("small bumps and slow crossings: every 'small' bump window was missed and the missed ones were "
                         "crossed slower; the jolt is visible but at walking pace it looks like a road undulation, and "
                         "two are buried in rough road",
                         "more examples of small bumps at several speeds; or a lower alert threshold (more false alarms)"),
    ("pothole called bump", 1): ("", ""), ("pothole called bump", 2): ("", ""),
    ("bump called pothole", 2): ("new car and phone", "labeled data from this car and phone"),
    ("bump called pothole", 1): ("", ""),
    ("false alarm", 1): ("unlabeled road features: the false alarms sit at a few places (phone GPS), three places "
                         "alarm on every pass over them, and their jolts are as strong as labeled hits. "
                         "Likely real jolts (drain covers, joints, patches) that were never labeled, i.e. label noise "
                         "as much as model error",
                         "check these spots on the route and label them (or add an 'other jolt' class); the data file "
                         "itself is not edited"),
    ("false alarm", 2): ("", ""),
}


# ---------------------------------------------------------------- raw signal (optional)
def load_signal(recording):
    """Vertical acceleration (m/s^2) and speed (km/h) at 50 Hz, computed as in the dataset build."""
    d = RAW / recording
    acc, grav = pd.read_csv(d / "Accelerometer.csv"), pd.read_csv(d / "Gravity.csv")
    t = acc.seconds_elapsed.to_numpy()
    grid = np.arange(np.ceil(t[0] * 100) / 100, t[-1], 0.01)
    a = np.column_stack([np.interp(grid, t, acc[c]) for c in "xyz"])
    g = np.column_stack([np.interp(grid, grav.seconds_elapsed, grav[c]) for c in "xyz"])
    vert = (a * (g / np.linalg.norm(g, axis=1, keepdims=True))).sum(1)
    n = len(grid) // 2 * 2
    sig = pd.DataFrame({"t": grid[:n].reshape(-1, 2).mean(1), "vert": vert[:n].reshape(-1, 2).mean(1)})
    loc = pd.read_csv(d / "Location.csv")
    loc = loc[loc.seconds_elapsed > 0]
    speed = loc.speed.where(loc.speed >= 0).interpolate().bfill().ffill()
    sig["kmh"] = np.interp(sig.t, loc.seconds_elapsed, speed) * 3.6
    return sig


def raw_available():
    return all((RAW / r / f).exists() for r in ("rec_A", "rec_B") for f in ("Accelerometer.csv", "Gravity.csv",
                                                                            "Location.csv", "events.csv"))


def add_context(errors, signals, events):
    """For Setup-1 rows: nearest labeled event, its size, crossing speed and peak jolt."""
    rows = []
    for _, r in errors.iterrows():
        c = {"nearest_event_s": np.nan, "event_class": "", "event_size": "", "event_kmh": np.nan, "event_peak": np.nan}
        if r.recording in signals:
            ev, sig = events[r.recording], signals[r.recording]
            dt = ev.t_event - (r.t_start + 1.25)                     # from the window centre
            i = dt.abs().idxmin()
            e = ev.loc[i]
            near = sig[(sig.t >= e.t_event - 0.3) & (sig.t <= e.t_event + 0.3)]
            c = {"nearest_event_s": round(float(dt.loc[i]), 2), "event_class": e["class"],
                 "event_size": e["size"] if isinstance(e["size"], str) else "",
                 "event_kmh": round(float(np.interp(e.t_event, sig.t, sig.kmh)), 1),
                 "event_peak": round(float(near.vert.abs().max()), 2)}
        rows.append(c)
    return pd.concat([errors.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def false_alarm_spots(fa, radius_m=25, new_pass_s=20):
    """
    Group Setup-1 false alarms by place (phone GPS at the window centre, single linkage within `radius_m`).
    Only the grouping is returned; coordinates are never written to results (privacy).
    """
    if fa.empty:
        return pd.DataFrame(columns=["spot", "windows", "passes"])
    pos = []
    for _, r in fa.iterrows():
        loc = pd.read_csv(RAW / r.recording / "Location.csv")
        loc = loc[loc.seconds_elapsed > 0]
        t = r.t_start + 1.25
        pos.append((r.recording, np.radians(np.interp(t, loc.seconds_elapsed, loc.latitude)),
                    np.radians(np.interp(t, loc.seconds_elapsed, loc.longitude))))
    dist = lambda a, b: 6371000 * np.hypot((b[2] - a[2]) * np.cos((a[1] + b[1]) / 2), b[1] - a[1])
    spot, c = -np.ones(len(pos), int), 0
    for i in range(len(pos)):
        if spot[i] >= 0:
            continue
        stack, spot[i] = [i], c
        while stack:
            j = stack.pop()
            for k in range(len(pos)):
                if spot[k] < 0 and pos[k][0] == pos[j][0] and dist(pos[j], pos[k]) < radius_m:
                    spot[k] = c
                    stack.append(k)
        c += 1
    g = fa.assign(spot=spot).groupby("spot")
    out = g.agg(recording=("recording", "first"), windows=("row_id", "size"),
                passes=("t_start", lambda t: int((np.diff(np.sort(t)) > new_pass_s).sum()) + 1),
                median_p_hit=("p_hit", "median"), median_v_absmax=("v_absmax", "median"))
    # how many times the car drove past each place in total (alarm or not), from the whole GPS track
    visits = []
    for sp in out.index:
        idx = np.flatnonzero(spot == sp)
        rec = pos[idx[0]][0]
        lat0, lon0 = np.mean([pos[i][1] for i in idx]), np.mean([pos[i][2] for i in idx])
        loc = pd.read_csv(RAW / rec / "Location.csv")
        loc = loc[loc.seconds_elapsed > 0]
        la, lo = np.radians(loc.latitude.to_numpy()), np.radians(loc.longitude.to_numpy())
        d = 6371000 * np.hypot((lo - lon0) * np.cos((la + lat0) / 2), la - lat0)
        t = loc.seconds_elapsed.to_numpy()[d < radius_m]
        visits.append(int((np.diff(t) > new_pass_s).sum()) + 1 if len(t) else 0)
    out["visits"] = visits
    return out.sort_values(["passes", "windows"], ascending=False).reset_index(drop=True)


def plot_traces(rows, signals, events, title, path, ncols=3):
    """Vertical acceleration around each window (shaded); labeled hits marked by class colour."""
    n = len(rows)
    if n == 0:
        return
    nrows = int(np.ceil(n / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(4.2 * ncols, 2.3 * nrows), squeeze=False, sharey=True)
    for ax, (_, r) in zip(axes.flat, rows.iterrows()):
        sig, ev = signals[r.recording], events[r.recording]
        a, b = r.t_start - 4, r.t_start + 6.5
        s = sig[(sig.t >= a) & (sig.t <= b)]
        ax.plot(s.t - r.t_start, s.vert, color="#55544f", lw=0.8)
        ax.axvspan(0, 2.5, color="#eda100", alpha=0.18, lw=0)
        for _, e in ev[(ev.t_event >= a) & (ev.t_event <= b)].iterrows():
            ax.axvline(e.t_event - r.t_start, color=COLORS[e["class"]], lw=1.6)
        kmh = float(np.interp(r.t_start + 1.25, sig.t, sig.kmh))
        ax.set_title(f"row {r.row_id}: {r.label} -> {r.pred}  (p_hit {r.p_hit:.2f}, {kmh:.0f} km/h)", fontsize=8,
                     loc="left")
        ax.tick_params(labelsize=7)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    for ax in list(axes.flat)[n:]:
        ax.axis("off")
    for ax in axes[-1]:
        ax.set_xlabel("seconds from window start", fontsize=8)
    for ax in axes[:, 0]:
        ax.set_ylabel("vertical acc. (m/s²)", fontsize=8)
    handles = [matplotlib.patches.Patch(color="#eda100", alpha=0.3, label="the 2.5 s window"),
               matplotlib.lines.Line2D([], [], color=COLORS["speed_bump"], label="labeled speed bump"),
               matplotlib.lines.Line2D([], [], color=COLORS["pothole"], label="labeled pothole")]
    fig.legend(handles=handles, loc="upper right", ncol=3, fontsize=8, frameon=False)
    fig.suptitle(title, x=0.01, ha="left", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- analysis
def bucket_of(o):
    return np.select([(o.label == "pothole") & (o.pred == "normal"), (o.label == "speed_bump") & (o.pred == "normal"),
                      (o.label == "pothole") & (o.pred == "speed_bump"), (o.label == "speed_bump") & (o.pred == "pothole"),
                      (o.label == "normal") & (o.pred != "normal")], BUCKETS, "")


def feature_contrast(o):
    """Median key features: each bucket vs the correctly classified windows of the same true class."""
    rows = []
    for b in BUCKETS:
        for setup in (1, 2):
            g = o[(o.bucket == b) & (o.setup == setup)]
            if g.empty:
                continue
            true_cls = g.label.iloc[0]
            ok = o[(o.label == true_cls) & (o.pred == true_cls)]
            ok_same = ok[ok.setup == setup]
            ref = ok_same if len(ok_same) else ok
            rows.append({"bucket": f"{b}, Setup {setup}", "n": len(g),
                         **{f: f"{g[f].median():.2f} / {ref[f].median():.2f}" for f in KEY_FEATURES if f != "v_first_sign"},
                         "reference (n)": f"correct {true_cls}, Setup {ref.setup.iloc[0] if len(ok_same) else '1+2'} ({len(ref)})"})
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not raw_available() and "Setup-1 hits: caught vs missed" in ((OUT / "summary.md").read_text()
                                                                     if (OUT / "summary.md").exists() else ""):
        print("data/raw/ not found (the raw recordings stay private: they contain GPS). Keeping the committed error "
              "analysis, which was made with them.")
        return
    df = load().set_index("row_id")
    o = pd.read_csv(OOF)
    o = o.join(df[KEY_FEATURES], on="row_id")
    o["setup"] = np.where(o.fold == 6, 2, 1)
    o["bucket"] = bucket_of(o)
    errors = o[o.bucket != ""].copy()

    signals, events = {}, {}
    if raw_available():
        for r in ("rec_A", "rec_B"):
            signals[r], events[r] = load_signal(r), pd.read_csv(RAW / r / "events.csv")
    errors = add_context(errors, signals, events)
    errors.round(4).to_csv(OUT / "errors.csv", index=False)

    # Setup-1 hits: caught vs missed, with event size, speed and peak (from the raw recordings)
    hit_rows = []
    if signals:
        s1_hits = add_context(o[(o.setup == 1) & (o.label != "normal")].copy(), signals, events)
        s1_hits["caught"] = s1_hits.pred != "normal"
        for (cls, caught), g in s1_hits.groupby(["label", "caught"]):
            hit_rows.append({"true class": cls, "model": "caught" if caught else "missed", "windows": len(g),
                             "sizes": ", ".join(f"{k}: {v}" for k, v in g.event_size.replace("", "n/a").value_counts().items()),
                             "median crossing speed (km/h)": f"{g.event_kmh.median():.1f}",
                             "median peak jolt (m/s²)": f"{g.event_peak.median():.2f}",
                             "median p_hit": f"{g.p_hit.median():.2f}"})
        fa = errors[(errors.bucket == "false alarm") & (errors.setup == 1)]
        near = int((fa.nearest_event_s.abs() <= 3).sum())
        spots = false_alarm_spots(fa)
        # figures: every Setup-1 missed hit, and the 12 most confident Setup-1 false alarms
        missed = errors[(errors.setup == 1) & (errors.bucket != "false alarm")].sort_values("t_start")
        plot_traces(missed, signals, events, f"{MODEL}: missed Setup-1 hits (raw vertical acceleration)",
                    OUT / "traces_missed_setup1.png")
        plot_traces(fa.sort_values("p_hit", ascending=False).head(12), signals, events,
                    f"{MODEL}: the 12 most confident Setup-1 false alarms", OUT / "traces_false_alarms_setup1.png")
    else:
        near, spots = None, None

    # bucket table
    table = []
    for b in BUCKETS:
        for setup in (1, 2):
            g = errors[(errors.bucket == b) & (errors.setup == setup)]
            if g.empty:
                continue
            ex = g.loc[(g.p_hit - g.p_hit.median()).abs().idxmin()]          # a typical window of the bucket
            cause, fix = CAUSES[(b, setup)]
            table.append({"bucket": b, "setup": setup, "count": len(g),
                          "folds": ", ".join(f"{k}: {v}" for k, v in g.fold.value_counts().sort_index().items()),
                          "typical example (row_id, t_start, p_hit)": f"{int(ex.row_id)}, {ex.t_start:.2f} s, {ex.p_hit:.2f}",
                          "likely cause": cause, "what would fix it": fix})
    totals = errors.groupby(["bucket", "setup"]).size().unstack(fill_value=0).reindex(BUCKETS).fillna(0).astype(int)
    plot_buckets(totals, OUT / "buckets.png")

    n_hits = int((o.label != "normal").sum())
    missed_s2 = int(((errors.setup == 2) & errors.bucket.isin(["missed pothole", "missed bump"])).sum())
    text = ["# Error analysis: " + MODEL, "",
            f"**{len(errors)} wrong windows** out of {len(o)} (E1 out-of-fold predictions). Of the {n_hits} real hit "
            f"windows, {int(errors.bucket.isin(['missed pothole', 'missed bump']).sum())} were missed: {missed_s2} of "
            f"them in Setup 2, where the model had only seen Setup 1. All {int((errors.bucket == 'false alarm').sum())} "
            f"false alarms are in Setup 1" + (f"; only {near} of them is within 3 s of a labeled hit, so they are not "
                                               f"label-boundary windows." if near is not None else "."), "",
            "## Error buckets", "", markdown_table(table), "",
            "## Typical feature values: errors vs correctly classified windows of the same class (median, error / correct)",
            "", markdown_table(feature_contrast(o)), ""]
    if hit_rows:
        text += ["## Setup-1 hits: caught vs missed (event size, crossing speed and peak jolt from the raw recordings)",
                 "", markdown_table(hit_rows), "",
                 "Raw traces: `traces_missed_setup1.png` (every missed Setup-1 hit) and "
                 "`traces_false_alarms_setup1.png` (the 12 most confident Setup-1 false alarms).", ""]
    if spots is not None and len(spots):
        multi = spots[spots.visits > 1]
        every = multi[multi.passes >= multi.visits]
        normal_absmax = o[(o.label == "normal") & (o.pred == "normal") & (o.setup == 1)].v_absmax.median()
        text += ["## Setup-1 false alarms grouped by place", "",
                 f"The {int(spots.windows.sum())} false-alarm windows come from **{len(spots)} places** (phone GPS, "
                 f"within 25 m; about {int(spots.passes.sum())} separate alerts, since neighbouring windows overlap). "
                 f"{len(multi)} of these places were driven over more than once; {len(every)} of them raised an alarm on "
                 f"every pass ({int(every.windows.sum())} windows), the others on {', '.join(f'{r.passes} of {r.visits}' for _, r in multi[multi.passes < multi.visits].iterrows()) or '-'} passes. "
                 f"Median peak |vertical acceleration| at these places: {spots.median_v_absmax.median():.2f} m/s², vs "
                 f"{normal_absmax:.2f} for correctly classified normal windows: real jolts that were not labeled. "
                 "Coordinates are not stored here (privacy).", "",
                 markdown_table([{"place": i + 1, "recording": r.recording, "windows": r.windows, "passes with an alarm":
                                  f"{r.passes} of {r.visits}", "median p_hit": f"{r.median_p_hit:.2f}",
                                  "median v_absmax (m/s²)": f"{r.median_v_absmax:.2f}"} for i, r in spots.iterrows()]), ""]
    (OUT / "summary.md").write_text("\n".join(text))
    print("\n".join(text))


def plot_buckets(totals, path):
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    y = np.arange(len(totals))
    left = np.zeros(len(totals))
    for setup, color, name in [(1, "#2a78d6", "Setup 1"), (2, "#eb6834", "Setup 2 (new car and phone)")]:
        vals = totals[setup].to_numpy() if setup in totals else np.zeros(len(totals))
        ax.barh(y, vals, left=left, color=color, height=0.6, label=name, edgecolor="white", linewidth=1)
        for yi, l, v in zip(y, left, vals):
            if v >= 3:
                ax.text(l + v / 2, yi, str(v), ha="center", va="center", fontsize=8, color="white")
            elif v:
                ax.text(l + v + 0.5, yi, str(v), ha="left", va="center", fontsize=8, color="#1f1f1e")
        left += vals
    ax.set_yticks(y, totals.index)
    ax.invert_yaxis()
    ax.set_xlabel("wrong windows")
    ax.set_title(f"{MODEL}: errors by type and setup (E1 out-of-fold)", loc="left", fontsize=11)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0, -0.2), ncol=2)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
