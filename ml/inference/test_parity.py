"""
Parity tests: run them after any change, and port the same checks to the phone code.
    python test_parity.py
1. Whole example recording -> features + predictions match examples/recording_example_expected.csv
2. 20 single windows (50 Hz samples) -> features, probabilities and labels match examples/windows_50hz.json
3. The plain-numbers model (models/model_export.json) gives the same probabilities as the scikit-learn model
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from export_model import proba_from_export  # noqa: E402
from features import FEATURES, window_features  # noqa: E402
from predict import MODELS, Model  # noqa: E402

EX = os.path.join(HERE, "examples")
m = Model(); spec = json.load(open(os.path.join(MODELS, "model_export.json")))

# 1. end to end on a recording
got = m.predict_recording(os.path.join(EX, "recording_example.csv"))
exp = pd.read_csv(os.path.join(EX, "recording_example_expected.csv"))
assert len(got) == len(exp) and np.allclose(got.t_start, exp.t_start)
d1 = np.abs(got[["p_normal", "p_pothole", "p_speed_bump"]].to_numpy() - exp[["p_normal", "p_pothole", "p_speed_bump"]].to_numpy()).max()
assert d1 < 1e-9 and (got.label.to_numpy() == exp.label.to_numpy()).all()
print(f"1. recording: {len(got)} windows, labels identical, largest probability difference {d1:.1e}")

# 2. single windows, using the plain-numbers model (what the phone would run)
ex = json.load(open(os.path.join(EX, "windows_50hz.json")))
worst_f = worst_p = 0.0
for e in ex:
    f = window_features(e["vert"], e["horiz"], e["gyro"])
    rel = max(abs(f[k] - e["expected_features"][k]) / max(1.0, abs(e["expected_features"][k])) for k in FEATURES)
    p = proba_from_export(spec, [[f[k] for k in FEATURES]])[0]
    dp = max(abs(p[i] - e["expected_probabilities"]["p_" + c]) for i, c in enumerate(spec["classes"]))
    assert rel < 1e-6 and dp < 1e-6 and spec["classes"][int(np.argmax(p))] == e["expected_label"]
    worst_f, worst_p = max(worst_f, rel), max(worst_p, dp)
print(f"2. single windows: {len(ex)} ok, largest feature difference {worst_f:.1e}, probability difference {worst_p:.1e}")

# 3. exported numbers vs scikit-learn on the whole dataset
d = pd.read_csv(os.path.join(os.path.dirname(HERE), "data", "Dataset.csv"))
d3 = np.abs(proba_from_export(spec, d[FEATURES]) - m.pipe.predict_proba(d)).max()
assert d3 < 1e-9
print(f"3. exported model: {len(d)} rows, largest probability difference {d3:.1e}")
print("ALL PARITY TESTS PASSED")
