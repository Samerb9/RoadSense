# First real drive (1 December 2026), what it showed

Two Auto trips on build 8, phone in the car, nobody labelling. **None of these detections has been checked yet**, so there is no precision figure from this drive. What it does show is how the app behaves in real traffic, and it found two problems that were then fixed. Positions are not published here (they are routes the driver took).

## What was recorded (from the 260 detections the phone sent to a local server, and the drive list)

| | Trip 1 | Trip 2 |
|---|---|---|
| Trip started | 08:55 | 09:36 |
| First and last detection | 08:55:20, 09:07:40 | 09:45:05, 10:07:11 |
| Distance between first and last detection | about 12.5 km, about 61 km/h on average | about 9.1 km, about 18 km/h on average (slow traffic) |
| Detections saved by the old app | 196 (177 potholes, 19 speed bumps) | 57 (54 potholes, 3 speed bumps) |
| Gaps between detections of exactly 1.5 s | 140 of 195 | 27 of 56 |
| Alerts after merging runs of flagged windows | 49 | 30 |

The two trips cover different roads: no alert of one lies within 50 m of an alert of the other, so nothing was confirmed by a second drive and no merged place exists from this data. Testing "merged beats single" needs the same route driven twice.

## Problem 1: trains of repeated detections

The model flags every overlapping 2.5 s window that still contains a jolt, and the app waited only 1.5 s between detections (a value from the 1 s windows of the threshold detector). 140 of the 195 gaps in trip 1 were exactly that 1.5 s, so a single jolt or a rough stretch produced trains of detections (up to 27 in a row). Merging detections less than 2 s apart (`ml/dedupe_detections.py`) turns 253 detections into 79 alerts, which is 4.0 a minute on trip 1 (12.3 minutes of detections) and 1.4 a minute on trip 2 (22.1 minutes). The app now reports one detection per run of flagged windows (`app/src/detection/runs.ts`, `app/src/__tests__/runs.test.ts`), the same rule used to count false alerts in the evaluation.

## Problem 2: one drive recorded as two trips

Trip 1 ended and trip 2 started 29 minutes later, while the driver was in a traffic jam for part of that time. Auto ended a trip after 2 minutes below about 5 km/h and only started a new one after 10 s above about 20 km/h, which slow traffic never reaches. The thresholds are now about 14 km/h to start and 5 minutes nearly stopped to end (`app/src/auto/controller.ts`).

## What it does not show

Whether the alerts are real (needs the Review step), recall (nobody labelled events), battery per hour (the trip log was not read), and anything about merging drives.
