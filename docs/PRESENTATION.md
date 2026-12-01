# Presentation plan (10 minutes plus 5 minutes of questions)

Friday 4 December. Each of us explains our own part and defends one choice with a number.

| Time | Slide | What to say | Evidence to show |
|---|---|---|---|
| 0:00 | Problem | Municipalities do not know which streets are worst. Crews inspect by hearsay. Who: road maintenance teams. | One real street or a published cost figure |
| 1:00 | What it does | A phone in a car classifies 2.5 s windows, a server merges drives into a ranked list. | The map with merged potholes |
| 2:00 | Success and the constraint | Merged list at least 1.5 times as precise as single drives; the top-20 share reported against a crew's break-even (no published threshold exists). Constraint: runs on the phone in real time with a battery budget. | Acceptance condition from the README |
| 3:00 | Baseline vs model | Threshold rule against logistic regression, same windows, same metric, whole recordings held out. | `ml/results/SUMMARY.md`: 54% vs 31% of potholes found, overall gain not significant (p = 0.67) |
| 4:30 | Choice defended | Why the simplest model: forests and KNN overfit, random splits inflate scores (0.659 vs 0.410). | `ml/results/e4`, `e5` |
| 5:30 | On the phone | Same 16 features and probabilities in the app, checked to 1e-6. 0.54 ms per window on the phone's benchmark and 2.6 to 3.7 ms mean on real driving windows over three Auto trips (95th percentile about 4.4 ms of 500 ms). Battery from the trip log: at most about 2.6% per hour. | `roadsense.test.ts`, trip log CSV |
| 6:30 | Real drive | Review-confirmed precision, model vs threshold on the same windows (`ml/score_drive.py`). | The table from the drive |
| 7:30 | Failures and limits | Potholes vs bumps, about 1.3 false alerts a minute at the shipped setting (3.9 with no cut-off), trained on another car and phone than the test drives, no rough-patch or manhole class. | `ml/results/07_errors`, failure table in the README |
| 8:30 | Responsible ML | Privacy (only detections leave the phone), human review, robustness (sign flip changes probabilities by at most 0.09). | README table, `check_failures.py` |
| 9:30 | Recommendation | Use it for a ranked inspection list with a person checking, not for driver warnings. Withdraw the recommendation if merged precision is not clearly above single-drive precision on new roads. | The drive numbers |

## Questions to be ready for

- Why does the model barely beat the threshold? (Not significant overall, wins 5 of 5 folds and finds more potholes. The data, not the model, is the limit.)
- What did the app add over the notebook? (Same features on the device, a Review screen that gives real precision, an API that merges drives.)
- What would change your conclusion? (Failing on the different phone and car of the test drives, or a merged list that is not clearly more precise than single drives.)
- What is your own contribution? (Say it in one sentence each.)
