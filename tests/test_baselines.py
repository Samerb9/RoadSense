"""The threshold rules learn only from training rows and behave as described in CLAUDE.md section 7."""
import numpy as np
import pandas as pd

from src.baselines import BASELINES, NeverRule, ThresholdRule, best_balanced_threshold, best_f1_threshold
from src.cv import run_lofo
from src.prepare import load


def test_best_f1_threshold_on_a_toy_case():
    score = [0.1, 0.2, 0.3, 0.8, 0.9]
    hit = [False, False, False, True, True]
    t, f1 = best_f1_threshold(score, hit)
    assert t == 0.8 and f1 == 1.0


def test_best_balanced_threshold_on_a_toy_case():
    t2, bal = best_balanced_threshold([1, 2, 3], [5, 6])
    assert 3 < t2 <= 5 and bal == 1.0


def test_rule_directions():
    X = pd.DataFrame({"v_min": [-3.0, -0.1, -2.5, -0.2], "h_max": [5.0, 0.0, 1.0, 0.0]})
    y = ["pothole", "normal", "speed_bump", "normal"]
    r = ThresholdRule("v_min", "<=").fit(X, y)
    assert list(r.predict(X)) == ["pothole", "normal", "speed_bump", "normal"]   # low v_min = hit
    assert r.learned_["tau"] < -0.2
    assert np.allclose(r.predict_proba(X).sum(axis=1), 1)


def test_never_rule_predicts_only_normal():
    X = pd.DataFrame({"v_std": [0.1, 5.0]})
    r = NeverRule().fit(X, ["normal", "pothole"])
    assert list(r.predict(X)) == ["normal", "normal"]


def test_cut_offs_come_from_training_rows_only():
    """Changing the test rows must not change what the rule learned."""
    df = load()
    train = df[df.fold != 6]
    r1 = ThresholdRule("v_std").fit(train[["v_std", "h_max"]], train.label)
    df2 = df.copy()
    df2.loc[df2.fold == 6, "v_std"] *= 10                  # tamper with the test fold
    train2 = df2[df2.fold != 6]
    r2 = ThresholdRule("v_std").fit(train2[["v_std", "h_max"]], train2.label)
    assert r1.learned_ == r2.learned_


def test_every_baseline_gives_one_prediction_per_real_row():
    df = load()
    for key, (name, factory, feats) in BASELINES.items():
        oof, info = run_lofo(df, factory, feats, verbose=False)
        assert len(oof) == 2821 and oof.row_id.is_unique, key
        assert all(i["learned"] for i in info), key
