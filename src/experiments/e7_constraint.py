"""
E7, the on-device constraint. Question: which models are small and fast enough for real-time use on a phone?
Budget on the laptop: model file < 1 MB and < 1 ms to classify one window (a window arrives every 0.5 s).

    python -m src.experiments.e7_constraint

Each method is refit on all rows with the hyperparameters E1 chose most often, saved with joblib (size), and timed
on single-window predict_proba calls (median and 95th percentile). Forests are timed with n_jobs=1, as on a phone.
Real phone measurements are Christopher's. Macro-F1 comes from E1 (pooled out-of-fold).
"""
import io
import os
import platform
import time

import joblib
import numpy as np

from src.config import SEED
from src.experiments.common import e1_params, e1_run, write_table
from src.experiments.e1_main import METHODS
from src.prepare import load

EXP = "e7_constraint"
KEYS = ["b3_stdev_z", "m1_tree_depth3", "m2_tree_tuned", "m3_svm_rbf", "m4_knn", "m5_random_forest",
        "m6_logreg", "m7_hgb", "m8_mlp"]
BUDGET_KB, BUDGET_MS = 1024, 1.0


def cpu_name():
    try:
        for line in open("/proc/cpuinfo"):
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def complexity(model):
    """A human-readable size of what the model stores."""
    clf = model.named_steps["clf"] if hasattr(model, "named_steps") else model
    kind = type(clf).__name__
    if kind == "DecisionTreeClassifier":
        return f"{clf.tree_.node_count} nodes (depth {clf.get_depth()})"
    if kind == "RandomForestClassifier":
        return f"{len(clf.estimators_)} trees, {sum(t.tree_.node_count for t in clf.estimators_):,} nodes"
    if kind == "HistGradientBoostingClassifier":
        trees = [p for it in clf._predictors for p in it]
        return f"{clf.n_iter_} rounds x {len(clf._predictors[0])} trees, {sum(len(t.nodes) for t in trees):,} nodes"
    if kind == "SVC":
        return f"{int(clf.n_support_.sum())} support vectors"
    if kind == "KNeighborsClassifier":
        return f"{clf.n_samples_fit_} stored training windows"
    if kind == "LogisticRegression":
        return f"{clf.coef_.size + clf.intercept_.size} weights"
    if kind == "MLPClassifier":
        return f"layers {clf.hidden_layer_sizes}, {sum(w.size for w in clf.coefs_) + sum(b.size for b in clf.intercepts_)} weights"
    if kind == "ThresholdRule":
        return "2 cut-offs"
    return kind


def size_kb(model):
    buf = io.BytesIO()
    joblib.dump(model, buf)
    return buf.tell() / 1024


def latency_ms(model, X, n):
    """Median and 95th percentile of one-window predict_proba calls (rows cycled from X)."""
    rows = [X.iloc[[i]] for i in range(min(200, len(X)))]
    for r in rows[:20]:
        model.predict_proba(r)                        # warm-up
    t = np.empty(n)
    for i in range(n):
        r = rows[i % len(rows)]
        t0 = time.perf_counter()
        model.predict_proba(r)
        t[i] = time.perf_counter() - t0
    return float(np.median(t) * 1e3), float(np.percentile(t, 95) * 1e3)


def batch_ms(model, X, reps=20):
    """Per-window time when 1,000 windows are classified in one call: the model's own computation, without
    scikit-learn's fixed per-call overhead."""
    Xb = X.sample(1000, replace=True, random_state=SEED)
    model.predict_proba(Xb)
    t = []
    for _ in range(reps):
        t0 = time.perf_counter()
        model.predict_proba(Xb)
        t.append((time.perf_counter() - t0) / len(Xb))
    return float(np.median(t) * 1e3)


def measure(df, key, n=10_000, macro_f1=None):
    name, make, feats, grid, prep = METHODS[key]
    params = e1_params(key) if grid else {}
    train = prep(df) if prep else df
    model = make(**params).fit(train[feats], train.label.values)
    clf = model.named_steps["clf"] if hasattr(model, "named_steps") else model
    if hasattr(clf, "n_jobs"):
        clf.n_jobs = 1
    X = df[df.source == "real"].sample(200, random_state=SEED)[feats]
    med, p95 = latency_ms(model, X, 200)
    if med > 2:                                      # slow models: fewer repetitions, same statistic
        n = 1_000
    med, p95 = latency_ms(model, X, n)
    per = batch_ms(model, X)
    kb = size_kb(model)
    e1 = e1_run(key)
    f1 = macro_f1 if macro_f1 is not None else (e1["metrics"]["classes"]["macro_f1"] if e1 else float("nan"))
    return {"method": name, "macro-F1 (pooled)": f"{f1:.3f}",
            "size (KB)": f"{kb:,.1f}", "what it stores": complexity(model), "features": len(set(feats)),
            "model time ms / window (batch)": f"{per:.4f}",
            "single call ms: median": f"{med:.3f}", "single call ms: 95th pct": f"{p95:.3f}", "timed calls": n,
            "within budget": "yes" if kb < BUDGET_KB and per < BUDGET_MS else "no",
            "_kb": kb, "_ms": per, "_params": params}


def main():
    df = load()
    rows = []
    for key in KEYS:
        print(METHODS[key][0])
        rows.append(measure(df, key))
    # a smaller version of the chosen model, evaluated with the same protocol, to show the size/score trade-off
    from src.cv import run_lofo, save_run
    from src.metrics import summarize
    METHODS["m7_small"] = ("M7 small (depth 3, 50 rounds)", lambda **p: _small_hgb(), METHODS["m7_hgb"][2], None, None)
    oof, info = run_lofo(df, lambda: _small_hgb(), METHODS["m7_hgb"][2], verbose=False)
    sm = summarize(oof)
    save_run(f"{EXP}/m7_small", oof, info, sm, {"experiment": EXP, "method": "M7 small (depth 3, 50 rounds)"})
    rows.append(measure(df, "m7_small", macro_f1=sm["classes"]["macro_f1"]))
    m7 = next(r for r in rows if r["method"].startswith("M7 gradient"))
    small = rows[-1]
    over = [r for r in rows if r["within budget"] == "no"]
    answer = (f"{len(rows) - len(over)} of {len(rows)} methods fit the budget (< 1 MB file, < 1 ms of model time per "
              f"window on this laptop). The chosen model, M7, is {m7['size (KB)']} KB and "
              f"{m7['model time ms / window (batch)']} ms per window ({'within' if m7['within budget'] == 'yes' else 'outside'} "
              f"budget); a smaller M7 is {small['size (KB)']} KB with macro-F1 {small['macro-F1 (pooled)']} "
              f"(vs {m7['macro-F1 (pooled)']}). Over budget: "
              + (", ".join(f"{r['method']} ({r['size (KB)']} KB)" for r in over) or "none") + ".")
    table = [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]
    write_table(EXP, "Which models are small and fast enough for real-time use on a phone?", answer, [
        (f"Measured on {cpu_name()}, {os.cpu_count()} cores, Python {platform.python_version()}", table),
        ("How to read it", "Size = the fitted pipeline saved with joblib. Model time = predict_proba on 1,000 windows "
         "in one call, divided by 1,000: the model's own computation, used for the budget. Single call = one window "
         "per predict_proba call through scikit-learn: an upper bound that is mostly scikit-learn's fixed per-call "
         "overhead (about 0.5-2 ms even for a 39-weight logistic regression), which an on-phone implementation "
         "would not have. The plan first defined the budget on single calls; it was switched to model time because "
         "the single-call number measures the library, not the model. A window arrives every 0.5 s (500 ms), so "
         "both are far below the real-time limit. Hyperparameters: the ones E1's nested tuning chose most often; "
         "M7 small is evaluated with the same leave-one-fold-out protocol (no tuning).")])


def _small_hgb():
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.pipeline import Pipeline
    return Pipeline([("clf", HistGradientBoostingClassifier(max_depth=3, max_iter=50, class_weight="balanced",
                                                            random_state=SEED))])


if __name__ == "__main__":
    main()
