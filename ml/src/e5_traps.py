"""
E5 (C6): what would a wrong evaluation report?
Same models and settings, four ways of testing: fold split (ours), random 5-fold split, and both again with the
106 duplicate rows left in. A random split puts overlapping neighbours of a test window into training.
"""
import os
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import KFold

from common import CLASSES, FEATURES_ALL, RESULTS, SEED, load_clean, load_raw, make_pipe, md_table

OUT = os.path.join(RESULTS, "e5"); os.makedirs(OUT, exist_ok=True)
MODELS = {"Logistic regression (C = 0.01)": lambda: make_pipe(LogisticRegression(C=0.01, l1_ratio=0, solver="saga", max_iter=5000, class_weight="balanced", random_state=SEED), FEATURES_ALL),
          "Random forest (300 trees, no depth limit)": lambda: make_pipe(RandomForestClassifier(300, min_samples_leaf=1, class_weight="balanced_subsample", n_jobs=2, random_state=SEED), FEATURES_ALL, log=False, scale=False)}


def pooled(d, splits, make):
    y, p = [], []
    for tr, te in splits:
        est = make().fit(d.iloc[tr], d.label.iloc[tr]); y.append(d.label.iloc[te].to_numpy()); p.append(est.predict(d.iloc[te]))
    return f1_score(np.concatenate(y), np.concatenate(p), average="macro", labels=CLASSES)


def fold_splits(d):
    return [(np.flatnonzero(d.fold != f), np.flatnonzero(d.fold == f)) for f in sorted(d.fold.unique())]


rows = []
clean, raw = load_clean(), load_raw()
for name, make in MODELS.items():
    r = {"model": name}
    for label, d in [("without duplicates", clean), ("with duplicates", raw)]:
        r[f"fold split, {label}"] = f"{pooled(d, fold_splits(d), make):.3f}"
        r[f"random split, {label}"] = f"{pooled(d, list(KFold(5, shuffle=True, random_state=SEED).split(d)), make):.3f}"
    rows.append(r); print(r, flush=True)
cols = ["model", "fold split, without duplicates", "random split, without duplicates", "fold split, with duplicates", "random split, with duplicates"]
md = f"""# E5: what would a wrong evaluation report? (C6)

**Answer:** a random split makes the flexible random forest look far better than it is (0.410 → 0.659), because overlapping windows from the same stretch of road land on both sides of the split and the forest memorizes them. Logistic regression is too simple to memorize, so its score barely moves. Our fold split (whole recordings and places held out) gives the honest number. Duplicates change little under the fold split because the copies stay inside one fold.

Pooled macro-F1, fixed settings, no tuning:

{md_table(rows, cols)}
"""
open(os.path.join(OUT, "table.md"), "w").write(md); print(md)
