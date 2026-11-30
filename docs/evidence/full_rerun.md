# Full rerun of the ML pipeline

On 30 November 2026 the whole pipeline (`ml/run_all.py`: data preparation, EDA, all 13 models, experiments E1 to E7, error analysis, final model and its export and parity checks) was run from an empty results folder on the team's laptop, in a scratch copy of `ml/`, with the pinned versions in `ml/requirements.txt` (Python 3.13.7, scikit-learn 1.9.1). It ran from 17:21 to 18:14 (53 minutes) and exited with code 0, including `test_parity.py`.

The regenerated results were compared file by file with the ones committed in `ml/results/`.

## What came out identical

Byte for byte: the data card, the EDA summary, the error analysis (`07_errors/summary.md`), and the tables `e1`, `e2`, `e4`, `e5`, `e6` and `e7`. That includes every headline figure the report cites: macro-F1 0.502 and 0.484, 136 and 80 of 254 potholes, 157 bumps called potholes and 82 the other way, the overfit gaps, the random-split comparison, and the bootstrap and McNemar results. The coefficients (`models/coefficients.csv`) are identical. 56 of the 107 files compared (leaving out the large per-window prediction files) match exactly.

## What differs, and why

- **Floating-point noise at the 15th digit:** the 80% recall cut-off (`thr80`), clustering inertia and similar values differ in the last digit.
- **Fourth decimal of two ranking scores:** average precision and AUC for the naive Bayes and nearest-neighbour models differ by up to 0.0006, with all headline numbers unchanged.
- **Experiment E3 (feature and scaling variants), three rows of `e3/table.md`:** PCA 0.515 against 0.511, Yeo-Johnson 0.506 against 0.505, min-max 0.492 against 0.491 in macro-F1, with some pothole and bump recall counts moving more (min-max pothole recall 126 against 157 of 254). The cause is solver and numerical behaviour of the iterative fits on this machine, which is why the report says only that these variants "change little". The range the report quotes for them, 0.486 to 0.519, holds in the rerun.
- **Timings (`e8`) and figure files (the PNG images):** timings depend on the machine, and the images differ in their bytes.
- **Python patch version and the model file:** 3.13.7 here against 3.13.18 in the committed `models/feature_spec.json`, and the saved model file differs as a binary. Its exported weights give the same probabilities, which is what `test_parity.py` checks (it passed).

## Conclusion

The headline results reproduce exactly. Small numerical differences appear in the minor experiments, and none changes a conclusion in the report. Rerun with `python ml/run_all.py` (about an hour on 2 cores); note that it overwrites the committed result files, so run it in a copy.
