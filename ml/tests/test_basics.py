"""Safety checks: python -m pytest -q   (run from the repository root)."""
import json, os, subprocess, sys
import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from common import CLASSES, FEATURES_ALL, FEATURES_COMPACT, load_clean, load_raw  # noqa: E402


def test_dataset_counts_and_cleaning():
    raw, d = load_raw(), load_clean()
    assert raw.shape == (4857, 20) and raw.isna().sum().sum() == 0
    assert len(d) == 4751 and not d.drop(columns="segment").duplicated().any()
    assert d.label.value_counts().to_dict() == {"normal": 4061, "speed_bump": 436, "pothole": 254}


def test_duplicates_never_cross_folds():
    raw = load_raw()
    feats = raw.drop(columns=["fold"])
    dup = raw[feats.duplicated(keep=False)]
    assert dup.groupby(list(feats.columns)).fold.nunique().max() == 1


def test_no_forbidden_inputs():
    for f in ["fold", "t_start", "t_end", "label", "segment"]:
        assert f not in FEATURES_ALL and f not in FEATURES_COMPACT


def test_every_fold_has_every_class():
    d = load_clean()
    assert (pd.crosstab(d.fold, d.label)[CLASSES] > 0).all().all()


def test_reference_numbers():
    d = load_clean()
    assert round((d.label == "normal").mean(), 3) == 0.855
    assert round(f1_score(d.label, ["normal"] * len(d), average="macro"), 3) == 0.307


def test_out_of_fold_predictions_cover_each_window_once():
    path = os.path.join(ROOT, "results", "e1", "M2", "oof.csv")
    if not os.path.exists(path):  # the per-window prediction files are not copied into this repository; p3_run_model.py makes it
        import pytest
        pytest.skip("oof.csv not present: run src/p3_run_model.py M2 first")
    oof = pd.read_csv(path); d = load_clean()
    assert sorted(oof.row) == list(range(len(d)))
    assert (d.loc[oof.row, "fold"].to_numpy() == oof.fold.to_numpy()).all()


def test_inference_parity():
    r = subprocess.run([sys.executable, "test_parity.py"], cwd=os.path.join(ROOT, "inference"), capture_output=True, text=True)
    assert r.returncode == 0 and "ALL PARITY TESTS PASSED" in r.stdout, r.stdout + r.stderr
