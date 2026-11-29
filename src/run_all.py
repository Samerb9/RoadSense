"""
Regenerate every result from the dataset, in order (takes about an hour on 2 CPU cores):
    python -m src.run_all
E1 must run first: the other experiments reuse its saved predictions and chosen hyperparameters.
"""
import time

from src import error_analysis, report, train_final
from src.experiments import (e1_main, e2_synthetic, e4_cross_setup, e5_features, e6_leakage, e7_constraint,
                             e8_normalization)

STEPS = [("E1 main comparison", e1_main.main), ("E2 synthetic ablation", e2_synthetic.main),
         ("E4 cross-setup", e4_cross_setup.main), ("E5 features", e5_features.main),
         ("E6 leakage demonstration", e6_leakage.main), ("E7 constraint", e7_constraint.main),
         ("E8 per-setup normalization", e8_normalization.main),
         ("Error analysis (raw traces only if data/raw/ holds the recordings)", error_analysis.main),
         ("Final model and model card", train_final.main),
         ("Final tables and figures", report.main)]


def main():
    for name, step in STEPS:
        t0 = time.time()
        print(f"\n######## {name}")
        step()
        print(f"######## {name}: {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
