#!/bin/bash
# Records the phone screen while walking through the app. Avoids the Map tab (real drive positions).
OUT=${1:-$HOME/roadsense/docs/evidence/demo.mp4}
RAW=$(dirname "$0")/raw.mp4
SID=$(curl -s localhost:8100/status | python3 -c "import sys,json;print(json.load(sys.stdin).get('sessionId',''))")
hold() { curl -s -X POST localhost:8100/session/$SID/wda/touchAndHold -H 'Content-Type: application/json' -d '{"x":196,"y":694,"duration":2.5}' >/dev/null; }
menu() { iphone tap 372 82 >/dev/null; sleep 1; iphone tap-label "$1" >/dev/null; sleep 1.2; }
rm -f "$RAW"
ffmpeg -loglevel error -y -f mjpeg -i http://localhost:9100 -vf "fps=15,scale=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -pix_fmt yuv420p -preset veryfast -t 70 "$RAW" &
FF=$!
sleep 2
iphone back >/dev/null; sleep 2.5                 # Detect result -> Drives
iphone tap-label "Record" >/dev/null; sleep 2.5   # Record setup
iphone back >/dev/null; sleep 1.5
menu Detect; iphone tap-label "Start" >/dev/null; sleep 8; hold; sleep 2.5; iphone back >/dev/null; sleep 1.5
menu Performance; sleep 3.5; iphone back >/dev/null; sleep 1.5
menu Settings; sleep 3; iphone back >/dev/null; sleep 2
kill -INT $FF 2>/dev/null; wait $FF 2>/dev/null
cp "$RAW" "$OUT"; ls -la "$OUT"
