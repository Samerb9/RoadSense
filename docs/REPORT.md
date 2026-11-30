# RoadSense: project report

EECE 490, Fall 2026-27. Samer Bannout (data and ML) and Christopher Ferzli (app, API, dashboard).

This report follows the order of the grading rubric. Each section says what we claim, where to check it (a file or a command), and what is still open. Nothing here is a number we did not measure or a source we did not read. Items marked **Pending the drive** are filled in after the test drive and are empty until then.

Start here: `README.md` (problem, reproduction commands, failure table), then `ml/results/SUMMARY.md` (the evaluation in one page).

## 1. User and problem

**Who.** Road-maintenance teams in a municipality or at the Ministry of Public Works, and the drivers who bear the damage.

**The decision and its consequence.** A crew has to decide which roads to patch or resurface first. Without a continuous measure of road condition, that decision rests on complaints and chance sightings, so repairs go to the loudest report and not to the worst road.

**Evidence that the problem exists and what it costs** (each source was opened and read; figures are as stated by the publisher):

- A national agency estimate for Lebanon: the World Bank reports that about a third of Lebanon's main road network of 6,500 km is in poor condition (its text says "moderate to poor" in one place and "fair to poor" in another), after years of neglect and the financial crisis. Its Roads and Employment Project (US$200 million, launched 2017) rehabilitated more than 530 km and maintained about 1,000 km by mid-2025. [World Bank, 17 November 2025](https://www.worldbank.org/en/news/feature/2025/11/17/lebanon-road-repairs-improve-connectivity-and-create-jobs)
- How repair works in Beirut today: an AFP report describes Beirut's roads as riddled with potholes, and says municipal tenders for road and pavement maintenance drew no bidders because contractors would not accept payment in Lebanese pounds. It is from April 2021, so it describes that moment and not today. [AFP via Gulf News, 19 April 2021](https://gulfnews.com/amp/story/world%2Fmena%2Fpotholes-graffiti-broken-streetlights-beirut-is-crumbling-1.78605943)
- Repair is done by hand in selected places: an ILO programme funded by Germany patches potholes with local labour in chosen clusters (Mount Lebanon, South, Akkar), from March to December 2024. [ILO, 13 May 2024](https://www.ilo.org/resource/news/ilo-leads-initiative-rehabilitate-key-road-networks-and-create-decent-jobs)
- The cost to drivers, from the one large published survey we found: AAA reported that pothole damage cost US drivers about $15 billion over five years (about $3 billion a year), that about 16 million drivers were affected, and that an average repair was about $300. This is a US figure, so it shows that the cost is real and large, not what it is in Lebanon. The AAA page itself carries no date; news coverage of the release dates it to 2016. [AAA press release](https://info.oregon.aaa.com/pothole-damage-costs-u-s-drivers-3-billion-annually)

**What this adds up to.** Road condition is a recognised national problem. Repair money is limited and goes to chosen clusters, and the sources give no continuous measure of which roads are worst. A phone in an ordinary car can provide that measure cheaply. We did not find a published per-kilometre cost for a phone-based survey, so we make no cost-saving claim.

**How often it matters on our own route.** **Pending the drive:** potholes and speed bumps per kilometre from our recording: ___ events in ___ km.

## 2. Definition of success

The tool is worth using if a crew that inspects the top 20 places on the merged list finds a real pothole or speed bump at **at least 40%** of them. Why 40%: a single window is right only about 22% of the time for potholes (precision in `ml/results/SUMMARY.md`), so the merge across drives has to raise that; sending a crew to an empty street costs more than missing one pothole, so precision on the ranked list matters more than recall. This is the team's proposal and the threshold is our judgement, not a published standard.

How it is measured: confirmed detections over total detections in the Review screen, and by the merged list after several drives. **Pending the drive:** ___ of ___ detections confirmed.

## 3. Current alternative

The proposal's baseline is a threshold rule (flag a pothole when the vertical acceleration peak passes a cut-off) in two variants. It is fair because:

- It is evaluated on exactly the same 2.5 s windows, the same recordings held out, and the same macro-F1 as the model.
- Its threshold and its pothole-vs-bump split are tuned on the training recordings only (`ml/reproduce.py`, class `ThresholdRule`), choosing the best cut-off for it, not a default.
- Four variants of the rule were tried (peak, jerk, standard deviation, minimum) and the best one is the one reported.

Result (`ml/results/e1/table.md`): the rule scores macro-F1 0.484 and finds 80 of 254 potholes; the final model scores 0.502 and finds 136 of 254. The model wins in 5 of 5 folds, but the overall difference is not statistically established (McNemar p = 0.67). We report that honestly and do not claim a clear win.

Check it: `python ml/reproduce.py` reproduces the rule's numbers exactly and the model's within 0.011 (see the script header for why it is not identical).

## 4. ML design decision

The final model is the simplest one that did as well as any: a regularised logistic regression on 16 window features. Evidence (`ml/results/e1`, `e2`, `e3`, `e4`, `e5`, `DECISIONS.md`):

- Models that fit the training data very closely did worse on unseen recordings: K-nearest neighbours (training macro-F1 0.991, test 0.447), gradient boosting (0.939 vs 0.476) and the random forest (0.750 vs 0.484). Logistic regression, SVM and the small neural network had small train-test gaps (0.025 to 0.032).
- Handling class imbalance matters most: without it logistic regression finds 13 of 254 potholes; class weights, oversampling and jitter all work about equally.
- Feature choices and scaling change little (all variants 0.486 to 0.519), so extra complexity there is not justified.
- Random splits would have inflated the forest from 0.410 to 0.659, which is why every split is by recording.

The decision: logistic regression, because more complex models did not beat it on held-out recordings and it fits on the phone in 2.5 KB at about 0.001 ms per window in Python.

## 5. Data and test validity

- **Source and labels:** real recordings of a phone in a car, 97 recordings, 4,751 unique windows after removing 106 exact duplicates (85.5% normal, 9.2% speed bump, 5.3% pothole), labelled by an observer's presses and refined to individual jolts (`ml/models/model_card.md`, `ml/data/Dataset.csv`).
- **Split by the right unit:** leave-one-fold-out over 5 folds of whole recordings, so a test window never shares a road trip with a training window. Hyperparameters and thresholds are chosen on training folds only (nested), and the final model was trained on everything only after selection.
- **Leakage checked directly:** the random-split comparison above is the direct check of the main leakage risk (neighbouring windows from the same trip). No GPS, speed or identifiers are used as features.
- **Same inputs at the point of use:** the phone computes the same 16 features from its own sensors and was checked against the reference windows to 1e-6 (`app/src/__tests__/roadsense.test.ts`). It also rebuilds the training signal (100 Hz grid, pairs averaged to 50 Hz), which reproduces Samer's 186 predictions on his example recording to 1e-12 (`roadsense_signal.test.ts`).
- **Limit:** the training data came from one data collection (one car and phone). **Pending the drive:** results on recordings made with the app on a different phone and day.

## 6. Measured user outcome

**Pending the drive.** Fill in from `ml/score_drive.py` (model vs threshold, same windows) and from the Review screen:

| | Model | Threshold rule |
|---|---|---|
| Windows scored / real events labelled | ___ / ___ | same |
| Precision, recall | ___ , ___ | ___ , ___ |
| False alerts per minute | ___ | ___ |
| Detections confirmed in Review | ___ of ___ | n/a |

Report counts with the percentages. With only a few real events the margin is wide, so do not call small differences wins. Labels made after the drive from the chart and notes favour large jolts, so recall is probably an overestimate.

## 7. Failure analysis (`ml/results/07_errors/summary.md`)

- **Potholes vs speed bumps:** the main confusion, 157 bumps called potholes and 82 potholes called bumps. The features describe how strong a jolt is, not its shape over time, and the first-jolt direction carries no signal (about half up, half down in every class).
- **False alarms on strong normal-road jolts:** 74% of the strongest fifth of normal windows are flagged, many of which look like real unlabelled jolts (manholes, joints), because the data has no "other event" class. About 3.9 separate false alerts per minute of driving.
- **Missed potholes:** weak jolts (median peak 2.06 m/s2 against 2.42 for potholes that were found).
- **Consequence and human action:** a false alert wastes a crew visit. Detections are therefore a ranked list for a person to inspect, shown with a Review step, and never an automatic action.
- **Not yet tested:** a mitigation on new cases (for example requiring two overlapping windows to agree). **Pending the drive.**

## 8. Approved constraint

The constraint approved in the proposal: the model must run on the phone in real time, with a measured latency and battery budget per hour of driving.

- **Latency:** 0.8 ms mean per window, 0.82 ms at the 95th percentile, over 2,000 windows on an iPhone 15 Pro (Performance screen). A new window arrives every 500 ms, so it uses about 0.16% of the available time.
- **Size:** the model is 2.5 KB.
- **Rate:** the phone sampled at a steady 50 Hz with no gaps while recording and detecting at the same time, tested for about 3 minutes.
- **Battery per hour:** **Pending the drive.** The trip log writes it for Auto trips over 10 minutes while not charging: ___ % per hour (Record keeps the screen on, so use an Auto-only trip for the screen-off figure).
- **Operating limit:** the app skips windows when the car is below 2 km/h, as in training. **Pending the drive:** how the result changes at different speeds.

## 9. Responsible ML

Four topics, each tied to the system:

- **Privacy:** GPS reveals where people drive. Only the detection (id, drive, time, position, class, confidence) is sent, and the server refuses anything else; the check is `api/scripts/check_failures.py` (raw samples get a 422). Raw sensor traces stay on the phone, and sending is off by default.
- **Human oversight and error consequences:** about 3.9 false alerts a minute, so a person confirms or rejects each one in Review, and the output is a ranked inspection list. It should not be used for driver warnings.
- **Robustness and distribution shift:** only one car and phone are in the training data. Flipping the vertical signal changes probabilities by at most 0.09 over the reference windows, so the gravity-direction convention is not a risk. Mount, speed and suspension are not tested. **Pending:** any second phone or car, or a simulated change in signal scale (to be labelled as a simulation if done).
- **Safety:** the driver never touches the phone. Labels come from a passenger or are added afterwards.

The most consequential risk is false alerts sending crews to empty places. The protection that works is the human review and the requirement that several drives agree before a place is listed. The remaining risk is a systematic bias when the road, car or phone differs from the training data.

## 10. Working application

A complete workflow runs end to end: the phone records or detects, detections queue locally and upload to a Dockerized FastAPI service that merges drives with DBSCAN and shows them on a map.

Try it in five minutes with the commands in `README.md` ("Try the whole workflow"). It posts the same pothole from two drives and expects one merged pothole with 2 confirmations.

## 11. End-to-end reliability

Checked cases with expected and observed results are in the README table. Reproduce them with `python3 api/scripts/check_failures.py` and `bash api/scripts/check_recovery.sh`. They cover bad inputs, a missing or wrong key, five repeated runs, a container killed without warning and restarted on the same volume (nothing lost, re-sent data stored once), and the phone's queue keeping detections while the server is unreachable (`app/src/__tests__/upload.test.ts`).

## 12. Recommendation

Use it to build a ranked inspection list that a person checks, in places where several drives pass. Do not use it for driver warnings: about 3.9 false alerts a minute, and it finds about half of potholes. Keep the current method (complaints and surveys) as the source of truth. Withdraw the recommendation if confirmed precision on new roads falls below the 40% target.

A traced decision: the first result was that logistic regression only barely beats the threshold rule overall. The follow-up was to check by fold and by pothole recall, which showed it wins every fold and finds more potholes, and a random-split check showed why the more complex models looked better than they are. That led us to keep the simplest model. **Pending the drive:** the same trace on our own recording.

## 13. Independent reproduction

```bash
pip install -r ml/requirements.txt
python ml/inference/test_parity.py     # ALL PARITY TESTS PASSED
python ml/reproduce.py                 # threshold rule vs logistic regression, fold by fold: PASS
cd app && npm install && npx jest src/__tests__/roadsense
```

Inputs: `ml/data/Dataset.csv` and `ml/models/`. Settings are in `ml/models/feature_spec.json`. Full training (nested tuning, all 13 models) is `run_all.py` in Samer's repository.

Contributions:

- **Samer Bannout:** data collection and labelling, preprocessing, features, baselines, models, evaluation, error analysis, the final model and its inference code (`ml/`).
- **Christopher Ferzli:** the iPhone app (recording, Review, detection, Auto mode, trip log, on-device model and signal matching), the FastAPI service and map dashboard, the Docker setup, the reliability checks, and the reproduction scripts.
