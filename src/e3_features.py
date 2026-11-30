"""
E3 (C3, C5, C6): which features and which scaling, for the chosen model (M2 logistic regression)?
Variants: ALL vs COMPACT, log1p on/off, StandardScaler vs min-max vs Yeo-Johnson, PCA (95 % variance) and LDA (2)
inside the pipeline, degree-2 polynomial features. Then grouped permutation importance of the E1 model.
"""
import json, os
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, PolynomialFeatures, PowerTransformer, StandardScaler

from common import (CLASSES, FEATURES_ALL, FEATURES_COMPACT, FOLDS, RESULTS, SEED, Log1p, Select, load_clean,
                    nested_cv, save_run, summarize)
from models import SPECS

OUT = os.path.join(RESULTS, "e3"); os.makedirs(OUT, exist_ok=True)


def lr(C, l1_ratio, solver="saga"):
    return LogisticRegression(C=C, l1_ratio=l1_ratio, solver=solver, max_iter=5000, class_weight="balanced", random_state=SEED)


def build(feats, log=True, scaler="standard", extra=None):
    def make(C, l1_ratio):
        steps = [("select", Select(feats))]
        if log: steps.append(("log", Log1p(feats)))
        steps.append(("scale", {"standard": StandardScaler(), "minmax": MinMaxScaler(), "yeo-johnson": PowerTransformer()}[scaler]))
        if extra == "pca": steps.append(("pca", PCA(n_components=0.95, random_state=SEED)))
        if extra == "lda": steps.append(("lda", LinearDiscriminantAnalysis(n_components=2)))
        if extra == "poly": steps += [("poly", PolynomialFeatures(2, include_bias=False)), ("scale2", StandardScaler())]
        steps.append(("model", lr(C, l1_ratio, "lbfgs" if extra == "poly" else "saga")))
        return Pipeline(steps)
    return make


VARIANTS = {
    "compact (13)": build(FEATURES_COMPACT),
    "no log1p": build(FEATURES_ALL, log=False),
    "min-max instead of standard": build(FEATURES_ALL, scaler="minmax"),
    "Yeo-Johnson instead of log1p + standard": build(FEATURES_ALL, log=False, scaler="yeo-johnson"),
    "PCA (95 % variance)": build(FEATURES_ALL, extra="pca"),
    "LDA (2 axes)": build(FEATURES_ALL, extra="lda"),
    "degree-2 polynomial features (L2 only, L-BFGS solver: SAGA is too slow on 152 inputs)": build(FEATURES_ALL, extra="poly"),
}
GROUPS = {"vertical size (v_std, v_max, v_min, v_absmax)": ["v_std", "v_max", "v_min", "v_absmax"],
          "horizontal (h_std, h_max)": ["h_std", "h_max"], "rotation (gyro_std, gyro_max)": ["gyro_std", "gyro_max"],
          "vertical energy bands (v_e_*)": ["v_e_0_3", "v_e_3_10", "v_e_10_25"], "v_jerk_max": ["v_jerk_max"],
          "shape (v_kurt, v_skew)": ["v_kurt", "v_skew"], "peak_gap_s": ["peak_gap_s"], "v_first_sign": ["v_first_sign"]}

if __name__ == "__main__":
    d = load_clean()
    for name, make in VARIANTS.items():
        folder = os.path.join(OUT, name.split(" (")[0].replace(" ", "_").replace("+", "").replace("-", "_"))
        if os.path.exists(os.path.join(folder, "metrics.json")):
            continue
        spec = dict(SPECS["M2"]); spec.update(name=f"M2 {name}", make=make)
        if "polynomial" in name:
            spec["grid"] = [g for g in spec["grid"] if g["l1_ratio"] == 0]
        oof, info = nested_cv(d, spec, verbose=False); m = summarize(oof); save_run(folder, oof, info, m)
        json.dump({"variant": name}, open(os.path.join(folder, "variant.json"), "w"))
        print(f"{name}: macro-F1 {m['macro_f1']:.3f} ({info['seconds']} s)", flush=True)

    # grouped permutation importance of the E1 logistic regression (per outer fold, chosen params, 20 repeats)
    info = json.load(open(os.path.join(RESULTS, "e1", "M2", "info.json")))
    rng = np.random.default_rng(SEED); rows = []
    for f in FOLDS:
        tr, te = d[d.fold != f], d[d.fold == f]
        est = SPECS["M2"]["make"](**info["folds"][str(f)]["params"]).fit(tr, tr.label)
        base = f1_score(te.label, est.predict(te), average="macro", labels=CLASSES)
        for g, cols in GROUPS.items():
            drops = []
            for _ in range(20):
                X = te.copy(); perm = rng.permutation(len(X))
                X[cols] = X[cols].to_numpy()[perm]                   # permute the group together
                drops.append(base - f1_score(te.label, est.predict(X), average="macro", labels=CLASSES))
            rows.append({"fold": f, "group": g, "drop": float(np.mean(drops))})
    imp = pd.DataFrame(rows).groupby("group").drop.agg(["mean", "min", "max"]).sort_values("mean", ascending=False).round(4)
    imp.to_csv(os.path.join(OUT, "permutation_importance.csv")); print(imp)
