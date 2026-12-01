# First real drive (1 December 2026): findings and fixes

Two Auto trips on build 8, phone in the car, nobody labelling. The drive tested the app in real traffic and led to two improvements, both already in the code. **None of these detections has been checked yet**, so there is no precision figure from this drive; that comes from the Review step. Positions are not published here (they are routes the driver took).

## Outcome

- Detections are now merged into one alert per run of flagged windows: the 253 detections of this drive become **66 alerts** (39 and 27), counted the same way as in the model's evaluation.
- Auto now handles slow traffic: a jam no longer ends a trip, so one drive stays one trip.

## What was recorded (from the 260 detections the phone sent to a local server, and the drive list)

| | Trip 1 | Trip 2 |
|---|---|---|
| Trip started and ended (trip log, local time) | 08:55:17 to 09:27:47 (32.5 min) | 09:36:54 to 10:21:42 (44.8 min) |
| First and last detection | 08:55:20, 09:07:40 | 09:45:05, 10:07:11 |
| Distance between first and last detection | about 12.5 km in 12.3 min, about 61 km/h on average | about 9.1 km in 22.1 min, about 25 km/h on average (slow traffic) |
| Detections saved by the earlier version | 196 (177 potholes, 19 speed bumps) | 57 (54 potholes, 3 speed bumps) |
| Gaps between detections of exactly 1.5 s | 140 of 195 | 27 of 56 |
| Alerts after merging runs of flagged windows (3 s) | 39 | 27 |

The two trips cover different roads: no alert of one lies within 50 m of an alert of the other, so nothing was confirmed by a second drive and no merged place exists from this data. Testing "merged beats single" needs the same route driven twice.

## Finding 1: one jolt reported several times, fixed by merging runs

The model flags every overlapping 2.5 s window that still contains a jolt, and the app waited only 1.5 s between detections (a value from the 1 s windows of the threshold detector). 140 of the 195 gaps in trip 1 were exactly that 1.5 s, so a jolt or a rough stretch was reported repeatedly, in runs of up to 27. Merging detections less than 3 s apart (`ml/dedupe_detections.py`; 3 s is the 2.5 s window plus the 0.5 s step, the furthest apart two flagged windows can be and still contain the same jolt) gives the 66 alerts. Per minute of trip that is 1.2 on trip 1 (39 alerts in 32.5 minutes) and 0.6 on trip 2 (27 in 44.8 minutes); counted only between each trip's first and last detection (12.3 and 22.1 minutes) it is 3.2 and 1.2 a minute. Trip 1 made no detections after 09:07:40 although it ran until 09:27:47. At 2 s it gave 79; the 13 extra were one jolt flagged by two runs 2 to 3 s apart. The app now reports one detection per run of flagged windows (`app/src/detection/runs.ts`, tested in `app/src/__tests__/runs.test.ts`), similar to how the evaluation counts alerts (it merges gaps up to 1.5 s, the app up to 3 s).

## Finding 2: slow traffic ended a trip, fixed by new thresholds

Trip 1 ended at 09:27:47, 20 minutes after its last detection, and trip 2 started at 09:36:54, 9 minutes later, with a traffic jam in between (the driver's report; speeds were not saved, so it is consistent with the trip log but not checked against it). Auto ended a trip after 2 minutes below about 5 km/h and only started a new one after 10 s above about 20 km/h, which slow traffic never reaches. The thresholds are now about 14 km/h to start and 5 minutes nearly stopped to end (`app/src/auto/controller.ts`, tested in `app/src/__tests__/controller.test.ts`).

## Applied on the phone

The same merging ran on the saved data of the phone itself, automatically, when the updated app started (1 December 2026). After the final version (3 s gap, merged from each drive's saved original labels) the two Auto drives show 35 potholes and 4 speed bumps (39 alerts) and 26 and 1 (27 alerts), matching the 39 and 27 above, down from 177 and 19 and from 54 and 3. The home screen's label count went from 261 to 74. Each drive's original labels are kept as `labels_before_merge.csv`.

## Check it yourself

`docs/evidence/first_drive_detections_anonymous.csv` holds the 253 detections of the drive with times relative to each trip's first detection (no clock times and no positions). The `along_m` column is the distance along the trip's path between successive detections, so each trip's last value gives the distances quoted above (12,476 m and 9,085 m, with the first-to-last detection spans of 12.3 and 22.1 minutes giving about 61 and 25 km/h). `python ml/dedupe_detections.py docs/evidence/first_drive_detections_anonymous.csv` prints `253 detections -> 66 alerts`, with 196 to 39 for trip 1 and 57 to 27 for trip 2.

## Settings in force

Both morning trips ran on build 8 with the model's plain most-likely-class rule and no sensitivity cut-off, and with the old 1.5 s repeat guard. The 12:10 trip (`second_drive.md`) ran after the over-the-air updates of that morning (build 12 with repeat merging, the Medium sensitivity cut-off of 0.70 and the Auto distance count), so its alert rate is not directly comparable with theirs.

## Counts

The phone sent 260 detections to the local server: the 253 of this drive plus 7 older ones from two Auto drives of 19 November. The analysis uses the 253 of 1 December.

## Still to measure

Whether the alerts are real (the Review step), recall (nobody labelled events), a battery figure from a longer trip (the 12:10 trip gives a bound, `second_drive.md`), and the effect of merging drives.
