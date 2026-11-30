"""
Phase 2: exploratory data analysis (C3). Question: what do the features look like per class, and which
preparation decisions do they support (log transform, compact set, keep outliers)?
Writes tables and figures to results/02_eda/.
"""
# %%
import json, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import skew
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

from common import FEATURES_ALL, LOG_FEATURES, RESULTS, load_clean

OUT = os.path.join(RESULTS, "02_eda"); os.makedirs(OUT, exist_ok=True)
d = load_clean()
ORDER = ["normal", "speed_bump", "pothole"]
PAL = {"normal": "#2a78d6", "pothole": "#eb6834", "speed_bump": "#1baf7a"}   # fixed categorical order
plt.rcParams.update({"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False, "font.size": 9,
                     "axes.grid": True, "grid.color": "#e6e6e3", "grid.linewidth": 0.6, "axes.axisbelow": True})
T = {}

# %% 1. distribution analysis: summary statistics per class, skewness before / after log1p
summ = d.groupby("label")[FEATURES_ALL].agg(["mean", "median", "std"]).T.unstack(1)
summ = d.groupby("label")[FEATURES_ALL].median().T[ORDER].round(3)
summ.to_csv(os.path.join(OUT, "median_by_class.csv"))
sk = pd.DataFrame({"skew": d[FEATURES_ALL].apply(skew),
                   "skew_after_log1p": [skew(np.log1p(d[f])) if f in LOG_FEATURES else np.nan for f in FEATURES_ALL]},
                  index=FEATURES_ALL).round(2).sort_values("skew", ascending=False)
sk.to_csv(os.path.join(OUT, "skewness.csv"))
T["mode_v_first_sign"] = d.groupby("label").v_first_sign.agg(lambda s: s.mode().iloc[0]).to_dict()

# %% 2. outliers: Z-score and IQR (C3)
hit = (d.label != "normal").to_numpy()
z = (((d[FEATURES_ALL] - d[FEATURES_ALL].mean()) / d[FEATURES_ALL].std()).abs() > 3)
q1, q3 = d[FEATURES_ALL].quantile(.25), d[FEATURES_ALL].quantile(.75)
iqr = (d[FEATURES_ALL] < q1 - 1.5 * (q3 - q1)) | (d[FEATURES_ALL] > q3 + 1.5 * (q3 - q1))
out = pd.DataFrame({lab: {"any |Z|>3": z[d.label == lab].any(axis=1).mean(), "any IQR outlier": iqr[d.label == lab].any(axis=1).mean()}
                    for lab in ORDER}).T.round(3)
out.loc["all"] = [z.any(axis=1).mean().round(3), iqr.any(axis=1).mean().round(3)]
out.to_csv(os.path.join(OUT, "outliers.csv"))

# %% 3. single-feature ROC AUC: hit vs normal, pothole vs bump
def auc(y, x):
    a = roc_auc_score(y, x); return max(a, 1 - a)
hb = d[hit]
aucs = pd.DataFrame({"hit_vs_normal": {f: auc(hit, d[f]) for f in FEATURES_ALL},
                     "pothole_vs_bump": {f: auc(hb.label == "pothole", hb[f]) for f in FEATURES_ALL}}).round(3)
aucs = aucs.sort_values("hit_vs_normal", ascending=False); aucs.to_csv(os.path.join(OUT, "single_feature_auc.csv"))

# %% 4. correlation
corr = d[FEATURES_ALL].corr()
pairs = sorted([(a, b, round(corr.loc[a, b], 3)) for i, a in enumerate(FEATURES_ALL) for b in FEATURES_ALL[i + 1:]
                if abs(corr.loc[a, b]) >= 0.85], key=lambda x: -abs(x[2]))
T["correlated_pairs_ge_0.85"] = pairs

# %% figures
# fig1: label counts overall and per fold (count plot)
fig, ax = plt.subplots(1, 2, figsize=(9, 3.2), gridspec_kw={"width_ratios": [1, 2.2]})
cnt = d.label.value_counts()[ORDER]
ax[0].bar(ORDER, cnt.values, color=[PAL[c] for c in ORDER], width=0.6)
for i, v in enumerate(cnt.values): ax[0].text(i, v + 40, f"{v:,}\n({100*v/len(d):.1f} %)", ha="center", va="bottom", fontsize=8)
ax[0].set_ylim(0, cnt.max() * 1.25); ax[0].set_title("Windows per class (4,751)"); ax[0].set_ylabel("windows")
pf = pd.crosstab(d.fold, d.label)[ORDER]; x = np.arange(len(pf)); w = 0.27
for j, c in enumerate(ORDER):
    ax[1].bar(x + (j - 1) * w, pf[c], w - 0.03, color=PAL[c], label=c)
ax[1].set_xticks(x, [f"fold {f}" for f in pf.index]); ax[1].set_yscale("log"); ax[1].set_ylabel("windows (log scale)")
ax[1].set_title("Every fold contains every class"); ax[1].legend(frameon=False, ncol=3, loc="upper left", bbox_to_anchor=(0, 1.0))
ax[1].set_ylim(10, 5000)
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig1_counts.png")); plt.close()

# fig2: violin plots of every feature by class (log1p where used)
fig, axs = plt.subplots(4, 4, figsize=(11, 9.5))
for a, f in zip(axs.ravel(), aucs.index):
    v = np.log1p(d[f]) if f in LOG_FEATURES else d[f]
    sns.violinplot(x=d.label, y=v, order=ORDER, hue=d.label, palette=PAL, ax=a, inner="quartile", cut=0, linewidth=0.7,
                   density_norm="width", legend=False)
    a.set_title(f"{f}{'  (log1p)' if f in LOG_FEATURES else ''}\nAUC hit {aucs.loc[f,'hit_vs_normal']:.2f} | pot-bump {aucs.loc[f,'pothole_vs_bump']:.2f}", fontsize=8)
    a.set_xlabel(""); a.set_ylabel(""); a.tick_params(labelsize=7)
fig.suptitle("Each feature by class (sorted by hit-vs-normal AUC). Hits separate from normal; potholes and bumps overlap", fontsize=10)
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig2_violins.png")); plt.close()

# fig3: box plots of 4 key features (raw scale, shows the outliers)
key = ["v_absmax", "v_std", "h_std", "v_e_10_25"]
fig, axs = plt.subplots(1, 4, figsize=(11, 3))
for a, f in zip(axs, key):
    sns.boxplot(x=d.label, y=d[f], order=ORDER, hue=d.label, palette=PAL, ax=a, fliersize=1.5, linewidth=0.7, legend=False)
    a.set_title(f); a.set_xlabel(""); a.set_ylabel("")
fig.suptitle("Box plots: the points beyond the whiskers (IQR outliers) are mostly potholes and bumps, so they are kept", fontsize=10)
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig3_boxplots.png")); plt.close()

# fig4: correlation heat map (diverging, gray-free midpoint at 0)
fig, ax = plt.subplots(figsize=(8, 6.8))
sns.heatmap(corr, cmap="RdBu_r", vmin=-1, vmax=1, center=0, annot=True, fmt=".2f", annot_kws={"size": 6}, ax=ax,
            cbar_kws={"label": "Pearson r"}, linewidths=0.5, linecolor="white")
ax.set_title("Correlation between features: dropped from the compact set: h_max, gyro_max, v_max")
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig4_correlation.png")); plt.close()

# fig5: pair plot of 5 key features (log1p)
pp = d[["v_absmax", "v_std", "h_std", "gyro_std", "v_e_10_25", "label"]].copy()
for f in pp.columns[:-1]: pp[f] = np.log1p(pp[f])
g = sns.pairplot(pp.sample(frac=1, random_state=490), hue="label", hue_order=ORDER, palette=PAL, plot_kws={"s": 5, "alpha": 0.5, "linewidth": 0},
                 diag_kind="kde", diag_kws={"common_norm": False}, height=1.7)
g.figure.suptitle("Pair plot (log1p): hits spread away from normal, potholes and bumps mix", y=1.02, fontsize=10)
g.savefig(os.path.join(OUT, "fig5_pairplot.png")); plt.close("all")

# fig6: PCA and LDA (pictures only)
Xs = StandardScaler().fit_transform(np.c_[np.log1p(d[LOG_FEATURES]), d[[f for f in FEATURES_ALL if f not in LOG_FEATURES]]])
pca = PCA(random_state=490).fit(Xs); P = pca.transform(Xs)[:, :2]
lda = LinearDiscriminantAnalysis(n_components=2).fit(Xs, d.label); L = lda.transform(Xs)
T["pca_explained_variance"] = pca.explained_variance_ratio_.round(3).tolist()
T["pca_components_for_95pct"] = int(np.searchsorted(np.cumsum(pca.explained_variance_ratio_), 0.95) + 1)
fig, ax = plt.subplots(1, 2, figsize=(10, 4))
for c in ORDER:  # normal first so hits draw on top
    m = (d.label == c).to_numpy()
    ax[0].scatter(P[m, 0], P[m, 1], s=4, alpha=0.45 if c == "normal" else 0.8, color=PAL[c], label=c, linewidths=0)
    ax[1].scatter(L[m, 0], L[m, 1], s=4, alpha=0.45 if c == "normal" else 0.8, color=PAL[c], label=c, linewidths=0)
ev = pca.explained_variance_ratio_
ax[0].set_title(f"PCA (unsupervised): PC1 {100*ev[0]:.0f} %, PC2 {100*ev[1]:.0f} % of variance")
ax[0].set_xlabel("PC1"); ax[0].set_ylabel("PC2")
ax[1].set_title("LDA (uses the labels, C − 1 = 2 axes)"); ax[1].set_xlabel("LD1"); ax[1].set_ylabel("LD2")
ax[0].legend(frameon=False, markerscale=3)
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig6_pca_lda.png")); plt.close()

# fig7: skewness before / after log1p
s2 = sk.dropna()
fig, ax = plt.subplots(figsize=(7, 3.2)); y = np.arange(len(s2))
ax.barh(y + 0.2, s2["skew"], 0.38, color="#2a78d6", label="raw"); ax.barh(y - 0.2, s2["skew_after_log1p"], 0.38, color="#86b6ef", label="after log1p")
ax.set_yticks(y, s2.index); ax.invert_yaxis(); ax.axvline(0, color="#999", lw=0.8); ax.set_xlabel("skewness")
ax.set_title("log1p removes most of the right skew (gyro_std stays at 2.3)"); ax.legend(frameon=False)
plt.tight_layout(); plt.savefig(os.path.join(OUT, "fig7_skewness.png")); plt.close()

json.dump(T, open(os.path.join(OUT, "eda_numbers.json"), "w"), indent=1, default=str)

# %% summary
md = f"""# EDA (Phase 2, C3)

**Question:** what do the features look like per class, and which preparation decisions do they support?
**Answer:** hits stand apart from normal road on almost every motion feature (best single-feature AUC {aucs.hit_vs_normal.max():.3f}), but potholes and bumps look alike (best {aucs.pothole_vs_bump.max():.3f}). The features are right-skewed (log1p fixes most), several pairs are almost duplicates (compact set), and the outliers are the hits (kept).

## Skewness (fig7)
{sk.to_markdown()}

## Outliers (share of windows with at least one outlying feature; fig3)
{out.to_markdown()}

Most hit windows are outliers, so removing outliers (a C3 option) would delete the potholes: **outliers are kept**.

## Single-feature ROC AUC (fig2)
{aucs.to_markdown()}

## Correlated pairs |r| ≥ 0.85 (fig4)
""" + "".join(f"- {a} – {b}: {r}\n" for a, b, r in pairs) + f"""
→ the compact set drops `h_max`, `gyro_max`, `v_max`.

## Median per class
{summ.to_markdown()}

## Dimensionality (fig6)
16 features for 4,751 windows is low-dimensional. PCA: PC1 + PC2 explain {100*sum(T['pca_explained_variance'][:2]):.0f} % of the variance; {T['pca_components_for_95pct']} components are needed for 95 %. In the PCA picture the hits sit toward high PC1 (stronger motion) but overlap the normal cloud; even LDA, which uses the labels, separates potholes from bumps only partly.

## Figures
fig1 counts · fig2 violins · fig3 box plots · fig4 correlation · fig5 pair plot · fig6 PCA/LDA · fig7 skewness

## What we learned
1. Use macro-F1 and class weights (85.5 % normal).
2. log1p then standardize for distance and gradient models; trees need neither.
3. Keep outliers; drop one feature of each near-duplicate pair in the compact set.
4. Expect most errors between pothole and bump.
"""
open(os.path.join(OUT, "eda_summary.md"), "w").write(md)
print(md)
