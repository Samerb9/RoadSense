"""
Phase 3 / E1: run one or more models through nested leave-one-fold-out CV and save the out-of-fold predictions.
Usage: python p3_run_model.py B0 B1 M1 ...   (results/e1/<ID>/oof.csv, info.json, metrics.json)
"""
import os
import sys

from common import RESULTS, load_clean, nested_cv, save_run, summarize
from models import SPECS

d = load_clean()
for mid in sys.argv[1:]:
    spec = SPECS[mid]
    print(f"== {spec['name']}", flush=True)
    oof, info = nested_cv(d, spec)
    m = summarize(oof)
    save_run(os.path.join(RESULTS, "e1", mid), oof, info, m)
    print(f"   macro-F1 {m['macro_f1']:.3f} | pothole recall {m['pothole_recall_counts']} | bump recall "
          f"{m['speed_bump_recall_counts']} | false alarms/min {m['false_alarms_per_min']:.2f} | {info['seconds']} s", flush=True)
