"""E8 addition: the full per-window cost on the laptop = computing the 16 features + running the model.
Writes results/e8/feature_timing.md."""
import json, os, time
import numpy as np, pandas as pd
from features import signals, window_features, COMBINED_COLUMNS as C, WIN, STEP, FEATURES
from export_model import proba_from_export
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
raw = pd.read_csv(os.path.join(HERE, "examples", "recording_example.csv"))
sig = signals(raw[C["t"]], raw[C["acc"]].to_numpy(), raw[C["grav"]].to_numpy(), raw[C["gyro"]].to_numpy())
v, h, g = sig.vert.to_numpy(), sig.horiz.to_numpy(), sig.gyro.to_numpy()
spec = json.load(open(os.path.join(ROOT, "models", "model_export.json")))
ft, mt = [], []
for _ in range(5):
    for s in range(0, len(sig) - WIN, STEP):
        t0 = time.perf_counter(); f = window_features(v[s:s + WIN], h[s:s + WIN], g[s:s + WIN]); t1 = time.perf_counter()
        proba_from_export(spec, [[f[k] for k in FEATURES]]); t2 = time.perf_counter()
        ft.append((t1 - t0) * 1000); mt.append((t2 - t1) * 1000)
md = f"""# E8 addition: full cost per window (laptop, Python)

| step | median | 95th percentile |
|---|---|---|
| compute the 16 features (incl. FFT) | {np.median(ft):.3f} ms | {np.percentile(ft, 95):.3f} ms |
| model from the exported numbers (48 weights) | {np.median(mt):.4f} ms | {np.percentile(mt, 95):.4f} ms |

{len(ft)} windows timed. A new window arrives every 500 ms, so even a phone 10× slower than this laptop would use
about 2 % of the time available. Computing the features costs far more than the model itself. Battery use must be
measured on the phone (sensors running for an hour of driving).
"""
os.makedirs(os.path.join(ROOT, "results", "e8"), exist_ok=True)
open(os.path.join(ROOT, "results", "e8", "feature_timing.md"), "w").write(md); print(md)
