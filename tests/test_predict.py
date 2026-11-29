"""The saved final model loads, predicts the three classes, fits the budget; the feature code matches the dataset."""
import importlib
import io
import contextlib

import numpy as np
import pytest

from src.config import CLASSES, MODELS, RAW
from src.prepare import FEATURES, load


def test_import_has_no_side_effects():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        importlib.reload(importlib.import_module("src.predict"))
    assert out.getvalue() == ""


@pytest.mark.skipif(not (MODELS / "final_model.joblib").exists(), reason="run python -m src.train_final first")
def test_final_model_predicts_and_fits_budget():
    from src.predict import load_model, predict
    model, spec = load_model()
    assert spec["features"] == FEATURES and spec["classes"] == CLASSES
    assert (MODELS / "final_model.joblib").stat().st_size < 1024 * 1024        # E7 budget: < 1 MB
    rows = load().sample(20, random_state=0)
    labels, proba = predict(rows, model, spec)
    assert set(labels) <= set(CLASSES)
    assert np.allclose(proba[[f"p_{c}" for c in CLASSES]].sum(axis=1), 1)
    assert np.allclose(proba.p_hit, proba.p_speed_bump + proba.p_pothole)
    with pytest.raises(KeyError):
        predict(rows.drop(columns=["v_std"]), model, spec)


@pytest.mark.skipif(not (RAW / "rec_A" / "Gyroscope.csv").exists(), reason="raw recordings not in data/raw/")
def test_feature_code_reproduces_the_dataset():
    from src.features import WINDOW, load_recording, window_features
    df = load()
    for rec in ("rec_A", "rec_B"):
        sig = load_recording(RAW / rec)
        for _, r in df[(df.recording == rec) & (df.source == "real")].sample(15, random_state=1).iterrows():
            i = int(np.searchsorted(sig.t.values, r.t_start - 1e-6))
            f = window_features(sig.vert.values[i:i + WINDOW], sig.horiz.values[i:i + WINDOW], sig.gyro.values[i:i + WINDOW])
            for k in FEATURES:
                assert abs(f[k] - r[k]) <= 0.005 * abs(r[k]) + 1e-3, (rec, r.row_id, k)   # CSV has 4 decimals
