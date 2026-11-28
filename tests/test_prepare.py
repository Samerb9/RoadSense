"""Safety tests for data loading and splitting (Phase 0). If any of these fail, no result can be trusted."""
import numpy as np
import pytest

from src import prepare as pr
from src.config import DATA, FORBIDDEN


@pytest.fixture(scope="module")
def df():
    return pr.load(DATA, verbose=False)


def test_default_load_counts(df):
    assert len(df) == 2873
    assert df.label.value_counts().to_dict() == {"normal": 2714, "speed_bump": 81, "pothole": 78}
    assert (df.ambiguous == "after").sum() == 0           # the 78 "after" windows are dropped by default
    assert (df.ambiguous == "before").sum() == 23


def test_ambiguous_options():
    assert len(pr.load(DATA, ambiguous="none", verbose=False)) == 2951
    assert len(pr.load(DATA, ambiguous="all", verbose=False)) == 2850


def test_row_id_is_original_csv_row(df):
    full = pr.load(DATA, ambiguous="none", verbose=False)
    assert full.row_id.tolist() == list(range(2951))
    assert df.row_id.is_unique


def test_feature_lists_have_no_forbidden_columns():
    for feats in (pr.FEATURES, pr.FEATURES_COMPACT, pr.LOG_FEATURES):
        assert not set(feats) & set(FORBIDDEN)
    assert len(pr.FEATURES) == 16 and len(pr.FEATURES_COMPACT) == 12
    assert set(pr.FEATURES_COMPACT) <= set(pr.FEATURES) and set(pr.LOG_FEATURES) <= set(pr.FEATURES)


def test_no_missing_values_in_features(df):
    assert df[pr.FEATURES].notna().all().all()


def test_folds_are_clean(df):
    seen_test = []
    for f, tr, te in pr.folds(df):
        train, test = df.loc[tr], df.loc[te]
        assert (train.fold != f).all()                    # nothing from the test fold in training
        assert (test.fold == f).all()
        assert (test.source == "real").all()              # test rows are real only
        seen_test.extend(te)
    assert len(seen_test) == len(set(seen_test)) == 2821  # every real row tested exactly once
    assert (df.loc[seen_test].source == "real").all()
    assert not set(df.index[df.source == "synthetic"]) & set(seen_test)


def test_purge_removes_time_overlaps(df):
    for f, tr, te in pr.folds(df):
        if f not in pr.RECORDINGS:
            continue
        test = df.loc[te]
        same = df.loc[tr]
        same = same[(same.recording == pr.RECORDINGS[f]) & same.t_start.notna()]
        for s, e in zip(test.t_start.values, test.t_end.values):
            assert not ((same.t_start.values < e) & (same.t_end.values > s)).any()
