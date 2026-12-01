"""
Simple non-ML baselines (the project spec 7.1). Every threshold is learned on the training rows only.

hit vs normal : hit if direction * feature >= tau, tau chosen to maximize hit-vs-normal F1
pothole vs bump: among hit windows, pothole if d2 * f* >= tau2; f*, d2, tau2 chosen to maximize balanced accuracy
"""
import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin

from common import FEATURES_ALL


def _best_f1_threshold(score, pos):
    """Threshold t maximizing F1 of (score >= t) for the positive mask. Returns (t, f1)."""
    o = np.argsort(-score, kind="stable"); s = score[o]; y = pos[o].astype(float)
    tp = np.cumsum(y); k = np.arange(1, len(s) + 1)
    f1 = 2 * tp / (k + y.sum())
    last = np.r_[s[1:] != s[:-1], True]           # only cut where the value changes
    f1 = np.where(last, f1, -1)
    i = int(np.argmax(f1))
    return float(s[i]), float(f1[i])


def _best_ba_threshold(score, pos):
    """Threshold t maximizing balanced accuracy of (score >= t) -> positive. Returns (t, ba)."""
    o = np.argsort(-score, kind="stable"); s = score[o]; y = pos[o]
    P, N = y.sum(), (~y).sum()
    tpr = np.cumsum(y) / P; fpr = np.cumsum(~y) / N
    ba = (tpr + 1 - fpr) / 2
    last = np.r_[s[1:] != s[:-1], True]
    ba = np.where(last, ba, -1)
    i = int(np.argmax(ba))
    return float(s[i]), float(ba[i])


class ThresholdRule(BaseEstimator, ClassifierMixin):
    def __init__(self, feature="v_absmax", direction=1, split_features=tuple(FEATURES_ALL)):
        self.feature, self.direction, self.split_features = feature, direction, split_features

    def fit(self, X, y, **kw):
        y = np.asarray(y)
        s = self.direction * X[self.feature].to_numpy(float)
        self.tau_, f1 = _best_f1_threshold(s, y != "normal")
        hits = y != "normal"
        best = (-1, None, None, None)
        for f in self.split_features:
            v = X.loc[hits, f].to_numpy(float)
            for d in (1, -1):
                t, ba = _best_ba_threshold(d * v, y[hits] == "pothole")
                if ba > best[0]:
                    best = (ba, f, d, t)
        self.ba2_, self.f2_, self.d2_, self.tau2_ = best
        self.classes_ = np.array(["normal", "pothole", "speed_bump"])
        self.learned_ = {"feature": self.feature, "direction": self.direction, "tau": round(self.tau_, 4),
                         "train_hit_f1": round(f1, 4), "split_feature": self.f2_, "split_direction": self.d2_,
                         "tau2": round(self.tau2_, 4), "train_balanced_acc": round(self.ba2_, 4)}
        return self

    def hit_score(self, X):
        return self.direction * X[self.feature].to_numpy(float)

    def predict(self, X):
        hit = self.hit_score(X) >= self.tau_
        pot = self.d2_ * X[self.f2_].to_numpy(float) >= self.tau2_
        return np.where(~hit, "normal", np.where(pot, "pothole", "speed_bump"))


class NeverRule(BaseEstimator, ClassifierMixin):
    """B0: always 'normal' (the accuracy trap)."""
    def fit(self, X, y, **kw):
        self.classes_ = np.array(["normal", "pothole", "speed_bump"]); self.learned_ = None
        return self

    def hit_score(self, X):
        return np.zeros(len(X))

    def predict(self, X):
        return np.array(["normal"] * len(X))


RULES = {
    "B0": ("never", lambda: NeverRule()),
    "B1": ("Z-THRESH v_absmax", lambda: ThresholdRule("v_absmax", 1)),
    "B2": ("Z-DIFF v_jerk_max", lambda: ThresholdRule("v_jerk_max", 1)),
    "B3": ("STDEV(Z) v_std", lambda: ThresholdRule("v_std", 1)),
    "B4": ("G-ZERO v_min", lambda: ThresholdRule("v_min", -1)),
}
