# RoadSense API and dashboard

FastAPI service that receives pothole detections from the phone app, merges repeated detections of the same defect across drives, and serves them ranked as JSON and as a web map. The JSON shapes are defined in `docs/API_CONTRACT.md`; this service follows it exactly.

Privacy: only detection fields (id, drive_id, t_ms, lat, lon, class, confidence) are accepted. Any extra field, such as raw sensor `samples`, is rejected with 422.

## Run with Docker (one container)

```bash
docker build -t roadsense-api api
docker run -d --name roadsense -p 8000:8000 -v roadsense-data:/data roadsense-api
```

The SQLite file lives at `/data/roadsense.db` on the `roadsense-data` volume, so data survives restarts. Open `http://localhost:8000` for the dashboard. Seed synthetic drives:

```bash
docker exec roadsense python scripts/seed.py
```

Stop and remove: `docker rm -f roadsense` (add `docker volume rm roadsense-data` to wipe the data).

### Phone on the same Wi-Fi

Use the laptop's address on the Wi-Fi network, port 8000: `http://<laptop-ip>:8000` (find it with `hostname -I`). The laptop firewall must allow port 8000. iOS release builds block plain HTTP unless the app allows local networking.

## Run without Docker

```bash
cd api
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
ROADSENSE_DB=roadsense.db .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
.venv/bin/python scripts/seed.py          # in another terminal
.venv/bin/pytest                          # tests
```

## Configuration (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `ROADSENSE_DB` | `roadsense.db` (`/data/roadsense.db` in Docker) | SQLite file path |
| `ROADSENSE_API_KEY` | unset | When set, every endpoint except `GET /health` needs the `X-API-Key` header. The dashboard asks for the key once and remembers it in the browser. |

## Endpoints

| Method and path | Purpose |
|---|---|
| `POST /detections` | Batch of 1 to 500 detections. Idempotent by `id`. Returns `{accepted, duplicates}`. |
| `GET /potholes` | Merged potholes ranked best first. Query: `class`, `min_confirmations` (default 1), `bbox` (`min_lon,min_lat,max_lon,max_lat`), `limit` (default 500). |
| `GET /potholes/{id}` | One pothole, 404 if unknown. |
| `POST /feedback` | `{pothole_id, kind}` with `kind` of `false_alarm`, `fixed` or `null` (clear). |
| `GET /stats` | Counts and the time of the latest detection. |
| `GET /health` | `{"status": "ok"}`, never needs the key. |
| `GET /` | The dashboard. |

CORS is open (`*`). Interactive docs are at `/docs`.

## Merging rules

1. All stored detections are clustered with scikit-learn DBSCAN, haversine metric, eps 15 m, `min_samples` 2.
2. Points from one drive count once: a cluster is listed only if it holds detections from at least 2 distinct drives. Isolated points, and clusters made of one drive only, are noise and are not listed.
3. Per cluster, the best (highest confidence) detection of each distinct drive is used for everything below.
4. Class: the confidence weighted majority (sum of confidence per class, ties go to the class listed first in the contract).
5. Confidence: `1 - prod(1 - c)` over those best detections. Confirmations: the number of distinct drives.
6. Rank: `confidence * ln(1 + confirmations)`, the same formula as the app. The list is sorted by rank, then by most recent sighting.
7. Position: confidence weighted mean of the best detections. `first_seen` and `last_seen` span all member detections.
8. Clustering runs lazily: new detections only mark the data as stale, and the next read re-clusters.
9. Ids (`p-N`) are kept when a cluster keeps most of an earlier pothole's detections, so feedback stays attached as drives are added. A merge or split may change ids. Feedback is stored per pothole id and the latest value wins.

## Seed data

`scripts/seed.py [--url URL] [--key KEY] [--seed N]` posts synthetic drives along the Beirut corridors used by the app's sample data: about 4 GPS metres of jitter, occasional misclassification, double triggers inside one drive, single-drive defects and isolated false alarms. It uses only the standard library and is deterministic per seed; re-running it sends the same ids, so nothing is stored twice.

## Layout

```
app/main.py      FastAPI app, auth, CORS, routes, static dashboard
app/models.py    pydantic models (extra fields forbidden)
app/db.py        sqlite3 storage and lazy re-clustering
app/cluster.py   DBSCAN merging
app/ranking.py   confidence and rank formulas
app/static/      dashboard (HTML, JS, CSS, Leaflet 1.9.4 from unpkg)
scripts/seed.py  synthetic data
tests/           pytest suite
```

The dashboard's **Try a fresh case** panel sends one spot as two separate drives and shows the expected result beside the listed one; the test detections stay in the database.
