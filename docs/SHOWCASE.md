# App walkthrough (screenshots)

For a reader who cannot run the iPhone app. These are screenshots of the release build (version 1.0.0, build 8) on an iPhone 15 Pro, taken on 30 November 2026 while the phone sat on a desk. They show the screens and the figures the report cites, not a drive: the screens that need a real drive are in the captioned video, `evidence/demo.mp4`, and the labelled drives' numbers are in `evidence/third_drive.md`; no separate screenshots of them were taken. The drives shown are two short test recordings with the phone sitting still.

| Screen | What it shows | Supports |
|---|---|---|
| ![Home](evidence/screenshots/home.png) | **Home.** The Record tile, the **Auto** switch turned on, a count of drives, distance and labels, and the recent drives. | Working application (report section 10) |
| ![Record setup](evidence/screenshots/record-setup.png) | **Record setup.** Live checks before a drive: sensor rate (50 Hz), GPS accuracy, battery, storage; route and car name; the mount. | Section 8 (rate), section 10 |
| ![Detect running](evidence/screenshots/detect-running.png) | **Detect.** Live detection after 9 seconds: 50 Hz, GPS accuracy 2 m, and a live line of the vertical acceleration. The detector in use is the built-in RoadSense model (the default). | Sections 8 and 10 |
| ![Performance](evidence/screenshots/performance.png) | **Performance, latency.** Features plus prediction for the RoadSense model over 2,000 synthetic windows on the phone: mean 0.544 ms, 95th percentile 0.562 ms, slowest 0.711 ms. A real window arrives every 500 ms. | Section 8 (latency) |
| ![Trip log](evidence/screenshots/triplog.png) | **Performance, trip log and battery.** The automatic log of Auto trips and Detect runs, with the button to share it as CSV, and the 10 minute battery run. Empty here because no run over a minute had been logged since it was cleared; the three Auto trips of 1 December are in `evidence/trip_log_1dec.csv`. | Section 8 (battery, latency while driving) |
| ![Drive detail](evidence/screenshots/drive-detail.png) | **A finished drive.** 2 minutes 58 seconds at 50 Hz with 0 gaps, recorded by the team while the Detect screen was also running (the screenshot shows only the drive's result). The five label types are counted (all 0 here: no events, phone on a desk). | Section 8 (rate, recording and detection at once) |
| ![Review](evidence/screenshots/review.png) | **Review.** The whole-drive chart of vertical acceleration and a 10 second zoom, where labels are moved, retyped or added. Flat here because the phone was still. | Success condition and failure analysis (confirming detections) |
| ![Server](evidence/screenshots/server-sharing.png) | **Server sharing.** The "Send detections" switch (off by default) and the statement that only position, type and confidence leave the phone. Seven detections wait to send. The address field is cropped out. | Responsible ML, privacy (section 9) |
| ![Settings](evidence/screenshots/settings.png) | **Settings.** Units, haptics, data on the phone and its deletion, and the version, 1.0.0 (8), confirming which build these screenshots come from. | Section 13 (version traceable) |
| ![Dashboard](evidence/screenshots/dashboard.png) | **Dashboard.** The map and ranked list of merged potholes, bumps and rough road, with class and minimum-confirmation filters. The positions are synthetic seed data (270 detections in 12 simulated drives), not real roads or real drives. | Sections 8 and 10 (merging, map) |
| ![Fresh case](evidence/screenshots/dashboard-try.jpg) | **Dashboard, Try a fresh case.** Anyone can pick a spot, send it as two drives and compare the expected result with the observed one. The two places shown are test points placed in the browser, not road data. | Section 10 (a fresh task through the interface) |

## What is not shown yet

- A drive with real events: the Review chart with spikes and labels, the Auto trip's clips and detections, the map with detected and merged points.
- A longer Auto trip for a tighter battery figure (the shared trip log of 1 December is in `evidence/trip_log_1dec.csv`).
- A second phone.

The map is left out until the drive because it shows the phone's location; it will be cropped or shown on a test area before it is added.

**Video.** `evidence/demo.mp4` is a 68 second captioned screen recording taken from the phone (scripts: `evidence/record_demo.sh` and `evidence/make_demo.py`): launch from the home screen, Drives with Auto mode on and the real Auto trips, the map at city level with its filters, the ranked list, a recording with a pothole and a speed bump label, Detect running live at 50 Hz, Sensor check (the GPS position is hidden), Performance (0.544 ms mean per window) with the trip log of Auto runs, and Settings. It is silent and the phone was still. The Server screen is left out because it shows the server address.

| Time | Screen |
|---|---|
| 0:00 | iPhone home screen, then launching RoadSense |
| 0:03 | Drives, with Auto mode on and the real Auto trips |
| 0:06 | Map at city level |
| 0:08 | Filters |
| 0:12 | Ranked list of detections |
| 0:18 | Drives again (Auto trips) |
| 0:28 | Record setup (sensor rate, GPS, battery, storage) |
| 0:32 | Recording: tapping the pothole and speed bump labels |
| 0:34 | The saved drive with its labels |
| 0:41 | Detect running live at 50 Hz |
| 0:49 | Sensor check (GPS position hidden) |
| 0:55 | Performance: latency 0.544 ms mean |
| 0:58 | Trip log of Auto runs |
| 1:05 | Settings |
