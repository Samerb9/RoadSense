"""Rebuild every result from data/: python run_all.py  (about 1 hour on 2 cores)."""
import subprocess, sys, os
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
steps = [["p1_data_preparation.py"], ["p2_eda.py"],
         ["p3_run_model.py", "B0", "B1", "B2", "B3", "B4", "M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8"],
         ["e1_table.py"], ["e2_imbalance.py"], ["e2_table.py"], ["e3_features.py"], ["e3_table.py"],
         ["e4_bias_variance.py"], ["e5_traps.py"], ["e6_unsupervised.py"], ["p7_error_analysis.py"], ["p8_final.py"]]
inf_steps = [["export_model.py"], ["time_features.py"], ["test_parity.py"]]
for s in steps:
    print(">>", " ".join(s), flush=True)
    subprocess.run([sys.executable] + s, cwd=SRC, check=True, stdout=subprocess.DEVNULL)
INF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "inference")
for s in inf_steps:
    print(">>", " ".join(s), flush=True)
    subprocess.run([sys.executable] + s, cwd=INF, check=True, stdout=subprocess.DEVNULL)
print("done")
