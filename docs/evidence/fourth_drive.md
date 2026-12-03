# Fourth drive: the merged list against single drives on a real road (3 December 2026)

The acceptance condition (report section 2) is that the merged list is at least 1.5 times as precise as single-drive detections on the same roads. This is the first test of it on real roads. **It is not met on this sample.**

## What was driven

On 3 December an Auto trip (82 minutes, 37.4 km, 102 alerts) went back over parts of the two roads that had been labelled by taps on 1 December (`third_drive.md`): about 43% of drive A's road and 63% of drive B's, in the same direction. It is compared with the Auto trips that ran during the labelled drives on 1 December, so each road has two passes on two different days. Positions are kept outside the repository.

## Method (fixed before the numbers were computed)

Script: `ml/merged_vs_single.py`. For each road the stretch is what the new trip also covered (within 30 m). Truth is the pothole and speed-bump taps on that stretch; drive A's 15 manhole-button taps count as potholes, as in `third_drive.md`. A single-pass alert or a merged place is right when it lies within 25 m of such a tap. Merging is the API's own code (DBSCAN 15 m, two distinct drives).

## Result

| | right | precision |
|---|---|---|
| 1 December pass alone | 23 of 35 | 0.66 |
| 3 December pass alone | 18 of 35 | 0.51 |
| both passes, single alerts together | 41 of 70 | 0.59 |
| **merged places** | **10 of 14** | **0.71** (95% interval 0.45 to 0.88) |

- **Ratio of merged to single: 1.22**, below the 1.5 bar. At a single precision of 0.59, 1.5 times would need a merged precision of about 0.89.
- Merged places were near 11 of the 32 pothole and speed-bump taps on the stretches.
- A spot chosen at random on the stretches counts as right 42% of the time, so the 25 m match is a loose test and the margin over chance is modest.

## Other choices (all stay below the bar)

| variation | merged | ratio to single |
|---|---|---|
| match distance 15 m | 9 of 14 = 0.64 | 1.36 |
| match distance 35 m | 12 of 14 = 0.86 | 1.36 |
| drive A's taps as originally pressed | 7 of 14 = 0.50 | 1.17 |
| adding the 1 December noon trip as a third pass on road B | 12 of 16 = 0.75 | 1.28 |

## Limits

Fourteen merged places is a small sample and the interval is wide. The 1 December pass ran at the same time as the taps were made, so it is not independent of them. Alerts are matched to taps by position here, not by time as in `third_drive.md`, so the two sets of precision figures are not comparable. Nothing was reviewed in the app, and the roads were chosen for being rough.

## What it changes

Merging two passes raised precision (0.59 to 0.71), in the direction the design expects, but by much less than the bar we set. By the report's own withdrawal rule the merged list is not shown to be clearly more precise than single drives, so we do not recommend it as a proven ranking (report section 12).

## Battery, driver's report

The driver reports a drain of about 2.8% per hour. The app's trip log has no entry for the 3 December trips, so this is not a logged figure, and which trip it was and the screen state are not recorded. It is within the 5% per hour budget and close to the logged bound of 2.6% per hour or less.
