# RoadSense: project report

EECE 490, Fall 2026-27. Samer Bannout (data and ML) and Christopher Ferzli (app, API, dashboard).

This report follows the order of the grading rubric. Each section says what we claim, where to check it (a file or a command), and what is still open. Every number comes from a file or command named next to it, and every source below was opened and read on 30 November 2026 (the first-drive material in `docs/evidence/first_drive.md` is dated 1 December 2026). A few figures were read off the phone's screen, and `docs/evidence/` says exactly how each was obtained. Items marked **Pending the drive** are filled in after the test drive and are empty until then.

Start here: `README.md` (problem, reproduction commands, failure table), then `ml/results/SUMMARY.md` (the evaluation in one page).

## 1. User and problem

**Who.** Road-maintenance teams in a municipality or at the Ministry of Public Works, and the drivers who bear the damage.

**The decision and its consequence.** A crew has to decide which roads to patch or resurface first. Without a continuous measure of road condition, that decision rests on complaints and chance sightings, so repairs go to the loudest report and not to the worst road.

**Evidence that the problem exists and what it costs** (each source was opened and read; figures are as stated by the publisher):

- A national agency estimate for Lebanon: the World Bank reports that about a third of Lebanon's main road network of 6,500 km is in poor condition (its text says "moderate to poor" in one place and "fair to poor" in another), after years of neglect and the financial crisis. Its Roads and Employment Project (US$200 million, launched 2017) rehabilitated more than 530 km and maintained about 1,000 km by mid-2025. [World Bank, 17 November 2025](https://www.worldbank.org/en/news/feature/2025/11/17/lebanon-road-repairs-improve-connectivity-and-create-jobs). As an order of magnitude for what road repair costs there: US$200 million over about 530 km rehabilitated plus about 1,000 km maintained is roughly US$130,000 per kilometre treated. That is an upper bound, not a unit cost, because the money also paid for equipment, drainage and short-term jobs.
- How repair works in Beirut today: an AFP report describes Beirut's roads as riddled with potholes, and says municipal tenders for road and pavement maintenance drew no bidders because contractors would not accept payment in Lebanese pounds. It is from April 2021, so it describes that moment and not today. [AFP via Gulf News, 19 April 2021](https://gulfnews.com/amp/story/world%2Fmena%2Fpotholes-graffiti-broken-streetlights-beirut-is-crumbling-1.78605943)
- Local reports of the problem, qualitative only: an LBCI report from February 2016 describes potholed roads that residents of more than 30 towns in the Koura district must cross and says they have damaged residents' vehicles ([LBCI, 2016](https://www.lbcgroup.tv/news/breaking-news/250967/report-koura-roads-potholes-a-never-ending-struggle/en)); an LBCI report from September 2024 on road deaths (253 deaths and 1,574 injuries so far that year, by the Traffic Control Center, with no cause given for potholes) notes that many argue the state should first fix potholes, lighting and uneven surfaces ([LBCI, 2024](https://www.lbcgroup.tv/news/news-bulletin-reports/794385/traffic-fatalities-on-the-rise-in-lebanon-the-urgent-need-for-road-saf/en)). We found no official count of pothole complaints or of potholes per kilometre in Lebanon, so how often the problem occurs on a given road is left to our own drive (below).
- Repair is done by hand in selected places: an ILO programme funded by Germany patches potholes with local labour in chosen clusters (Mount Lebanon, South, Akkar), from March to December 2024. [ILO, 13 May 2024](https://www.ilo.org/resource/news/ilo-leads-initiative-rehabilitate-key-road-networks-and-create-decent-jobs)
- The cost to drivers, from the one large published survey we found: AAA reported that pothole damage cost US drivers about $15 billion over five years (about $3 billion a year), that about 16 million drivers were affected, and that an average repair was about $300. This is a US figure, so it shows that the cost is real and large, not what it is in Lebanon. The AAA page itself carries no date; news coverage of the release dates it to 2016. [AAA press release](https://info.oregon.aaa.com/pothole-damage-costs-u-s-drivers-3-billion-annually)

**What this adds up to.** Road condition is a recognised national problem. Repair money is limited and goes to chosen clusters, and the sources give no continuous measure of which roads are worst. A phone in an ordinary car can provide that measure cheaply. We did not find a published per-kilometre cost for a phone-based survey, so we make no cost-saving claim.

**How often it matters on our own route.** **Pending the drive:** potholes and speed bumps per kilometre from our recording: ___ events in ___ km.

## 2. Definition of success

**No outside source sets an acceptable precision for this task.** We searched for a published acceptance threshold for crowdsourced pothole detection and found none; the published work reports detector performance on its own data, with different definitions, not what a crew should require. For context only:

- A 2020 *Sensors* paper reports 88.5% precision and 75% recall for potholes with a random forest, on a phone placed loose on a back seat, in Hangzhou, at about 30 km/h. As we read its methods (we could read only part of the page), the figures come from repeated random splits of windows, which our own check shows inflates scores (random vs by-recording split, `ml/results/e5`). [Wu et al., Sensors 20(19), 5564, 2020](https://www.mdpi.com/1424-8220/20/19/5564)
- The MIT Pothole Patrol project reports detecting 75% of surface conditions that a human observer called bad, with a false positive rate under 5%, in a taxi fleet in Boston, calibrated against human perception. The page does not define how either figure was counted, and it notes the false positives are often manholes, drains and tiled roads, the same cause we suspect in our false alarms. [Pothole Patrol project page, 2007](https://people.csail.mit.edu/hari/nmsweb/projects.ia/cartel/doku.php@id=p2_pothole_patrol.html)

Because there is no external number, we do not invent one. The tool is worth using if, on the drives we collect:

1. **The merged list is clearly more precise than single-drive detections on the same drives**, by at least a factor of 1.5. Merging is the part of the system that justifies the server and the extra drives, so it has to earn its place. Why 1.5: in the simulation (`ml/results/e12_merge_simulation.md`, made-up roads) one drive alone is right about 40% of the time, and 1.5 times that is 0.60, the precision at which a crew visit pays off whenever fixing a defect is worth at least 1.7 visits (break-even p > C / V with C / V = 0.6). Two merged drives reach it as long as no more than about half of the false alerts repeat at fixed places (ratio 1.7 at 40% repeating, 1.4 at 60%, 1.2 if all repeat), so a result below 1.5 on real drives would count against the design. One clarification from the false-alert density table: when single-drive precision is already above about 0.67, a gain of 1.5 times is impossible (it would exceed 1), and the real drives so far have fewer alerts per kilometre than the offline recordings. For that case the bar is a merged precision of at least 0.9.
2. **The share of the top 20 merged places that hold a real defect is reported with counts and an interval**, and a crew can compare it with their own break-even: a visit pays off when the share p of visits that find a real defect, times the value V of fixing one, exceeds the cost C of a visit, that is p > C / V. We do not have crew figures for C and V, so we state the rule and do not set a threshold for them.

Both are the team's proposal, and Samer agreed to them. Precision matters more than recall because sending a crew to an empty street costs more than missing one pothole.

How it is measured after the drive: detections confirmed in the Review screen for single drives, and the share of merged places that hold a real defect when we check them. **Pending the drive:** ___ of ___ single-drive detections confirmed; ___ of the top ___ merged places real; ratio ___.

## 3. Current alternative

The proposal's baseline is a threshold rule (flag a pothole when the vertical acceleration peak passes a cut-off) in two variants. It is fair because:

- It is evaluated on exactly the same 2.5 s windows, the same recordings held out, and the same macro-F1 as the model.
- Its threshold and its pothole-vs-bump split are tuned on the training recordings only (`ml/reproduce.py`, class `ThresholdRule`), choosing the best cut-off for it, not a default.
- Equal information: a logistic regression given only the rule's main feature (`v_absmax`) scores macro-F1 0.478 against the rule's 0.484 and the full model's 0.513 (`ml/results/e11_proxy.md`), so the rule is not handicapped by what it sees. The full model scores higher (0.513) with its extra features, although its overall difference from the rule is not statistically established (p = 0.67).

Result (`ml/results/e1/table.md`): the rule scores macro-F1 0.484 and finds 80 of 254 potholes; the final model scores 0.502 and finds 136 of 254. The model wins in 5 of 5 folds, but the overall difference is not statistically established (McNemar p = 0.67). We report that honestly and do not claim a clear win.

B1 is the rule named in the proposal, fixed before any results were seen (`ml/DECISIONS.md`); the other three variants were run as additional controls, not used to pick the baseline.

Current practice is a different alternative: complaints and occasional surveys, which produce no measurement we can score. The threshold rule is the closest measurable stand-in, with the same inputs as the model (the same windows and the same 16 features available to it).

Check it: `python ml/reproduce.py` reproduces the rule's numbers exactly (0.484, 80 of 254 potholes). It reproduces the model's pooled macro-F1 within 0.011 (per fold up to 0.04 above the published values, printed beside each fold) but finds more potholes (156 of 254 against the published 136), because it fixes the regularisation that the published run tuned inside each fold. The headline figures in this report (0.502, 136 of 254, 54%) are the published ones from `run_all.py` in Samer's repository.

## 4. ML design decision

The final model is the simplest one that did as well as any: a regularised logistic regression on 16 window features. Evidence (`ml/results/e1`, `e2`, `e3`, `e4`, `e5`, `DECISIONS.md`):

- The random forest appears twice with different scores because it is run two ways: 0.484 when tuned inside each fold (`e1`, the same score as the threshold rule by coincidence), and 0.410 with fixed untuned settings (300 trees, no depth limit) in the leakage check (`e5`), where the same fixed forest reaches 0.659 on a random split.
- Models that fit the training data very closely did worse on unseen recordings: K-nearest neighbours (training macro-F1 0.991, test 0.447), gradient boosting (0.939 vs 0.476) and the random forest (0.750 vs 0.484). Logistic regression, SVM and the small neural network had small train-test gaps (0.025 to 0.032).
- Handling class imbalance matters most: without it logistic regression finds 13 of 254 potholes; class weights, oversampling and jitter all work about equally.
- Feature choices and scaling change little (all variants 0.486 to 0.519), so extra complexity there is not justified.
- Random splits would have inflated the forest from 0.410 to 0.659, which is why every split is by recording.

The decision: logistic regression. No more complex model was clearly better: its macro-F1 (0.502) is within noise of the SVM (0.491), naive Bayes (0.485) and the small network (0.500), and the bootstrap intervals of its differences from them all include zero (`ml/results/e7/table.md`; McNemar p-values on overlapping windows are too optimistic, as that file notes). The linear model is the smallest and easiest to explain: 2.5 KB, each class score a weighted sum of 16 features (`ml/models/coefficients.csv`). The SVM finds more potholes (154 of 254 against 136) at lower precision and overall macro-F1, and we did not choose it because its overall score is not better and it is a larger model. We do not claim logistic regression is the best model, only that nothing more complex justified its cost.

## 5. Data and test validity

- **Source and labels:** real recordings of a phone in a car, 97 recordings, 4,751 unique windows after removing 106 exact duplicates (85.5% normal, 9.2% speed bump, 5.3% pothole), labelled by an observer's presses and refined to individual jolts (`ml/models/model_card.md`, `ml/data/Dataset.csv`).
- **Split by the right unit:** leave-one-fold-out over 5 folds of whole recordings, so a test window never shares a road trip with a training window. Hyperparameters and thresholds are chosen on training folds only (nested), and the final model was trained on everything only after selection.
- **Leakage checked directly:** the random-split comparison above is the direct check of the main leakage risk (neighbouring windows from the same trip). No GPS (for the RoadSense model; the threshold detectors' `mean_speed` feature uses speed), speed or identifiers are used as features.
- **Same inputs at the point of use:** the phone computes the same 16 features from its own sensors and was checked against the reference windows to 1e-6 (`app/src/__tests__/roadsense.test.ts`). It also rebuilds the training signal (100 Hz grid, pairs averaged to 50 Hz), which reproduces Samer's 186 predictions on his example recording to 1e-12 (`roadsense_signal.test.ts`).
- **Label selection risk, not tested:** labels were refined from the observer's presses to individual jolts, which can make labelled events easier to detect than raw presses would. The raw presses are not in the data we have, so we cannot measure the effect.
- **Recording count, checked from the code and data:** the bootstrap's 88 "segments" are exactly the runs found by `load_clean()` in `ml/src/common.py` (a new run starts when the fold changes or `t_start` goes down), ids 1 to 88 in the de-duplicated 4,751 rows. The same rule on the file before removing duplicates gives 94, because duplicate rows split runs. 39 of the 88 runs begin after 1 s, so some recordings start with their early windows dropped, and two recordings that follow each other in the file without `t_start` going down would be counted as one run. So 88 is a lower bound on the number of recordings, which is consistent with the model card's 97; `Dataset.csv` alone cannot confirm 97, and nothing in the fold-based results depends on it, because folds are whole blocks of the file.
- **Different phone and car at test time:** the model was trained on recordings from another car and another phone than the ones used for the test drives (the training data are Samer's recordings; the test drives use Christopher's iPhone 15 Pro and car; Samer agreed to this description, but his phone and car models are not recorded here). So the real-drive results measure how the model carries over to a different phone and car, not performance in the training setup. Training itself used one data collection, so no per-phone or per-car breakdown exists. **Pending the drive:** those results.

## 6. Measured user outcome

Offline, on held-out recordings (`ml/results/e1/table.md`, `e7`, `e11_proxy.md`): the model finds 136 of 254 potholes (recall 0.54, precision 0.22) and the threshold rule finds 80 (recall 0.31, precision 0.20); the 95% intervals for pothole recall in the published run (`ml/results/e1/M2/metrics.json`, `B1/metrics.json`) are 0.47 to 0.60 for the model (0.54) and 0.26 to 0.37 for the rule (0.31), which do not overlap. The faster fixed-regularisation rerun in `e11_proxy.md` has its own bootstrap intervals (model 0.61, 0.54 to 0.68; rule 0.31, 0.24 to 0.39), a slightly different model, so the two sets of figures are not interchangeable. A different measure, hit recall (pothole or bump, any single window) is 0.83 for the model in `e10_followup.md`; do not mix the two. Ranked-list proxy: in each held-out fold the 20 highest-scoring windows (kept 3 s apart) contain real hits 72 of 100 times for the model (95% interval 0.63 to 0.80) and 69 of 100 for the rule, a high share but not separating the model from the rule, and taken from one recording set per fold, not from drives merged. The overall macro-F1 difference between model and rule is not statistically established (e7): the bootstrap interval of the difference is -0.017 to +0.057. On hit windows (pothole or speed bump together) the model ranks better: average precision 0.484 against 0.450, precision at 80% hit recall 0.42 against 0.38 (`ml/results/e1/table.md`), and McNemar on the hit windows gives p = 0.054, a borderline result (`e7`).

Per fold (macro-F1, `ml/results/e1/table.md`):

| fold | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|
| threshold rule B1 | 0.500 | 0.496 | 0.477 | 0.434 | 0.495 |
| logistic regression M2 | 0.502 | 0.515 | 0.478 | 0.477 | 0.521 |
| difference | +0.002 | +0.019 | +0.001 | +0.043 | +0.026 |

The model is ahead in all five folds, but folds 6 and 8 are ties (differences of 0.002 and 0.001). On all windows McNemar counts the rule right and the model wrong 275 times against 264 the other way (p = 0.67), and the rule has the better speed-bump recall (0.50 against 0.43). The model's clear advantage is on potholes (136 against 80 found).

**Pending the drive.** The outcome on our own phone. Fill in from `ml/score_drive.py` (model vs threshold, same windows) and from the Review screen:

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
- **Mitigation tested on held-out recordings** (`ml/mitigation.py`, `ml/results/e10_followup.md`): alert only when two overlapping windows both flag. It cut false alerts per minute for the model from 2.30 to 1.79 (about 22% fewer) but cut hit recall from 0.83 to 0.53 and window precision from 0.42 to 0.32, so we did not adopt it. The remaining failure is not fixed by filtering: false alerts per minute stay high either way. A confidence cut-off on the hit probability trades better (`ml/results/e13_threshold_sweep.md`): raising it from 0.50 to 0.70 lowers false alerts per minute from 2.90 to 1.94 (about a third fewer) while hit recall falls from 0.91 to 0.76 (about a sixth), and macro-F1 is highest at 0.70 (0.517 against 0.492). The app offers this as the Low, Medium and High sensitivity tiles for the RoadSense model (cut-offs 0.80, 0.70 and 0.60, default Medium). The cut-off was chosen on the same held-out predictions, so we checked the choice: picking it for each fold from the other folds gives 0.70 in four folds and 0.65 in one, and a pooled macro-F1 of 0.516 against 0.517 at the best single value, so the 0.70 choice is not tuned on any one fold (the predictions used came from models that saw the held-out fold in training, so this checks a one-number choice and is not fully nested).
- **Where the false alarms come from** (`ml/results/e11_proxy.md`, section 5): of the 802 windows the fixed-regularisation rerun flags that are labelled normal (the nested published run has 795 false alarms in `ml/results/07_errors/summary.md`; the 7-window difference comes from the model's regularisation), 73% lie within 2.5 s of a labelled hit, so they are windows that catch the edge of a real event (an overlap and label-boundary effect, within a few tens of metres at driving speed, and they merge into the same alert), 19% are isolated windows with a jolt at least as strong as the median pothole, and 8% are isolated weaker jolts. The 19% are the cases the error analysis suspects are unlabelled manholes, joints or potholes; the data has no "other event" label so we cannot confirm that here. The real drive's Review step is where those can be checked.
- **Real-drive finding and fix** (`docs/evidence/first_drive.md`, unlabelled): the first drive showed that one jolt was reported several times (140 of 195 gaps in trip 1 were exactly the 1.5 s repeat guard, runs of up to 27). The app now merges runs of flagged windows (gaps up to 3 s; the evaluation counts alerts with gaps up to 1.5 s): the 253 detections become 66 alerts (1.2 a minute over trip 1's 32.5 minutes and 0.6 over trip 2's 44.8 minutes; 3.2 and 1.2 if counted only between each trip's first and last detection). Like for like, the offline recordings at the setting the app ships (Medium, cut-off 0.70, runs joined across 3 s) give 6.95 alerts of all kinds a minute and 1.29 false alerts a minute (`ml/results/e13_threshold_sweep.md`), so the real drives' 0.6 to 1.2 alerts a minute are about 6 to 12 times lower, because the offline recordings are rich in events (14.5% of their windows are hits). Whether the real drives show fewer alerts because ordinary roads have fewer events, or because the model is less sensitive on a different phone and car, cannot be told without labels. Which alerts are real is the Review step.
- **Two recall definitions, kept apart:** pothole recall 0.54 and precision 0.22 are per class (potholes only, `e1`); hit recall 0.83 with precision 0.42 treats pothole and speed bump as one "hit" (`e10`). The model finds about half of the potholes and about 0.8 of all hits.
- **Two false-alert figures, and why:** the model card's 3.9 alerts per minute (`false_alert_events_per_min` = 3.93 in `ml/results/e1/M2/metrics.json`, recomputed by `alert_events()` in `ml/src/common.py` when `p3_run_model.py M2` runs; the threshold rule has 3.66 in `e1/B1/metrics.json`) and the 2.30 above count differently (the model card merges overlapping windows into separate alerts by its own rule in Samer's evaluation code; `mitigation.py` counts runs of flagged windows, gaps up to 1.5 s merged, in which every window is labelled normal). The raw rate is 23.5 flagged normal windows per minute. The threshold rule is slightly lower (22.4 flagged normal windows per minute against the model's 23.5), so false alarms are mostly a property of the task and data, though the model adds a little.

## 8. Approved constraint

The constraint approved in the proposal: the model must run on the phone in real time, with a measured latency and battery budget per hour of driving.

- **Latency (screenshot of the release build, `docs/evidence/screenshots/performance.png`):** 0.544 ms mean per window, 0.562 ms at the 95th percentile, 0.711 ms slowest, over 2,000 synthetic windows on an iPhone 15 Pro, version 1.0.0 (build 8). An earlier reading on the development build (0.8 ms mean, 0.82 ms at the 95th percentile) was transcribed from the screen with no screenshot (`docs/evidence/latency.md`). A new window arrives every 500 ms, so the mean uses about 0.11% of the time between windows and the slowest window 0.14%.
- **Size:** the model is 2.5 KB.
- **Latency and rate while driving (trip log, `docs/evidence/trip_log_1dec.csv`):** three Auto trips of 22 to 45 minutes ran at 50 Hz and processed every window (2,736, 3,895 and 5,373 windows, one every 0.5 s). Per-window latency in the running app was 2.6 to 3.7 ms on average, 4.3 to 4.5 ms at the 95th percentile and 11.4 ms at most, about 0.9% of the 500 ms between windows at the 95th percentile. It is higher than the synthetic 0.54 ms because it includes resampling and the app's other work.
- **Rate (screenshot of the drive detail screen, `docs/evidence/screenshots/drive-detail.png`: 2:58 at 50 Hz, 0 gaps):** the drive detail screen shows a steady 50 Hz with no gaps over 2:58. The team recorded this drive while the Detect screen was also running; the screenshot shows the drive's result, not the Detect screen, so that part is the team's account, and the three Auto trips of the next section are the stronger evidence of a sustained 50 Hz.
- **Battery per hour:** one Auto trip of 23 minutes with the screen off (`docs/evidence/second_drive.md`) showed no drop of a full 1% in the battery level, so the cost is at most about one step in 23 minutes, roughly 2.6% per hour or less. Battery levels move in 1% steps, so this is a bound. The trip log shows 85% to 85% over 22.84 minutes, not charging. **Pending:** a longer trip for a tighter figure (Record keeps the screen on, so the figure comes from Auto-only trips).
- **Battery budget (our own, the proposal gives none):** at most 5% of the battery per hour of driving with Auto on and the screen off, so a four hour trip uses at most 20%. The bound above (about 2.6% per hour or less) is inside it, from one trip.
- **Operating limit:** the app skips windows when the car is below 2 km/h, as in training. Sensitivity to weaker or stronger jolts is simulated in section 9. Signal quality was tested offline on the sample recording (`ml/results/e14_operating_limits.md`, `python ml/operating_limits.py`): noise and 300 ms dropouts change at most 2% of the window flags, but a lower sampling rate (25 Hz, or an uneven 35 Hz) changes about 9 to 11% of them, mostly towards flagged, so the model is moderately sensitive to the sampling rate. That is why the app measures its rate and resamples to the training signal. It is a signal-quality test, not a test of a phone under load.
- **Evidence:** the phone figures are written up in `docs/evidence/latency.md`, with a development-machine timing from `app/src/__tests__/latency_bench.test.ts` (about 2.5 ms mean under jest, which overstates the phone's cost).

## 9. Responsible ML

The topics below are each tied to the system:

- **Privacy:** GPS reveals where people drive. Only the detection (id, drive, time, position, class, confidence) is sent, and the server refuses anything else; the check is `api/scripts/check_failures.py` (raw samples get a 422). Raw sensor traces stay on the phone, and sending is off by default.
- **Location privacy, design audit:** the server stores for each detection only id, drive id, time, position, class and confidence (`api/app/models.py`, extra fields forbidden). It never receives a route or raw samples. Remaining risk: the first and last detections of a drive can sit near a home or workplace, and the drive id links one person's detections together. We did not implement trimming of detections near a trip's start and end; that would be the next protection.
- **Human oversight and error consequences:** about 3.9 false alerts a minute, so a person confirms or rejects each one in Review, and the output is a ranked inspection list. It should not be used for driver warnings.
- **Robustness and distribution shift:** the model was trained on recordings from another car and another phone than the test drives use (the training data are Samer's; the test drives use Christopher's iPhone 15 Pro and car; Samer agreed), so the real drives are themselves a test on a different phone and car, with the iPhone's own motion sensors and the app's resampler in place of the training logger. No per-phone or per-car breakdown of the training data exists. Flipping the vertical signal changes probabilities by at most 0.09 over the reference windows, so the gravity-direction convention is not a risk. A simulated change in jolt strength (`ml/results/e10_followup.md`, a simulation and not a second phone or car): scaling the vertical signal by 0.7 to 1.3 moves the model's macro-F1 between 0.469 and 0.513 (0.513 unscaled) and its false alerts per minute between 1.74 and 3.01 (2.30 unscaled), and the model stays at or above the threshold rule at every scale tested. Hit recall moves most for the rule (0.34 at 0.7 to 0.93 at 1.3) and less for the model (0.62 to 0.93). Mount noise, other phones' sensors and other roads are untested.
- **Spread across recordings:** false alerts per minute by held-out fold range from 1.97 to 2.82 (`e11_proxy.md`), so the rate depends on which recordings are held out. Recordings are not tagged by area.
- **Where an alert is placed, and merging:** merging needs two drives to put the same defect within 15 m. The first version put each alert at the GPS fix from the end of its 2.5 s window, which can be 35 to 40 m after the jolt at driving speed. The merge simulation with position error (`ml/results/e12_merge_simulation.md`, sensitivity table) shows what that costs: with two drives and the measured 19% of repeating false alerts, the top-20 precision falls from 0.75 at 4 m to 0.58 at 20 m, and fewer places are confirmed. The app now places each alert where the strongest vertical jolt of the window happened, interpolating between GPS fixes (`app/src/detection/position.ts`), which keeps the error near the GPS error. This is checked in unit tests and by the simulation's sensitivity table, not yet against a real repeated route.
- **Merged confidence is a score:** the API combines the confidences of the drives that saw a place as `1 - prod(1 - c)` (`api/README.md`). That treats the detections as independent and calibrated, which they are not (fixed features repeat), so the merged confidence is a ranking score and not a probability.
- **Fairness:** rougher roads produce more strong jolts and so more false alarms, so some neighbourhoods could be flooded with alerts or start being ignored (`ml/models/model_card.md`). The data has no "other event" class (manholes, joints), which makes this worse. Before any deployment the alert rate would have to be checked per area, and the ranked list uses several drives agreeing, not single detections.
- **Safety:** the driver never touches the phone. Labels come from a passenger or are added afterwards.

The most consequential risk is false alerts sending crews to empty places. A simulation (`api/scripts/simulate_merge.py`, `ml/results/e12_merge_simulation.md`, made-up roads with measured error rates as inputs) bounds the protection we rely on. One drive alone would be right about 40% of the time. With the API's own merge and two drives, the top 20 are right about 89% of the time if false alerts fall at random places (a ceiling), about 76% if the measured 19% of them repeat at fixed sites, and about 48% if every false alert repeats at a fixed site (a floor). So merging is predicted to help in every case simulated, by a factor of 1.2 to 2.3 over one drive, and to meet the 1.5 bar of section 2 when no more than about half of the false alerts repeat at fixed places; the share of real defects per kilometre matters too (ratio 2.5 at 1 per km, 1.9 at 3, 1.6 at 6, with the single-drive precision itself 0.18, 0.40 and 0.57). The drives decide where in that range we are. We tested one protection on held-out data, filtering single-window blips, and it costs too much recall (section 7). The protections we keep are the human review of every alert and the requirement that several drives agree before a place is listed (verified in the API, `README.md` five-minute workflow). What remains is a systematic bias when the road, car or phone differs from the training data. The model card allows "possibly" warning drivers; this project does not: the app and the report limit use to a ranked inspection list.

## 10. Working application

A walkthrough of the app's screens with screenshots is in `docs/SHOWCASE.md`. A complete workflow runs end to end: the phone records or detects, detections queue locally and upload to a Dockerized FastAPI service that merges drives with DBSCAN and shows them on a map.

Try it in five minutes with the commands in `README.md` ("Try the whole workflow"). It posts the same pothole from two drives and expects one merged pothole with 2 confirmations.

## 11. End-to-end reliability

Checked cases with expected and observed results are in the README table. Reproduce them with `python3 api/scripts/check_failures.py` and `bash api/scripts/check_recovery.sh`. They cover bad inputs, a missing or wrong key, five repeated runs, a container killed without warning and restarted on the same volume (nothing lost, re-sent data stored once), and the phone's queue keeping detections while the server is unreachable (`app/src/__tests__/upload.test.ts`).

## 12. Recommendation

Use it to build a ranked inspection list that a person checks, in places where several drives pass. Do not use it for driver warnings: at the plain most-likely-class rule it gives about 3.9 false alerts a minute and finds 54% of potholes; at the Medium setting the app ships (cut-off 0.70, runs joined across 3 s) the offline figures are 1.29 false alerts a minute, hit recall 0.76, pothole recall 0.58 (147 of 254) with precision 0.25, and speed-bump recall 0.38 with precision 0.27 (`ml/results/e13_threshold_sweep.md`). Keep the current method (complaints and surveys) as the source of truth. Withdraw the recommendation if, on new roads, the merged list is not clearly more precise than single-drive detections, or if a crew's own break-even (section 2) says the confirmed share is too low to justify a visit.

Three traced decisions:

1. **Model choice.** First result: logistic regression only barely beats the threshold rule overall (p = 0.67). Follow-up: by fold and by pothole recall it wins all five folds and finds 136 against 80 potholes, and a random-split check showed why the complex models looked better than they are. Effect: we keep the simplest model and do not claim a clear overall win.
2. **How to reduce false alerts.** First result: about 3.9 false alerts per minute. Candidate fix: alert only when two overlapping windows agree. Follow-up test on held-out recordings (`ml/results/e10_followup.md`): 22% fewer false alerts, but hit recall falls from 0.83 to 0.53. Effect on the recommendation: we do not filter single windows, and the recommendation depends on human review and on several drives agreeing before a place is listed, with merged-versus-single-drive precision as the check.

3. **Real drive: merging repeats and handling slow traffic.** First result: 253 detections from two Auto trips on the first real drive, and one drive recorded as two trips about 9 minutes apart (the trip log). Follow-up: the gaps between detections showed 140 of 195 were exactly the 1.5 s repeat guard, and the driver reported a traffic jam, consistent with trip 2 averaging about 25 km/h between its first and last detection. Effect: detections are now one per run of flagged windows (253 become 66 alerts on the saved data), and Auto starts above about 14 km/h and ends only after 5 minutes nearly stopped. To be re-measured on the next drive.

**Pending the drive:** the same trace on our own labelled recording.

## 13. Independent reproduction

One-line summary for a reviewer: `python ml/reproduce.py` (quick), `cd ml/src && python p3_run_model.py B1 M2` (Samer's own code, identical published numbers), `python -m pytest -q ml/tests` (8 pass and 1 skipped; 9 pass once `p3_run_model.py` has written the prediction file), `python ml/replay_drive.py ml/examples/sample_drive ...` (sensor rows to merged list), and `cd api && pip install -r requirements-dev.txt && python -m pytest -q` (17 pass).

```bash
pip install -r ml/requirements.txt
python ml/inference/test_parity.py     # ALL PARITY TESTS PASSED
python ml/reproduce.py                 # threshold rule vs logistic regression, fold by fold: PASS
cd app && npm install && npx jest src/__tests__/roadsense
```

Inputs: `ml/data/Dataset.csv` and `ml/models/`. Settings are in `ml/models/feature_spec.json`. Full training (nested tuning, all 13 models) is `ml/run_all.py` with the code in `ml/src` (copied from Samer's repository); its result tables (`ml/results/e1` to `e9`, `01_data`, `02_eda`, `07_errors`) are included here so every figure cited in this report can be opened. `python ml/mitigation.py` regenerates `ml/results/e10_followup.md`, and `python ml/proxy_metrics.py` regenerates `ml/results/e11_proxy.md`.

What a rerun recovers: `python ml/reproduce.py` is the quick version (the rule exactly, the model within 0.011, 5 of 5 folds). The exact published figures are recovered by Samer's own code, which is now in `ml/src`: running `cd ml/src && python p3_run_model.py B1 M2` rewrote `ml/results/e1/B1/metrics.json` and `ml/results/e1/M2/metrics.json` byte-identical to the committed files (macro-F1 0.484 and 0.502, 80 and 136 of 254 potholes). The full rebuild is `python ml/run_all.py` (about 1 hour on 2 cores). We ran it end to end from an empty results folder on 30 November 2026 (53 minutes, exit code 0): the headline tables and figures are identical, and the differences, all small numerical ones in the minor experiments, are listed in `docs/evidence/full_rerun.md`.

Contributions:

- **Samer Bannout:** data collection and labelling, preprocessing, features, baselines, models, evaluation, error analysis, the final model and its inference code (`ml/`).
- **Christopher Ferzli:** the iPhone app (recording, Review, detection, Auto mode, trip log, on-device model and signal matching), the FastAPI service and map dashboard, the Docker setup, the reliability checks, and the reproduction scripts.

## Confirmations from Samer

Samer is the other team member and owns the data and the ML. Status of what was put to him:

| Item | Status |
|---|---|
| The success condition in section 2 (merged precision at least 1.5 times single-drive precision, and the top-20 share reported with counts and an interval) | Agreed. |
| The training data come from another car and another phone than the test drives (his recordings, against Christopher's iPhone 15 Pro and car) | Agreed. His phone and car models are not recorded. |
| The recording count (97 in the model card; 88 file-order runs in the code check) | Reconciled from the code (section 5): 88 is exactly the number of runs `load_clean()` finds and a lower bound on the recordings, consistent with 97. No answer needed; no result depends on it. |
| Whether the raw observer presses from before labels were refined to individual jolts still exist | They do not. So the effect of the refinement cannot be measured, and it is stated as a limit in section 5. |
