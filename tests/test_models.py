"""Every model builds, fits and predicts the three classes; preprocessing and undersampling touch training rows only."""
import numpy as np
from sklearn.model_selection import ParameterGrid

from src.config import CLASSES, FORBIDDEN
from src.models import MODELS, undersample_normals
from src.prepare import load


def test_models_fit_and_predict_three_classes():
    df = load()
    train, test = df[df.fold != 2], df[(df.fold == 2) & (df.source == "real")]
    for key, (name, make, feats, grid, prep) in MODELS.items():
        assert not set(feats) & set(FORBIDDEN), key
        first = list(ParameterGrid(grid))[0]
        tr = prep(train) if prep else train
        m = make(**first).fit(tr[feats], tr.label)
        assert set(m.classes_) == set(CLASSES), key
        p = m.predict_proba(test[feats])
        assert p.shape == (len(test), 3) and np.allclose(p.sum(axis=1), 1), key


def test_undersampling_keeps_all_hits_and_caps_normals():
    df = load()
    u = undersample_normals(df, ratio=5)
    hits = (df.label != "normal").sum()
    assert (u.label != "normal").sum() == hits
    assert (u.label == "normal").sum() == 5 * hits
    assert u.index.is_unique and set(u.index) <= set(df.index)
