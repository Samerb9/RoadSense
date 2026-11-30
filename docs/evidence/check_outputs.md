# Recorded output of the check scripts

Captured on 2026-11-30 from a clean build of the API image on the team's laptop, so a reviewer can read what the scripts print without running Docker. Rerun them to confirm.

## `bash api/scripts/check_recovery.sh`

```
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

```
ok   expected 200 observed 200  normal detection is accepted
ok   expected 200 observed 200  same id sent again is a duplicate, not an error  {'accepted': 0, 'duplicates': 1}
ok   expected 422 observed 422  raw sensor samples are refused (privacy)
ok   expected 422 observed 422  latitude out of range
ok   expected 422 observed 422  confidence above 1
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

```
drive a: 50 detections (44 pothole, 6 speed bump)
  API: {'accepted': 50, 'duplicates': 0}
drive b: 50 detections (44 pothole, 6 speed bump)
  API: {'accepted': 50, 'duplicates': 0}
merged list: 9 places
  p-7 pothole confidence 0.969 confirmations 2 rank 1.0646
  p-1 pothole confidence 0.9188 confirmations 2 rank 1.0094
  p-9 pothole confidence 0.874 confirmations 2 rank 0.9602
  p-4 speed_bump confidence 0.8624 confirmations 2 rank 0.9474
  p-2 pothole confidence 0.8579 confirmations 2 rank 0.9425
```

## The five-minute workflow from the README (fresh container)

```
{"accepted":1,"duplicates":0}
{"accepted":1,"duplicates":0}
{"generated_at":"2026-11-30T15:04:05Z","potholes":[{"id":"p-1","lat":33.8999,"lon":35.4781,"class":"pothole","confidence":0.96,"confirmations":2,"first_seen":"2024-11-17T08:00:00Z","last_seen":"2024-11-17T08:00:00Z","rank":1.0547,"feedback":null}]}
```
