"""
E6 (C5, C6): can unsupervised learning find the classes, or at least the hits?
U1 structure: k-means (k = 2..8, elbow + silhouette; k = 3 vs labels with ARI / NMI; Davies-Bouldin), DBSCAN,
agglomerative (Ward) dendrogram on 1,000 windows. Fitted on all windows (exploration).
U2 label-free detector: k-means on the training folds without labels; score = distance to nearest centroid;
hit-vs-normal ROC AUC / average precision on the test fold (leave-one-fold-out). U2b: centroids from normal windows only.
"""
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import dendrogram, linkage
from sklearn.cluster import DBSCAN, KMeans
from sklearn.metrics import (adjusted_rand_score, average_precision_score, davies_bouldin_score,
                             normalized_mutual_info_score, roc_auc_score, silhouette_score)
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from common import FEATURES_ALL, FOLDS, RESULTS, SEED, Log1p, Select, load_clean

OUT = os.path.join(RESULTS, "e6"); os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9,
                     "axes.grid": True, "grid.color": "#e6e6e3", "axes.axisbelow": True})
d = load_clean(); hit = (d.label != "normal").to_numpy()
prep = lambda: Pipeline([("s", Select(FEATURES_ALL)), ("l", Log1p(FEATURES_ALL)), ("z", StandardScaler())])
X = prep().fit_transform(d)
R = {}

# U1: k-means for k = 2..8
km = {}
for k in range(2, 9):
    m = KMeans(k, n_init=10, random_state=SEED).fit(X)
    km[k] = {"inertia": float(m.inertia_), "silhouette": float(silhouette_score(X, m.labels_, sample_size=3000, random_state=SEED)),
             "davies_bouldin": float(davies_bouldin_score(X, m.labels_))}
R["kmeans"] = km
m3 = KMeans(3, n_init=10, random_state=SEED).fit(X)
R["k3_ari"] = float(adjusted_rand_score(d.label, m3.labels_)); R["k3_nmi"] = float(normalized_mutual_info_score(d.label, m3.labels_))
R["k3_crosstab"] = pd.crosstab(m3.labels_, d.label).to_dict()

# DBSCAN: eps from the 10-NN distance (90th percentile = the knee region)
dist = np.sort(NearestNeighbors(n_neighbors=10).fit(X).kneighbors(X)[0][:, -1])
eps = float(np.percentile(dist, 90)); db = DBSCAN(eps=eps, min_samples=10).fit(X); noise = db.labels_ == -1
R["dbscan"] = {"eps": eps, "clusters": int(db.labels_.max() + 1), "noise_share_all": float(noise.mean()),
               "noise_share_normal": float(noise[~hit].mean()), "noise_share_pothole": float(noise[(d.label == "pothole").to_numpy()].mean()),
               "noise_share_bump": float(noise[(d.label == "speed_bump").to_numpy()].mean()),
               "noise_as_hit_detector_precision": float(hit[noise].mean()), "noise_as_hit_detector_recall": float(noise[hit].mean())}

# U2 / U2b: label-free detector inside leave-one-fold-out
scores = {"U2 all training windows": np.zeros(len(d)), "U2b normal training windows only": np.zeros(len(d))}
for f in FOLDS:
    tr, te = (d.fold != f).to_numpy(), (d.fold == f).to_numpy()
    p = prep().fit(d[tr]); Xtr, Xte = p.transform(d[tr]), p.transform(d[te])
    ks = {k: silhouette_score(Xtr, KMeans(k, n_init=5, random_state=SEED).fit_predict(Xtr), sample_size=2000, random_state=SEED) for k in range(2, 9)}
    k = max(ks, key=ks.get)
    for name, rows in [("U2 all training windows", np.ones(tr.sum(), bool)), ("U2b normal training windows only", ~hit[tr])]:
        c = KMeans(k, n_init=10, random_state=SEED).fit(Xtr[rows])
        scores[name][te] = np.min(c.transform(Xte), axis=1)
b1 = d.v_absmax.to_numpy(); oof_m2 = pd.read_csv(os.path.join(RESULTS, "e1", "M2", "oof.csv")).sort_values("row")
R["detector"] = {n: {"auc": float(roc_auc_score(hit, s)), "ap": float(average_precision_score(hit, s))} for n, s in scores.items()}
R["detector"]["B1 rule score (v_absmax)"] = {"auc": float(roc_auc_score(hit, b1)), "ap": float(average_precision_score(hit, b1))}
R["detector"]["M2 logistic regression (supervised)"] = {"auc": float(roc_auc_score(hit, oof_m2.score)), "ap": float(average_precision_score(hit, oof_m2.score))}
R["chance_ap"] = float(hit.mean())
json.dump(R, open(os.path.join(OUT, "numbers.json"), "w"), indent=1, default=str)

# figures
fig, axs = plt.subplots(1, 2, figsize=(9, 3))
ks = list(km); axs[0].plot(ks, [km[k]["inertia"] for k in ks], "-o", ms=3, lw=2, color="#2a78d6"); axs[0].set_title("Elbow: inertia vs k"); axs[0].set_xlabel("k")
axs[1].plot(ks, [km[k]["silhouette"] for k in ks], "-o", ms=3, lw=2, color="#2a78d6"); axs[1].set_title("Silhouette vs k (higher = better separated)"); axs[1].set_xlabel("k")
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig_kmeans_k.png")); plt.close()
rng = np.random.default_rng(SEED); s = rng.choice(len(d), 1000, replace=False)
Z = linkage(X[s], "ward")
fig, ax = plt.subplots(figsize=(9, 3.2)); dendrogram(Z, no_labels=True, color_threshold=0.7 * Z[:, 2].max(), ax=ax)
ax.set_title("Agglomerative clustering (Ward) of 1,000 random windows"); ax.set_ylabel("merge distance"); ax.grid(False)
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig_dendrogram.png")); plt.close()

det = "".join(f"| {n} | {v['auc']:.3f} | {v['ap']:.3f} |\n" for n, v in R["detector"].items())
kt = "".join(f"| {k} | {v['inertia']:.0f} | {v['silhouette']:.3f} | {v['davies_bouldin']:.2f} |\n" for k, v in km.items())
ct = pd.crosstab(m3.labels_, d.label).rename_axis("cluster").to_markdown()
db_ = R["dbscan"]
md = f"""# E6: can unsupervised learning find the classes or the hits? (C5, C6)

**Answer:** no natural 3-group structure matches the labels (k = 3: ARI {R['k3_ari']:.3f}, NMI {R['k3_nmi']:.3f}; 1 = perfect, 0 = chance). But "unusual" windows are often hits: a label-free distance-to-centroid score reaches hit-vs-normal AUC {R['detector']['U2 all training windows']['auc']:.3f}, well above chance but below the B1 rule ({R['detector']['B1 rule score (v_absmax)']['auc']:.3f}) and below supervised logistic regression ({R['detector']['M2 logistic regression (supervised)']['auc']:.3f}). It cannot tell potholes from bumps.

## U1 k-means (all windows, log1p + standardized)
| k | inertia | silhouette | Davies–Bouldin |
|---|---|---|---|
{kt}
k = 3 clusters vs true labels:
{ct}

## DBSCAN (MinPts = 10, ε = {db_['eps']:.2f} from the 10-nearest-neighbour distances)
{db_['clusters']} cluster(s); noise = {100*db_['noise_share_all']:.1f} % of windows: {100*db_['noise_share_normal']:.1f} % of normal, {100*db_['noise_share_pothole']:.1f} % of pothole, {100*db_['noise_share_bump']:.1f} % of bump windows. Read as a hit detector, "noise" has precision {db_['noise_as_hit_detector_precision']:.2f} and recall {db_['noise_as_hit_detector_recall']:.2f}.

## U2 label-free detector (leave-one-fold-out)
| score | hit-vs-normal ROC AUC | average precision (chance {R['chance_ap']:.3f}) |
|---|---|---|
{det}
Figures: fig_kmeans_k.png (elbow, silhouette), fig_dendrogram.png.
"""
open(os.path.join(OUT, "table.md"), "w").write(md); print(md)
