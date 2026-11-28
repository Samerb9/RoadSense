"""Safety tests for data loading and splitting. If any of these fail, no result can be trusted."""
import pytest

from src import prepare as pr
from src.config import FORBIDDEN


@pytest.fixture(scope="module")
def df():
    return pr.load()


def test_dataset_shape_and_counts(df):
    assert len(df) == 2873
    assert df.label.value_counts().to_dict() == {"normal": 2714, "speed_bump": 81, "pothole": 78}
    assert df.source.value_counts().to_dict() == {"real": 2821, "synthetic": 52}
    assert "v_p2p" not in df.columns and "kmh" not in df.columns
    assert set(df.columns) == {"row_id", "recording", "source", "fold", "t_start", "t_end", "label", *pr.FEATURES}
    assert df.row_id.tolist() == list(range(2873))


def test_feature_lists_have_no_forbidden_columns():
    for feats in (pr.FEATURES, pr.FEATURES_COMPACT, pr.LOG_FEATURES):
        assert not set(feats) & set(FORBIDDEN)
    assert len(pr.FEATURES) == 16 and len(pr.FEATURES_COMPACT) == 12
    assert set(pr.FEATURES_COMPACT) <= set(pr.FEATURES) and set(pr.LOG_FEATURES) <= set(pr.FEATURES)


def test_no_missing_values_in_features(df):
    assert df[pr.FEATURES].notna().all().all()


def test_folds_are_clean(df):
    tested = []
    for f, tr, te in pr.folds(df):
        assert (df.loc[tr].fold != f).all()               # nothing from the test fold in training
        assert (df.loc[te].fold == f).all()
        assert (df.loc[te].source == "real").all()        # test rows are real only
        tested.extend(te)
    assert len(tested) == len(set(tested)) == 2821        # every real row tested exactly once
    assert not set(df.index[df.source == "synthetic"]) & set(tested)


def test_purge_removes_time_overlaps(df):
    for f, tr, te in pr.folds(df):
        if f not in pr.RECORDINGS:
            continue
        test, train = df.loc[te], df.loc[tr]
        same = train[(train.recording == pr.RECORDINGS[f]) & train.t_start.notna()]
        for s, e in zip(test.t_start.values, test.t_end.values):
            assert not ((same.t_start.values < e) & (same.t_end.values > s)).any()
