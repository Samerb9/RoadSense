# Second real drive (1 December 2026, 12:10 PM): Auto, on the updated app

An Auto trip on build 12 with the over-the-air updates applied that morning (repeat merging across 3 s, the Auto distance count, slow-traffic thresholds and the Medium sensitivity cut-off of 0.70; the alert-position change came later and is not in this trip). Figures from the phone's Drives list and from the trip log shared as CSV (`docs/evidence/trip_log_1dec.csv`, the three Auto trips of the day; the first two are the morning's trips on build 8). **The alerts have not been reviewed yet**, so there is no precision figure. Positions are not published.

| | Value |
|---|---|
| Trip | one trip, 22.84 min by the trip log (the Drives list shows 22:42, the span of its sensor clips) |
| Distance | 11.5 km (counted from the trip's location fixes; the first Auto drive with a distance) |
| Alerts | 31 (23 potholes, 8 speed bumps), one per run of flagged windows |
| Alert rate | 31 alerts in 22.84 minutes is about 1.36 a minute, and 2.7 per kilometre. These are all alerts, unreviewed; they are not the README's 1.3 false alerts per minute (1.57 fully nested), which is an offline rate that counts only alerts with no real hit in them |
| Trip log entry | 22.84 min, 50 Hz, 2,736 windows, 31 detections, battery read 85% to 85% (not charging). The log's "0 per hour" is not a measurement: the app reads the battery in 5% steps, so this bounds drain only at about 13% per hour |
| Per-window latency while driving | mean 3.38 ms, 95th percentile 4.48 ms, maximum 11.41 ms (features, resampling and prediction, measured on the real windows of the trip) |

## What it shows

- **Repeats are merged as the alerts are made.** The morning's first drive reported 196 detections between its first and last detection, about 12 minutes apart (the trip itself lasted 32.5 minutes), before the fix; this trip reports 31 alerts in 23 minutes.
- **Auto counts distance.** The earlier Auto drives showed 0.0 km because an Auto drive holds only short clips; this one shows the trip's real distance.
- **Battery cost of Auto: only loosely bounded.** An earlier version of this file claimed about 2.6% per hour or less, assuming 1% steps. That was wrong: the app can only read the battery in 5% steps (iOS rounds it; every value in the trip log is a multiple of 5). The unchanged 85% over 23 minutes (screen off by the team's account) shows only less than about one 5% step, at most about 13% per hour. A trip of two hours or more is needed.

## Real windows, from the trip log

All three Auto trips ran at 50 Hz and processed every window: 2,736 windows in 22.84 minutes is one every 0.5 s (22.84 minutes x 120 windows a minute = 2,741), and the same holds for the 3,895 windows in 32.5 minutes and the 5,373 in 44.81 minutes. Per-window latency in the running app was 2.59 to 3.72 ms on average, 4.30 to 4.48 ms at the 95th percentile and 11.4 ms at most, about 0.9% of the 500 ms between windows at the 95th percentile. That is higher than the 0.54 ms of the Performance screen's synthetic benchmark, because the trip figure includes resampling to the training signal and the app's other work. The first two trips were charging (battery 10% to 35% and 45% to 65%), so they report no battery per hour.

## Recompute it

`python ml/trip_log_summary.py` recomputes the windows per minute, latency ranges, detection rates and the battery bound from `docs/evidence/trip_log_1dec.csv`. The log records only the app version 1.0.0; the build number is recorded from the next version of the app on.

## Not yet known

Whether the alerts are real (needs the Review step), anything about merging two drives (needs the same road driven twice).
