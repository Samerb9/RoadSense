"""Checks that the metrics compute what CLAUDE.md section 6 says, on hand-made cases and on the real data."""
import math

import numpy as np
import pandas as pd
import pytest

from src.metrics import (alert_events, bootstrap_diff, class_report, false_alarms_per_minute, hit_metrics,
                         metrics_at_threshold, pothole_recall_by_setup, threshold_for_recall, wilson)
from src.prepare import load


def test_wilson_interval():
    lo, hi = wilson(0, 10)
    assert lo == 0 and 0.27 < hi < 0.28                     # 0/10 -> [0, 0.278]
    lo, hi = wilson(10, 10)
    assert hi == 1 and 0.72 < lo < 0.73
    lo, hi = wilson(17, 26)                                  # textbook value: [0.463, 0.806]
    assert abs(lo - 0.463) < 0.002 and abs(hi - 0.806) < 0.002
    assert all(math.isnan(v) for v in wilson(0, 0))


def test_perfect_predictions_give_macro_f1_one():
    y = ["normal"] * 50 + ["speed_bump"] * 5 + ["pothole"] * 3
    r = class_report(y, y)
    assert r["macro_f1"] == 1.0
    assert r["per_class"]["pothole"]["recall"] == 1.0 and r["per_class"]["pothole"]["tp"] == 3


def test_class_report_counts_and_confusions():
    y = ["normal", "normal", "speed_bump", "speed_bump", "pothole", "pothole"]
    p = ["normal", "pothole", "speed_bump", "pothole", "speed_bump", "pothole"]
    r = class_report(y, p)
    assert r["confusion"] == [[1, 0, 1], [0, 1, 1], [0, 1, 1]]
    assert r["bump_as_pothole"] == 1 and r["pothole_as_bump"] == 1
    assert r["per_class"]["pothole"]["n_pred"] == 3 and abs(r["per_class"]["pothole"]["precision"] - 1 / 3) < 1e-9


def test_always_normal_has_high_accuracy_but_low_macro_f1():
    df = load()
    real = df[df.source == "real"]
    r = class_report(real.label, ["normal"] * len(real))
    assert (real.label == "normal").mean() > 0.95            # the accuracy trap
    assert r["macro_f1"] < 0.35


def test_v_std_reference_numbers():
    """CLAUDE.md section 4.6: v_std alone on all real rows."""
    df = load()
    real = df[df.source == "real"]
    m = hit_metrics(real.label, real.v_std)
    assert round(m["roc_auc"], 3) == 0.917
    assert round(m["ap"], 3) == 0.406
    assert m["n_hits"] == 107 and m["n_normal"] == 2714


def test_threshold_for_recall_reaches_target():
    df = load()
    real = df[df.source == "real"]
    thr = threshold_for_recall(real.label, real.v_std, 0.8)
    m = metrics_at_threshold(real.label, real.v_std, thr)
    assert m["hit_recall"] >= 0.8
    assert m["hits_caught"] == math.ceil(0.8 * 107)          # the highest threshold that reaches 80%
    assert m["false_alarms"] + m["n_normal"] - m["false_alarms"] == 2714


def test_per_row_thresholds_and_false_alarms_per_minute():
    y = np.array(["normal"] * 4 + ["pothole"] * 2)
    s = np.array([0.1, 0.9, 0.2, 0.3, 0.8, 0.4])
    m = metrics_at_threshold(y, s, np.array([0.5] * 6))
    assert (m["hits_caught"], m["false_alarms"]) == (1, 1)
    assert false_alarms_per_minute(1, 120) == 1.0            # 120 windows = 1 minute
    assert abs(m["false_alarms_per_min"] - 1 / (4 * 0.5 / 60)) < 1e-9


def test_alert_events_merge_consecutive_windows():
    oof = pd.DataFrame({"recording": ["rec_A"] * 6 + ["fold6"],
                        "t_start": [10.0, 10.5, 11.0, 20.0, 30.0, 30.5, 1.0],
                        "label": ["normal", "pothole", "normal", "normal", "normal", "normal", "normal"],
                        "fold": [1] * 6 + [6]})
    ev, s = alert_events(oof, [True, True, True, True, False, True, True])
    assert list(ev.n_windows) == [3, 1, 1]                   # fold 6 skipped
    assert list(ev.true_alert) == [True, False, False]
    assert s["false_events"] == 2


def test_pothole_recall_by_setup_text():
    oof = pd.DataFrame({"fold": [2, 4, 6, 6, 6], "label": ["pothole"] * 5,
                        "pred": ["pothole", "normal", "pothole", "pothole", "speed_bump"]})
    r = pothole_recall_by_setup(oof)
    assert r["setup1"]["text"] == "1/2" and r["setup2"]["text"] == "2/3"


def test_bootstrap_diff_is_zero_for_identical_models():
    y = ["normal"] * 20 + ["pothole"] * 5
    r = bootstrap_diff(y, y, y, n_boot=50)
    assert r["diff"] == 0 and r["ci"] == (0.0, 0.0)
