# RoadSense ML v2: results in one page

Data: 4,751 real windows (after removing 106 duplicates): 4,061 normal, 436 speed bump, 254 pothole. Every score below is
measured on recordings the model never saw (nested leave-one-fold-out over 5 folds). Whether the same road appears in two folds cannot be checked, since there are no area tags.

| Question | Answer | Evidence |
|---|---|---|
| Which model is best? | Logistic regression: macro-F1 0.502 (accuracy 0.755). It finds 136 of 254 pothole windows (54 %) | `e1/table.md` |
| Does it beat the threshold rule? | Not proven overall. The rule (B1) gets 0.484 and finds 80 of 254 potholes. The model is ahead in 5/5 folds (two are ties, so 3 are clearly ahead) and finds more potholes (a z-test gives z = 5.03, but it treats overlapping windows as independent and so overstates the evidence; the non-overlapping 95% intervals are 0.47 to 0.60 against 0.26 to 0.37), but McNemar on all windows gives p = 0.667 and the bootstrap interval of the difference is [−0.017, +0.057] | `e1`, `e7` |
| How should class imbalance be handled? | Some correction is essential: without it logistic regression finds only 13 of 254 potholes. Class weights, oversampling and light jitter all work about equally (0.502–0.516) | `e2/table.md` |
| Do features or scaling matter? | Little: all variants 0.486–0.519. The most useful features are the vertical energy bands and the vertical jolt size; `peak_gap_s` and `v_first_sign` add nothing | `e3/table.md` |
| Over- or under-fitting? | The good models (logistic regression, SVM, Naive Bayes, MLP) have small train–test gaps (0.018–0.032) and mostly pick strongly regularized settings, so they are limited by what the features can tell. KNN, boosting and the forest over-fit (gaps 0.27–0.55). More data helps logistic regression only a little (learning curve flattens) | `e4/table.md` |
| What if we had split randomly? | The forest would look far better than it is: 0.659 instead of 0.410 | `e5/table.md` |
| Can unsupervised learning find the classes? | No (k = 3 clusters vs labels: ARI 0.075). An "unusual window" score finds hits above chance (AUC 0.748) but below the rule (0.859) | `e6/table.md` |
| Does it fit on a phone? | Yes: 2.5 KB; about 0.001 ms per window for the model alone in a batch on a laptop (`e8`), 0.544 ms per window for features plus model on the phone (`docs/evidence/latency.md`) | `e8/table.md` |
| Does it work with another car and phone? | Not tested inside the training data (all recordings come from one data collection; folds hold out whole recordings, but route tags do not exist, so shared roads between folds were not checked). The app's real drives on a different phone and car are the test: `docs/evidence/first_drive.md`, `second_drive.md`, and the labelled drives in `docs/evidence/third_drive.md` (alert precision 0.40, recall 0.46 on two drives) | limitation, real drives |
| What goes wrong? | Potholes vs bumps (157 bumps → pothole, 82 potholes → bump); false alarms on the strongest normal-road jolts (74 % of the top fifth flagged), many of which look like real, unlabelled jolts; missed potholes are weak jolts | `07_errors/summary.md` |

**Recommendation.** On this data a simple, well-tuned model is as good as anything more complex, and it beats the
threshold rule at finding potholes (54 % vs 31 % of pothole windows) without a clear overall gain. For a maintenance team, the
threshold rule is the simplest adequate design; the app's model list can also be used, as candidates a person checks and not as a proven ranking (see the 3 December test below) (the model's edge over the rule is small and not statistically established, and at matched recall the rule ties it on our own drives). For driver warnings, neither is ready: about 4
separate false alerts per minute of driving with no cut-off (about 1.3 per minute at the cut-off the app ships, `e13`; 1.57 with C and the cut-off chosen fully nested, `e18`). The next gains would come from the data, not from the model: an "other event"
label for manholes and joints, more potholes, and features that capture the shape of a jolt over time.

**Real-road merged test (3 December), which changes the recommendation above:** merged places were right 10 of 14 times (0.71) against 0.59 for single-pass alerts, a ratio of 1.22 (roughly 0.77 to 1.71). The 1.5 bar is not met on this sample. The merged ranking is withdrawn; places are candidates for a person to check (`docs/evidence/fourth_drive.md`).
