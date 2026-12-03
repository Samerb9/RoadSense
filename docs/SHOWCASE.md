# App walkthrough (screenshots)

For a reader who cannot run the iPhone app. These are screenshots of the release build (version 1.0.0, build 8) on an iPhone 15 Pro, taken on 30 November 2026 while the phone sat on a desk. They show the screens and the figures the report cites, not a drive: the captioned video, `evidence/demo.mp4`, shows more screens (the phone was still, so it is not a drive either), and the labelled drives' numbers are in `evidence/third_drive.md`; no separate screenshots of them were taken. The drives shown are two short test recordings with the phone sitting still.

| Screen | What it shows | Supports |
|---|---|---|
| ![Home](evidence/screenshots/home.png) | **Home.** The Record tile, the **Auto** switch turned on, a count of drives, distance and labels, and the recent drives. | Working application (report section 10) |
| ![Record setup](evidence/screenshots/record-setup.png) | **Record setup.** Live checks before a drive: sensor rate (50 Hz), GPS accuracy, battery, storage; route and car name; the mount. | Section 8 (rate), section 10 |
| ![Detect running](evidence/screenshots/detect-running.png) | **Detect.** Live detection after 9 seconds: 50 Hz, GPS accuracy 2 m, and a live line of the vertical acceleration. The detector in use is the built-in RoadSense model (the default). | Sections 8 and 10 |
| ![Performance](evidence/screenshots/performance.png) | **Performance, latency.** Features plus prediction for the RoadSense model over 2,000 synthetic windows on the phone: mean 0.544 ms, 95th percentile 0.562 ms, slowest 0.711 ms. A real window arrives every 500 ms. This screenshot is from an older build (1.0.0, build 8): its battery caption says 1% steps, while the app in this repository says 5%, which is what iOS reports. | Section 8 (latency) |
| ![Trip log](evidence/screenshots/triplog.png) | **Performance, trip log and battery.** The automatic log of Auto trips and Detect runs, with the button to share it as CSV, and the 10 minute battery run. Empty here because no run over a minute had been logged since it was cleared; the three Auto trips of 1 December are in `evidence/trip_log_1dec.csv`. | Section 8 (battery, latency while driving) |
| ![Drive detail](evidence/screenshots/drive-detail.png) | **A finished drive.** 2 minutes 58 seconds at 50 Hz with 0 gaps, recorded by the team while the Detect screen was also running (the screenshot shows only the drive's result). The five label types are counted (all 0 here: no events, phone on a desk). | Section 8 (rate, recording and detection at once) |
| ![Review](evidence/screenshots/review.png) | **Review.** The whole-drive chart of vertical acceleration and a 10 second zoom, where labels are moved, retyped or added. Flat here because the phone was still. | Success condition and failure analysis (confirming detections) |
| ![Server](evidence/screenshots/server-sharing.png) | **Server sharing.** The "Send detections" switch (off by default) and the statement that only position, type and confidence leave the phone. Seven detections wait to send. The address field is cropped out. | Responsible ML, privacy (section 9) |
| ![Settings](evidence/screenshots/settings.png) | **Settings.** Units, haptics, data on the phone and its deletion, and the version, 1.0.0 (8), confirming which build these screenshots come from. | Section 13 (version traceable) |
| ![Dashboard](evidence/screenshots/dashboard.png) | **Dashboard.** The map and sorted list of candidate places (the screenshot says ranked; it is a sort order, not a validated ranking), with class and minimum-confirmation filters. The positions are synthetic seed data (270 detections in 12 simulated drives), not real roads or real drives. | Sections 8 and 10 (merging, map) |

## What is not shown yet

- Screenshots of a drive with real events (the Review chart with spikes and labels, an Auto trip's clips). The labelled drives' numbers are in `evidence/third_drive.md` and `evidence/fourth_drive.md`; the demo video shows the map and a recording with label taps.
- A battery figure logged by the app: the 82 minute trip of 3 December was read by hand, and the app only sees 5% steps.
- A second phone.

No screenshot shows a real map position; the dashboard picture uses synthetic data.

The video was recorded on 1 December with an older build, so some wording differs from the code now (battery "1% steps", "most confirmed first", "confirmed 1×"; the app reads 5% steps and the places are unverified). Settings shows "Model: None", which refers to an imported model file: the built-in RoadSense model is in use.

**Video.** `evidence/demo.mp4` is a 64 second captioned screen recording taken from the phone (scripts: `evidence/record_demo.sh` and `evidence/make_demo.py`): Drives with Auto mode on and the real Auto trips, the map at city level with its filters, the list, a recording with a pothole and a speed bump label, Detect running live at 50 Hz, Sensor check (the GPS position is hidden), Performance (0.544 ms mean per window) with the trip log of Auto runs, and Settings. It is silent and the phone was still. The Server screen is left out because it shows the server address.

| Time | Screen |
|---|---|
| 0:00 | Drives, with Auto mode on and the real Auto trips |
| 0:02 | Map at city level |
| 0:04 | Filters |
| 0:08 | List of detections |
| 0:14 | Drives again (Auto trips) |
| 0:24 | Record setup (sensor rate, GPS, battery, storage) |
| 0:28 | Recording: tapping the pothole and speed bump labels |
| 0:30 | The saved drive with its labels |
| 0:37 | Detect running live at 50 Hz |
| 0:45 | Sensor check (GPS position hidden) |
| 0:51 | Performance: latency 0.544 ms mean |
| 0:54 | Trip log of Auto runs |
| 1:01 | Settings |
