# Recorded output of the check scripts

Captured on 2026-12-03 (the workflow check on 2026-12-01) from a clean build of the API image and the current code on the team's laptop, so a reader can see what the scripts print without running Docker. Rerun them to confirm.

## `bash api/scripts/check_recovery.sh`

```
DEPRECATED: The legacy builder is deprecated and will be removed in a future release.
            Install the buildx component to build images with BuildKit:
            https://docs.docker.com/go/buildx/

seeded: 270 detections
ok   bad-input checks, run 1 (expected 0, observed 0)
ok   bad-input checks, run 2 (expected 0, observed 0)
ok   bad-input checks, run 3 (expected 0, observed 0)
ok   bad-input checks, run 4 (expected 0, observed 0)
ok   bad-input checks, run 5 (expected 0, observed 0)
killed the container without warning
ok   server is down while killed (expected 7, observed 7)
ok   detections after restart (expected 271, observed 271)
sent 270 detections: accepted 0, duplicates 270
ok   re-sent detections stored once (expected 271, observed 271)
ok   bad-input checks after recovery (expected 0, observed 0)
```

## `python3 api/scripts/check_failures.py --url http://localhost:8040 --key SECRET`

The container was started with `docker run -d -p 8040:8000 -e ROADSENSE_API_KEY=SECRET roadsense-api`.

```
ok   expected 200 observed 200  normal detection is accepted
ok   expected 200 observed 200  same id sent again is a duplicate, not an error  {'accepted': 0, 'duplicates': 1}
ok   expected 422 observed 422  raw sensor samples are refused (privacy)
ok   expected 422 observed 422  latitude out of range
ok   expected 422 observed 422  confidence above 1
ok   expected 422 observed 422  latitude is not a number
ok   expected 422 observed 422  confidence is not a number
ok   expected 422 observed 422  timestamp far in the future
ok   expected 422 observed 422  timestamp too large to store
ok   expected 200 observed 200  the list still loads after bad input
ok   expected 422 observed 422  unknown class
ok   expected 422 observed 422  empty batch
ok   expected 422 observed 422  batch of 501
ok   expected 422 observed 422  body is not JSON
ok   expected 404 observed 404  unknown pothole id
ok   expected 200 observed 200  health needs no key
ok   expected 401 observed 401  missing key is refused
ok   expected 401 observed 401  wrong key is refused
```

## `python ml/replay_drive.py ml/examples/sample_drive --url http://localhost:8040 --drive-id a --again b` (fresh container)

Detections are one per run of flagged windows (gaps up to 3 s) at the app's default 0.70 cut-off. The second drive is a copy of the first, so each place gets 2 confirmations by construction.

```
drive a: 5 detections (5 pothole, 0 speed bump)
  API: {'accepted': 5, 'duplicates': 0}
drive b: 5 detections (5 pothole, 0 speed bump)
  API: {'accepted': 5, 'duplicates': 0}
merged list: 5 places
  p-4 pothole confidence 0.969 confirmations 2 rank 1.0646
  p-2 pothole confidence 0.749 confirmations 2 rank 0.8229
  p-3 pothole confidence 0.7409 confirmations 2 rank 0.814
  p-1 pothole confidence 0.7337 confirmations 2 rank 0.8061
  p-5 pothole confidence 0.6762 confirmations 2 rank 0.7429
```

## `cd app && npx jest src/__tests__/runs src/__tests__/controller src/__tests__/roadsense src/__tests__/merge src/__tests__/distance src/__tests__/position src/__tests__/upload src/__tests__/queue src/__tests__/latency_bench`

```
Test Suites: 11 passed, 11 total
Tests:       65 passed, 65 total
```

## `python -m pytest -q ml/tests`

```
......s..                                                                 [100%]
8 passed, 1 skipped in 2.0s
```

## check_workflow.py (1 Dec 2026)

Run twice against a freshly built container (the second time on a container that already held the first run's data): every line `ok`, `ALL OK`, exit 0.
