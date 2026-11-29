"""
Phase 6: the final model.

    python -m src.train_final

1. Apply the selection rule fixed before E1 (NOTES.md, Decisions) to E1, and check the E7 budget.
2. Choose hyperparameters with the same leave-one-fold-out tuning, now over all 6 folds (pooled macro-F1).
3. Refit on all rows (real + synthetic) and save models/final_model.joblib.
4. models/feature_spec.json: feature order, units and definitions, window timing, classes, threshold, versions.
5. models/model_card.md, with every number read from results/.
"""
import json
import platform
import re

import joblib
import numpy as np
import sklearn
from sklearn.model_selection import ParameterGrid

from src.config import CLASSES, MODELS, RECALL_TARGET, RESULTS, SEED, STEP_S, WINDOW_S, SAMPLE_HZ
from src.cv import _inner_oof, git_commit
from src.experiments.e1_main import METHODS, choose_model, load_run
from src.features import FEATURE_DOC
from src.metrics import bootstrap_diff, class_report, macro_f1, metrics_at_threshold, threshold_for_recall
from src.prepare import load

E7_TABLE = RESULTS / "e7_constraint" / "table.md"


def e7_row(name):
    """The E7 table row of a method, as a dict (read from table.md)."""
    lines = [l for l in E7_TABLE.read_text().splitlines() if l.startswith("|")]
    head = [c.strip() for c in lines[0].strip("|").split("|")]
    for l in lines[2:]:
        cells = [c.strip() for c in l.strip("|").split("|")]
        if cells[0] == name:
            return dict(zip(head, cells))
    return None


def main():
    df = load()
    runs = {k: r for k in METHODS if (r := load_run(k)) is not None}
    key, why = choose_model(runs)
    name, make, feats, grid, prep = METHODS[key]
    e7 = e7_row(name)
    if e7 is None or e7["within budget"] != "yes":
        raise SystemExit(f"{name} is not within the E7 budget; apply the next step of the selection rule by hand.")
    print(f"selected: {name} ({why}); E7: {e7['size (KB)']} KB, {e7['model time ms / window (batch)']} ms/window")

    # tuning over all 6 folds
    scores, oofs = [], []
    for p in ParameterGrid(grid):
        o = _inner_oof(make, p, df, feats, prep, purge=True)
        scores.append(macro_f1(o.label, o.pred))
        oofs.append(o)
        print(f"  {p}: pooled macro-F1 {scores[-1]:.3f}")
    b = int(np.argmax(scores))
    params = list(ParameterGrid(grid))[b]
    thr = threshold_for_recall(oofs[b].label, oofs[b].score, RECALL_TARGET)
    at = metrics_at_threshold(oofs[b].label, oofs[b].score, thr)

    train = prep(df) if prep else df
    model = make(**params).fit(train[feats], train.label.values)
    MODELS.mkdir(exist_ok=True)
    joblib.dump(model, MODELS / "final_model.joblib")
    kb = (MODELS / "final_model.joblib").stat().st_size / 1024

    spec = {
        "model": name, "hyperparameters": params, "selected_because": why,
        "features": feats,
        "feature_units_and_definitions": {f: {"unit": FEATURE_DOC[f][0], "definition": FEATURE_DOC[f][1]} for f in feats},
        "feature_reference_code": "src/features.py (phone_signals, window_features)",
        "window_s": WINDOW_S, "step_s": STEP_S, "sample_hz": SAMPLE_HZ,
        "signals": "vertical = acceleration (without gravity) projected on the unit gravity vector; horizontal = "
                   "magnitude of the rest; gyro = rotation-rate magnitude; resampled to 100 Hz, then pairs averaged to 50 Hz",
        "classes": CLASSES,
        "decision": "use the model's class prediction (predict); p_hit = p_speed_bump + p_pothole ranks windows",
        "p_hit_threshold_80_recall": thr,
        "p_hit_threshold_note": ("learned on pooled out-of-fold predictions over all 6 folds, as planned; it is "
                                 f"{thr:.4g}, i.e. it flags {at['n_alerts']} of {at['n_hits'] + at['n_normal']} windows, "
                                 "because fold 6 (a car and phone unseen in training) gets p_hit near 0 for most hits. "
                                 "Not usable as an alert threshold; kept for transparency."),
        "log1p_columns": [], "scaling": "none (tree model)",
        "training_rows": {"total": len(train), "real": int((train.source == "real").sum()),
                          "synthetic": int((train.source == "synthetic").sum())},
        "file_kb": round(kb, 1), "sklearn_version": sklearn.__version__, "python_version": platform.python_version(),
        "seed": SEED, "git_commit": git_commit(),
    }
    (MODELS / "feature_spec.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False))
    write_model_card(runs, key, name, params, spec, e7, at)
    print(f"saved models/final_model.joblib ({kb:.0f} KB), feature_spec.json, model_card.md")


def _rate(d):
    lo, hi = d["recall_ci"]
    return f"{d['recall']:.2f} ({d['tp']}/{d['n_true']}; 95% {lo:.2f}-{hi:.2f})"


def _prec(d):
    lo, hi = d["precision_ci"]
    return f"{d['precision']:.2f} ({d['tp']}/{d['n_pred']}; 95% {lo:.2f}-{hi:.2f})"


def _section(path, title):
    """The text of one '## title' section of a results markdown file."""
    t = path.read_text()
    m = re.search(rf"## {re.escape(title)}.*?\n\n(.*?)(?=\n## |\Z)", t, re.S)
    return m.group(1).strip() if m else ""


def write_model_card(runs, key, name, params, spec, e7, at):
    m = runs[key]["metrics"]
    b3 = runs["b3_stdev_z"]["metrics"]
    pc, bc = m["classes"]["per_class"], b3["classes"]["per_class"]
    oof = runs[key]["oof"]
    by_setup = {}
    for tag, mask in [("Setup 1", oof.fold != 6), ("Setup 2", oof.fold == 6)]:
        by_setup[tag] = class_report(oof[mask].label, oof[mask].pred)
    n = lambda mask, c: int(((oof.label == c) & mask).sum())
    s1, s2 = oof.fold != 6, oof.fold == 6
    acc_normal = (oof.label == "normal").mean()
    both = oof.merge(runs["b3_stdev_z"]["oof"][["row_id", "pred"]], on="row_id", suffixes=("", "_b3"))
    diff = {}
    for tag, mask in [("Setup 1", both.fold != 6), ("Setup 2", both.fold == 6)]:
        d = bootstrap_diff(both[mask].label, both[mask].pred, both[mask].pred_b3)
        diff[tag] = f"{d['diff']:+.3f} macro-F1 vs the rule (bootstrap 95% {d['ci'][0]:+.3f} to {d['ci'][1]:+.3f})"
    errors = (RESULTS / "error_analysis" / "summary.md").read_text().split("\n\n")[1] \
        if (RESULTS / "error_analysis" / "summary.md").exists() else ""
    e4 = (RESULTS / "e4_cross_setup" / "table.md").read_text()
    e4_answer = re.search(r"\*\*Answer:\*\* (.*)", e4).group(1)
    e6_answer = re.search(r"\*\*Answer:\*\* (.*)", (RESULTS / "e6_leakage" / "table.md").read_text()).group(1)
    e8_answer = re.search(r"\*\*Answer:\*\* (.*)", (RESULTS / "e8_normalization" / "table.md").read_text()).group(1)

    def setup_line(tag):
        c = by_setup[tag]["per_class"]
        return (f"| {tag} | {by_setup[tag]['macro_f1']:.3f} | {_rate(c['speed_bump'])} | {_rate(c['pothole'])} | "
                f"{c['normal']['n_true'] - c['normal']['tp']}/{c['normal']['n_true']} |")

    card = f"""# Model card: RoadSense road-hit classifier

**Model:** {name} (scikit-learn `HistGradientBoostingClassifier`), hyperparameters {params}, class weights
"balanced", seed {SEED}. File `models/final_model.joblib` ({spec['file_kb']} KB), inputs and units in
`models/feature_spec.json`, feature code in `src/features.py`, usage in `src/predict.py`.
Selected by the rule fixed before the experiments: {spec['selected_because']}; within the size and speed budget (E7).

## What it does
Classifies each 2.5 s window of driving (a new window every 0.5 s; phone accelerometer, gravity and gyroscope at
50 Hz, phone fixed in a holder) as `normal`, `speed_bump` or `pothole`, from 16 numbers computed from the window.
It outputs a class and a probability per class; `p_hit` = p(speed bump) + p(pothole) ranks windows.

## Intended use
- **A ranked list of places for people to inspect** (e.g. municipal road crews), never an automatic repair decision.
- **Driver warnings in a car whose own labeled drives were used for training** (see Limits).

## Data
- {spec['training_rows']['total']:,} windows: {spec['training_rows']['real']:,} real and {spec['training_rows']['synthetic']} synthetic
  (augmented copies of real pothole windows, training only).
- Real data: two recording setups, each with a different car and phone. Setup 1 = folds 1-5 ({n(s1, 'normal'):,} normal,
  {n(s1, 'speed_bump')} speed-bump and {n(s1, 'pothole')} pothole windows); Setup 2 = fold 6 ({n(s2, 'normal'):,} normal,
  {n(s2, 'speed_bump')} speed-bump and {n(s2, 'pothole')} pothole windows).
- Cleaned before modeling (EDA report): 78 doubtful normal windows, one duplicate feature and the speed column removed.
- No location data is used by the model.

## How it was evaluated
Leave-one-fold-out over the 6 folds, hyperparameters tuned inside the training folds only (nested), training
windows overlapping a test window removed, test windows real only, all out-of-fold predictions pooled. A random
split would have inflated the score (E6): {e6_answer}

## Performance (pooled out-of-fold, {len(oof):,} real windows)

| | {name} | B3 STDEV(Z) rule |
|---|---|---|
| macro-F1 | {m['classes']['macro_f1']:.3f} | {b3['classes']['macro_f1']:.3f} |
| speed-bump recall | {_rate(pc['speed_bump'])} | {_rate(bc['speed_bump'])} |
| pothole recall | {_rate(pc['pothole'])} | {_rate(bc['pothole'])} |
| pothole precision | {_prec(pc['pothole'])} | {_prec(bc['pothole'])} |
| false alarms (normal windows flagged) | {pc['normal']['n_true'] - pc['normal']['tp']}/{pc['normal']['n_true']} | {bc['normal']['n_true'] - bc['normal']['tp']}/{bc['normal']['n_true']} |
| hit average precision | {m['hit']['ap']:.3f} | {b3['hit']['ap']:.3f} |

Overall it ties with the one-feature rule (difference {m['classes']['macro_f1'] - b3['classes']['macro_f1']:+.3f}, bootstrap
interval includes 0): it raises fewer false alarms, but **the rule finds more potholes** ({bc['pothole']['tp']}/{bc['pothole']['n_true']} vs
{pc['pothole']['tp']}/{pc['pothole']['n_true']}), almost all of the difference on the unseen setup. **By setup:**

| setup | macro-F1 | speed-bump recall | pothole recall | false alarms |
|---|---|---|---|---|
{setup_line('Setup 1')}
{setup_line('Setup 2')}

- **Setup 1** (the model had seen this car and phone): {diff['Setup 1']}, with fewer false alarms.
- **Setup 2** (the model had only seen Setup 1): {diff['Setup 2']}; it finds almost no hits. Cross-setup test (E4): {e4_answer}
  A label-free per-setup calibration does not fix it (E8): {e8_answer}

**Alert threshold.** The planned 80%-recall threshold, learned on out-of-fold predictions, is
{spec['p_hit_threshold_80_recall']:.4g}: it would flag {at['n_alerts']} of {at['n_hits'] + at['n_normal']} windows. It is not usable; use the class
prediction instead.

## Size and speed (E7)
{e7['size (KB)']} KB; {e7['model time ms / window (batch)']} ms of model time per window and {e7['single call ms: median']} ms for one
scikit-learn call on a laptop ({e7['what it stores']}). A window arrives every 500 ms.

## Known failure modes (error analysis)
{errors}

Details: `results/error_analysis/summary.md` (missed small bumps and slow crossings in Setup 1; false alarms at a few
places that jolt the car on every pass and are probably unlabeled road features).

## When NOT to use it
- **On a car or phone it was not trained on** without first collecting and labeling drives from that car and phone:
  on the unseen setup it found almost no hits (above).
- Other vehicle types (trucks, motorbikes, buses), very different speeds, or roads unlike the training drives
  (the Setup-1 potholes were crossed slowly; Setup 1 has only {n(s1, 'pothole')} real pothole windows).
- With the phone loose, in a pocket or in a hand: the features assume a phone fixed in a holder.
- As an automatic decision to repair, close or reroute: it misses most potholes on an unseen setup and raises false
  alarms at unlabeled jolts; a person must check.
- To estimate pothole depth or damage: it was never trained for that.

## Responsible use
- **Privacy:** the model needs no location; the app decides whether to attach GPS to an alert.
- **Errors have costs:** missed potholes can damage cars; false alarms waste crews' time and annoy drivers. Report
  both with counts, never accuracy alone (always predicting "normal" is {acc_normal:.0%} accurate).
- **Human oversight:** the output is a ranked suggestion list.

Reproduce: `python -m src.run_all` then `python -m src.train_final` (seed {SEED}, scikit-learn {spec['sklearn_version']}).
"""
    (MODELS / "model_card.md").write_text(card)


if __name__ == "__main__":
    main()
