"""Helpers shared by the experiment scripts: reuse E1 runs, summarize by setup, write table.md."""
import json
from collections import Counter

import numpy as np

from src.config import RESULTS
from src.metrics import bootstrap_diff, class_report, hit_metrics, markdown_table


def e1_run(key):
    """A saved E1 run (oof, metrics, config), or None."""
    from src.experiments.e1_main import load_run
    return load_run(key)


def _tuplify(v):
    return tuple(v) if isinstance(v, list) else v


def e1_params(key):
    """The hyperparameters E1's nested tuning chose most often across the 6 outer folds."""
    folds = e1_run(key)["config"]["folds"]
    best = Counter(json.dumps(f["params"], sort_keys=True) for f in folds).most_common(1)[0][0]
    return {k: _tuplify(v) for k, v in json.loads(best).items()}


def first_params(grid):
    """The first (simplest) grid point: used when there is no data to tune on."""
    from sklearn.model_selection import ParameterGrid
    return list(ParameterGrid(grid))[0] if grid else {}


def summary(name, oof):
    """One table row: pooled numbers, then each setup that is present in `oof`."""
    c = class_report(oof.label, oof.pred)
    row = {"method": name, "macro-F1": f"{c['macro_f1']:.3f}", "hit AP": f"{hit_metrics(oof.label, oof.score)['ap']:.3f}"}
    for tag, m in [("S1", oof.fold != 6), ("S2", oof.fold == 6)]:
        g = oof[m]
        if g.empty:
            continue
        pc = class_report(g.label, g.pred)
        p = pc["per_class"]
        row.update({f"{tag} macro-F1": f"{pc['macro_f1']:.3f}",
                    f"{tag} bumps": f"{p['speed_bump']['tp']}/{p['speed_bump']['n_true']}",
                    f"{tag} potholes": f"{p['pothole']['tp']}/{p['pothole']['n_true']}",
                    f"{tag} false alarms": f"{p['normal']['n_true'] - p['normal']['tp']}/{p['normal']['n_true']}"})
    return row


def paired_diff(oof_a, oof_b, mask=None):
    """Bootstrap of macro-F1(a) - macro-F1(b) on the same rows; returns 'diff [lo, hi]'."""
    o = oof_a.merge(oof_b[["row_id", "pred"]], on="row_id", suffixes=("", "_b"))
    if mask is not None:
        o = o[mask(o)]
    d = bootstrap_diff(o.label, o.pred, o.pred_b)
    return f"{d['diff']:+.3f} [{d['ci'][0]:+.3f}, {d['ci'][1]:+.3f}]"


def write_table(exp, question, answer, sections):
    """results/<exp>/table.md: question, one-line answer (generated from the numbers), then the tables."""
    out = RESULTS / exp
    out.mkdir(parents=True, exist_ok=True)
    text = [f"# {exp}", "", f"**Question:** {question}", "", f"**Answer:** {answer}", ""]
    for title, body in sections:
        text += [f"## {title}", "", body if isinstance(body, str) else markdown_table(body), ""]
    (out / "table.md").write_text("\n".join(text))
    print("\n".join(text))
    return out
