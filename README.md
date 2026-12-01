# RoadSense

EECE 490 (AUB) semester project: detecting and mapping potholes with smartphone sensors. Team: Samer Bannout (data and ML) and Christopher Ferzli (app, API, dashboard).

The full write-up, organised by the grading rubric with a check for every claim, is `docs/REPORT.md`. If you cannot run the iPhone app, `docs/SHOWCASE.md` walks through it with screenshots.

**Problem.** Municipalities do not know which streets are worst, because road damage is reported ad hoc and manual surveys are slow and expensive. RoadSense turns phones in ordinary cars into a survey: each phone classifies 2.5 s windows of its motion sensors as normal, speed bump or pothole, and a server merges detections from many drives into a ranked list of places for a maintenance crew to inspect.

**Intended user.** Municipal road-maintenance teams. The output is a ranked list for human inspection, not an automatic decision and not a driver warning.

**Approved real-world constraint** (proposal section 6): the model must run on the phone in real time, with a measured latency and battery budget per hour of driving. Also stated there: variability between phones, cars and mounts, and few labelled potholes (class imbalance).

**How it is handled today.** Potholes get fixed after drivers complain or a crew happens to see them. There is no continuous measurement, so the worst streets are not known and crews inspect by hearsay.

**Definition of success** (proposed by Christopher, to be confirmed with Samer before the defense). We searched and found no published acceptance threshold for crowdsourced pothole detection, so we do not invent a number. The tool is worth using if, on our drives, (1) the merged list is **clearly more precise than single-drive detections** on the same drives (at least 1.5 times), because merging is what justifies the server, and (2) the share of the top 20 merged places that hold a real defect is reported with counts and an interval, to be compared with a crew's own break-even (a visit pays off when the share exceeds visit cost divided by fix value). Precision matters more than recall: an empty street costs more than a missed pothole. Details and the published benchmarks used for context are in `docs/REPORT.md` section 2. Checked from the Review screen after the test drives.

| Folder | What | Owner |
|---|---|---|
| `app/` | Expo (React Native) iPhone app: drive recorder, labelling, Review, map, live detection with the built-in model, Auto mode | Christopher |
| `api/` | FastAPI service that receives detections and merges them across drives with DBSCAN, plus the web map dashboard. Dockerized | Christopher |
| `ml/` | Samer's model, data, inference code and results, vendored from github.com/Samerb9/RoadSense (see `ml/README.md`) | Samer |
| `docs/` | Feature spec, API contract, UI rules | both |

## Reproduce the main results

Python 3.13 with the pinned versions in `ml/requirements.txt` (scikit-learn must be 1.9.1 to load the model file).

```bash
pip install -r ml/requirements.txt
python ml/inference/test_parity.py                 # model, features and exported weights agree: prints ALL PARITY TESTS PASSED
python ml/reproduce.py                             # threshold rule vs logistic regression, fold by fold: prints PASS (quick, approximate)
(cd ml/src && python p3_run_model.py B1 M2)        # Samer's own code: rewrites ml/results/e1/B1 and M2 metrics identically (0.484, 0.502)
python ml/proxy_metrics.py && python ml/mitigation.py   # held-out proxies and follow-up tests: ml/results/e11_proxy.md, e10_followup.md
(cd api && python scripts/simulate_merge.py)       # SIMULATED effect of merging drives: ml/results/e12_merge_simulation.md
python ml/threshold_sweep.py                       # confidence cut-off sweep: ml/results/e13_threshold_sweep.md
python ml/operating_limits.py                      # signal-quality test on the sample recording: ml/results/e14_operating_limits.md
python -m pytest -q ml/tests                       # includes the replay regression check
cat ml/results/SUMMARY.md                          # the evaluation in one page: baselines vs models, nested leave-fold-out
```

The full training and evaluation (all experiments, tables, figures) is `python ml/run_all.py` (about an hour; run it in a copy because it rewrites `ml/results`). It was run end to end on 30 November 2026 and reproduced the committed results, with small differences listed in `docs/evidence/full_rerun.md`. Samer's repository also holds the training data pipeline. `ml/data/Dataset.csv` is the feature table it produces: 4,857 rows, of which 4,751 are unique (106 exact duplicates are removed first, as in all the reported numbers). Samer's code is in `ml/src`.

The phone app computes the same 16 features and the same probabilities in TypeScript, checked against the reference windows (`app/src/__tests__/roadsense.test.ts`, within 1e-6):

```bash
cd app && npm install && npx jest src/__tests__/roadsense
```

Score a drive recorded with the app, model against the threshold rule on the same windows:

```bash
python ml/score_drive.py <drive_folder>
```

## Run the API (Docker)

```bash
docker build -t roadsense-api api
docker run -d --name roadsense -p 8000:8000 -v roadsense-data:/data roadsense-api
python3 api/scripts/check_failures.py             # expected vs observed for bad inputs (all must say ok)
bash api/scripts/check_recovery.sh                # repeated use, kill the container, restart, nothing lost
```

Details, merging rules and endpoints are in `api/README.md`. The API and the ML code are separate environments: the API pins scikit-learn 1.6.1 (it only uses DBSCAN), while `ml/requirements.txt` pins 1.9.1 because the saved model file must load in the version that wrote it. The data `seed.py` posts is synthetic and only for demonstrating the dashboard.

Replay a recorded drive through the whole chain (sensor rows, model, detections, API, merged list) without a phone, using the sample drive in `ml/examples/sample_drive` (a real sensor recording with synthetic GPS positions):

```bash
python ml/replay_drive.py ml/examples/sample_drive --url http://localhost:8000 --drive-id a --again b
```

Expected: about 50 detections per drive and a merged list in which each place has 2 confirmations (the second drive is a copy, so this checks the pipeline, not the road).

## Try the whole workflow in five minutes

One server, two drives that hit the same pothole, and the merged result. No phone needed (the phone does the same through the Server screen):

```bash
docker build -t roadsense-api api && docker run -d --name roadsense -p 8000:8000 roadsense-api
for d in a b; do curl -s -X POST localhost:8000/detections -H 'Content-Type: application/json' \
  -d "{\"detections\":[{\"id\":\"try-$d\",\"drive_id\":\"drive-$d\",\"t_ms\":1731830400000,\"lat\":33.8999,\"lon\":35.4781,\"class\":\"pothole\",\"confidence\":0.8}]}"; done
curl -s localhost:8000/potholes
```

Expected, on a freshly started container: one pothole with `confirmations: 2` and confidence 0.96 (two independent drives agree). The pothole id (`p-1` on a fresh container) and the list differ if the container already holds other data. One drive alone is not listed, by design. Open `http://localhost:8000` for the same list on the map. On the phone: Settings, Server, enter `http://<laptop-ip>:8000` and switch on "Send detections"; Auto trips and Detect runs then upload on their own.

## Reliability: what happens when things go wrong

Checked with `api/scripts/check_failures.py` against the Docker container (with and without an API key), plus the app tests:

| Situation | Expected and observed |
|---|---|
| Raw sensor samples or any extra field sent | Refused with 422, so raw traces cannot leave the phone by mistake |
| Latitude out of range, confidence above 1, unknown class, empty or 501-item batch, body not JSON | 422 |
| Same detection id sent twice | 200, counted as a duplicate, stored once |
| Missing or wrong API key (when a key is set) | 401 |
| Unknown pothole id | 404 |
| Container restarted or killed without warning | Same detections afterwards, and re-sending them stores nothing twice (`check_recovery.sh`, data is on a Docker volume) |
| Server unreachable while driving | Detections stay in the phone's queue, the error is reported, and they are sent when the server is back (`upload.test.ts`) |
| No GPS fix for a detection | Skipped and counted as "skipped, no GPS", never uploaded with a made-up position |
| Phone sensors drop out for over 100 ms | The RoadSense detector restarts its window, nothing is invented across the gap |

## Responsible ML

| Topic | What the system does, and the evidence |
|---|---|
| Privacy | GPS reveals where people drive. Only detection fields (id, drive, time, position, class, confidence) are uploaded, and the server rejects anything else (422 case above). Raw sensor traces stay on the phone. |
| Errors and human oversight | About 3.9 false alerts per minute of driving by the model card's count (2.3 by `ml/mitigation.py`'s count of runs of flagged windows with no real event; 23.5 flagged normal windows per minute in `ml/results/e1/table.md`, which counts every overlapping window), and the model finds 54% of pothole windows (Samer's out-of-fold results, `ml/results/SUMMARY.md`). So the output is a ranked list that a person checks, and the Review screen lets a person confirm or reject each detection. Not suitable for driver warnings. |
| Robustness | Only one car and phone were in the training data, so other cars and phones are untested. Two checks: flipping the vertical signal changes probabilities by at most 0.09 (the gravity direction convention does not matter), and the phone app rebuilds the training signal exactly (resampler test). The remaining risk is suspension, mount and speed. |
| Safety | The passenger labels; the driver never uses the phone. |

## Status and limits

- Single-window precision is low: about 22% of the model's pothole calls on held-out recordings are real potholes (136 of 620), so a single detection is a candidate, not a finding. That is why the output is a ranked list that a person reviews, why alerts are merged per run, and why the success condition is about the merged list. See `docs/REPORT.md` sections 2, 6 and 7.
- Fold results: the model is ahead in 5 of 5 folds, but folds 6 and 8 are ties (+0.002 and +0.001 macro-F1) and the overall difference is not statistically established.
- First real drive (two Auto trips, unlabelled): what it showed and what was changed is in `docs/evidence/first_drive.md`. Real precision, recall and battery per hour are still to be measured, along with a second car or phone.
- Model vs threshold rule: better in 5 of 5 folds and finds more potholes, but the overall difference is not statistically established (McNemar p = 0.67). See `ml/results/SUMMARY.md`.

## Run the app on an iPhone

The app is built with EAS (account `parrymiles`, project `roadsense`). Three profiles in `app/eas.json`:

| Profile | What it is | How it reaches the phone |
|---|---|---|
| `production` | Release build, store signed, bundle ID `com.chris.roadsense` | `eas build --platform ios --profile production --auto-submit` uploads it to TestFlight |
| `device` | Same release build, ad-hoc signed for registered devices | Download the .ipa and run `ios install --path=<ipa>` over USB |
| `dev` | Dev client "RoadSense Dev", bundle ID `com.chris.roadsense.dev`, installs next to the production app | USB install, then `npx expo start --dev-client` |

Run builds from `app/`. JavaScript-only changes can be sent to an installed `device` or `production` build without a new build: `npx eas-cli update --channel device --message "what changed"` (the app downloads it in the background and applies it the next time it opens). Native changes, new packages with native code and changes to `app.json` still need a build. Each build asks for an Apple sign-in once.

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
cd app && npx jest src/__tests__/csv.test.ts src/__tests__/roadsense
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
app/         routes: (tabs)/index (drives), (tabs)/map, drive/{new,calibrate,record,[id]}, debug/sensors
sensors/     DeviceMotion at 50 Hz, GPS watcher
recording/   session (singleton recorder), align (clock, rate meter, GPS forward-fill, label alignment)
storage/     drive folders, CSV encode/parse, zip export, remembered setup
map/         clustering, ranking, feedback, point sheet
data/        map point sources (your labels, your detections, and merged potholes from the server)
```

## Map

The map shows three sources, each with its own toggle:
- **Mine:** labels from your own drives, drawn with a black outline.
- **Detected:** the on-device model's detections.
- **Merged:** DBSCAN clusters from the API, shown only when a server address is set in Settings. With no server there are no merged points (there are no sample points).

Colors: pothole red, speed bump amber, manhole blue, rough purple. Opacity follows confidence, and the badge shows the number of confirmations. The List view ranks points by `confidence × ln(1 + confirmations)`.

- Model vs threshold rule: better in 5 of 5 folds and finds more potholes, but the overall difference is not statistically established (McNemar p = 0.67). See `ml/results/SUMMARY.md`.

## Run the app on an iPhone

The app is built with EAS (account `parrymiles`, project `roadsense`). Three profiles in `app/eas.json`:

| Profile | What it is | How it reaches the phone |
|---|---|---|
| `production` | Release build, store signed, bundle ID `com.chris.roadsense` | `eas build --platform ios --profile production --auto-submit` uploads it to TestFlight |
| `device` | Same release build, ad-hoc signed for registered devices | Download the .ipa and run `ios install --path=<ipa>` over USB |
| `dev` | Dev client "RoadSense Dev", bundle ID `com.chris.roadsense.dev`, installs next to the production app | USB install, then `npx expo start --dev-client` |

Run builds from `app/`. JavaScript-only changes can be sent to an installed `device` or `production` build without a new build: `npx eas-cli update --channel device --message "what changed"` (the app downloads it in the background and applies it the next time it opens). Native changes, new packages with native code and changes to `app.json` still need a build. Each build asks for an Apple sign-in once.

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
cd app && npx jest src/__tests__/csv.test.ts src/__tests__/roadsense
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
app/         routes: (tabs)/index (drives), (tabs)/map, drive/{new,calibrate,record,[id]}, debug/sensors
sensors/     DeviceMotion at 50 Hz, GPS watcher
recording/   session (singleton recorder), align (clock, rate meter, GPS forward-fill, label alignment)
storage/     drive folders, CSV encode/parse, zip export, remembered setup
map/         clustering, ranking, feedback, point sheet
data/        map point sources (your labels, your detections, and merged potholes from the server)
```

## Map

The map shows three sources, each with its own toggle:
- **Mine:** labels from your own drives, drawn with a black outline.
- **Detected:** the on-device model's detections.
- **Merged:** DBSCAN clusters from the API, shown only when a server address is set in Settings. With no server there are no merged points (there are no sample points).

Colors: pothole red, speed bump amber, manhole blue, rough purple. Opacity follows confidence, and the badge shows the number of confirmations. The List view ranks points by `confidence × ln(1 + confirmations)`.
