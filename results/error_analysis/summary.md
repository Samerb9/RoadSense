# Error analysis: M7 gradient boosting

**140 wrong windows** out of 2821 (E1 out-of-fold predictions). Of the 107 real hit windows, 80 were missed: 68 of them in Setup 2, where the model had only seen Setup 1. All 59 false alarms are in Setup 1; only 1 of them is within 3 s of a labeled hit, so they are not label-boundary windows.

## Error buckets

| bucket | setup | count | folds | typical example (row_id, t_start, p_hit) | likely cause | what would fix it |
|---|---|---|---|---|---|---|
| missed pothole | 1 | 3 | 2: 1, 4: 1, 5: 1 | 159, 518.56 s, 0.00 | the weakest jolts of the 6 Setup-1 potholes (one barely visible, one inside rough road at 14 km/h); the third is a clear jolt scored just below the cut-off | more real potholes: Setup 1 has only 6 |
| missed pothole | 2 | 20 | 6: 20 | 593, 29.09 s, 0.00 | new car and phone: when fold 6 is tested the model has only seen Setup 1. Setup-2 hits carry far more high-frequency vibration (v_e_10_25, v_jerk_max several times higher), so they look like no Setup-1 hit | labeled data from this car and phone (E4; the label-free calibration of E8 does not fix it) |
| missed bump | 1 | 9 | 2: 7, 4: 2 | 2273, 100.56 s, 0.01 | small bumps and slow crossings: every 'small' bump window was missed and the missed ones were crossed slower; the jolt is visible but at walking pace it looks like a road undulation, and two are buried in rough road | more examples of small bumps at several speeds; or a lower alert threshold (more false alarms) |
| missed bump | 2 | 48 | 6: 48 | 270, 5.59 s, 0.00 | new car and phone (same as missed potholes, Setup 2) | labeled data from this car and phone |
| bump called pothole | 2 | 1 | 6: 1 | 269, 78.09 s, 1.00 | new car and phone | labeled data from this car and phone |
| false alarm | 1 | 59 | 1: 31, 2: 4, 3: 7, 5: 17 | 1935, 302.57 s, 0.95 | unlabeled road features: the false alarms sit at a few places (phone GPS), three places alarm on every pass over them, and their jolts are as strong as labeled hits. Likely real jolts (drain covers, joints, patches) that were never labeled, i.e. label noise as much as model error | check these spots on the route and label them (or add an 'other jolt' class); the data file itself is not edited |

## Typical feature values: errors vs correctly classified windows of the same class (median, error / correct)

| bucket | n | v_std | v_absmax | v_jerk_max | v_e_10_25 | h_max | gyro_max | reference (n) |
|---|---|---|---|---|---|---|---|---|
| missed pothole, Setup 1 | 3 | 0.66 / 0.86 | 1.82 / 2.80 | 82.30 / 63.47 | 1.86 / 1.63 | 2.59 / 3.33 | 0.40 / 0.56 | correct pothole, Setup 1 (3) |
| missed pothole, Setup 2 | 20 | 0.85 / 0.86 | 2.31 / 2.80 | 151.78 / 63.47 | 15.67 / 1.63 | 4.80 / 3.33 | 0.68 / 0.56 | correct pothole, Setup 1+2 (3) |
| missed bump, Setup 1 | 9 | 0.68 / 1.03 | 2.18 / 3.03 | 69.98 / 57.16 | 2.14 / 1.84 | 2.30 / 2.37 | 0.19 / 0.26 | correct speed_bump, Setup 1 (21) |
| missed bump, Setup 2 | 48 | 0.74 / 0.86 | 2.29 / 2.86 | 142.18 / 88.46 | 16.82 / 3.51 | 4.05 / 3.01 | 0.48 / 0.40 | correct speed_bump, Setup 2 (2) |
| bump called pothole, Setup 2 | 1 | 0.96 / 0.86 | 2.72 / 2.86 | 85.23 / 88.46 | 2.20 / 3.51 | 3.97 / 3.01 | 1.05 / 0.40 | correct speed_bump, Setup 2 (2) |
| false alarm, Setup 1 | 59 | 0.70 / 0.34 | 2.69 / 1.09 | 120.23 / 56.00 | 7.85 / 2.19 | 4.52 / 1.99 | 0.58 / 0.24 | correct normal, Setup 1 (1797) |

## Setup-1 hits: caught vs missed (event size, crossing speed and peak jolt from the raw recordings)

| true class | model | windows | sizes | median crossing speed (km/h) | median peak jolt (m/s²) | median p_hit |
|---|---|---|---|---|---|---|
| pothole | missed | 3 | n/a: 3 | 7.0 | 1.62 | 0.00 |
| pothole | caught | 3 | n/a: 3 | 6.7 | 2.80 | 0.96 |
| speed_bump | missed | 9 | small: 7, medium: 2 | 6.3 | 2.18 | 0.01 |
| speed_bump | caught | 21 | n/a: 10, medium: 7, big: 4 | 8.7 | 2.24 | 1.00 |

Raw traces: `traces_missed_setup1.png` (every missed Setup-1 hit) and `traces_false_alarms_setup1.png` (the 12 most confident Setup-1 false alarms).

## Setup-1 false alarms grouped by place

The 59 false-alarm windows come from **14 places** (phone GPS, within 25 m; about 19 separate alerts, since neighbouring windows overlap). 9 of these places were driven over more than once; 3 of them raised an alarm on every pass (23 windows), the others on 2 of 5, 1 of 2, 1 of 2, 1 of 2, 1 of 3, 1 of 2 passes. Median peak |vertical acceleration| at these places: 2.41 m/s², vs 1.09 for correctly classified normal windows: real jolts that were not labeled. Coordinates are not stored here (privacy).

| place | recording | windows | passes with an alarm | median p_hit | median v_absmax (m/s²) |
|---|---|---|---|---|---|
| 1 | rec_A | 13 | 3 of 3 | 0.99 | 2.93 |
| 2 | rec_A | 7 | 2 of 2 | 0.84 | 3.44 |
| 3 | rec_B | 7 | 2 of 5 | 0.91 | 2.05 |
| 4 | rec_A | 3 | 2 of 2 | 0.67 | 2.51 |
| 5 | rec_B | 5 | 1 of 1 | 0.99 | 2.08 |
| 6 | rec_B | 4 | 1 of 1 | 1.00 | 2.13 |
| 7 | rec_B | 4 | 1 of 2 | 0.89 | 1.95 |
| 8 | rec_A | 4 | 1 of 2 | 0.86 | 3.14 |
| 9 | rec_B | 4 | 1 of 1 | 1.00 | 5.21 |
| 10 | rec_B | 2 | 1 of 2 | 0.79 | 2.31 |
| 11 | rec_A | 2 | 1 of 1 | 0.71 | 1.07 |
| 12 | rec_A | 2 | 1 of 3 | 1.00 | 0.98 |
| 13 | rec_B | 1 | 1 of 2 | 0.98 | 2.59 |
| 14 | rec_B | 1 | 1 of 1 | 0.97 | 2.84 |
