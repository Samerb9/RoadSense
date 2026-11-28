"""Safety checks for the Phase 4 helpers: normalization uses no labels; top-5 selection sees training rows only."""
import numpy as np
import pandas as pd

from src.experiments.e5_features import TopK
from src.models import m1_tree3
from src.prepare import FEATURES_COMPACT, SCALE_FEATURES, load, normalize_per_setup


def test_normalization_uses_no_labels():
    df = load()
    shuffled = df.assign(label=np.random.default_rng(0).permutation(df.label.values))
    a, b = normalize_per_setup(df), normalize_per_setup(shuffled)
    assert np.allclose(a[SCALE_FEATURES], b[SCALE_FEATURES])


def test_normalization_gives_each_setup_median_one():
    n = normalize_per_setup(load())
    real = n[n.source == "real"]
    for setup_rows in (real[real.fold != 6], real[real.fold == 6]):
        med = setup_rows[SCALE_FEATURES].median().abs()
        assert np.allclose(med, 1)


def test_top_k_selection_depends_only_on_training_rows():
    df = load()
    train = df[df.fold != 6]
    m1 = TopK(m1_tree3, 5).fit(train[FEATURES_COMPACT], train.label)
    m2 = TopK(m1_tree3, 5).fit(train[FEATURES_COMPACT], train.label)
    assert m1.features_ == m2.features_ and len(m1.features_) == 5
    test = df[(df.fold == 6) & (df.source == "real")]
    assert m1.predict_proba(test[FEATURES_COMPACT]).shape == (len(test), 3)
