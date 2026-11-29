"""
Use the final model. No side effects on import.

    from src.predict import load_model, predict
    model, spec = load_model()
    labels, proba = predict(features_df)        # features_df: one row per 2.5 s window, the 16 feature columns

    python -m src.predict                        # smoke test on 5 rows of the dataset

`labels` are the model's class decisions (normal / speed_bump / pothole). `proba` has one column per class
(p_normal, p_speed_bump, p_pothole) plus p_hit = p_speed_bump + p_pothole.
"""
import json

import joblib
import pandas as pd

from src.config import MODELS

MODEL_PATH = MODELS / "final_model.joblib"
SPEC_PATH = MODELS / "feature_spec.json"


def load_model(model_path=MODEL_PATH, spec_path=SPEC_PATH):
    return joblib.load(model_path), json.loads(spec_path.read_text())


def predict(features_df, model=None, spec=None):
    """Class decisions and probabilities for each window. Missing feature columns raise a KeyError."""
    if model is None or spec is None:
        model, spec = load_model()
    X = features_df[spec["features"]]
    p = model.predict_proba(X)
    proba = pd.DataFrame(p, columns=[f"p_{c}" for c in model.classes_], index=features_df.index)
    proba = proba[[f"p_{c}" for c in spec["classes"]]]
    proba["p_hit"] = proba.p_speed_bump + proba.p_pothole
    return pd.Series(model.predict(X), index=features_df.index, name="label"), proba


def main():
    from src.prepare import load
    df = load()
    real = df[df.source == "real"]
    rows = pd.concat([real[real.label == c].head(n) for c, n in [("normal", 2), ("speed_bump", 2), ("pothole", 1)]])
    labels, proba = predict(rows)
    out = rows[["row_id", "fold", "label"]].rename(columns={"label": "true"}).assign(predicted=labels.values)
    print(out.join(proba.round(3)).to_string(index=False))
    print("\nNote: these rows were in the final model's training data, so this only checks that loading and "
          "prediction work; the honest scores are in results/e1_main/.")


if __name__ == "__main__":
    main()
