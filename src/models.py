"""
The ML models M1-M8 (CLAUDE.md section 8; M8, a small neural network, was added after E1). Each entry gives what src.cv.run_lofo needs:

    MODELS[id] = (name, make_model, features, grid, prep_train)

make_model(**params) builds a fresh scikit-learn Pipeline; `grid` is tuned by the nested inner
leave-one-fold-out; `prep_train` (only KNN) changes the training rows of every training step.
All models use class weights (except KNN, which has none and is undersampled instead) and SEED.
Grids list the simplest values first, because the first grid point wins ties.
"""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

try:
    from src.config import SEED
    from src.prepare import FEATURES, FEATURES_COMPACT, LOG_FEATURES
except ImportError:
    from config import SEED
    from prepare import FEATURES, FEATURES_COMPACT, LOG_FEATURES


def _scaled(clf, feats):
    """log1p on the heavy-tailed features, then standardize (fit on training rows only, inside the Pipeline)."""
    log_cols = [c for c in LOG_FEATURES if c in feats]
    pre = ColumnTransformer([("log", FunctionTransformer(np.log1p), log_cols)], remainder="passthrough")
    return Pipeline([("log", pre), ("scale", StandardScaler()), ("clf", clf)])


def undersample_normals(train_df, ratio=5, seed=SEED):
    """Keep every hit row and at most `ratio` normal rows per hit row (training rows only; for KNN)."""
    hits = train_df[train_df.label != "normal"]
    normal = train_df[train_df.label == "normal"]
    n = min(len(normal), ratio * len(hits))
    return pd.concat([hits, normal.sample(n=n, random_state=seed)]).sort_index()


def m1_tree3(min_samples_leaf=20):
    return Pipeline([("clf", DecisionTreeClassifier(max_depth=3, min_samples_leaf=min_samples_leaf,
                                                    class_weight="balanced", random_state=SEED))])


def m2_tree(max_depth=3, min_samples_leaf=20):
    return Pipeline([("clf", DecisionTreeClassifier(max_depth=max_depth, min_samples_leaf=min_samples_leaf,
                                                    class_weight="balanced", random_state=SEED))])


def m3_svm(C=1.0, gamma="scale"):
    return _scaled(SVC(kernel="rbf", C=C, gamma=gamma, class_weight="balanced", probability=True,
                       random_state=SEED), FEATURES_COMPACT)


def m4_knn(n_neighbors=15, weights="uniform"):
    return _scaled(KNeighborsClassifier(n_neighbors=n_neighbors, weights=weights), FEATURES_COMPACT)


def m5_forest(max_depth=8, min_samples_leaf=5, max_features="sqrt"):
    return Pipeline([("clf", RandomForestClassifier(n_estimators=300, max_depth=max_depth,
                                                    min_samples_leaf=min_samples_leaf, max_features=max_features,
                                                    class_weight="balanced_subsample", n_jobs=-1,
                                                    random_state=SEED))])


def m6_logreg(C=0.01):
    return _scaled(LogisticRegression(C=C, class_weight="balanced", max_iter=2000, random_state=SEED),
                   FEATURES_COMPACT)


def m7_hgb(max_depth=3, learning_rate=0.05):
    return Pipeline([("clf", HistGradientBoostingClassifier(max_depth=max_depth, learning_rate=learning_rate,
                                                            class_weight="balanced", random_state=SEED))])


def m8_mlp(hidden_layer_sizes=(16,), alpha=0.1):
    """
    Small neural network (multi-layer perceptron), added after E1 on request ("did you try a neural network?").
    MLPClassifier has no class weights, so normal rows are undersampled like KNN. Early stopping holds out 15% of
    the training rows (never test rows) to decide when to stop.
    """
    return _scaled(MLPClassifier(hidden_layer_sizes=hidden_layer_sizes, alpha=alpha, early_stopping=True,
                                 validation_fraction=0.15, n_iter_no_change=20, max_iter=2000,
                                 random_state=SEED), FEATURES_COMPACT)


MODELS = {
    "m1_tree_depth3": ("M1 decision tree (depth 3)", m1_tree3, FEATURES,
                       {"min_samples_leaf": [20, 10, 5]}, None),
    "m2_tree_tuned": ("M2 decision tree (tuned)", m2_tree, FEATURES,
                      {"max_depth": [3, 5, 8, None], "min_samples_leaf": [20, 10, 5, 1]}, None),
    "m3_svm_rbf": ("M3 SVM (RBF)", m3_svm, FEATURES_COMPACT,
                   {"C": [0.3, 1, 3, 10], "gamma": ["scale", 0.03, 0.1]}, None),
    "m4_knn": ("M4 KNN", m4_knn, FEATURES_COMPACT,
               {"n_neighbors": [15, 9, 5, 3], "weights": ["uniform", "distance"]}, undersample_normals),
    "m5_random_forest": ("M5 random forest", m5_forest, FEATURES,
                         {"max_depth": [8, None], "min_samples_leaf": [5, 3, 1], "max_features": ["sqrt", 0.5]}, None),
    "m6_logreg": ("M6 logistic regression", m6_logreg, FEATURES_COMPACT,
                  {"C": [0.01, 0.1, 1, 10]}, None),
    "m7_hgb": ("M7 gradient boosting", m7_hgb, FEATURES,
               {"max_depth": [3, None], "learning_rate": [0.05, 0.1]}, None),
    "m8_mlp": ("M8 small neural network (MLP)", m8_mlp, FEATURES_COMPACT,
               {"alpha": [0.1, 0.01, 0.001], "hidden_layer_sizes": [(16,), (32,), (32, 16)]}, undersample_normals),
}
