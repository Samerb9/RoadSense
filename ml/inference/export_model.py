"""
Export the final model as plain numbers (models/model_export.json) so it can run on a phone without Python,
and check that the plain-numbers version gives the same probabilities as scikit-learn.

On the phone, for one window with the 16 features x (in FEATURES order):
  1. z_i = log(1 + x_i)              for the features listed in "log1p_features", else z_i = x_i
  2. s_i = (z_i - mean_i) / scale_i
  3. score_k = intercept_k + sum_i coef_k,i * s_i        for k in classes (normal, pothole, speed_bump)
  4. p_k = exp(score_k) / sum_j exp(score_j)              (softmax);  label = class with the largest p_k
"""
import json
import os
import sys

import joblib
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from features import FEATURES  # noqa: E402

MODELS = os.path.join(os.path.dirname(HERE), "models")


def export():
    pipe = joblib.load(os.path.join(MODELS, "final_model.joblib"))
    sel, log, sc, lr = (pipe.named_steps[k] for k in ["select", "log", "scale", "model"])
    assert list(sel.features) == FEATURES
    spec = {"features": FEATURES, "log1p_features": [f for f in FEATURES if f in log.log_features],
            "scaler_mean": sc.mean_.tolist(), "scaler_scale": sc.scale_.tolist(),
            "classes": list(lr.classes_), "coef": lr.coef_.tolist(), "intercept": lr.intercept_.tolist(),
            "steps": __doc__.split("On the phone")[1].strip()}
    json.dump(spec, open(os.path.join(MODELS, "model_export.json"), "w"), indent=1)
    return pipe, spec


def proba_from_export(spec, X):
    X = np.asarray(X, float).copy()
    idx = [spec["features"].index(f) for f in spec["log1p_features"]]
    X[:, idx] = np.log1p(X[:, idx])
    S = (X - np.array(spec["scaler_mean"])) / np.array(spec["scaler_scale"])
    z = S @ np.array(spec["coef"]).T + np.array(spec["intercept"])
    z -= z.max(1, keepdims=True); e = np.exp(z)
    return e / e.sum(1, keepdims=True)


if __name__ == "__main__":
    pipe, spec = export()
    d = pd.read_csv(os.path.join(os.path.dirname(HERE), "data", "Dataset.csv"))
    diff = np.abs(proba_from_export(spec, d[FEATURES]) - pipe.predict_proba(d)).max()
    print(f"plain-numbers model vs scikit-learn on all {len(d)} rows: largest probability difference {diff:.2e}")
    assert diff < 1e-9
