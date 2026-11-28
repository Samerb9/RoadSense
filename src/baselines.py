"""
Non-ML baselines (CLAUDE.md section 7): the classic phone-based pothole rules, mapped onto our window features.

    B0  never                     always "normal" (the accuracy trap)
    B1  Z-THRESH   v_absmax  >= τ  biggest vertical jolt above a limit
    B2  Z-DIFF     v_jerk_max >= τ fastest change between consecutive samples
    B3  STDEV(Z)   v_std     >= τ  overall vertical shaking (main baseline)
    B4  G-ZERO     v_min     <= -τ strong downward drop

Each rule learns, from the training rows only:
  τ  : the cut-off with the best hit-vs-normal F1;
  τ2 : a hit window is "pothole" if h_max >= τ2, else "speed_bump" (best balanced accuracy on training hits).
The ranking score (for AP and the 80%-recall threshold) is the feature itself (negated for "<=" rules).
They plug into src.cv.run_lofo like any scikit-learn classifier.
"""
import numpy as np

try:
    from src.config import CLASSES
except ImportError:
    from config import CLASSES

POTHOLE_FEATURE = "h_max"


def best_f1_threshold(score, is_hit):
    """Cut-off t maximizing F1 of 'score >= t' for hit vs normal. Ties -> the higher cut-off (fewer alarms)."""
    score, is_hit = np.asarray(score, float), np.asarray(is_hit, bool)
    order = np.argsort(-score, kind="mergesort")
    s, h = score[order], is_hit[order]
    tp = np.cumsum(h)
    n_pred = np.arange(1, len(s) + 1)
    last = np.r_[s[1:] != s[:-1], True]            # evaluate only at the end of each run of equal values
    f1 = 2 * tp[last] / (h.sum() + n_pred[last])
    return float(s[last][int(np.argmax(f1))]), float(f1.max())


def best_balanced_threshold(x_bump, x_pothole):
    """Cut-off t2: 'pothole if x >= t2' with the best balanced accuracy (mean of bump and pothole recall)."""
    x_bump, x_pothole = np.sort(np.asarray(x_bump, float)), np.sort(np.asarray(x_pothole, float))
    if len(x_bump) == 0 or len(x_pothole) == 0:
        return float("inf") if len(x_pothole) == 0 else float("-inf"), float("nan")
    cand = np.unique(np.r_[x_bump, x_pothole, np.inf])
    bump_rec = np.searchsorted(x_bump, cand, side="left") / len(x_bump)            # bumps below t2
    pot_rec = 1 - np.searchsorted(x_pothole, cand, side="left") / len(x_pothole)    # potholes at or above t2
    bal = (bump_rec + pot_rec) / 2
    i = int(np.argmax(bal))
    return float(cand[i]), float(bal[i])


class ThresholdRule:
    """Hit if feature >= τ (direction '>=') or feature <= τ (direction '<='); then pothole vs bump by h_max >= τ2."""

    def __init__(self, feature, direction=">=", pothole_feature=POTHOLE_FEATURE):
        assert direction in (">=", "<=")
        self.feature, self.direction, self.pothole_feature = feature, direction, pothole_feature
        self.classes_ = np.array(CLASSES)

    def hit_score(self, X):
        x = X[self.feature].to_numpy(float)
        return x if self.direction == ">=" else -x

    def fit(self, X, y):
        y = np.asarray(y)
        hit = y != "normal"
        self.tau_score_, self.train_f1_ = best_f1_threshold(self.hit_score(X), hit)
        hp = X[self.pothole_feature].to_numpy(float)
        self.tau2_, self.train_bal_acc_ = best_balanced_threshold(hp[y == "speed_bump"], hp[y == "pothole"])
        tau = self.tau_score_ if self.direction == ">=" else -self.tau_score_
        self.learned_ = {"tau": round(tau, 5), "rule": f"{self.feature} {self.direction} {tau:.4g}",
                         "tau2_h_max": round(self.tau2_, 5), "train_hit_f1": round(self.train_f1_, 4),
                         "train_bump_vs_pothole_bal_acc": round(self.train_bal_acc_, 4)}
        return self

    def predict(self, X):
        hit = self.hit_score(X) >= self.tau_score_
        pothole = X[self.pothole_feature].to_numpy(float) >= self.tau2_
        return np.where(~hit, "normal", np.where(pothole, "pothole", "speed_bump"))

    def predict_proba(self, X):
        """Rules give no probabilities: one-hot of the predicted class (the ranking uses hit_score instead)."""
        pred = self.predict(X)
        return (pred[:, None] == self.classes_[None, :]).astype(float)


class NeverRule:
    """B0: always 'normal'. Constant score, so it can't rank windows (AP = share of hits)."""

    def __init__(self):
        self.classes_ = np.array(CLASSES)

    def fit(self, X, y):
        self.learned_ = {"rule": "always normal"}
        return self

    def hit_score(self, X):
        return np.zeros(len(X))

    def predict(self, X):
        return np.full(len(X), "normal", dtype=object)

    def predict_proba(self, X):
        p = np.zeros((len(X), len(CLASSES)))
        p[:, CLASSES.index("normal")] = 1
        return p


# id -> (name for tables, factory, feature columns the rule needs)
BASELINES = {
    "b0_never": ("B0 never", NeverRule, ["v_std"]),
    "b1_z_thresh": ("B1 Z-THRESH", lambda: ThresholdRule("v_absmax"), ["v_absmax", POTHOLE_FEATURE]),
    "b2_z_diff": ("B2 Z-DIFF", lambda: ThresholdRule("v_jerk_max"), ["v_jerk_max", POTHOLE_FEATURE]),
    "b3_stdev_z": ("B3 STDEV(Z)", lambda: ThresholdRule("v_std"), ["v_std", POTHOLE_FEATURE]),
    "b4_g_zero": ("B4 G-ZERO", lambda: ThresholdRule("v_min", "<="), ["v_min", POTHOLE_FEATURE]),
}
