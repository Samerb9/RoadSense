# Changelog

Newest first. Store builds, decisions and known issues. Not a list of commits.

## 2026-12-01

- The trip log now records the build number with the app version (for example `1.0.0 (12)`), so a logged trip can be traced to the build that made it. JavaScript only; it goes out with the next over-the-air update.

- Alerts are now placed where the strongest jolt of their window happened, interpolating between GPS fixes, not at the fix from the end of the window. A window is 2.5 s long, so the old position could be 35 to 40 m past the jolt at driving speed, while the server merges only places within 15 m; the merge simulation with position error shows the top-20 precision falling from 0.75 to 0.58 at a 20 m error. JavaScript only; detections saved earlier keep their old positions.

- Three fixes from looking at the first drive again: (1) the map drew every Auto alert twice, as a label and as a detection, so unreviewed Auto drive labels are no longer drawn; (2) one jolt could still be reported twice when two runs of flagged windows were up to 3 s apart, so runs now join across the window length plus one step (3 s for the RoadSense model, 1.5 s for the threshold detectors), and the saved data is merged once more with that gap, starting from each Auto drive's saved original labels so the result is the same as merging the originals once; (3) Auto drives showed 0.0 km because an Auto drive holds only short clips, so the distance is now counted from the trip's location fixes (older Auto drives keep 0.0 km). JavaScript only, sent as over-the-air updates.

- (Superseded: the merge gap was first 2 s, giving 79 alerts, then 3 s, giving the final 66; the 49 and 30 quoted in older entries were counted at 2 s.) Detections and Auto drive labels saved before the app merged runs itself are now merged automatically, once, the first time this version starts (no button): gaps up to 2 s become one, the most confident detection is kept, and each Auto drive's original labels are saved once as `labels_before_merge.csv`. JavaScript only, sent as an over-the-air update.

- Sensitivity tiles now also work for the RoadSense model, as a cut-off on the hit probability (first Low 0.75, Medium 0.65, High 0.55, then raised to Low 0.80, Medium 0.70, High 0.60 because macro-F1 is highest at 0.70 and the cut-off chosen from the other folds was 0.70 in four folds of five). Measured on held-out recordings, 0.65 to 0.70 removes about a third of the false alerts for about a sixth of the hits found. This is a JavaScript-only change, and it was sent as the first over-the-air update (channel `device`, 1 December 2026) to build 12 (1.0.0, build 12, runtime fingerprint 0df9e3bc; the first screenshots in `docs/evidence/screenshots` and the morning's trips are from build 8, which came before), then checked on the phone: after two launches the Detect screen showed the Low, Medium and High tiles with Medium selected.

- Added over-the-air updates (`expo-updates`, runtime version by native fingerprint, channels `device`, `production` and `development` in `app/eas.json`). The next build is the first that can receive them, so a JavaScript-only change can reach the phone with `cd app && npx eas-cli update --channel device --message "..."` instead of a new build. The app launches straight from what it has and downloads an update in the background, applied the next time it opens, so a drive never waits on the network. Changes to native code or config still need a build.

- First real Auto drives (two trips, 253 detections) looked too high. Checked on the detections themselves: in the 8:55 AM drive 140 of 195 gaps between detections were exactly 1.5 s, the repeat guard, so one jolt or one rough stretch fired a train of detections (runs of up to 27). The model flags every overlapping 2.5 s window that still contains a jolt. Detections are now merged into one per run of flagged windows (`detection/runs.ts`, gaps under 1.5 s join a run). Merging the saved detections the same way gives about 49 alerts for the 196 in that drive and 30 for the 57 in the other, so roughly three times fewer. Needs a new build; detections already saved keep their duplicates.

- Auto made two trips in what felt like one continuous drive. From the trip log: trip 1 ran 08:55:17 to 09:27:47 and trip 2 started 09:36:54, about 9 minutes later (trip 1's last detection was at 09:07:40, 20 minutes before it ended). Most likely cause, consistent with the driver's report of a traffic jam but not checked against saved speeds: a jam below about 5 km/h for 2 minutes ended trip 1, and a new trip needs 20 km/h for 10 s, which slow traffic never reaches. Changed: a trip now starts above about 14 km/h and ends only after 5 minutes nearly stopped.

## 2026-11-30

- The built-in RoadSense model is now the default detector, with the training signal rebuilt on the phone, rotation rate (`wx, wy, wz`) recorded in drives, and an automatic trip log with latency, Hz and battery. Made-up data removed from release builds: no sample points on the map, and the Mock detector is development only. Needs a new build (the gyroscope columns and trip log only exist in builds made after this).
- Checked on an iPhone 15 Pro (dev build): the model ran at 50 Hz with GPS and no errors, 0.8 ms per window on the Performance screen. Not measured yet: a real drive, battery per hour, a second phone or car.
- New app icon, splash and in-app mark: an amber pin with a pothole in it and signal arcs over a navy road, on dark navy. Sources and the generator are in `app/scripts/icon-source/` (`make-pin-icons.py`). Splash background is now navy.
- Device build 7 started with `eas build --profile device`. Builds 6 and 7 were cancelled before finishing: 6 still had sample map points, and 7 was replaced to include the new logo.

## 2026-11-17

- Auto mode (background detection), model import, a speed gate, and Auto drives made of clips. Needs a new dev build and release build (background location and `expo-task-manager`). Tested here: the pure logic (controller, clip recorder, model checks, speed gate). Still to check on a real device: arming, starting by itself, background sensors with the screen locked, and battery use.

- Usability pass: a clearer home (Record and Detect tiles), one Record setup screen with live checks, no outlines anywhere (tonal buttons, soft cards), sensitivity tiles, the live shake line, route map, rename, select and share all, server status, and Settings. No instruction text was added on purpose, see `UI_STYLE.md`.

- Added the shared feature spec (`FEATURE_SPEC.md`, `spec/features_ref.py`, 30 test vectors), the threshold baseline and live detection, the Performance screen, the server link and API contract (`API_CONTRACT.md`), the label review chart, and the FastAPI server with the Leaflet dashboard (`api/`).
- Checked on an iPhone 15 Pro: detection ran at 50 Hz with 0.30 ms mean per window live; the threshold detector measured 0.027 ms mean and 0.037 ms at the 95th percentile over 2000 windows; detections uploaded to the server on the laptop over Wi-Fi and merged into a new pothole; the review chart moved a label and kept it. Not measured yet: the 10 minute battery run, and a detection from a real pothole.
- Fixed: releasing the Hold to stop button on the Detect screen started a new run (the stop and start buttons shared one instance).

- Motion pass: shared motion values, press animation on controls, sliding confirmation sheet, eased point card, native timed calibration bar, one-step handoff from recording to the summary. Map markers no longer have a heavy outline, which looked like a black ring around the location dot.

- Second UI pass: one light blue brand colour, event types told apart by icon, road mark logo and icon, native stack headers with Liquid Glass buttons and a native Filters menu, map stays mounted when switching to the list. The new icon and splash need a new build to show up.

- First TestFlight build of the production app (`com.chris.roadsense`, build 2). Internal group "Team (Expo)".
- Ad-hoc release build for USB install (`device` profile) and a dev client variant (`dev` profile, `com.chris.roadsense.dev`, named RoadSense Dev) that installs next to the production app.
- UI redone with design tokens, shared components and the native Liquid Glass tab bar. See `UI_STYLE.md`.
- Measured on an iPhone 15 Pro: 49.9 Hz, no gaps over a 40 second drive.
- Known: points recorded at the phone's own position sit under the blue location dot on the map.
