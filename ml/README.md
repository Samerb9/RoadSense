# ml/

Samer's data, training code, trained model and inference code, copied from github.com/Samerb9/RoadSense at commit ff0c052
(`src/`, `run_all.py`, `tests/`, `data/`, `inference/`, `models/` and the result tables in `results/`; the large per-window prediction files are left out).

The app does not run Python. It uses `app/src/detection/roadsense/model.json`, a copy of the four
numbers-only fields of `models/model_export.json`. To update the model: copy the new `inference/` and
`models/` here, rewrite `model.json` from `model_export.json`, and run the app's `roadsense.test.ts`
(it checks the 20 windows in `inference/examples/windows_50hz.json`).

## Scoring a recorded drive: `score_drive.py`

```bash
pip install -r requirements.txt
python score_drive.py <drive_folder>        # data.csv and labels.csv exported from the app
```

Compares the model with the threshold rule on the same 2.5 s windows (hit recall, precision, false alerts per minute).
Needs a drive recorded with the rotation-rate columns (`wx, wy, wz`), so only drives from a build that includes them.
Checked on Samer's example recording converted to the app's format: it flags the same 134 of 186 windows as his expected output (the 50 Hz `examples/sample_drive` made from the same recording flags 142 of 186, because thinning to 50 Hz changes the signal).

## Merging repeated detections: `dedupe_detections.py`

Detections saved before the app merged runs of flagged windows contain trains of repeats. `python dedupe_detections.py detections.csv -o merged.csv` keeps one alert per run (gaps up to 3 s merged, highest confidence kept). On the first real drives it turned 253 detections into 66 alerts.
