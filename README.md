# RoadSense

EECE 490 (AUB) semester project: detecting and mapping potholes with smartphone sensors. Team: Samer Bannout (data and ML) and Christopher Ferzli (app, API, dashboard).

The full write-up, organised by the grading rubric with a check for every claim, is `docs/REPORT.md`. If you cannot run the iPhone app, `docs/SHOWCASE.md` walks through it with screenshots.

## Headline numbers

| What | The number | Where it comes from |
|---|---|---|
| Potholes found, held-out recordings | 136 of 254 (recall 0.54, 95% interval 0.47 to 0.60, which is too narrow because windows overlap; `docs/REPORT.md` section 6) for the model; 80 of 254 (0.31) for the threshold rule | `ml/results/e1`, `e7` (published nested run) |
| False alerts a crew would see | **1.3 per minute of driving** at the app's default setting, offline (cut-off 0.70, runs joined across 3 s; with C and the cut-off chosen fully nested inside the training folds it is **1.57**, at cut-off 0.65, `ml/results/e18_nested_cutoff.md`); the 3.9, 2.3 and 23.5 below count alerts differently (no cut-off, different merge rules and denominators; see the notes under the table) | `ml/results/e13_threshold_sweep.md` |
| Time per window on the phone | 0.544 ms mean on an iPhone 15 Pro in the benchmark, 2.6 to 3.7 ms mean per window on real Auto trips (a window arrives every 500 ms) | `docs/evidence/latency.md` |
| Battery | about 2.2% per hour by hand reading (the driver read 73% on the phone before and 70% after the 82 minute Auto trip of 3 December (1.5 to 2.9 given 1% display steps)); inside our 5% budget (the driver confirms unplugged, screen off, Auto only). The app's own log only bounds it at about 13% per hour, since it reads 5% steps | `docs/REPORT.md` section 8 |
| Real roads (own phone and car) | Auto's alerts against taps on two labelled drives (match window 2.5 s): **precision 0.40 (17 of 43), recall 0.46 (19 of 41 hit taps)**; as tapped, before relabelling 15 manhole-button taps as potholes on drive A (a post hoc correction), 0.23 and 0.42; with a 1.0 s window 0.14, 1.5 s 0.26, 3.5 s 0.56; at matched recall the threshold rule does about as well as the model on these drives (the model beats the rule only against the rule's default 3 m/s2 setting). Two drives only. The rule comparison is at the most likely class; at the shipped 0.70 cut-off no benefit over the rule is shown (`ml/results/e22_real_drive_settings.md`) | `docs/evidence/third_drive.md` |
| Merged against single, real roads (the acceptance test) | merged places right **10 of 14 (0.71, 95% 0.45 to 0.88)** against 41 of 70 (0.59) for single passes: ratio **1.22 (roughly 0.77 to 1.71), short of our 1.5 bar**; chance 0.42 | `docs/evidence/fourth_drive.md` |

### Which number is which

| Figure | Which model and setting it comes from |
|---|---|
| Potholes found: 136 of 254 | the published nested run (`ml/results/e1`), most-likely-class rule |
| Potholes found: 156 of 254 | the quick `reproduce.py` rerun (fixed regularisation C = 0.01, leave-one-fold-out) |
| Potholes found: 147 of 254 | the same rerun at the app's default cut-off 0.70 (`ml/results/e13`) |
| False alerts 1.3 per minute (1.57 fully nested) | cut-off 0.70, runs joined across 3 s, quick rerun (`e13`); 1.57 is the fully nested estimate at cut-off 0.65 (`e18`); use about 1.3 to 1.6 |
| False alerts 2.3 per minute | most-likely-class rule, runs joined across 1.5 s (`e10`) |
| False alerts 3.9 per minute | the model card's count of separate alerts, no cut-off (`e1`) |
| False flagged windows 23.5 per minute | every overlapping flagged window counted (`e1/table.md`) |

## Project structure

| Folder | What | Owner |
|---|---|---|
| `app/` | Expo (React Native) iPhone app: drive recorder, labelling, Review, map, live detection with the built-in model, Auto mode | Christopher |
| `api/` | FastAPI service that receives detections and merges them across drives with DBSCAN, plus the web map dashboard. Dockerized | Christopher |
| `ml/` | Samer's model, data, inference code and results, vendored from github.com/Samerb9/RoadSense (see `ml/README.md`) | Samer |
| `docs/` | Feature spec, API contract, UI rules | both |

## Installation

Needs Python 3.13, and Docker for the API. The commands in this README are written for Linux and macOS; we have run them on Linux only.

```bash
python3.13 -m venv .venv && . .venv/bin/activate && pip install -r ml/requirements.txt   # model and experiments
docker build -t roadsense-api api                                                        # API and dashboard
```

**On Windows** (not tested): the simplest route is WSL, where the commands work as written. In PowerShell use `py -3.13 -m venv .venv`, `.venv\Scripts\activate` and `python` instead of `python3`, and run `python api/scripts/check_workflow.py` in place of the `curl` loop (`check_recovery.sh` needs Bash).

Node 22 is what we used for the app's tests. The iPhone app is installed separately: `docs/APP.md` (first section: building it on your own iPhone).

## First ten minutes

**Who has the problem, and what this does for them.** A municipal road-maintenance team does not know which streets are worst. RoadSense lets phones in ordinary cars survey the roads, and gives the team a list of candidate places to check on site. The server lists only places that more than one drive flagged, but on our real roads that agreement did not make the list clearly more accurate (see below), so each place is a candidate, not a confirmed defect.

**One representative case, its expected result, and the baseline** (2 seconds, no phone, no Docker; Python 3.13; use a virtualenv: `python3.13 -m venv .venv && . .venv/bin/activate && pip install -r ml/requirements.txt`):

```bash
python ml/reproduce.py
```

It runs the baseline (a threshold rule on the vertical jolt, `B1`) and the model (logistic regression on 16 window features, `M2`) on the same held-out recordings and prints, fold by fold, the macro-F1 of each. Expected: `B1` pooled 0.484 and 80 of 254 potholes found; `M2` pooled 0.513 and 156 of 254 found (0.502 and 136 in the published nested run); `PASS`. The honest reading: the model finds more potholes than the rule, but the overall difference is not statistically established (McNemar p = 0.67, `ml/results/e7`).

**A difficult case.** False alerts: about 1.3 per minute of driving at the shipped setting (1.57 fully nested), where the model has only three classes. In the held-out analysis 73% of false alarms fall near a labelled event and 19% are strong isolated jolts (an unlabelled manhole or joint is the likely cause, not tested). We tested a filter, rejected it, and chose a confidence cut-off instead: `docs/REPORT.md` section 7, `ml/results/e13_threshold_sweep.md`.

**The evidence behind the strongest claim, and its limit.** The same spots are found again on later trips well above chance (0.51 against 0.18), but on two labelled roads driven twice merged places were right 10 of 14 times (0.71, 95% interval 0.45 to 0.88) against 0.59 for single-pass alerts pooled (0.66 and 0.51 per pass), a ratio of 1.22 (95% roughly 0.77 to 1.71); a random spot there counts as right 42% of the time. The 1.5 times condition is not met on this sample, and with 14 places we can neither show that merging helps nor rule out that it would reach the bar. `docs/evidence/fourth_drive.md`; the simulation (`e12`) had predicted a larger gain.

**Our conclusion changed.** Our rule was to withdraw the recommendation if the merged list was not clearly more precise than single-drive detections. It was not (1.22 times, interval including 1), so we withdraw the merged list as a ranking of confirmed places and offer it only as candidates for a person to check. What would reverse this: the same test on more roads meeting 1.5 times (`docs/REPORT.md` section 12).

**No iPhone?** `docs/SHOWCASE.md` has screenshots of every screen, and `docs/evidence/demo.mp4` is a 64 second captioned screen recording of the app on the phone: Drives with Auto mode, the map and its filters, the list, a real recording with two label taps, Detect running at 50 Hz, Sensor check (the GPS position is hidden), Performance with the trip log, and Settings. It is silent and the phone was still, so it shows the screens, not a drive. The map is at city level and the Server screen is left out.

**Problem.** Municipalities do not know which streets are worst, because road damage is reported ad hoc and manual surveys are slow and expensive. RoadSense turns phones in ordinary cars into a survey: each phone classifies 2.5 s windows of its motion sensors as normal, speed bump or pothole, and a server merges detections from many drives into a sorted list of candidate places for a maintenance crew to check.

**Intended user.** Municipal road-maintenance teams. The output is a list of unverified candidate places, sorted by score, for human inspection: not a validated ranking (the merged test missed its bar), not an automatic decision and not a driver warning.

**Approved real-world constraint** (proposal section 6): the model must run on the phone in real time, with a measured latency and battery budget per hour of driving. Also stated there: variability between phones, cars and mounts, and few labelled potholes (class imbalance).

**How it is handled today.** Potholes get fixed after drivers complain or a crew happens to see them. There is no continuous measurement, so the worst streets are not known and crews inspect by hearsay.

**Definition of success** (proposed on 30 November, before any merged result; Samer's agreement was recorded on 1 December). We searched and found no published acceptance threshold for crowdsourced pothole detection, so we do not invent a number. The tool is worth using if, on our drives, (1) the merged list is **clearly more precise than single-drive detections** on the same drives (at least 1.5 times), because merging is what justifies the server, and (2) the share of the top 20 merged places that hold a real defect is reported with counts and an interval, to be compared with a crew's own break-even (a visit pays off when the share exceeds visit cost divided by fix value). Precision matters more than recall: an empty street costs more than a missed pothole. Details and the published benchmarks used for context are in `docs/REPORT.md` section 2. Tested on 3 December against taps on the label buttons, not the Review screen: not met (`docs/evidence/fourth_drive.md`).

## Reproduce the main results

Python 3.13 with the pinned versions in `ml/requirements.txt` (scikit-learn must be 1.9.1 to load the model file).

```bash
pip install -r ml/requirements.txt
python ml/inference/test_parity.py                 # model, features and exported weights agree: prints ALL PARITY TESTS PASSED
python ml/reproduce.py                             # threshold rule vs logistic regression, fold by fold: prints PASS (quick, approximate)
(cd ml/src && python p3_run_model.py B1 M2)        # Samer's own code: rewrites ml/results/e1/B1 and M2 metrics.json identically (0.484, 0.502); it also writes oof.csv files, and info.json changes in a few values at rounding level and in its runtime field, so run it in a copy of the repository if you want to keep the git tree clean
python ml/proxy_metrics.py && python ml/mitigation.py   # held-out proxies and follow-up tests: ml/results/e11_proxy.md, e10_followup.md
# the next two need the API's packages, which pin a different scikit-learn, so they use a second virtualenv
python3.13 -m venv .venv-api && .venv-api/bin/pip install -r api/requirements-dev.txt
(cd api && ../.venv-api/bin/python scripts/simulate_merge.py)   # SIMULATED effect of merging drives: ml/results/e12_merge_simulation.md
python ml/degraded_accuracy.py                    # accuracy on the labelled drives with a worse signal: ml/results/e20_degraded_accuracy.md
python ml/merged_from_csv.py                       # the real merged test from position-free inputs: docs/evidence/fourth_drive.md
python ml/real_drive_from_csv.py --potholes-only   # real-road alerts counting potholes only (recount made after the results)
python ml/real_drive_settings.py                  # alert settings on the two labelled drives: ml/results/e22_real_drive_settings.md
python ml/threshold_sweep.py --interval             # model against rule at matched recall, with an interval (e19)
python ml/threshold_sweep.py                       # confidence cut-off sweep: ml/results/e13_threshold_sweep.md
python ml/score_drive.py docs/evidence/real_drives/B --k 1.75   # the real-drive model-versus-rule tables (also A with --swap manhole=pothole)
python ml/train_with_drive.py                     # one of our drives added to training: ml/results/e16_train_with_drive.md
python ml/real_drive_from_csv.py                  # Auto's alerts against the taps, from times only
python ml/crossfold_neighbours.py                  # nearest-neighbour leakage check across folds: ml/results/e15_crossfold_neighbours.md
python ml/operating_limits.py                      # signal-quality test on the sample recording: ml/results/e14_operating_limits.md
python -m pytest -q ml/tests                       # includes the replay regression check (9 pass after the `p3_run_model.py` line above; 8 pass and 1 skip without it, since one test needs the oof.csv it writes)
cat ml/results/SUMMARY.md                          # the evaluation in one page: baselines vs models, nested leave-fold-out
```

The full training and evaluation (all experiments, tables, figures) is `python ml/run_all.py` (about an hour; run it in a copy because it rewrites `ml/results`). It was run end to end on 30 November 2026 and reproduced the committed results, with small differences listed in `docs/evidence/full_rerun.md`. Samer's repository also holds the training data pipeline. `ml/data/Dataset.csv` is the feature table it produces: 4,857 rows, of which 4,751 are unique (106 exact duplicates are removed first, as in all the reported numbers). Samer's code is in `ml/src`.

The phone app computes the same 16 features and the same probabilities in TypeScript, checked against the reference windows (`app/src/__tests__/roadsense.test.ts`, within 1e-6):

```bash
cd app && npm install && npx jest src/__tests__/roadsense src/__tests__/runs src/__tests__/controller src/__tests__/merge src/__tests__/distance src/__tests__/position src/__tests__/upload src/__tests__/queue src/__tests__/latency_bench
```

Score a drive recorded with the app, model against the threshold rule on the same windows:

```bash
python ml/score_drive.py ml/examples/sample_drive   # or the folder of your own drive
```

## Run the API (Docker)

The Docker setup serves the system around the model (receiving detections, merging, the map). It does not run model inference: that happens on the phone, and is checked in Python with `python ml/reproduce.py` and `python ml/replay_drive.py`.

```bash
docker build -t roadsense-api api
docker run -d --name roadsense -p 8000:8000 -v roadsense-data:/data roadsense-api   # use a fresh container (remove an old one first: `docker rm -f roadsense`): the checks add test detections to whatever is running
until curl -sf localhost:8000/health >/dev/null; do sleep 1; done   # wait for the server to start
python3 api/scripts/check_failures.py             # expected vs observed for bad inputs (all must say ok)
# the same with an API key (adds the two 401 cases); only one container can use port 8000 at a time
docker rm -f roadsense
docker run -d --name roadsense -p 8000:8000 -e ROADSENSE_API_KEY=SECRET roadsense-api
until curl -sf localhost:8000/health >/dev/null; do sleep 1; done
python3 api/scripts/check_failures.py --key SECRET
docker rm -f roadsense
bash api/scripts/check_recovery.sh                # repeated use, kill the container, restart, nothing lost
python3.13 -m venv .venv-api && .venv-api/bin/pip install -r api/requirements-dev.txt && (cd api && ../.venv-api/bin/python -m pytest -q)   # the API's own tests (19); separate environment, it pins another scikit-learn
```

Details, merging rules and endpoints are in `api/README.md`. The API and the ML code are separate environments: the API pins scikit-learn 1.6.1 (it only uses DBSCAN), while `ml/requirements.txt` pins 1.9.1 because the saved model file must load in the version that wrote it. The data `seed.py` posts is synthetic and only for demonstrating the dashboard.

Replay a recorded drive through the whole chain (sensor rows, model, detections, API, merged list) without a phone, using the sample drive in `ml/examples/sample_drive` (a real sensor recording with synthetic GPS positions):

```bash
. .venv/bin/activate   # the Python environment from Installation
docker rm -f roadsense 2>/dev/null; docker run -d --name roadsense -p 8000:8000 roadsense-api && until curl -sf localhost:8000/health >/dev/null; do sleep 1; done   # a fresh server
python ml/replay_drive.py ml/examples/sample_drive --url http://localhost:8000 --drive-id a --again b   # expected on a fresh container: 5 merged places, 2 confirmations each (a container that already holds data shows more)
```

This is a smoke test of the pipeline, not evidence of precision (the sample is a rough stretch in which 142 of 186 windows are flagged by the most likely class). The replay applies the app's default 0.70 cut-off. Expected: 5 detections per drive (one per run of flagged windows) and a merged list of 5 places, each with 2 confirmations (the second drive is a copy, so this checks the pipeline, not the road).

## Try the whole workflow in five minutes

One server, two drives that hit the same pothole, and the merged result. No phone needed (the phone does the same through the Server screen):

```bash
docker rm -f roadsense 2>/dev/null; docker build -t roadsense-api api && docker run -d --name roadsense -p 8000:8000 roadsense-api
until curl -sf localhost:8000/health >/dev/null; do sleep 1; done
for d in a b; do curl -s -X POST localhost:8000/detections -H 'Content-Type: application/json' \
  -d "{\"detections\":[{\"id\":\"try-$d\",\"drive_id\":\"drive-$d\",\"t_ms\":1731830400000,\"lat\":33.8999,\"lon\":35.4781,\"class\":\"pothole\",\"confidence\":0.8}]}"; done
curl -s localhost:8000/potholes
```

The same check as a script, with a random place and fresh ids so it also works on a container that already holds data (it asserts: one drive alone is never listed, two drives give one merged pothole with `confirmations: 2` and confidence 0.96, a third drive gives 3, the dashboard loads): `python3 api/scripts/check_workflow.py` (prints `ALL OK`).

Expected, on a freshly started container: one pothole with `confirmations: 2` and confidence 0.96 (two independent drives agree). The pothole id (`p-1` on a fresh container) and the list differ if the container already holds other data. One drive alone is not listed, by design. Open `http://localhost:8000` for the same list on the map. On the phone: Settings, Server, enter `http://<laptop-ip>:8000` and switch on "Send detections"; Auto trips and Detect runs then upload on their own.

## Reliability: what happens when things go wrong

Checked with `api/scripts/check_failures.py` against the Docker container (with and without an API key), plus the app tests:

| Situation | Expected and observed |
|---|---|
| Raw sensor samples or any extra field sent | Refused with 422, so raw traces cannot leave the phone by mistake |
| Latitude out of range, confidence above 1, unknown class, empty or 501-item batch, body not JSON | 422 |
| Not-a-number position or confidence, impossible timestamp | 422, and the list keeps working |
| One detection the server refuses | The phone sends the others and stops retrying that one (`upload.test.ts`) |
| Same detection id sent twice | 200, counted as a duplicate, stored once |
| Missing or wrong API key (when a key is set) | 401 |
| Unknown pothole id | 404 |
| Container restarted or killed without warning | Same detections afterwards, and re-sending them stores nothing twice (`check_recovery.sh`, data is on a Docker volume) |
| Server unreachable while driving | Detections stay in the phone's queue (capped at 2,000; uploaded ones are dropped first, and the oldest unsent only beyond 2,000 unsent), the error is reported, and they are sent when the server is back (`upload.test.ts`; the cap in `queue.test.ts`) |
| No GPS fix for a detection | Skipped and counted as "skipped, no GPS", never uploaded with a made-up position |
| Phone sensors drop out for over 100 ms | The RoadSense detector restarts its window, nothing is invented across the gap |

## Responsible ML

| Topic | What the system does, and the evidence |
|---|---|
| Privacy | GPS reveals where people drive. Only detection fields (id, drive, time, position, class, confidence) are uploaded, and the server rejects anything else (422 case above). Raw sensor traces stay on the phone. |
| Errors and human oversight | About 1.3 false alerts per minute of driving at the setting the app ships (1.57 fully nested; 3.9 by the model card's count with no cut-off; see the table below and `docs/REPORT.md` section 7 for why the figures differ). So the output is a sorted list of candidates that a person checks, and the Review screen lets a person confirm or reject each detection. Not suitable for driver warnings. |
| Robustness | The model was trained on another car and another phone than the ones used in the test drives (the training data are Samer's recordings, the test drives use Christopher's iPhone 15 Pro and car), so the real drives test it on a different phone and car; the training data itself has no per-phone or per-car breakdown. Two checks: flipping the vertical signal changes probabilities by at most 0.094 over the 20 reference windows (`ml/sign_flip_check.py`, `ml/results/e17_sign_flip.md`; the gravity direction convention is not a large risk), and the phone app rebuilds the training signal exactly (resampler test). The remaining risk is suspension, mount and speed. |
| Safety | The driver never touches the phone while driving; labels are meant to be tapped by a passenger or added afterwards (the app does not record who tapped). |

### The false-alert figures

| Figure | What it counts | Where |
|---|---|---|
| **1.3 per minute** (1.57 fully nested; read it as about 1.3 to 1.6) | Runs of flagged windows with no real hit, at the app's default setting (cut-off 0.70 on the hit probability, runs joined across 3 s), offline on the held-out predictions | `ml/results/e13_threshold_sweep.md` |
| 3.9 per minute | Separate false alerts per minute of driving, as counted in the model card (overlapping windows merged); `false_alert_events_per_min` 3.93 for the model and 3.66 for the threshold rule | `ml/results/e1/M2/metrics.json`, `B1/metrics.json` (computed by `alert_events()` in `ml/src/common.py`) |
| 2.3 per minute | Runs of flagged windows (gaps up to 1.5 s) in which every window is labelled normal | `ml/results/e10_followup.md` |
| 23.5 per minute | Flagged normal windows, every overlapping window counted | `ml/results/e1/table.md` |

The first is what the app ships with; the others count the same false alarms differently (the 3.9 and 2.3 use the plain most-likely-class rule, with no cut-off); the app now reports one alert per run of flagged windows (gaps up to 3 s for the RoadSense model).

One more difference: the 3.9 and 3.66 and the 23.5 divide by the minutes of normal windows only (about 33.8 minutes), while the 1.3 and the 2.3 divide by all windows (about 39.6 minutes), so the numbers per minute are not exactly like for like (3.93 per normal minute is about 3.4 per minute of all windows).

## Status and limits

**Unresolved:** the recordings are not tagged by area, so whether a road in a test fold also appears in a training fold cannot be checked. The folds hold out whole recordings, which is the protection we have.

- Single-window precision is low: about 22% of the model's pothole calls on held-out recordings are real potholes (136 of 620), so a single detection is a candidate, not a finding. That is why the output is a sorted list of candidates for a person to review, why alerts are merged per run, and why the success condition is about the merged list. See `docs/REPORT.md` sections 2, 6 and 7.
- Model against threshold rule: the overall difference is **not statistically established** (McNemar p = 0.67). The model is ahead in 5 of 5 folds, but in the published nested run folds 6 and 8 are ties (+0.002 and +0.001 macro-F1; the quick `reproduce.py` rerun, which uses a fixed regularisation, shows fold 6 at +0.042 and only fold 8 as a tie), and it finds more potholes (136 against 80 of 254).
- First real drive (two Auto trips, unlabelled): what it showed and what was changed is in `docs/evidence/first_drive.md`. Real-road precision and recall from two labelled drives are in `docs/evidence/third_drive.md`; Review-confirmed figures are still to be measured; the merged test (not met) is in `docs/evidence/fourth_drive.md`. Battery: about 2.2% per hour from a hand reading (73% to 70% over 82 minutes, unplugged, screen off, Auto only, as confirmed by the driver); the app log is too coarse to confirm it. The drives already use a different phone and car from the training data.

## The iPhone app

Building and installing the app needs an Apple developer account and a registered phone, so it is documented separately in `docs/APP.md` (running it, the recording flow, the drive data format and the app structure). `docs/SHOWCASE.md` shows every screen with screenshots and a captioned video, without a phone.
