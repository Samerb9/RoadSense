# The iPhone app: running it, recording, data format, structure

Moved out of the README, which now keeps the parts a reviewer can run without a phone. The screenshots and the video in `SHOWCASE.md` show the app without one.

## Build it on your own iPhone (for a reviewer)

Not tested on another Apple account or Mac. You need a Mac with Xcode, Node, and an iPhone with Developer Mode on.

1. Clone the repository.
2. In `app/app.config.ts`, change `com.chris.roadsense` to an identifier of your own (the original is registered to the team's account).
3. With the iPhone plugged in, from the `app` folder:

```bash
npm install
npx expo run:ios --device --configuration Release
```

If signing fails, open the generated project in `app/ios` with Xcode, choose your team under Signing & Capabilities, and run it from there. The built-in model runs on the phone, so no server is needed to try detection.

## Run the app on an iPhone

The app is built with EAS (account `parrymiles`, project `roadsense`). Three profiles in `app/eas.json`:

| Profile | What it is | How it reaches the phone |
|---|---|---|
| `production` | Release build, store signed, bundle ID `com.chris.roadsense` | `eas build --platform ios --profile production --auto-submit` uploads it to TestFlight |
| `device` | Same release build, ad-hoc signed for registered devices | Download the .ipa and run `ios install --path=<ipa>` over USB |
| `dev` | Dev client "RoadSense Dev", bundle ID `com.chris.roadsense.dev`, installs next to the production app | USB install, then `npx expo start --dev-client` |

Run builds from `app/` (`npx eas-cli` provides the `eas` command; Node 22 is what we used). JavaScript-only changes can be sent to an installed `device` or `production` build without a new build: `npx eas-cli update --channel device --message "what changed"` (the app downloads it in the background and applies it the next time it opens). Native changes, new packages with native code and changes to `app.json` still need a build. Each build asks for an Apple sign-in once.

Daily development uses the dev client:

```bash
cd app
npm install
APP_VARIANT=development npx expo start --dev-client
```

Open RoadSense Dev on the phone (or scan the QR code with the camera). The phone and laptop must be on the same Wi-Fi network. JavaScript changes reload live. Native changes (new packages with native code) need a new `dev` build.

Before the first real drive, open **Drives → Sensor check** with the phone in its mount. It should show **≥ 45 Hz**, a max gap under ~100 ms, |g| ≈ 9.8, and a GPS fix.

Tests (pure logic only, for example the model and signal tests):

```bash
cd app && npx jest src/__tests__/csv.test.ts src/__tests__/roadsense src/__tests__/runs src/__tests__/controller src/__tests__/merge src/__tests__/distance src/__tests__/position src/__tests__/upload src/__tests__/latency_bench
```

## Recording flow

1. **New drive:** route, car and mount. The values are remembered for the next drive.
2. **Calibrate:** with the phone mounted and the car stopped, hold still for 3 s. This records the gravity vector, which gives the phone's orientation.
3. **Record:** the passenger taps Pothole, Speed bump, Manhole, Rough patch or Other. Undo removes the last tap. Hold Stop to end the drive. The screen stays awake, and the app must stay in the foreground, because iOS pauses the sensors otherwise.
4. **Drive detail:** shows stats and label counts. **Share as zip** sends `data.csv`, `labels.csv` and `meta.json` by AirDrop, Files or WhatsApp.

If the app is killed mid-drive, the data up to the last write (≤ 2 s earlier) is kept. On the next launch the drive is marked `recovered`.

## Data format (one folder per drive)

`data.csv`, sampled at about 50 Hz:

| column | meaning |
|---|---|
| `t_ms` | Unix time, in ms. The first sensor timestamp is anchored to the phone clock |
| `ax, ay, az` | acceleration **including gravity**, m/s², in phone axes |
| `gx, gy, gz` | gravity estimate, m/s². The vertical component is `(a · g) / |g|` |
| `lat, lon, speed_mps, gps_acc_m` | latest GPS fix (1 Hz), forward-filled. Empty if the fix is older than 5 s |
| `wx, wy, wz` | rotation rate, rad/s (DeviceMotion). Added for the RoadSense model, which uses the gyroscope. Older drives have 12 columns without these |
| `label` | class written on the sample nearest a tap, if any. **`labels.csv` is the source of truth** |

`labels.csv`: `t_ms,label,lat,lon`, one row per tap, after undos. lat/lon is the latest GPS fix at the moment of the tap, and is empty if there was no fix in the last 5 s. Taps come late (reaction time), so shift them when building windows.

`meta.json`: route, car, mount, phone model, OS, calibration gravity and std, measured Hz, gap count (dropouts > 250 ms), distance, and label counts.

Note: the `label` column in `data.csv` is written as samples are flushed. An undo pressed more than ~1.5 s after a tap removes it from `labels.csv` but not from `data.csv`. Always rebuild labels from `labels.csv`.

## App structure (`app/src`)

```
app/         routes: (tabs)/(drives), (tabs)/(map), drive/{new,record,review,[id]}, detect, performance, server, settings, debug/sensors
sensors/     DeviceMotion at 50 Hz, GPS watcher
recording/   session (singleton recorder), align (clock, rate meter, GPS forward-fill, label alignment)
detection/   on-device model, windows, runs of flags, the upload queue
auto/        hands-free trips (background location)
api/         server client and upload
review/      chart and label editing
storage/     drive folders, CSV encode/parse, zip export, remembered setup
map/         clustering, ranking, feedback, point sheet
data/        map point sources (your labels, your detections, and merged potholes from the server)
motion/      animation timings
components/, theme/, settings/, perf/, labeling/, lib/, haptics.ts, __tests__/
```

## Map

The map shows three sources, each with its own toggle:
- **Mine:** labels from your own drives, drawn with a black outline.
- **Detected:** the on-device model's detections.
- **Merged:** DBSCAN clusters from the API, shown only when a server address is set in Settings. With no server there are no merged points (there are no sample points).

Event types are told apart by icon and label (see `UI_STYLE.md`). Opacity follows confidence, and the badge shows the number of confirmations. The List view ranks points by `confidence × ln(1 + confirmations)`.
