# Third drive: two labelled Record drives with Auto running at the same time (1 December 2026)

Same phone (iPhone 15 Pro) and the team's car, recorded with the app's Record mode (taps on the label buttons while driving) while Auto mode ran on the same phone. Auto's alerts were not reviewed in the Review screen; the taps are the reference. No positions are published here (the drive folders stay outside the repository). Method: `ml/match_auto_to_taps.py` (alerts against taps) and `ml/score_drive.py` (model against the threshold rule on the recording's windows).

## What was tapped

| drive | length | taps |
|---|---|---|
| A (10.6 min, 2.9 km) | 10 min 35 s | 8 speed bumps, 15 taps on the **manhole** button, 18 rough patches, 1 other |
| B (14.3 min, 3.5 km) | 14 min 14 s | 15 potholes, 7 speed bumps, 21 rough patches |

On drive A the driver reports that the 15 manhole-button taps were potholes, pressed on the wrong button. Both readings are shown below; the corrected one is marked. The correction was made after seeing the first results, which is why the as-tapped numbers are kept.

## Auto's alerts against the taps (shipped setting, 2.5 s match window, taps moved back 0.8 s)

| | overlap of the two | alerts | hit taps | hit taps with an alert near (recall) | alerts near a pothole or bump tap (precision) | alerts explained only by a manhole, rough or other tap | alerts near no tap |
|---|---|---|---|---|---|---|---|
| Drive B | 12.5 min | 20 | 18 | 7 (0.39) | 6 (0.30) | 3 | 11 (0.88 per minute) |
| Drive A, 15 manhole taps counted as potholes | 6.7 min | 23 | 23 | 12 (0.52) | 11 (0.48) | 7 | 5 (0.75 per minute) |
| Drive A, as tapped | 6.7 min | 23 | 8 | 4 (0.50) | 4 (0.17) | 14 | 5 (0.75 per minute) |
| **A (corrected) and B together** | 19.2 min | 43 | 41 | **19 (0.46)** | **17 (0.40)** | 10 | 16 (0.83 per minute) |

## Model against the threshold rule on the recordings (same windows, same taps; `ml/score_drive.py`)

| drive | detector | hit windows found | window precision |
|---|---|---|---|
| B | RoadSense model (most likely class) | 51 of 108 (0.47) | 0.21 |
| B | threshold rule, 3 m/s2 | 14 of 108 (0.13) | 0.29 |
| A (corrected) | RoadSense model | 45 of 111 (0.41) | 0.19 |
| A (corrected) | threshold rule, 3 m/s2 | 12 of 111 (0.11) | 0.18 |

## What it shows, and what it does not

- Against the threshold rule on the recordings, the comparison depends on the rule's setting. At the repository's 3 m/s2 the rule flags far fewer windows (114 against 477) and finds 0.12 of the hit windows against 0.44 for the model; but that is a different operating point. Matched to the model's recall, the rule is about equal (below), so these two drives do **not** show the model beating the rule.
- A single drive's alerts were right about 40% of the time (17 of 43). The merge simulation assumed about 0.40 (`ml/results/e12_merge_simulation.md`), so that input holds.
- Recall was lower than offline: 0.46 of hit taps found by Auto, against 0.78 per labelled event offline at the same cut-off (`e13`). A different phone, car and road, or the taps being late or early, could each account for part of it; this drive cannot separate them.
- 10 of the 43 alerts were explained only by a rough-patch, manhole or other tap, which supports the report's suspected cause of false alerts (the model has no class for those). It does not prove it: five more were near no tap.
- Two drives and 41 hit taps give wide uncertainty, the 2.5 s window is generous, Auto's alerts were not reviewed, and nothing here is a merged result (two drives over the same road, merged by the API). That test is still open.

## The threshold rule at matched recall (both drives together, 2,500 windows, 219 hit windows; `ml/score_drive.py` windows)

| detector | windows flagged | hit recall | precision | false flagged windows per minute |
|---|---|---|---|---|
| RoadSense model (most likely class) | 477 | 0.44 (96/219) | 0.20 | 18.3 |
| rule, 3 m/s2 | 114 | 0.12 | 0.23 | 4.2 |
| rule, 2.5 m/s2 | 201 | 0.24 | 0.26 | 7.2 |
| rule, 2 m/s2 | 342 | 0.35 | 0.23 | 12.7 |
| **rule, 1.75 m/s2** | 497 | **0.42** | **0.19** | 19.4 |
| rule, 1.5 m/s2 | 682 | 0.60 | 0.19 | 26.4 |

At about the same recall (0.42 against 0.44) the rule and the model have the same precision (0.19 against 0.20) and the same false-flag rate. This agrees with the offline result, where the model's advantage is small and not statistically established (`e7`). Where the model differs is in what it can do beyond a single cut-off: it separates potholes from speed bumps and its cut-off can be raised to trade recall for fewer false alerts (`e13`); on these drives it called almost everything a pothole (41 of 43 Auto alerts), and it missed 9 of 14 speed-bump taps and 13 of 27 pothole taps.
