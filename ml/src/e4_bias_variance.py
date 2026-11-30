"""
E4 (C6, C7): over- or under-fitting?
1. train-vs-test gap per E1 model; 2. learning curves (logistic regression, random forest);
3. validation curves (tree depth, KNN K, SVM C, logistic C); 4. MLP loss per epoch (train vs held-out fold).
Curves use leave-one-fold-out with fixed settings (no inner search), so they show how the score moves with one knob.
"""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

from common import (CLASSES, FEATURES_ALL, FEATURES_COMPACT, FOLDS, RESULTS, SEED, load_clean, make_pipe,
                    undersample_normals, md_table)
from models import EarlyStopMLP

OUT = os.path.join(RESULTS, "e4"); os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9,
                     "axes.grid": True, "grid.color": "#e6e6e3", "axes.axisbelow": True})
TRAIN_C, TEST_C = "#86b6ef", "#2a78d6"
d = load_clean()
mf1 = lambda y, p: f1_score(y, p, average="macro", labels=CLASSES)


def lofo(make, frac=1.0, resample=None):
    tr_s, te_s = [], []
    for f in FOLDS:
        tr, te = d[d.fold != f], d[d.fold == f]
        if frac < 1:
            tr = tr.sample(frac=frac, random_state=SEED)
        X, y = tr, tr.label.to_numpy()
        if resample is not None:
            X, y = resample(X, y, np.random.default_rng(SEED))
        est = make().fit(X, y)
        tr_s.append(mf1(tr.label, est.predict(tr))); te_s.append(mf1(te.label, est.predict(te)))
    return float(np.mean(tr_s)), float(np.mean(te_s)), float(np.std(te_s, ddof=1))


LR = lambda C=0.01: make_pipe(LogisticRegression(C=C, l1_ratio=0, solver="saga", max_iter=5000, class_weight="balanced", random_state=SEED), FEATURES_ALL)
RF = lambda: make_pipe(RandomForestClassifier(300, max_depth=8, min_samples_leaf=5, class_weight="balanced_subsample", n_jobs=2, random_state=SEED), FEATURES_ALL, log=False, scale=False)

res = {}
# 1. gaps from E1
gap_rows = []
for mid in ["M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8"]:
    info = json.load(open(os.path.join(RESULTS, "e1", mid, "info.json")))
    tr = np.mean([v["train_macro_f1"] for v in info["folds"].values()]); te = np.mean([v["test_macro_f1"] for v in info["folds"].values()])
    verdict = "over-fits (high variance)" if tr - te > 0.1 else "small gap: limited by bias / by the features"
    gap_rows.append({"model": info["name"], "train macro-F1": f"{tr:.3f}", "test macro-F1": f"{te:.3f}", "gap": f"{tr-te:.3f}", "reading": verdict})

# 2. learning curves
fracs = [0.1, 0.2, 0.4, 0.6, 0.8, 1.0]
res["learning"] = {name: [lofo(mk, fr) for fr in fracs] for name, mk in [("Logistic regression (C = 0.01)", LR), ("Random forest (depth 8)", RF)]}
print("learning curves done", flush=True)

# 3. validation curves
depths = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, None]
Ks = [1, 3, 5, 9, 15, 25, 51, 101]
Cs_svm = [0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30]
Cs_lr = [0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 1, 10, 100]
res["tree_depth"] = [lofo(lambda m=m: make_pipe(DecisionTreeClassifier(max_depth=m, min_samples_leaf=5, class_weight="balanced", random_state=SEED), FEATURES_ALL, log=False, scale=False)) for m in depths]
res["knn_k"] = [lofo(lambda k=k: make_pipe(KNeighborsClassifier(n_neighbors=k), FEATURES_COMPACT), resample=undersample_normals) for k in Ks]
res["svm_c"] = [lofo(lambda c=c: make_pipe(SVC(C=c, gamma=0.03, class_weight="balanced"), FEATURES_COMPACT)) for c in Cs_svm]
res["lr_c"] = [lofo(lambda c=c: LR(c)) for c in Cs_lr]
print("validation curves done", flush=True)

# 4. MLP loss curve: train on folds 6-8, held-out fold 9 (as early stopping would), no early stop, 150 epochs
tr = d[d.fold.isin([6, 7, 8, 9])]
mlp = make_pipe(EarlyStopMLP(hidden=(64, 32), alpha=1e-3, patience=150, max_epochs=150), FEATURES_ALL)
mlp.fit(tr, tr.label, model__groups=tr.fold.to_numpy())
curve = mlp.steps[-1][1].curve_; best_ep = int(np.argmin(curve["val_loss"]) + 1)
res["mlp_curve"] = curve; res["mlp_best_epoch"] = best_ep
json.dump(res, open(os.path.join(OUT, "curves.json"), "w"), default=str)

# figures
fig, axs = plt.subplots(1, 2, figsize=(9, 3.3), sharey=True)
for a, (name, vals) in zip(axs, res["learning"].items()):
    n = [int(fr * len(d) * 0.8) for fr in fracs]
    a.plot(n, [v[0] for v in vals], "-o", ms=3, lw=2, color=TRAIN_C, label="training folds")
    a.plot(n, [v[1] for v in vals], "-o", ms=3, lw=2, color=TEST_C, label="test fold")
    a.set_title(name); a.set_xlabel("training windows (approx.)"); a.set_ylim(0.3, 1.0)
axs[0].set_ylabel("macro-F1 (mean of 5 folds)"); axs[0].legend(frameon=False)
fig.suptitle("Learning curves: logistic regression's curves meet early (more data helps little); the forest keeps a gap (variance)", fontsize=9)
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig_learning_curves.png")); plt.close()

fig, axs = plt.subplots(1, 4, figsize=(13, 3.2), sharey=True)
for a, (key, xs, title, log) in zip(axs, [("tree_depth", [str(x) for x in depths], "Decision tree: max depth", False),
                                          ("knn_k", Ks, "KNN: K (neighbours)", True), ("svm_c", Cs_svm, "SVM: C", True),
                                          ("lr_c", Cs_lr, "Logistic regression: C = 1/λ", True)]):
    vals = res[key]; x = range(len(xs)) if not log else xs
    a.plot(x, [v[0] for v in vals], "-o", ms=3, lw=2, color=TRAIN_C, label="training folds")
    a.plot(x, [v[1] for v in vals], "-o", ms=3, lw=2, color=TEST_C, label="test fold")
    if log: a.set_xscale("log")
    else: a.set_xticks(list(x), xs, fontsize=7)
    a.set_title(title)
axs[0].set_ylabel("macro-F1"); axs[0].legend(frameon=False); axs[0].set_ylim(0.3, 1.02)
fig.suptitle("Validation curves: where the training curve leaves the test curve, the model starts to over-fit", fontsize=9)
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig_validation_curves.png")); plt.close()

fig, ax = plt.subplots(figsize=(6, 3.2)); ep = np.arange(1, len(curve["val_loss"]) + 1)
ax.plot(ep, curve["train_loss"], lw=2, color=TRAIN_C, label="training folds (6–8)"); ax.plot(ep, curve["val_loss"], lw=2, color=TEST_C, label="held-out fold (9)")
ax.axvline(best_ep, color="#eb6834", lw=1, ls="--"); ax.text(best_ep + 2, max(curve["val_loss"]), f"early stopping keeps epoch {best_ep}", color="#eb6834", fontsize=8, va="top")
ax.set_xlabel("epoch"); ax.set_ylabel("weighted cross-entropy"); ax.legend(frameon=False, loc="center right")
ax.set_title("MLP (64, 32): training loss keeps falling, held-out loss turns up → over-fitting after the best epoch", fontsize=8.5)
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig_mlp_loss.png")); plt.close()

best = lambda key, xs: xs[int(np.argmax([v[1] for v in res[key]]))]
md = f"""# E4: over- or under-fitting? (C6, C7)

**Answer:** the models that score best (logistic regression, SVM, Naive Bayes, MLP) have small train–test gaps and pick their most regularized settings: they are limited by bias, i.e. by what the 16 features can tell, not by over-fitting. Flexible models (KNN, boosting, forest, deep trees) learn the training folds almost perfectly but gain nothing on unseen folds: high variance.

## 1. Train vs test macro-F1 (E1, nested CV)
{md_table(gap_rows, list(gap_rows[0]))}

## 2. Learning curves (fig_learning_curves.png)
| training share | LR train | LR test | RF train | RF test |
|---|---|---|---|---|
""" + "".join(f"| {fr:.0%} | {a[0]:.3f} | {a[1]:.3f} | {b[0]:.3f} | {b[1]:.3f} |\n" for fr, a, b in zip(fracs, *res["learning"].values())) + f"""
## 3. Validation curves (fig_validation_curves.png): best test value
- Tree depth: best at {best('tree_depth', depths)} (test {max(v[1] for v in res['tree_depth']):.3f}); depth 3 is almost as good (test {res['tree_depth'][2][1]:.3f}, train {res['tree_depth'][2][0]:.3f}); unlimited depth: train {res['tree_depth'][-1][0]:.3f}, test {res['tree_depth'][-1][1]:.3f}.
- KNN K: best at {best('knn_k', Ks)} (test {max(v[1] for v in res['knn_k']):.3f}); K = 1: train {res['knn_k'][0][0]:.3f}, test {res['knn_k'][0][1]:.3f}.
- SVM C: best at {best('svm_c', Cs_svm)} (test {max(v[1] for v in res['svm_c']):.3f}).
- Logistic C: best at {best('lr_c', Cs_lr)} (test {max(v[1] for v in res['lr_c']):.3f}); the curve is almost flat from C = 0.003 up.

## 4. MLP loss per epoch (fig_mlp_loss.png)
Held-out loss is lowest at epoch {best_ep} ({min(curve['val_loss']):.3f}) and {curve['val_loss'][-1]:.3f} after {len(ep)} epochs, while training loss falls from {curve['train_loss'][0]:.3f} to {curve['train_loss'][-1]:.3f}: the gap after the best epoch is over-fitting, which early stopping (C7) prevents.
"""
open(os.path.join(OUT, "table.md"), "w").write(md); print(md)
