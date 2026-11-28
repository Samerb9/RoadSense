"""
E6, what leakage would do (labeled "what NOT to do" in the report).
Question: how much would common evaluation mistakes inflate the scores?

    python -m src.experiments.e6_leakage

The chosen model (M7, gradient boosting) with fixed hyperparameters (the ones E1 chose most often), so only the
evaluation changes:
  correct      leave-one-fold-out, purge, test on real rows only (our protocol);
  mistake A    random stratified 5-fold split of all rows: overlapping windows and synthetic copies of a test
               pothole end up in training;
  mistake B    our folds, but synthetic rows are also scored in the test fold;
  A + B        both mistakes.
"""
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

from src.config import SEED
from src.cv import run_lofo
from src.experiments.common import e1_params, write_table
from src.experiments.e1_main import METHODS
from src.metrics import class_report, hit_metrics
from src.prepare import folds, load

EXP = "e6_leakage"
KEY = "m7_hgb"


def _predict(model, feats, test):
    p = model.predict_proba(test[feats])
    return pd.DataFrame({"label": test.label.values, "pred": model.predict(test[feats]), "source": test.source.values,
                         "p_hit": 1 - p[:, list(model.classes_).index("normal")]})


def random_split(df, make, feats, synthetic_in_test):
    parts = []
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=SEED).split(df, df.label):
        train, test = df.iloc[tr], df.iloc[te]
        if not synthetic_in_test:
            test = test[test.source == "real"]
        parts.append(_predict(make().fit(train[feats], train.label.values), feats, test))
    return pd.concat(parts)


def lofo_with_synthetic_test(df, make, feats):
    parts = []
    for f, tr, _ in folds(df):                                    # same purged training rows as our protocol
        train, test = df.loc[tr], df[df.fold == f]                # but the fold's synthetic rows are scored too
        parts.append(_predict(make().fit(train[feats], train.label.values), feats, test))
    return pd.concat(parts)


def row(name, r, ref=None):
    c = class_report(r.label, r.pred)
    p = c["per_class"]
    out = {"evaluation": name, "rows scored": len(r), "macro-F1": f"{c['macro_f1']:.3f}",
           "pothole recall": f"{p['pothole']['recall']:.2f} ({p['pothole']['tp']}/{p['pothole']['n_true']})",
           "bump recall": f"{p['speed_bump']['recall']:.2f} ({p['speed_bump']['tp']}/{p['speed_bump']['n_true']})",
           "hit AP": f"{hit_metrics(r.label, r.p_hit)['ap']:.3f}"}
    out["inflation vs correct"] = "—" if ref is None else f"{c['macro_f1'] - ref:+.3f}"
    return out, c["macro_f1"]


def main():
    df = load()
    name, make_model, feats, _, _ = METHODS[KEY]
    params = e1_params(KEY)
    make = lambda: make_model(**params)
    oof, _ = run_lofo(df, make, feats, inner=False, verbose=False)
    correct, ref = row("correct: leave-one-fold-out, purge, real test rows", oof.assign(source="real"))
    rows = [correct,
            row("mistake A: random 5-fold split (real test rows)", random_split(df, make, feats, False), ref)[0],
            row("mistake B: our folds, synthetic rows also tested", lofo_with_synthetic_test(df, make, feats), ref)[0],
            row("A + B: random split, synthetic rows also tested", random_split(df, make, feats, True), ref)[0]]
    worst = max(rows[1:], key=lambda r: float(r["inflation vs correct"]))
    answer = (f"With the correct protocol {name} scores macro-F1 {correct['macro-F1']}; the worst mistake "
              f"(\"{worst['evaluation']}\") reports {worst['macro-F1']} ({worst['inflation vs correct']}) and pothole "
              f"recall {worst['pothole recall']} instead of {correct['pothole recall']}.")
    write_table(EXP, "How much would common evaluation mistakes inflate the scores?", answer, [
        (f"{name}, fixed hyperparameters {params}", rows),
        ("Why", "Mistake A: windows start every 0.5 s and last 2.5 s, so a random split puts a test window's "
         "neighbours (sharing 2 s of the same signal) and the synthetic copies of a test pothole in training; the model "
         "recognizes the event it has already seen instead of generalizing, and fold 6 stops being a test on a new car "
         "and phone. Mistake B alone changes little here, because each synthetic copy sits in the same fold as its "
         "parent, so the parent is never in training when the copy is scored; it still triples the pothole count "
         "(78 instead of 26), so pothole recall would no longer describe real potholes. Combined with a random split "
         f"(A + B) it reports pothole recall {rows[3]['pothole recall']}.")])


if __name__ == "__main__":
    main()
