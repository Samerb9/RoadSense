"""
E5, feature ablation. Question: does the chosen model need all 16 features, and is v_first_sign a trap?

    python -m src.experiments.e5_features

The chosen model (M7, gradient boosting) through the E1 protocol (nested tuning) with four feature sets:
  all 16 (= E1), the 12 compact features, all but v_first_sign (15), and the top 5.
The top 5 are chosen INSIDE every training step (outer and inner), by permutation importance of a model fit on
those training rows: the test fold never influences which features are used.
"""
import numpy as np
from sklearn.inspection import permutation_importance
from sklearn.metrics import f1_score, make_scorer

from src.config import SEED
from src.cv import run_lofo, save_run
from src.experiments.common import e1_run, paired_diff, summary, write_table
from src.experiments.e1_main import METHODS
from src.metrics import summarize
from src.prepare import FEATURES, FEATURES_COMPACT, load

EXP = "e5_features"
KEY = "m7_hgb"
MACRO_F1 = make_scorer(f1_score, average="macro")


class TopK:
    """Fit the model, rank features by permutation importance on the training rows, refit on the top k."""

    def __init__(self, make, k=5, **params):
        self.make, self.k, self.params = make, k, params

    def fit(self, X, y):
        full = self.make(**self.params).fit(X, y)
        imp = permutation_importance(full, X, y, scoring=MACRO_F1, n_repeats=3, random_state=SEED).importances_mean
        self.features_ = [X.columns[i] for i in np.argsort(-imp)[: self.k]]
        self.model_ = self.make(**self.params).fit(X[self.features_], y)
        self.classes_ = self.model_.classes_
        self.learned_ = {"top_features": self.features_}
        return self

    def predict(self, X):
        return self.model_.predict(X[self.features_])

    def predict_proba(self, X):
        return self.model_.predict_proba(X[self.features_])


def main():
    df = load()
    name, make, feats, grid, prep = METHODS[KEY]
    e1 = e1_run(KEY)["oof"]
    variants = {
        "compact_12": ("12 compact features", make, FEATURES_COMPACT),
        "no_first_sign_15": ("all but v_first_sign (15)", make, [f for f in FEATURES if f != "v_first_sign"]),
        "top5": ("top 5, chosen inside each training set", lambda **p: TopK(make, 5, **p), FEATURES),
    }
    rows, diffs, top = [summary("all 16 features (E1)", e1)], [], []
    for vkey, (label, factory, fs) in variants.items():
        print(label)
        oof, info = run_lofo(df, factory, fs, grid=grid, prep_train=prep)
        save_run(f"{EXP}/{vkey}", oof, info, summarize(oof), {"experiment": EXP, "variant": label, "features": fs})
        rows.append(summary(label, oof))
        diffs.append({"feature set": label, "macro-F1 minus all 16": paired_diff(oof, e1),
                      "Setup 1 only": paired_diff(oof, e1, lambda o: o.fold != 6),
                      "Setup 2 only": paired_diff(oof, e1, lambda o: o.fold == 6)})
        if vkey == "top5":
            top = [{"test fold": i["fold"], "top 5 features (chosen on its training rows)": ", ".join(i["learned"]["top_features"])}
                   for i in info]
    answer = (f"{name} pooled macro-F1: " + "; ".join(f"{r['method']} {r['macro-F1']}" for r in rows)
              + ". Without v_first_sign: Setup 1 " + rows[2]["S1 macro-F1"] + " (vs " + rows[0]["S1 macro-F1"]
              + "), Setup 2 " + rows[2]["S2 macro-F1"] + " (vs " + rows[0]["S2 macro-F1"] + ").")
    write_table(EXP, "Does the chosen model need all 16 features, and is v_first_sign a trap?", answer, [
        (f"{name}, E1 protocol (nested tuning), four feature sets", rows),
        ("Paired bootstrap vs all 16 features (2,000 resamples; too narrow because windows overlap)", diffs),
        ("Top 5 features chosen in each outer training set", top)])


if __name__ == "__main__":
    main()
