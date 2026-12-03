# Model card: RoadSense window classifier (v2)

**Model:** multinomial logistic regression (scikit-learn), L2 penalty, C = 0.01 (λ = 100), class-weighted cross-entropy.
Pipeline: 16 window features → `log1p` on 11 skewed features → StandardScaler → logistic regression.
File: `final_model.joblib` (2.5 KB). Feature order, transforms and classes: `feature_spec.json`; weights: `coefficients.csv`.

## Intended use
Classify each 2.5 s window of phone motion in a moving car (a new window every 0.5 s) as `normal`, `speed_bump` or `pothole`,
to build a **list of candidate places, sorted by score, for a road-maintenance team to check** (the order is not a validated ranking). It is not for warning drivers.
Not for automatic repair, routing or enforcement decisions.

## Training data
Real recordings: 4,751 unique windows from 97 recordings (85.5 % normal, 9.2 % bump, 5.3 % pothole), phone in a car,
labels from an observer's start/end presses, refined to individual jolts. 106 exact duplicate rows removed. No GPS, speed or IDs used.

## How it was evaluated
Nested leave-one-fold-out over 5 folds of whole recordings (test recordings never seen in training; shared roads between folds cannot be checked, there are no area tags); hyperparameters and
thresholds chosen on training folds only. Numbers are out-of-fold over all 4,751 windows (`results/e1/`).

| measure | value |
|---|---|
| macro-F1 (main metric) | 0.502 (folds 0.499 ± 0.021) |
| accuracy (misleading here; "always normal" = 0.855) | 0.755 |
| pothole recall | 0.54 (136/254; 95 % CI 0.47–0.60) |
| pothole precision | 0.22 (136/620) |
| speed-bump recall / precision | 0.43 (186/436) / 0.25 (186/736) |
| any hit flagged (pothole or bump) | 0.81 of hit windows |
| false alarms | 23.5 flagged normal windows per minute; 3.9 separate false alerts per minute (overlapping windows merged) |
| at 80 % hit recall | precision 0.42 (552 of 1,313 flagged windows are real hits) |
| macro ROC AUC (one-vs-rest) | 0.857 |
| versus the threshold rule (B1, 0.484) | better in 5/5 folds and finds more potholes (136 vs 80, z = 5.03), but the overall gain is **not statistically established** (McNemar p = 0.67; bootstrap CI of the difference −0.017 to +0.057) |
| another car and phone | not tested inside the training data; the app team's two labelled drives on an iPhone 15 Pro are in `docs/evidence/third_drive.md` (see the note at the end) |
| model time | about 0.001 ms per window in a batch; 2.5 KB |

## Known failure modes (`results/07_errors/summary.md`)
- **Pothole vs speed bump:** the main confusion (157 bumps → pothole, 82 potholes → bump). The features describe how strong a jolt is, not its shape over time.
- **False alarms on strong normal-road jolts:** 74 % of the strongest fifth of normal windows are flagged. Many look like real jolts (manholes, joints, possibly unlabelled potholes), because the data has no "other event" class.
- **Missed potholes:** weak jolts (median peak 2.06 m/s² vs 2.42 for potholes found).
- **New vehicles and phones:** not tested. Jolt strength depends on the car's suspension, speed and phone mount, so thresholds learned here may not carry over.

## When not to use it
- As the only basis for a repair or safety decision: always a human check.
- With a phone that is loose, in a pocket or hand-held (trained with a mounted phone).
- On vehicles or phones very different from the training ones without re-checking the false-alarm rate.
- When the car is (almost) stopped.

## Ethics
- **Privacy:** no GPS, speed or identifiers in the model; locations belong only to the app's alerts, with consent.
- **Fairness:** rougher roads produce more strong jolts and so more false alarms; some neighbourhoods could be flooded with alerts or start being ignored. Check per area before deployment.
- **Accountability and oversight:** the output is a sorted list of candidates for people to check.
- **Transparency:** a linear model; each class score is a weighted sum of the 16 features (`coefficients.csv`).

## Notes from the app team (added when the model was combined with the phone app)

- The app and the project report do **not** use the model to warn drivers. Output is a sorted list of candidate places for a person to check, built from drives that agree; agreement did not clearly raise precision in the real test (`docs/evidence/fourth_drive.md`).
- The phone and car used to record the training data are not recorded in this repository, so "another car and phone" for the app's own test drives is the team's account (Samer's data, Christopher's iPhone 15 Pro and car), not something this card can show.
