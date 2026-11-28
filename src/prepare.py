"""
Load data/pothole_dataset.csv and give leak-free cross-validation splits.

    from src.prepare import load, FEATURES, FEATURES_COMPACT, folds
    df = load()
    for test_fold, train_idx, test_idx in folds(df):
        X_tr, y_tr = df.loc[train_idx, FEATURES], df.loc[train_idx, "label"]
        X_te, y_te = df.loc[test_idx, FEATURES], df.loc[test_idx, "label"]

The dataset is already cleaned (see the EDA report): the 78 potentially mislabeled normal windows that follow a hit
are removed, v_p2p (exactly v_max - v_min) is removed, and speed (kmh) is removed: it was missing for every setup-2
normal-road window ("missing = normal") and in setup 1 "slow = hit".

folds(): leave-one-fold-out. Test rows are REAL only. Training rows that overlap a test window in time (same
recording) are removed ("purged"), so no signal is shared between train and test.
"""
import numpy as np
import pandas as pd

try:
    from src.config import DATA
except ImportError:                      # when run as a plain script from src/
    from config import DATA

FEATURES = ["v_std", "v_max", "v_min", "v_absmax", "v_kurt", "v_skew", "v_jerk_max", "v_first_sign",
            "v_e_0_3", "v_e_3_10", "v_e_10_25", "peak_gap_s", "h_std", "h_max", "gyro_std", "gyro_max"]
# for distance-based models (KNN, SVM, logistic regression): one feature per redundant group
FEATURES_COMPACT = ["v_std", "v_absmax", "v_kurt", "v_skew", "v_jerk_max", "v_first_sign",
                    "v_e_0_3", "v_e_3_10", "v_e_10_25", "peak_gap_s", "h_std", "gyro_max"]
# strongly right-skewed and >= 0: log1p before scaling for SVM / KNN / logistic regression (trees don't need it)
LOG_FEATURES = ["v_e_0_3", "v_e_3_10", "v_e_10_25", "v_jerk_max", "h_std", "h_max", "gyro_std", "gyro_max"]

# folds that are one continuous recording (windows can overlap in time only inside one of these)
RECORDINGS = {1: "rec_A", 2: "rec_B", 3: "rec_B", 4: "rec_B", 5: "rec_B"}   # fold 6: several separate recordings


def load(path=DATA):
    """Read the dataset. Adds `row_id` (the CSV row number, to trace predictions back) and `recording`."""
    df = pd.read_csv(path)
    df.insert(0, "row_id", np.arange(len(df)))
    df["recording"] = df.fold.map(RECORDINGS).fillna("fold6")
    return df


def _overlaps(a, b):
    """bool array: for each row of a, does its [t_start, t_end) overlap any row of b?"""
    if len(a) == 0 or len(b) == 0:
        return np.zeros(len(a), bool)
    order = np.argsort(b.t_start.values)
    bs, be = b.t_start.values[order], b.t_end.values[order]
    out = np.zeros(len(a), bool)
    for i, (s, e) in enumerate(zip(a.t_start.values, a.t_end.values)):
        j = np.searchsorted(bs, e)                 # b windows starting before a ends
        out[i] = j > 0 and (be[:j] > s).any()
    return out


def folds(df, purge=True):
    """Yield (test_fold, train_index, test_index) for leave-one-fold-out."""
    for f in sorted(df.fold.unique()):
        test = df[(df.fold == f) & (df.source == "real")]
        train = df[df.fold != f]
        if purge and f in RECORDINGS:
            same = train[(train.recording == RECORDINGS[f]) & train.t_start.notna()]
            train = train.drop(same.index[_overlaps(same, test)])
        yield f, train.index, test.index


if __name__ == "__main__":
    d = load()
    print(d.label.value_counts().to_dict())
    for f, tr, te in folds(d):
        print(f"test fold {f}: train {len(tr):5d} rows (purged {(d.fold != f).sum() - len(tr):3d}), "
              f"test {len(te):4d} real rows {d.loc[te].label.value_counts().to_dict()}")


# features that measure an amount of movement: divided by the setup's typical value in E8 (signed/shape features kept)
SCALE_FEATURES = ["v_std", "v_max", "v_min", "v_absmax", "v_jerk_max", "v_e_0_3", "v_e_3_10", "v_e_10_25",
                  "h_std", "h_max", "gyro_std", "gyro_max"]


def setup_of(df):
    """1 for folds 1-5 (Setup 1), 2 for fold 6 (Setup 2)."""
    return np.where(df.fold == 6, 2, 1)


def normalize_per_setup(df):
    """
    E8: divide each movement feature by its median over all real windows of the same setup (|median| for v_min).
    Uses no labels: an app could compute the same medians from the first minutes of any drive ("calibration").
    It does use the unlabeled feature values of the test setup, which is stated in the report.
    """
    out = df.copy()
    setup = setup_of(df)
    for s in (1, 2):
        rows, real = setup == s, (setup == s) & (df.source == "real").to_numpy()
        for c in SCALE_FEATURES:
            out.loc[rows, c] = df.loc[rows, c] / abs(df.loc[real, c].median())
    return out
