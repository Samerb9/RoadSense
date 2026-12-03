# API contract

The agreement between the phone app (`app/src/api`) and the FastAPI server (`api/`). Change it in both places at once. All bodies are JSON, all times are ISO 8601 UTC strings except `t_ms` (Unix milliseconds). Classes are `pothole`, `speed_bump`, `manhole`, `rough`, `other`.

Privacy rule: only the fields below ever leave the phone. The server rejects any extra field (pydantic `extra = "forbid"`), so raw sensor traces cannot be uploaded by mistake.

If the server sets an API key (environment variable), every request except `GET /health` must send it in the `X-API-Key` header.

## POST /detections

Body:

```json
{
  "detections": [
    { "id": "det-20261117-101500-1731830400123", "drive_id": "det-20261117-101500", "t_ms": 1731830400123,
      "lat": 33.8999123, "lon": 35.4781456, "class": "pothole", "confidence": 0.82 }
  ]
}
```

- 1 to 500 detections per request. `confidence` is 0 to 1. `lat` is -90 to 90, `lon` is -180 to 180.
- `id` is unique per detection. Sending the same id again is not an error and is not stored twice.

Response `200`:

```json
{ "accepted": 1, "duplicates": 0 }
```

`422` for a bad body (including extra fields), `401` for a missing or wrong API key.

## GET /potholes

Merged candidate places, sorted by a score (not a validated ranking). Optional query: `class`, `min_confirmations` (default 1), `bbox` (`min_lon,min_lat,max_lon,max_lat`), `limit` (default 500).

Response `200`:

```json
{
  "generated_at": "2026-11-17T12:00:00Z",
  "potholes": [
    { "id": "p-7", "lat": 33.8991, "lon": 35.4789, "class": "pothole", "confidence": 0.93,
      "confirmations": 4, "first_seen": "2026-11-10T08:12:00Z", "last_seen": "2026-11-16T17:40:00Z",
      "rank": 1.5, "feedback": null }
  ]
}
```

- `confirmations` is the number of distinct drives that detected it.
- `confidence` is `1 - prod(1 - c)` over the best detection of each distinct drive.
- `rank` is `confidence * ln(1 + confirmations)`, and the list is sorted by it, highest first.
- `feedback` is `null`, `"false_alarm"` or `"fixed"` (the latest feedback received).
- `id` is stable while the cluster keeps the same detections, and may change when clusters merge or split.

## GET /potholes/{id}

One pothole in the same shape, `404` if unknown.

## POST /feedback

Body: `{ "pothole_id": "p-7", "kind": "false_alarm" }` where `kind` is `false_alarm` or `fixed`, or `kind: null` to clear it. Response `200`: `{ "ok": true }`. `404` if the pothole is unknown.

## GET /stats

`{ "detections": 120, "drives": 14, "potholes": 31, "last_detection_at": "2026-11-16T17:40:00Z" }`

## GET /health

`{ "status": "ok" }`
