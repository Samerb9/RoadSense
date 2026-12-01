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

- Why does the model barely beat the threshold? (Not significant overall, wins 5 of 5 folds (two of them are ties, +0.002 and +0.001, in the published run) and finds more potholes. The data, not the model, is the limit.)
- What did the app add over the notebook? (Same features on the device, a Review screen that gives real precision, an API that merges drives.)
- What would change your conclusion? (Failing on the different phone and car of the test drives, or a merged list that is not clearly more precise than single drives.)
- What is your own contribution? (Say it in one sentence each.)
- Your 1.5 times bar comes from a simulation. What would you accept as pass or fail, and why? (The bar is relative: merged precision at least 1.5 times single-drive precision, because merging is what justifies the server. When single-drive precision is already above about 0.67, 1.5 times is impossible, so the bar becomes merged precision of at least 0.9. The simulation only shows the bar is reachable; the pass or fail comes from the real merged list, which needs a road driven twice and reviewed.)
- Why a confidence cut-off and not an "other event" label for manholes and joints? (A new label needs labelled examples we do not have; the cut-off works with the data we have and trades recall for fewer false alerts. The cut-off was picked on the same held-out predictions, so we checked the choice: picking it for each fold from the other folds gives 0.70 in four folds and 0.65 in one, but this is not fully nested, and we say so.)
- Why use the model if it only beats the rule at p = 0.67 and precision is 0.22? (We do not claim a clear win. The model finds more potholes (136 against 80 of 254, intervals that do not overlap) and ranks hits better, while the rule is cheaper. Neither is precise enough alone, which is why the output is a ranked list a person checks and a place is listed only when several drives agree.)
- Is 1.3 false alerts a minute optimistic, since the cut-off was picked on held-out predictions? (It comes from the quick fixed-regularisation rerun, not the shipped model file, and the cut-off was chosen on the same predictions it is scored on. We checked the choice by picking it per fold from the other folds, which gives 0.70 in four folds and 0.65 in one, and the pooled score barely moves. It is not fully nested, so read 1.3 as an estimate, not a guarantee.)
- Real drives show 5 to 12 times fewer alerts than offline. A better road or a worse model? (We cannot tell without labels: the offline recordings were made on rough roads with many events, 14.5% of windows are hits, and the real drives are unreviewed. That is exactly what the Review step and the passenger-labelled drive are for.)
- How do you know the folds do not share roads? (We do not: there are no area tags, so a road can appear in a training and a test fold. What we checked: folds hold out whole recordings, a random split inflates the forest from 0.410 to 0.659 so we know leakage would show, and the nearest-neighbour check (`e15`) finds no window with a near-identical twin in another fold. Cross-fold neighbours are slightly closer than same-fold ones (0.384 against 0.412 at the 1st percentile), which is partly pool size. It remains an open limit, and the real drives, on another phone and car, are the independent test.)
- Why call the pothole gain significant with z = 5.03 when windows overlap? (We do not: that z-test treats overlapping windows as independent. Our claim uses non-overlapping 95% intervals, 0.47 to 0.60 against 0.26 to 0.37, and says the overall model-against-rule difference is not established, p = 0.67.)

