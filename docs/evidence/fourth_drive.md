# Fourth drive: the merged list against single drives on a real road (3 December 2026)

The acceptance condition (report section 2) is that the merged list is at least 1.5 times as precise as single-drive detections on the same roads. This is the first test of it on real roads. **It is not met on this sample.**

## What was driven

On 3 December an Auto trip (82 minutes, 37.4 km, 102 alerts) went back over parts of the two roads that had been labelled by taps on 1 December (`third_drive.md`): about 43% of drive A's road and 63% of drive B's, in the same direction. It is compared with the Auto trips that ran during the labelled drives on 1 December, so each road has two passes on two different days. Positions are kept outside the repository.

## Method

The 1.5 times bar was set on 30 November (commit `e01c617`), before any merged result existed. The matching choices below (25 m, which passes) were made on 3 December when the data arrived, so the variations table shows what other choices give.

Script: `ml/merged_vs_single.py` (run it in the API's virtualenv, `.venv-api`), run as

```bash
python ml/merged_vs_single.py --new <auto 3 Dec 10:52> \
  --road <record A>,<auto 1 Dec alongside A> --road <record B>,<auto 1 Dec alongside B> \
  --swap manhole=pothole --swap-road 1 --flags docs/evidence/fourth_drive_flags.csv
# third pass on road B: add  --also 2,<auto 1 Dec noon>
```

The drive folders carry positions and are not in the repository; `fourth_drive_flags.csv` holds one right/wrong flag per alert and per merged place (no positions), so 10 of 14 and 41 of 70 can be recounted.

 For each road the stretch is what the new trip also covered (within 30 m). Truth is the pothole and speed-bump taps on that stretch; drive A's 15 manhole-button taps count as potholes, as in `third_drive.md`. A single-pass alert or a merged place is right when it lies within 25 m of such a tap. Merging is the API's own code (DBSCAN 15 m, two distinct drives).

## Result

| | right | precision |
|---|---|---|
| 1 December pass alone | 23 of 35 | 0.66 |
| 3 December pass alone | 18 of 35 | 0.51 |
| both passes, single alerts together | 41 of 70 | 0.59 |
| **merged places** | **10 of 14** | **0.71** (95% interval 0.45 to 0.88) |

- **Ratio 1.22, 95% roughly 0.77 to 1.71** (bootstrap treating alerts and places as independent, so the real uncertainty is wider). It includes 1.0 and 1.5.
- Against the 1 December pass alone (0.66) the ratio is only 1.09.
- **Recall cost of requiring agreement:** 29 of 32 taps were near some single-pass alert, 11 of 32 near a merged place.

- **The bar:** at a single precision of 0.59, 1.5 times would need a merged precision of about 0.89. The 1.5 times condition is not met on this sample, and with 14 places we can neither show that merging helps nor rule out that it would reach the bar.
- A spot chosen at random on the stretches counts as right 42% of the time, so the 25 m match is a loose test and the margin over chance is modest.

## Other choices (all stay below the bar)

| variation | merged (real coordinates) | ratio | merged (position-free rerun) | ratio |
|---|---|---|---|---|
| match distance 15 m | 9 of 14 = 0.64 | 1.36 | 9 of 14 = 0.64 | 1.41 |
| match distance 25 m (main) | 10 of 14 = 0.71 | 1.22 | 10 of 14 = 0.71 | 1.25 |
| match distance 35 m | 12 of 14 = 0.86 | 1.36 | 11 of 14 = 0.79 | 1.34 |
| drive A's taps as originally pressed | 7 of 14 = 0.50 | 1.17 | not in the position-free file | |
| adding the 1 December noon trip as a third pass on road B | 12 of 16 = 0.75 | 1.28 | not in the position-free file | |

The two columns differ because the position-free file flattens each road to a distance along and across it (`ml/merged_from_csv.py --tol N`), which moves a few points near the match distance, mostly on bends. Every figure in both columns stays below 1.5.

## Limits

Fourteen merged places is a small sample and the interval is wide. The 1 December pass ran at the same time as the taps were made, so it is not independent of them. Alerts are matched to taps by position here, not by time as in `third_drive.md`, so the two sets of precision figures are not comparable. Nothing was reviewed in the app, and the roads were chosen for being rough.

## Are the same spots found again?

Agreement between separate trips, whatever the truth of the alerts (`python ml/repeat_pass_agreement.py <auto folders>`; "confirmed" means another trip has an alert within 15 m; the stricter chance level slides every alert 60 to 150 m along the same road):

| trips | alerts on a road another trip drove | confirmed | chance, anywhere on route | chance, slid along road |
|---|---|---|---|---|
| the five of 1 December | 72 | 14 (0.19) | 0.18 | 0.13 |
| all seven (1 and 3 December) | 295 | 150 (0.51) | 0.28 | 0.18 |
| the long 1 December evening trip and the two of 3 December | 151 | 63 (0.42) | 0.24 | 0.17 |

With the 3 December trips, the same spots are found again far more often than chance. This is repeatability, not correctness: a manhole or joint would be found every time too. The five 1 December trips alone showed little (short, mostly different roads, some with older repeat settings). Long routes are stored with at most 500 points, so these counts are approximate.

**Reading the two results together:** high repeatability with little gain in precision is consistent with false alerts recurring at fixed features, the repeating-false-alert case of the simulation (`e12`), which requiring agreement cannot filter out. It is not proof of that.

## What it changes

The 1.5 times condition is not met on this sample, and with 14 places we can neither show that merging helps nor rule out that it would reach the bar. By the report's own withdrawal rule (the merged list must be clearly more precise than single-drive detections) we withdraw the recommendation to use the merged list as a ranking (report section 12).

## Battery, read by hand

The driver read 73% on the phone before and 70% after the 82 minute Auto trip of 3 December, about 2.2% per hour (1.5 to 2.9 given 1% display steps). The driver confirms the phone was unplugged, the screen off and only Auto running. The app's trip log has no entry for the 3 December trips, so nothing logged confirms it. The driver's earlier estimate from their own testing was about 2.8% per hour. Both are inside the 5% per hour budget.

## Rerunning from the repository

`python ml/merged_from_csv.py` reruns the merged test from `fourth_drive_inputs.csv` (for each tap and alert: metres along the road and across it, no coordinates). In that flat frame it gives merged places 10 of 14 (the same) and single alerts 40 of 70 (one fewer than on real coordinates, 41), a ratio of 1.25 against 1.22.
