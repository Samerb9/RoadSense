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

- On the team's own phone and car, the model finds about three to four times as many hit windows as the threshold rule (0.41 to 0.47 against 0.11 to 0.13), with similar window precision.
- A single drive's alerts were right about 40% of the time (17 of 43). The merge simulation assumed about 0.40 (`ml/results/e12_merge_simulation.md`), so that input holds.
- Recall was lower than offline: 0.46 of hit taps found by Auto, against 0.78 per labelled event offline at the same cut-off (`e13`). A different phone, car and road, or the taps being late or early, could each account for part of it; this drive cannot separate them.
- 10 of the 43 alerts were explained only by a rough-patch, manhole or other tap, which supports the report's suspected cause of false alerts (the model has no class for those). It does not prove it: 16 more were near no tap.
- Two drives and 41 hit taps give wide uncertainty, the 2.5 s window is generous, Auto's alerts were not reviewed, and nothing here is a merged result (two drives over the same road, merged by the API). That test is still open.

## Uncertainty, chance level and conditions

- **Intervals (Wilson 95%), corrected reading:** alert precision 17 of 43 = 0.40 (0.26 to 0.54); recall 19 of 41 = 0.46 (0.32 to 0.61). As tapped (drive A's manhole-button taps not counted as potholes): precision 10 of 43 = 0.23 (0.13 to 0.38), recall 11 of 26 = 0.42 (0.26 to 0.61).
- **Chance level:** if alerts fell at random times, about 41 taps x 5 s of match window over 19.2 minutes would make roughly 0.18 of them look right, so 0.40 is above chance but not far above it.
- **Speed:** the two drives averaged about 16 km/h (drive A) and 15 km/h (drive B), slow urban driving; the merge simulation's rows are at 25, 36 and 61 km/h, so these drives are slower than anything it tried.
- **Offline against real:** per-window hit recall and precision on these drives (0.41 to 0.47, 0.19 to 0.21) are about half the offline values (0.76 to 0.83, 0.42 to 0.44), and the per-event recall is 0.46 against 0.78 offline. The false alerts per minute agree: (16 + 10) alerts in 19.2 minutes = 1.35 per minute against 1.29 offline.
- **Hit taps in the match:** 18 of the 22 hit taps on drive B and all 23 on drive A (corrected) fall inside the stretch where Auto and Record both ran (12.5 and 6.7 minutes).
- **Who tapped and the Auto setting:** the app does not record who made the taps, and the drive files do not record Auto's sensitivity setting (Medium is the default). Auto's alerts are not in the trip log because the trip log only logs runs the app finished normally with its logger on.
