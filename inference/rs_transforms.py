"""The two custom preprocessing steps inside the saved model pipeline. Keep this file next to predict.py:
the model file needs it to load (scikit-learn pickles refer to these classes by module name)."""
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

LOG_FEATURES = ["v_std", "v_max", "v_absmax", "v_jerk_max", "v_e_0_3", "v_e_3_10", "v_e_10_25",
                "h_std", "h_max", "gyro_std", "gyro_max"]


class Select(BaseEstimator, TransformerMixin):
    """Keep the given feature columns (in order) and return a float array."""
    def __init__(self, features):
        self.features = features

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        return X[self.features].to_numpy(dtype=float)


class Log1p(BaseEstimator, TransformerMixin):
    """log1p on the LOG_FEATURES among the selected columns (stateless, so it cannot leak)."""
    def __init__(self, features, log_features=tuple(LOG_FEATURES)):
        self.features, self.log_features = features, log_features

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        X = np.array(X, dtype=float, copy=True)
        idx = [i for i, f in enumerate(self.features) if f in self.log_features]
        X[:, idx] = np.log1p(X[:, idx])
        return X
