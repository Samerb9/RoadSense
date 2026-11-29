"""
Figures for the report (150 dpi PNG, axis labels with units, counts shown where they matter).

    plot_confusion(cm, "M5 random forest", path)
    plot_pr_curves({"B3 STDEV(Z)": (y, score), "M5": (y, p_hit)}, path, baseline="B3 STDEV(Z)")
    plot_per_fold(metrics.per_fold(oof), "M5", path)
    plot_importance(grouped_importance_dict, "M5", path)
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import average_precision_score, precision_recall_curve

try:
    from src.config import CLASSES, COLORS, RECALL_TARGET
except ImportError:
    from config import CLASSES, COLORS, RECALL_TARGET

DPI = 150
INK, MUTED, GRID = "#1f1f1e", "#6b6a64", "#e4e3de"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]  # fixed order
BASELINE_COLOR = "#55544f"
BLUES = ["#f4f8fd", "#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
LABELS = {"normal": "normal", "speed_bump": "speed bump", "pothole": "pothole"}

# features that measure the same thing are grouped, so importance isn't split between correlated copies
FEATURE_GROUPS = {
    "vertical amplitude": ["v_std", "v_max", "v_min", "v_absmax"],
    "vertical shape": ["v_kurt", "v_skew", "v_first_sign"],
    "vertical jerk": ["v_jerk_max"],
    "vertical frequency bands": ["v_e_0_3", "v_e_3_10", "v_e_10_25"],
    "peak timing": ["peak_gap_s"],
    "horizontal": ["h_std", "h_max"],
    "rotation (gyro)": ["gyro_std", "gyro_max"],
}


def _style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(MUTED)
    ax.tick_params(colors=MUTED, labelcolor=INK)
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _save(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def plot_confusion(cm, title, path, classes=CLASSES):
    """Pooled confusion matrix with counts; shading = share of the true class (row)."""
    cm = np.asarray(cm)
    share = cm / np.maximum(cm.sum(axis=1, keepdims=True), 1)
    fig, ax = plt.subplots(figsize=(4.6, 3.9))
    cmap = matplotlib.colors.ListedColormap(BLUES)
    ax.imshow(share, cmap=cmap, vmin=0, vmax=1)
    for i in range(len(classes)):
        for j in range(len(classes)):
            ax.text(j, i, f"{cm[i, j]}\n{share[i, j]:.0%}", ha="center", va="center", fontsize=10,
                    color="white" if share[i, j] > 0.55 else INK)
    names = [LABELS[c] for c in classes]
    ax.set_xticks(range(len(classes)), names)
    ax.set_yticks(range(len(classes)), [f"{n}\n(n={cm[i].sum()})" for i, n in enumerate(names)])
    ax.set_xlabel("Predicted class")
    ax.set_ylabel("True class")
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    return _save(fig, path)


def _draw_pr(ax, curves, baseline=None, points=None, recall_target=RECALL_TARGET, legend=True):
    """Draw PR curves on one axis. points: {name: (recall, precision, label)} markers (e.g. a learned threshold)."""
    k, h = 0, None
    colors = {}
    for name, (y, score) in curves.items():
        h = np.asarray(y) != "normal"
        p, r, _ = precision_recall_curve(h, score)
        ap = average_precision_score(h, score)
        if name == baseline:
            colors[name] = BASELINE_COLOR
            ax.plot(r, p, color=BASELINE_COLOR, lw=2, ls="--", label=f"{name}  AP {ap:.2f}")
        else:
            colors[name] = SERIES[k % len(SERIES)]
            ax.plot(r, p, color=colors[name], lw=2, label=f"{name}  AP {ap:.2f}")
            k += 1
    for name, (r, p, label) in (points or {}).items():
        ax.plot([r], [p], "o", ms=8, color=colors.get(name, INK), markeredgecolor="white", markeredgewidth=2, zorder=5)
        right = r > 0.6
        ax.annotate(label, (r, p), xytext=(-10 if right else 10, 12), textcoords="offset points",
                    ha="right" if right else "left", fontsize=7.5, color=INK,
                    bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "none", "alpha": 0.85})
    chance = float(h.mean())
    ax.axhline(chance, color=MUTED, lw=1, ls=":", label=f"chance  {chance:.2f}")
    ax.axvline(recall_target, color=MUTED, lw=1, ls=(0, (1, 3)))
    ax.text(recall_target, 1.065, f"{recall_target:.0%} recall", ha="center", fontsize=8, color=MUTED)
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Hit recall (share of bumps and potholes caught)")
    _style(ax)
    if legend:
        ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(1.01, 1))


def plot_pr_curves(curves, path, baseline=None, title="Hit vs normal: precision-recall (pooled out-of-fold)",
                   recall_target=RECALL_TARGET, points=None):
    """
    curves: {name: (y_labels, score)}. The baseline (e.g. "B3 STDEV(Z)") is drawn dashed and gray.
    Average precision in the legend; the dotted line is chance (share of hit windows).
    """
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    _draw_pr(ax, curves, baseline, points, recall_target)
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=16)
    ax.set_ylabel("Precision (share of alerts that are real hits)")
    return _save(fig, path)


def plot_pr_panels(panels, path, baseline=None, title=None, recall_target=RECALL_TARGET):
    """Side-by-side PR panels: {panel title: curves}. Each panel has its own legend (AP differs per panel)."""
    fig, axes = plt.subplots(1, len(panels), figsize=(5.2 * len(panels), 4.4), sharey=True)
    for ax, (t, curves) in zip(np.atleast_1d(axes), panels.items()):
        _draw_pr(ax, curves, baseline, None, recall_target, legend=False)
        ax.legend(frameon=False, fontsize=8, loc="upper right")
        ax.set_title(t, loc="left", fontsize=10, color=INK, pad=16)
    np.atleast_1d(axes)[0].set_ylabel("Precision (share of alerts that are real hits)")
    if title:
        fig.suptitle(title, x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    return _save(fig, path)


def plot_per_fold(rows, title, path, classes=("speed_bump", "pothole")):
    """Per-fold recall bars for the hit classes, each labeled with its count (caught/total). Empty = class absent."""
    folds = [r["fold"] for r in rows]
    x = np.arange(len(folds))
    w = 0.38
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    for i, c in enumerate(classes):
        off = (i - (len(classes) - 1) / 2) * (w + 0.02)
        for xi, r in zip(x, rows):
            n, k = r[f"{c}_n"], r[f"{c}_caught"]
            if n == 0:
                ax.text(xi + off, 0.02, "–", ha="center", fontsize=9, color=MUTED)
                continue
            ax.bar(xi + off, k / n, width=w, color=COLORS[c])
            ax.text(xi + off, k / n + 0.02, f"{k}/{n}", ha="center", fontsize=8, color=INK)
    ax.set_xticks(x, [f"fold {f}" for f in folds])
    ax.set_ylim(0, 1.12)
    ax.set_ylabel("Recall (caught / total)")
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    _style(ax)
    ax.grid(axis="x", visible=False)
    handles = [matplotlib.patches.Patch(color=COLORS[c], label=LABELS[c]) for c in classes]
    ax.legend(handles=handles, frameon=False, fontsize=8, loc="lower right", bbox_to_anchor=(1, 1.0), ncol=len(classes))
    return _save(fig, path)


def plot_importance(importance, title, path, xlabel="Drop in macro-F1 when the group is shuffled"):
    """Horizontal bars of grouped importance {group: value} (or {group: (mean, std)}), largest on top."""
    items = [(g, v if isinstance(v, (tuple, list)) else (v, 0.0)) for g, v in importance.items()]
    items.sort(key=lambda t: t[1][0])
    fig, ax = plt.subplots(figsize=(6.0, 0.45 * len(items) + 1.0))
    y = np.arange(len(items))
    means, stds = [m for _, (m, _) in items], [s for _, (_, s) in items]
    ax.barh(y, means, height=0.6, color=SERIES[0], xerr=stds, error_kw={"ecolor": MUTED, "elinewidth": 1, "capsize": 2})
    for yi, m, sd in zip(y, means, stds):
        ax.text(max(m, 0) + sd, yi, f"  {m:.3f}", va="center", fontsize=8, color=INK)
    ax.set_xlim(right=max(m + sd for m, sd in zip(means, stds)) * 1.18 or 1)
    ax.set_yticks(y, [g for g, _ in items])
    ax.set_xlabel(xlabel)
    ax.set_title(title, loc="left", fontsize=11, color=INK)
    _style(ax)
    ax.grid(axis="y", visible=False)
    return _save(fig, path)
