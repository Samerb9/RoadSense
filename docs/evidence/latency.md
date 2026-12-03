# Evidence for the on-device figures

How each phone figure in `docs/REPORT.md` was obtained. Written so a reviewer knows which are transcribed from the
screen and which a command reproduces.

## Latency on the phone (release build, screenshot)

On the installed release build (version 1.0.0, build 8), 30 November 2026, iPhone 15 Pro: Performance screen, "Measure latency", detector RoadSense model, 2,000 synthetic windows: **mean 0.544 ms, 95th percentile 0.562 ms, slowest 0.711 ms.** Screenshot: `screenshots/performance.png`. The version is confirmed on `screenshots/settings.png`.

## Latency on the phone (earlier reading, development build, transcribed)

- **What:** features plus prediction per window for the RoadSense detector, over 2,000 synthetic windows (125 samples each).
- **Where read:** Performance screen, "Measure latency" (`app/src/app/performance.tsx`, `app/src/perf/benchmark.ts`).
- **Device and build:** iPhone 15 Pro, iOS 27.0, the development client "RoadSense Dev", 30 November 2026.
- **Values read from the screen:** mean 0.800 ms, 95th percentile 0.822 ms.
- **How it was captured:** the values were read from the screen's text by an automated helper and written down. A screenshot was not saved at that time. The release build's screenshot is `screenshots/performance.png` (see the section above).

## Latency on a development machine (reproducible)

```bash
cd app && npx jest src/__tests__/latency_bench
```

Prints the mean, 95th percentile and maximum over 2,000 windows on the machine that runs it. On the team's laptop it printed
a mean of about 2.5 ms and a 95th percentile of about 3 ms. That is slower than the phone because the test runs under jest with a 1 ms timer resolution, so it overstates the cost. It is a check that the work per window is small next to the 500 ms between windows, not the phone's figure.

## Sampling rate with recording and detection at once

- **What:** the phone recorded a drive while the detector ran, for about 3 minutes, sitting still.
- **Observed:** Hz 50 and gaps 0 on the drive's detail screen (duration 2:58). A second run with Auto armed: Hz 49.9, gaps 0 (duration 1:29).
- **Where the data is:** each drive's `meta.json` on the phone (`measured_hz`, `n_gaps`). The two test drives' `meta.json` files were not exported, so the 50 Hz and 2:58 figure rests on the screenshot (`docs/evidence/screenshots/drive-detail.png`) and not on a file; the sustained-rate evidence is the trip log (`trip_log_1dec.csv`, 50 Hz over 22 to 45 minute trips).

## Not measured yet

A battery per hour logged by the app (the 82 minute trip of 3 December was read by hand, about 2.2% per hour, `fourth_drive.md`): the 23 minute trip of 1 December gives only a loose bound (about 13% per hour or less, since the app reads the battery in 5% steps; `second_drive.md`). Runs while driving are in the trip log (`trip_log_1dec.csv`): three Auto trips of 22 to 45 minutes at 50 Hz.
