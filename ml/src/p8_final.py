"""
Phase 8 + E7 + E8.
E7 (C6): are the differences real?  McNemar (all windows, hit windows), fold wins, block bootstrap.
Final model (the project spec 8): the E1 candidate, inner search over all 5 folds, refit on all 4,751 windows.
E8: does it fit on a phone?  File size and time per window.
"""
import json, os, platform, time
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, roc_auc_score

from common import (CLASSES, FEATURES_ALL, FOLDS, RESULTS, ROOT, SEED, _inner, load_clean, make_pipe,
                    md_table, predict_all, summarize, threshold_for_recall)
from baselines import ThresholdRule
from models import SPECS
from e1_table import M, OOF, INFO, mcnemar, fold_wins, block_bootstrap, chosen

d = load_clean()
MODELS = os.path.join(ROOT, "models"); os.makedirs(MODELS, exist_ok=True)

# ---------------------------------------------------------------- E7
OUT7 = os.path.join(RESULTS, "e7"); os.makedirs(OUT7, exist_ok=True)
y = OOF["B1"].label.to_numpy(); hm = y != "normal"
rows = []
for other in ["B1", "B3", "M1", "M4", "M8", "M6"]:
    if other == chosen: continue
    a, b = OOF[chosen].pred.to_numpy(), OOF[other].pred.to_numpy()
    n01, n10, p = mcnemar(a, b, y); h01, h10, ph = mcnemar(a[hm], b[hm], y[hm])
    lo, hi, share = block_bootstrap(chosen, other)
    rows.append({"comparison": f"{INFO[chosen]['name']} vs {INFO[other]['name']}",
                 "macro-F1": f"{M[chosen]['macro_f1']:.3f} vs {M[other]['macro_f1']:.3f}",
                 "McNemar all windows": f"{n01} vs {n10}, p = {p:.3g}", "McNemar hit windows": f"{h01} vs {h10}, p = {ph:.3g}",
                 "fold wins": f"{fold_wins(chosen, other)}/5", "bootstrap 95 % CI of difference": f"[{lo:+.3f}, {hi:+.3f}]",
                 "ahead in resamples": f"{100*share:.0f} %"})
md7 = f"""# E7: are the differences real? (C6)

**Answer:** see the rows. "Better" needs McNemar p < 0.05 **and** ≥ 4/5 fold wins; the bootstrap interval (resampling the 88 recording segments) must also exclude 0 to be convincing. Overlapping windows make McNemar p-values too small, so fold wins and the bootstrap are the safer evidence.

McNemar "a vs b" = windows only the first model gets right vs windows only the second gets right.

{md_table(rows, list(rows[0]))}
"""
open(os.path.join(OUT7, "table.md"), "w").write(md7); print(md7, flush=True)

# ---------------------------------------------------------------- final model
spec = SPECS[chosen]
scored = []
for params in spec["grid"]:
    sc, y_in, s_in = _inner(spec, params, d); scored.append((round(sc, 3), params, y_in, s_in))
best = max(range(len(scored)), key=lambda i: (scored[i][0], -i))
inner_f1, params, y_in, s_in = scored[best]
thr80 = threshold_for_recall(y_in != "normal", s_in)
final = spec["make"](**params).fit(d, d.label)
path = os.path.join(MODELS, "final_model.joblib"); joblib.dump(final, path)
lr = final.steps[-1][1]
coef = pd.DataFrame(lr.coef_, index=lr.classes_, columns=FEATURES_ALL).T.round(3)
spec_json = {"model": INFO[chosen]["name"], "params": params, "inner_macro_f1_all_folds": inner_f1,
             "features_in_order": FEATURES_ALL, "log1p_features": final.named_steps["log"].log_features,
             "then": "StandardScaler (fitted, inside the joblib pipeline)", "classes": list(lr.classes_),
             "hit_score": "p(pothole) + p(speed_bump)", "threshold_80pct_hit_recall": thr80,
             "window": "2.5 s at 50 Hz (125 samples), new window every 0.5 s", "seed": SEED,
             "versions": {"python": platform.python_version(), "scikit-learn": sklearn.__version__, "numpy": np.__version__, "pandas": pd.__version__}}
json.dump(spec_json, open(os.path.join(MODELS, "feature_spec.json"), "w"), indent=1, default=str)
coef.to_csv(os.path.join(MODELS, "coefficients.csv"))
print("final:", params, inner_f1, flush=True)

# ---------------------------------------------------------------- E8
OUT8 = os.path.join(RESULTS, "e8"); os.makedirs(OUT8, exist_ok=True)
size_kb = os.path.getsize(path) / 1024
X1000 = d.sample(1000, random_state=SEED)
reps = []
for _ in range(20):
    t = time.perf_counter(); final.predict_proba(X1000); reps.append((time.perf_counter() - t) / 1000 * 1000)
single = []
for i in range(300):
    row = X1000.iloc[[i % 1000]]; t = time.perf_counter(); final.predict_proba(row); single.append((time.perf_counter() - t) * 1000)
raw_ops = len(FEATURES_ALL) * 3 * 2  # multiply-adds of the linear layer
md8 = f"""# E8: does it fit on a phone? (proposal constraint)

**Answer:** yes, by a wide margin. Budget: < 1 MB and < 1 ms of model time per window (a window arrives every 0.5 s).

| measure | value |
|---|---|
| model file (`final_model.joblib`, pipeline incl. scaler) | {size_kb:.1f} KB |
| model time per window, batch of 1,000 (median of 20 runs) | {np.median(reps):.4f} ms |
| one call with one window (median / 95th percentile of 300) | {np.median(single):.3f} / {np.percentile(single, 95):.3f} ms |
| arithmetic of the model itself | {len(FEATURES_ALL)} log/scale steps + {raw_ops // 2} multiply-adds + softmax over 3 classes |

The single-call time is mostly scikit-learn's per-call overhead; on the phone the model is 3 × 16 weights + 3 biases, which can be written out in a few lines of code. Laptop: {platform.processor() or platform.machine()}, {os.cpu_count()} cores. Phone latency and battery are measured on the app side.
"""
open(os.path.join(OUT8, "table.md"), "w").write(md8); print(md8, flush=True)

json.dump({"thr80": thr80, "params": params, "size_kb": size_kb}, open(os.path.join(MODELS, "final_meta.json"), "w"), default=str)
