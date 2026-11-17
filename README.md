# RoadSense

EECE 490 (AUB) semester project: detecting and mapping potholes with smartphone sensors.

| Folder | What | Owner |
|---|---|---|
| `app/` | Expo (React Native) app: drive recorder, labeling, map, and later on-device detection | Christopher |
| `api/` | FastAPI service that receives detections and merges them with DBSCAN (not started) | Christopher |
| `dashboard/` | Web map of ranked potholes (not started) | Christopher |
| `ml/` | Preprocessing, features, models, evaluation (Samer's repo or folder) | Samer |

## Run the app on an iPhone

The app is built with EAS (account `parrymiles`, project `roadsense`). Three profiles in `app/eas.json`:

| Profile | What it is | How it reaches the phone |
|---|---|---|
| `production` | Release build, store signed, bundle ID `com.chris.roadsense` | `eas build --platform ios --profile production --auto-submit` uploads it to TestFlight |
| `device` | Same release build, ad-hoc signed for registered devices | Download the .ipa and run `ios install --path=<ipa>` over USB |
| `dev` | Dev client "RoadSense Dev", bundle ID `com.chris.roadsense.dev`, installs next to the production app | USB install, then `npx expo start --dev-client` |

Run builds from `app/`. Each build asks for an Apple sign-in once.

Daily development uses the dev client:

```bash
cd app
npm install
APP_VARIANT=development npx expo start --dev-client
```

Open RoadSense Dev on the phone (or scan the QR code with the camera). The phone and laptop must be on the same Wi-Fi network. JavaScript changes reload live. Native changes (new packages with native code) need a new `dev` build.

Before the first real drive, open **Drives → Sensor check** with the phone in its mount. It should show **≥ 45 Hz**, a max gap under ~100 ms, |g| ≈ 9.8, and a GPS fix.

Tests (pure logic only):

```bash
cd app && npx jest src/__tests__/csv.test.ts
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
| `label` | class written on the sample nearest a tap, if any. **`labels.csv` is the source of truth** |

`labels.csv`: `t_ms,label,lat,lon`, one row per tap, after undos. lat/lon is the latest GPS fix at the moment of the tap, and is empty if there was no fix in the last 5 s. Taps come late (reaction time), so shift them when building windows.

`meta.json`: route, car, mount, phone model, OS, calibration gravity and std, measured Hz, gap count (dropouts > 250 ms), distance, and label counts.

Note: the `label` column in `data.csv` is written as samples are flushed. An undo pressed more than ~1.5 s after a tap removes it from `labels.csv` but not from `data.csv`. Always rebuild labels from `labels.csv`.

## App structure (`app/src`)

```
app/         routes: (tabs)/index (drives), (tabs)/map, drive/{new,calibrate,record,[id]}, debug/sensors
sensors/     DeviceMotion at 50 Hz, GPS watcher
recording/   session (singleton recorder), align (clock, rate meter, GPS forward-fill, label alignment)
storage/     drive folders, CSV encode/parse, zip export, remembered setup
map/         clustering, ranking, feedback, point sheet
data/        map point sources (labels now; detections and API later; mock merged points)
```

## Map

The map shows three sources, each with its own toggle:
- **Mine:** labels from your own drives, drawn with a black outline.
- **Detected:** the on-device model's detections (phase 3).
- **Merged:** DBSCAN clusters from the API. Until the API exists, these come from `data/mockMerged.ts`.

Colors: pothole red, speed bump amber, manhole blue, rough purple. Opacity follows confidence, and the badge shows the number of confirmations. The List view ranks points by `confidence × ln(1 + confirmations)`.
