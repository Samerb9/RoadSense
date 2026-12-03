# Third drive: two labelled Record drives with Auto running at the same time (1 December 2026)

Same phone (iPhone 15 Pro) and the team's car, recorded with the app's Record mode (taps on the label buttons while driving) while Auto mode ran on the same phone. Auto's alerts were not reviewed in the Review screen; the taps are the reference. The raw traces in `real_drives` hold motion, rotation rate and speed, which could suggest a route's shape even without coordinates. No positions are published here (the drive folders stay outside the repository). Method: `ml/match_auto_to_taps.py` (alerts against taps) and `ml/score_drive.py` (model against the threshold rule on the recording's windows).

## What was tapped

| drive | length | taps |
|---|---|---|
| A (10.6 min, 2.9 km) | 10 min 35 s | 8 speed bumps, 15 taps on the **manhole** button, 18 rough patches, 1 other |
| B (14 min 14 s, 3.5 km) | 14 min 14 s | 15 potholes, 7 speed bumps, 21 rough patches |

On drive A the driver reports that the 15 manhole-button taps were potholes, pressed on the wrong button. Both readings are shown below; the corrected one is marked. The correction was made after seeing the first results, which is why the as-tapped numbers are kept.

## Auto's alerts against the taps (shipped setting, 2.5 s match window, taps moved back 0.8 s)

| | overlap of the two | alerts | hit taps | hit taps with an alert near (recall) | alerts near a pothole or bump tap (precision) | alerts explained only by a manhole, rough or other tap | alerts near no tap |
|---|---|---|---|---|---|---|---|
| Drive B | 12.5 min | 20 | 18 | 7 (0.39) | 6 (0.30) | 3 | 11 (0.88 per minute) |
| Drive A, 15 manhole taps counted as potholes | 6.7 min | 23 | 23 | 12 (0.52) | 11 (0.48) | 7 | 5 (0.75 per minute) |
| Drive A, as tapped | 6.7 min | 23 | 8 | 4 (0.50) | 4 (0.17) | 14 | 5 (0.75 per minute) |
| **A (corrected) and B together** | 19.2 min | 43 | 41 | **19 (0.46)** | **17 (0.40)** | 10 | 16 (0.84 per minute) |

## Model against the threshold rule on the recordings (same windows, same taps; `ml/score_drive.py`)

| drive | detector | hit windows found | window precision |
|---|---|---|---|
| B | RoadSense model (most likely class) | 51 of 108 (0.47) | 0.21 |
| B | threshold rule, 3 m/s2 | 14 of 108 (0.13) | 0.29 |
| A (corrected) | RoadSense model | 45 of 111 (0.41) | 0.19 |
| A (corrected) | threshold rule, 3 m/s2 | 12 of 111 (0.11) | 0.18 |

## What it shows, and what it does not

- Against the threshold rule on the recordings, the comparison depends on the rule's setting. At the repository's default of 3 m/s2 the rule flags far fewer windows (114 against 477 for both drives) and finds 0.12 of the hit windows against 0.44 for the model, but that is a different operating point. Matched to the model's recall, the rule is about equal (table below), so these two drives do **not** show the model beating the rule.
- A single drive's alerts were right about 40% of the time (17 of 43). The merge simulation's single-drive input is about 0.40 at its default setting and 0.52 at the shipped setting (`ml/results/e12_merge_simulation.md`); the real figure sits in that neighbourhood, but the real drives differ from the simulation's inputs (about 7 hit taps and 5 false alerts per kilometre at about 15 km/h, against 3 defects and 2.1 to 3.8 false alerts per kilometre at 25 to 61 km/h), so this is a loose agreement, not a confirmation.
- Recall was lower than offline: 0.46 of hit taps found by Auto, against 0.78 per labelled event offline at the same cut-off (`e13`). A different phone, car and road, or the taps being late or early, could each account for part of it; this drive cannot separate them.
- 10 of the 43 alerts were explained only by a rough-patch, manhole or other tap, which supports the report's suspected cause of false alerts (the model has no class for those). It does not prove it: 16 more were near no tap.
- Two drives and 41 hit taps give wide uncertainty, the 2.5 s window is generous, Auto's alerts were not reviewed, and nothing here is a merged result (two drives over the same road, merged by the API). That test is still open.

## Uncertainty, chance level and conditions

- **Intervals (Wilson 95%), corrected reading:** alert precision 17 of 43 = 0.40 (0.26 to 0.54); recall 19 of 41 = 0.46 (0.32 to 0.61). As tapped (drive A's manhole-button taps not counted as potholes): precision 10 of 43 = 0.23 (0.13 to 0.38), recall 11 of 26 = 0.42 (0.26 to 0.61).
- **Chance level:** if alerts fell at random times, about 41 taps x 5 s of match window over 19.2 minutes would make roughly 0.18 of them look right, so 0.40 is above chance but not far above it.
- **Speed:** the two drives averaged about 16 km/h (drive A) and 15 km/h (drive B), slow urban driving; the merge simulation's rows are at 25, 36 and 61 km/h, so these drives are slower than anything it tried.
- **Offline against real:** per-window hit recall and precision on these drives (0.41 to 0.47, 0.19 to 0.21) are about half the offline values (0.76 to 0.83, 0.42 to 0.44), and the per-event recall is 0.46 against 0.78 offline. The false alerts per minute agree: (16 + 10) alerts in 19.2 minutes = 1.35 per minute against 1.29 offline.
- **Hit taps in the match:** 18 of the 22 hit taps on drive B and all 23 on drive A (corrected) fall inside the stretch where Auto and Record both ran (12.5 and 6.7 minutes).
- **Who tapped and the Auto setting:** the app does not record who made the taps, and the drive files do not record Auto's sensitivity setting (Medium is the default). The Auto trip alongside drive A is in `docs/evidence/trip_log_1dec_evening.csv` (not in `trip_log_1dec.csv`, which holds the three earlier trips); the long trip alongside drive B is in neither.

## How much the result depends on the matching rules

The 2.5 s match window and 0.8 s tap delay are choices, and the precision moves a lot with them (corrected reading, both drives; rerun with `python ml/real_drive_from_csv.py --window W --reaction R` from `docs/evidence/third_drive_taps_alerts.csv`, which has times only and no positions):

| match window | tap delay | alert precision | hit taps found | alerts near no tap per minute |
|---|---|---|---|---|
| 1.0 s | 0.8 s | 6 of 43 (0.14) | 6 of 41 (0.15) | 1.57 |
| 1.5 s | 0.8 s | 11 of 43 (0.26) | 11 of 41 (0.27) | 1.15 |
| **2.5 s (the one used above)** | 0.8 s | **17 of 43 (0.40)** | **19 of 41 (0.46)** | 0.84 |
| 3.5 s | 0.8 s | 24 of 43 (0.56) | 27 of 41 (0.66) | 0.47 |
| 2.5 s | 0 s | 18 of 43 (0.42) | 19 of 41 (0.46) | 0.68 |
| 2.5 s | 1.5 s | 18 of 43 (0.42) | 19 of 41 (0.46) | 0.84 |

So the headline 0.40 is a middle value: a tight 1.5 s window gives 0.26, a loose 3.5 s window 0.56. The tap delay hardly matters between 0 and 1.5 s. A jolt is only a few tenths of a second long, but an alert is placed at a run of flagged windows that can be 2.5 s wide and the taps themselves come late and imprecisely, so a window near 2.5 s is a reasonable reading, not a proven one.

Other facts a reviewer asked for: the drive files' `meta.json` records the car as "unknown" on drive A and "2" on drive B (free text entered in the app), and the Auto sensitivity setting and app build are not recorded in the drive files.

## The threshold rule at matched recall (both drives together, 2,500 windows, 219 hit windows; windows from `ml/score_drive.py`)

| detector | windows flagged | hit recall | window precision | false flagged windows per minute |
|---|---|---|---|---|
| RoadSense model (most likely class) | 477 | 0.44 (96/219) | 0.20 | 18.3 |
| rule, 3 m/s2 (repository default) | 114 | 0.12 | 0.23 | 4.2 |
| rule, 2.5 m/s2 | 201 | 0.24 | 0.26 | 7.2 |
| rule, 2 m/s2 | 342 | 0.35 | 0.23 | 12.7 |
| **rule, 1.75 m/s2** | 497 | **0.42** | **0.19** | 19.4 |
| rule, 1.5 m/s2 | 682 | 0.60 | 0.19 | 26.4 |

(Most likely class, not the shipped 0.70 cut-off; see `ml/results/e22_real_drive_settings.md`.) At about the same recall (0.42 against 0.44) the rule and the model have the same precision (0.19 against 0.20) and the same false-flag rate. This agrees with the offline result, where the model's advantage is small and not statistically established (`e7`). The model's pothole-versus-bump label did not help here. On these drives it called almost everything a pothole (41 of 43 Auto alerts), and, within the 19.2 minutes where Auto and Record both ran (41 hit taps: 27 potholes and 14 speed bumps), Auto missed 13 of the 27 pothole taps and 9 of the 14 speed-bump taps.

## Two notes on how the figures are counted

- **Different denominators:** the per-minute rates in the Auto-against-taps table use the 19.2 minutes where Auto and Record both ran; the recording table (model against the rule) uses the 20.8 minutes of moving windows (2,500 windows) on the Record drives. They are not the same stretch of time.
- **The 1.35 against 1.29 comparison is loose:** the real-drive figure counts every alert not at a pothole or bump tap as false, including 10 alerts that lined up with rough-patch, manhole or other taps; the offline figure counts an alert as false only when every window in it is labelled normal. Read the agreement as "the same order of magnitude", not as a match.

## Repeat passes of the same roads, from the Auto trips (1 December)

The long Auto trips of 1 December (a morning commute, a late-morning trip, a noon trip, and two in the evening) drove some roads more than once, as separate trips, so they give a first look at whether an alert on one pass is matched by an alert on another. This is not a precision measurement (nothing is reviewed and there are no taps on those stretches), and the positions stay outside the repository, so the counts below cannot be rerun from here; the script that produced them is `ml/repeat_pass_agreement.py` and it reproduced the same counts on the original folders.

- Of 194 pothole and speed-bump alerts, 72 lay on a road that at least one other Auto trip also drove (route within 30 m).
- Of those 72, 14 (0.19) had an alert from another trip within 15 m.
- As a chance level, moving every alert to a random point on its own trip's route and counting again gave 0.18 (mean of 20 shuffles).

So on these trips the agreement between passes is not visibly above chance, but the result is inconclusive: the Wilson 95% interval for 14 of 72 is about 0.12 to 0.30, which contains the chance level, and the 15 m test equals the API's merge distance while alert positions are only good to tens of metres, which biases the test toward finding no agreement. What that does and does not mean: alerts are dense on these routes (so a random point often has a neighbour within 15 m), the position of an alert is only good to tens of metres (the merge simulation shows how fast agreement falls with position error, `ml/results/e12_merge_simulation.md`), and many of the repeated stretches are short. It does not show that the alerts are false. It does mean that this data gives no support for the claim that merging confirms real defects, and the acceptance condition (merged precision at least 1.5 times single-drive precision) may not be reached. The merged test with taps on a stretch that two other Auto trips already drove is still the missing measurement.

## Trip log of the labelled day (`trip_log_1dec_evening.csv`)

The phone's trip log gained one entry for the labelled drives: the Auto trip that ran while drive A was being recorded (15:19 to 15:33 UTC, 13.83 minutes, 24 alerts, 50 Hz, mean 2.76 ms and p95 4.33 ms per window, not charging), with the battery reading 65% then 60%, which the log turns into 21.7% per hour. Do not use that figure: the app can only read the battery in 5% steps (iOS rounds it; every value in the trip log is a multiple of 5), so the real drop could be anywhere from just above 0 to just under 10 points (up to about 43% per hour). It was also Auto and Record together with the screen on. The long 47 minute Auto trip that ran during drive B is not in the trip log, and the drive files do not say why.

**Later:** the merged test that this file calls missing was done on 3 December, see `fourth_drive.md`.
