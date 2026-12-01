"""
Model specifications for the nested protocol (the project spec 7.2, 7.3).
Each spec: make(**params) -> estimator, grid = list of params (most regularized first; ties go to the first),
and how the training rows are prepared (resampling, sample weights, groups for early stopping).
"""
import itertools
import warnings

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

from baselines import RULES
from common import (CLASSES, FEATURES_ALL, FEATURES_COMPACT, SEED, balanced_weights, make_pipe,
                    undersample_normals)

warnings.filterwarnings("ignore", category=ConvergenceWarning)


def grid(**axes):
    keys = list(axes)
    return [dict(zip(keys, v)) for v in itertools.product(*axes.values())]


class EarlyStopMLP(BaseEstimator, ClassifierMixin):
    """MLP (C7): ReLU hidden layers, softmax output, class-weighted cross-entropy + L2, Adam, mini-batches of 64.
    Early stopping: hold out the highest-numbered training fold, train one epoch at a time, keep the best epoch
    (patience 20, max 300), then refit on all training rows for that many epochs."""

    def __init__(self, hidden=(32,), alpha=1e-3, patience=20, max_epochs=300, lr=1e-3, batch_size=64, weighted=True):
        self.hidden, self.alpha, self.patience, self.max_epochs = hidden, alpha, patience, max_epochs
        self.weighted = weighted
        self.lr, self.batch_size = lr, batch_size

    def _new(self):
        return MLPClassifier(hidden_layer_sizes=self.hidden, activation="relu", solver="adam", alpha=self.alpha,
                             batch_size=self.batch_size, learning_rate_init=self.lr, shuffle=True, random_state=SEED)

    def fit(self, X, y, groups=None):
        y = np.asarray(y); X = np.asarray(X, dtype=float)
        cls = np.array(CLASSES)
        es = groups == np.max(groups)
        Xa, ya, Xe, ye = X[~es], y[~es], X[es], y[es]
        W = balanced_weights if self.weighted else (lambda v: np.ones(len(v)))
        wa, we = W(ya), W(ye)
        net = self._new(); best, best_ep, wait = np.inf, 0, 0
        self.curve_ = {"train_loss": [], "val_loss": []}
        for ep in range(1, self.max_epochs + 1):
            net.partial_fit(Xa, ya, sample_weight=wa, classes=cls)
            tl = log_loss(ya, net.predict_proba(Xa), sample_weight=wa, labels=cls)
            vl = log_loss(ye, net.predict_proba(Xe), sample_weight=we, labels=cls)
            self.curve_["train_loss"].append(round(tl, 5)); self.curve_["val_loss"].append(round(vl, 5))
            if vl < best - 1e-5:
                best, best_ep, wait = vl, ep, 0
            else:
                wait += 1
                if wait >= self.patience:
                    break
        self.best_epoch_ = best_ep
        self.net_ = self._new(); w = W(y)
        for _ in range(best_ep):
            self.net_.partial_fit(X, y, sample_weight=w, classes=cls)
        self.classes_ = self.net_.classes_
        self.learned_ = {"best_epoch": best_ep, "best_val_loss": round(best, 4), "epochs_run": len(self.curve_["val_loss"])}
        return self

    def predict(self, X):
        return self.net_.predict(np.asarray(X, dtype=float))

    def predict_proba(self, X):
        return self.net_.predict_proba(np.asarray(X, dtype=float))


UNIFORM = [1 / 3] * 3

SPECS = {
    "M1": dict(name="M1 Gaussian Naive Bayes",
               make=lambda var_smoothing, priors: make_pipe(GaussianNB(var_smoothing=var_smoothing,
                                                                       priors=UNIFORM if priors == "uniform" else None), FEATURES_COMPACT),
               grid=grid(var_smoothing=[1e-3, 1e-6, 1e-9], priors=["empirical", "uniform"])),
    "M2": dict(name="M2 Logistic regression",
               make=lambda C, l1_ratio: make_pipe(LogisticRegression(C=C, l1_ratio=l1_ratio, solver="saga", max_iter=5000,
                                                                      class_weight="balanced", random_state=SEED), FEATURES_ALL),
               grid=grid(C=[0.01, 0.1, 1, 10], l1_ratio=[0, 1])),
    "M3": dict(name="M3 K-nearest neighbours",
               make=lambda n_neighbors, weights, metric: make_pipe(KNeighborsClassifier(n_neighbors=n_neighbors, weights=weights,
                                                                                         metric=metric), FEATURES_COMPACT),
               grid=grid(n_neighbors=[25, 15, 9, 5, 3], weights=["uniform", "distance"], metric=["euclidean", "manhattan"]),
               resample=undersample_normals),
    "M4": dict(name="M4 SVM (RBF)",
               make=lambda C, gamma: make_pipe(SVC(C=C, gamma=gamma, kernel="rbf", class_weight="balanced"), FEATURES_COMPACT),
               grid=grid(C=[0.1, 1, 10], gamma=[0.03, "scale", 0.1])),
    "M5": dict(name="M5 Decision tree",
               make=lambda max_depth, min_samples_leaf, criterion: make_pipe(
                   DecisionTreeClassifier(max_depth=max_depth, min_samples_leaf=min_samples_leaf, criterion=criterion,
                                          class_weight="balanced", random_state=SEED), FEATURES_ALL, log=False, scale=False),
               grid=grid(max_depth=[3, 5, 8, None], min_samples_leaf=[20, 5], criterion=["gini", "entropy"])),
    "M6": dict(name="M6 Random forest",
               make=lambda max_depth, min_samples_leaf, max_features: make_pipe(
                   RandomForestClassifier(n_estimators=300, max_depth=max_depth, min_samples_leaf=min_samples_leaf,
                                          max_features=max_features, class_weight="balanced_subsample", n_jobs=2,
                                          random_state=SEED), FEATURES_ALL, log=False, scale=False),
               grid=grid(max_depth=[8, None], min_samples_leaf=[5, 1], max_features=["sqrt", 0.5])),
    "M7": dict(name="M7 Gradient boosting",
               make=lambda learning_rate, max_depth, l2_regularization: make_pipe(
                   HistGradientBoostingClassifier(learning_rate=learning_rate, max_depth=max_depth,
                                                  l2_regularization=l2_regularization, class_weight="balanced",
                                                  random_state=SEED), FEATURES_ALL, log=False, scale=False),
               grid=grid(learning_rate=[0.05, 0.1], max_depth=[3, None], l2_regularization=[1, 0])),
    "M8": dict(name="M8 Neural network (MLP)",
               make=lambda hidden, alpha: make_pipe(EarlyStopMLP(hidden=hidden, alpha=alpha), FEATURES_ALL),
               grid=grid(hidden=[(32,), (64, 32)], alpha=[1e-3, 1e-4]), needs_groups=True),
}

for k, (label, mk) in RULES.items():
    SPECS[k] = dict(name=f"{k} {label}", make=lambda mk=mk: mk(), grid=None, thr_from_inner=False, thr_on_train=k != "B0")
