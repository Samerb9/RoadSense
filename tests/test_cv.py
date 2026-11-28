"""run_lofo must give one clean out-of-fold prediction per real row, and never tune on the test fold."""
import numpy as np
import pytest
from sklearn.dummy import DummyClassifier
from sklearn.tree import DecisionTreeClassifier

from src.config import CLASSES, SEED
from src.cv import OOF_COLUMNS, run_lofo
from src.prepare import FEATURES, load


@pytest.fixture(scope="module")
def df():
    return load()


def test_dummy_model_gives_one_prediction_per_real_row(df):
    oof, info = run_lofo(df, lambda: DummyClassifier(strategy="prior"), FEATURES, verbose=False)
    real = df[df.source == "real"]
    assert list(oof.columns) == OOF_COLUMNS
    assert len(oof) == 2821 and oof.row_id.is_unique
    assert set(oof.row_id) == set(real.row_id)
    assert (oof.label.values == df.set_index("row_id").loc[oof.row_id, "label"].values).all()
    assert np.allclose(oof[[f"p_{c}" for c in CLASSES]].sum(axis=1), 1)
    assert len(info) == 6 and all(np.isfinite(i["thr80"]) for i in info)


def test_nested_tuning_records_params_per_fold(df):
    make = lambda max_depth=None: DecisionTreeClassifier(max_depth=max_depth, class_weight="balanced", random_state=SEED)
    oof, info = run_lofo(df, make, FEATURES, grid={"max_depth": [1, 3]}, verbose=False)
    assert len(oof) == 2821
    for i in info:
        assert i["params"]["max_depth"] in (1, 3) and len(i["inner_macro_f1"]) == 2
        assert 0 <= i["thr80"] <= 1                         # p_hit threshold learned on training rows


def test_grid_without_inner_loop_is_refused(df):
    with pytest.raises(ValueError):
        run_lofo(df, DummyClassifier, FEATURES, grid={"strategy": ["prior", "uniform"]}, inner=False)
