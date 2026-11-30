"""
Run the final model: raw recording or features -> normal / speed_bump / pothole for every 2.5 s window.

    python predict.py recording.csv            # combined-format recording, prints the detections
    python predict.py recording.csv out.csv    # also writes every window's prediction

From code (e.g. the API):
    from predict import Model
    m = Model()
    m.predict_features(df_with_16_feature_columns)  -> DataFrame: label, p_normal, p_pothole, p_speed_bump, hit_score
    m.predict_window(vert, horiz, gyro)             -> dict for one window of 125 samples at 50 Hz
    m.predict_recording("drive.csv")                -> one row per window
Use only while the car is moving: training windows below 2 km/h were removed.
"""
import json
import os
import sys

import joblib
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from features import FEATURES, features_from_combined_csv, window_features  # noqa: E402

MODELS = os.path.join(os.path.dirname(HERE), "models")


class Model:
    def __init__(self, models_dir=MODELS):
        self.pipe = joblib.load(os.path.join(models_dir, "final_model.joblib"))
        self.spec = json.load(open(os.path.join(models_dir, "feature_spec.json")))
        self.classes = list(self.pipe.classes_)
        self.thr80 = float(self.spec["threshold_80pct_hit_recall"])     # optional "inspection list" threshold

    def predict_features(self, df):
        X = df[FEATURES]
        p = self.pipe.predict_proba(X)
        out = pd.DataFrame(p, columns=[f"p_{c}" for c in self.classes], index=df.index)
        out.insert(0, "label", np.array(self.classes)[p.argmax(1)])
        out["hit_score"] = out["p_pothole"] + out["p_speed_bump"]
        out["flag_80pct_recall"] = out["hit_score"] >= self.thr80
        return out

    def predict_window(self, vert, horiz, gyro):
        f = pd.DataFrame([window_features(vert, horiz, gyro)])
        return {**f.iloc[0].to_dict(), **self.predict_features(f).iloc[0].to_dict()}

    def predict_recording(self, path):
        w = features_from_combined_csv(path)
        return pd.concat([w[["t_start", "t_end"]], self.predict_features(w)], axis=1)


if __name__ == "__main__":
    m = Model(); r = m.predict_recording(sys.argv[1])
    det = r[r.label != "normal"]
    print(f"{len(r)} windows, {len(det)} flagged:")
    print(det[["t_start", "label", "p_pothole", "p_speed_bump"]].round(3).to_string(index=False))
    if len(sys.argv) > 2:
        r.to_csv(sys.argv[2], index=False)
