"""
Load data/pothole_dataset.csv the way the EDA recommends, and give leak-free cross-validation splits.

    from src.prepare import load, FEATURES, FEATURES_COMPACT, folds
    df = load("data/pothole_dataset.csv")
    for test_fold, train_idx, test_idx in folds(df):
        X_tr, y_tr = df.loc[train_idx, FEATURES], df.loc[train_idx, "label"]
        X_te, y_te = df.loc[test_idx, FEATURES], df.loc[test_idx, "label"]

What it does (each step is explained in the EDA report):
  1. flags "normal" windows that overlap a pothole / bump window in the same recording (column `ambiguous`):
     "after" (78 windows) start after the hit window and often still contain the second jolt (rear wheels), so they are
     potentially mislabeled; "before" (23) end inside the hit window but hold only the approach and look like normal road.
     By default the "after" ones are dropped. Compare results with ambiguous="none" / "after" / "all".
  2. FEATURES leaves out kmh (missing for every setup-2 normal-road window, so "missing = normal"; and in setup 1
     "slow = hit") and v_p2p (exactly v_max - v_min)
  3. folds(): leave-one-fold-out; test rows are REAL only; training rows that overlap a test window in time (same
     recording) are removed, so no 2 s of signal is shared between train and test
"""
import numpy as np, pandas as pd

FEATURES = ["v_std", "v_max", "v_min", "v_absmax", "v_kurt", "v_skew", "v_jerk_max", "v_first_sign",
            "v_e_0_3", "v_e_3_10", "v_e_10_25", "peak_gap_s", "h_std", "h_max", "gyro_std", "gyro_max"]
# for distance-based models (KNN, SVM): one feature per redundant group, so "overall shake size" is not counted 5 times
FEATURES_COMPACT = ["v_std", "v_absmax", "v_kurt", "v_skew", "v_jerk_max", "v_first_sign",
                    "v_e_0_3", "v_e_3_10", "v_e_10_25", "peak_gap_s", "h_std", "gyro_max"]
# strongly right-skewed: log1p before scaling for SVM / KNN / logistic regression (trees don't need it)
LOG_FEATURES = ["v_e_0_3", "v_e_3_10", "v_e_10_25", "v_jerk_max", "h_std", "h_max", "gyro_std", "gyro_max"]

# which folds are one continuous recording (windows can overlap in time only inside one of these)
RECORDINGS = {1: "rec_A", 2: "rec_B", 3: "rec_B", 4: "rec_B", 5: "rec_B"}   # fold 6 = several separate recordings, no overlaps used


def _overlaps(a, b):
    """bool array: for each row of a, does its [t_start, t_end) overlap any row of b?"""
    if len(a) == 0 or len(b) == 0: return np.zeros(len(a), bool)
    bs = np.sort(b.t_start.values); be = b.t_end.values[np.argsort(b.t_start.values)]
    out = np.zeros(len(a), bool)
    for i, (s, e) in enumerate(zip(a.t_start.values, a.t_end.values)):
        j = np.searchsorted(bs, e)                       # b windows starting before a ends
        out[i] = j > 0 and (be[:j] > s).any()
    return out


def load(path="data/pothole_dataset.csv", ambiguous="after", verbose=True):
    """ambiguous: which flagged normal windows to drop: "after" (default), "all" (after + before) or "none"."""
    df = pd.read_csv(path)
    df.insert(0, "row_id", np.arange(len(df)))   # original CSV row number, so every prediction can be traced back
    df["recording"] = df.fold.map(RECORDINGS).fillna("fold6")
    df["ambiguous"] = ""
    for rec in ["rec_A", "rec_B"]:
        r = df[(df.recording == rec) & (df.source == "real")]
        n, h = r[r.label == "normal"], r[r.label != "normal"]
        for i in n.index[_overlaps(n, h)]:
            w = df.loc[i]; hw = h[(h.t_start < w.t_end) & (h.t_end > w.t_start)]
            df.loc[i, "ambiguous"] = "before" if w.t_start < hw.t_start.min() else "after"
    drop = {"after": ["after"], "all": ["after", "before"], "none": []}[ambiguous]
    if verbose:
        c = df.ambiguous.value_counts()
        print(f"flagged {int(c.get('after', 0))} 'after' and {int(c.get('before', 0))} 'before' normal windows; "
              f"dropping {int(df.ambiguous.isin(drop).sum())} (ambiguous={ambiguous!r})")
    return df[~df.ambiguous.isin(drop)].reset_index(drop=True)


def folds(df, purge=True):
    """yield (test_fold, train_index, test_index) for leave-one-fold-out."""
    for f in sorted(df.fold.unique()):
        test = df[(df.fold == f) & (df.source == "real")]
        train = df[df.fold != f]
        if purge and f in RECORDINGS:
            same = train[(train.recording == RECORDINGS[f]) & train.t_start.notna()]
            leak = same.index[_overlaps(same, test)]
            train = train.drop(leak)
        yield f, train.index, test.index


if __name__ == "__main__":
    import sys
    d = load(sys.argv[1] if len(sys.argv) > 1 else "data/pothole_dataset.csv")
    print(d.label.value_counts().to_dict())
    for f, tr, te in folds(d):
        purged = (d.fold != f).sum() - len(tr)
        print(f"test fold {f}: train {len(tr):5d} rows (purged {purged:3d} overlapping), "
              f"test {len(te):4d} real rows {d.loc[te].label.value_counts().to_dict()}")
