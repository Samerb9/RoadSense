# Features

What the app does today, and what is deliberately not built. Update this in the same change whenever a feature is added, removed or changed.

## Built

- **Recorder:** setup (route, car, mount), 3 second gravity calibration, recording at 50 Hz with GPS, five passenger label buttons with undo, hold to stop, live Hz, GPS accuracy, speed, distance and gap count.
- **Storage:** one folder per drive with `data.csv`, `labels.csv` (with the GPS position of each tap) and `meta.json`. Data is appended every 2 seconds, and an interrupted drive is repaired on the next launch.
- **Drives:** list, detail with stats and label counts, share as zip, delete with confirmation.
- **Sensor check:** live Hz, longest gap, gravity size and GPS, used before a drive.
- **Map:** native tab bar and native Liquid Glass header buttons, a native Filters menu (type, source, 70% confidence), clustering, glass detail card with "False alarm" and "Fixed", ranked list over the map, locate button. Points come from your own labels, your detections and, when a server is set, merged potholes from it. There are no sample points.
- **Motion:** shared motion values, native-driver press, sheet and fade animations, Reduce Motion respected.
- **Brand:** amber pin with a pothole and signal arcs over a navy road (`app/scripts/icon-source/make-pin-icons.py` writes the icon, splash and in-app mark), light blue accent in the UI.

- **Detection (threshold baseline):** live detection from the 50 Hz stream with 1 s windows every 0.5 s, 13 features per `docs/FEATURE_SPEC.md`, threshold or speed-adjusted threshold or mock detector, adjustable threshold, a forest evaluator for the exported model (stub until Samer's model exists), a local queue of detections, shown on the map as "Detected".
- **Performance screen:** latency of features plus prediction over 2000 windows (mean, 95th percentile, max), and a 10 minute battery run reported as percent per hour. Results can be shared as text for the report.
- **Server link:** server address, optional API key and an off-by-default "Send detections" switch (only detection fields are sent, see `docs/API_CONTRACT.md`). Merged potholes and feedback use the server when one is set. Without one, the map shows no merged points.
- **Review labels:** a chart of vertical acceleration for the whole drive and a 10 s zoom, with the labels marked. Select a label, move it by tapping or nudging by 0.1 s, change its type, delete it, or add one. The original taps are kept in `labels_raw.csv`.

- **Home:** one big Record tile (a Detecting tile appears while detection runs), an overview (drives, distance, labels), a searchable list of drives, Select (share or delete several), Share all, and a More menu for Detect, Sensor check, Performance, Server and Settings.
- **Record setup:** one screen with live checks (sensor rate, GPS, battery, storage), the route, car and mount, and one Start button that calibrates by itself. A drive without a name gets one from the date.
- **Live shake line** on the recording and detection screens.
- **Detect sensitivity:** Low, Medium and High tiles. For the threshold detectors they set the jolt threshold; for the RoadSense model they set a cut-off on the probability that a window is a hit (0.80, 0.70, 0.60; default Medium), chosen from the held-out sweep in `ml/results/e13_threshold_sweep.md`. Detector type and the exact threshold are under Advanced.
- **Route map** on each drive, with the labels marked.
- **Rename** a drive.
- **Server status:** a small notice when the server is offline or detections are waiting, and detections send themselves when the app comes into view and the server answers.
- **Settings:** units (metric or imperial), haptics, delete all drives, delete detections, version.

- **Mock detections** (the Mock detector under Advanced, development builds only) are counted and buzz the phone, but are never saved, shown on the map or sent to a server.

- **Auto mode.** A switch on the home screen. While on, the app watches your speed cheaply in the background (the system shows its location indicator) and **starts by itself above about 14 km/h** (so slow traffic counts), detects potholes with the model, and ends the trip after about 5 minutes nearly stopped (a jam or a long light does not end it). Each trip makes one "Auto" drive containing about 10 second raw clips around every detection, labelled by the model, plus the detections themselves (shown as "Detected" pins). Windows are gated by speed, so picking the phone up while standing still is not a pothole. It stops and switches itself off if the battery drops under 15% and the phone is not charging.
- **Model import.** Settings, Model: import the forest JSON exported by the Python side (format in `FEATURE_SPEC.md`). It is checked before use (shape, indexes, no loops, size). With a model, Auto and Detect use it. Without one, Auto uses the built-in RoadSense model (or the threshold detector scaled by speed if you picked it).
- **Limits of Auto (iOS).** It needs "Always" location access and a build that includes the background location mode and `expo-task-manager`. It works while the app is running in the background, including with the screen locked. If the app is **force-quit**, iOS does not restart it. Motion sensors in the background are expected to keep working under background location, and are checked on a real device. A public App Store release needs a justification for Always location.

- **RoadSense model (default detector).** Samer's logistic regression, built into the app (`src/detection/roadsense/`): 2.5 s windows, 16 features from vertical and horizontal acceleration and the gyroscope, rebuilt from the phone's samples the way the training data was (100 Hz grid, pairs averaged to 50 Hz). Checked against the model's own reference windows. Windows known to be under 2 km/h are skipped. See `FEATURE_SPEC.md`.
- **Rotation rate in drives.** `data.csv` has three extra columns, `wx, wy, wz` (rad/s). Older drives with 12 columns still open. `ml/score_drive.py` scores a drive with them.
- **Trip log.** Every Auto trip and Detect run over a minute adds a line by itself (detector, time, windows, detections, latency, Hz, battery and battery per hour for runs over 10 minutes). Performance screen, Trip log: share as CSV or clear.
- **API.** Dockerized FastAPI service and map dashboard under `api/`, with `scripts/check_failures.py` for bad-input checks.

- **Repeats merged automatically.** Detections made now are one per run of flagged windows. Detections and Auto drive labels saved by earlier versions are merged once, quietly, the first time a version that knows about it starts (gaps up to 3 s, the window length plus one step; the most confident detection kept; each Auto drive keeps its original labels in `labels_before_merge.csv`; a trip that ended less than 10 minutes ago is left for the next launch).

## Not built yet

- A model trained on the app's own recordings. The built-in one was trained on another logger's data.
- Importing another logger app's export.

## Deliberately not built

- Background recording. iOS pauses sensors in the background, so the screen stays awake and the app stays in the foreground.
- Driver-facing controls. The driver never touches the phone.
