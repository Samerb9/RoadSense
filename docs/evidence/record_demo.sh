#!/bin/bash
# Screen recording of the RoadSense app: launches from the home screen and visits every main screen except Server
# (it shows the server address). A marks file logs when each screen appears, so captions and the blur over the
# drive route and GPS position can be added afterwards (make_demo.py). The map stays at city level.
D=$(dirname "$0")
OUT=${1:-$D/demo_raw.mp4}
RAW=$D/raw7.mp4
MARKS=$D/marks.txt
SID=$(curl -s localhost:8100/status | python3 -c "import sys,json;print(json.load(sys.stdin).get('sessionId',''))")
hold() { curl -s -X POST localhost:8100/session/$SID/wda/touchAndHold -H 'Content-Type: application/json' -d '{"x":196,"y":694,"duration":2.5}' >/dev/null; }
go() { for i in 1 2 3 4; do iphone tap $1 $2 >/dev/null 2>&1; sleep 1.2; iphone elements --all 2>/dev/null | grep -q -- "$3" && return 0; done; echo "missed: $3" >&2; }
menu() { for i in 1 2 3 4; do iphone tap 372 82 >/dev/null 2>&1; sleep 1; iphone tap-label "$1" >/dev/null 2>&1; sleep 1.3; [ -z "$2" ] && return; iphone elements --all 2>/dev/null | grep -q -- "$2" && return; iphone back >/dev/null 2>&1; sleep 0.6; done; }
root() { for i in 1 2 3 4 5; do e=$(iphone elements --all 2>/dev/null); echo "$e" | grep -q "Search drives" && echo "$e" | grep -q "Record" && return; echo "$e" | grep -q "Cancel" && iphone tap-label "Cancel" >/dev/null 2>&1; iphone back >/dev/null 2>&1; sleep 0.8; done; }
vt() { tail -n 40 "$D/prog.txt" 2>/dev/null | grep out_time_us= | tail -1 | cut -d= -f2 | awk '{printf "%.2f", $1/1000000}'; }
mark() { printf '%s\t%s\n' "$(vt)" "$1" >> "$MARKS"; }
iphone terminate com.chris.roadsense >/dev/null 2>&1
iphone launch com.apple.springboard >/dev/null 2>&1; sleep 1.5
rm -f "$RAW" "$MARKS" "$D/prog.txt"
ffmpeg -loglevel error -y -f mjpeg -use_wallclock_as_timestamps 1 -i http://localhost:9100 -vf "fps=15,scale=trunc(iw/2)*2:trunc(ih/2)*2" -c:v libx264 -pix_fmt yuv420p -preset veryfast -progress "$D/prog.txt" -stats_period 0.2 -t 260 "$RAW" &
FF=$!
sleep 0.8; T0=$(python3 -c "import time;print(time.time())")
mark "cap	Home screen"
sleep 2
iphone tap-label "RoadSense" >/dev/null 2>&1; mark "cap	Open RoadSense"; sleep 3.5
mark "cap	Drives and Auto mode"; sleep 1.5
go 240 800 "Show as list"; mark "cap	Map of detections"; sleep 1.6
mark "cap	Filters"
iphone tap 295 81 >/dev/null; sleep 1.5; iphone tap 196 20 >/dev/null; sleep 0.6; iphone tap 40 640 >/dev/null; sleep 0.6
go 352 81 "points, most confirmed"; mark "cap	Ranked list"; sleep 1.6
go 352 81 "Show as list"; sleep 0.9
go 154 800 "Search drives"; sleep 0.9
mark "cap	Auto mode is on"; sleep 2.2
mark "cap	An Auto trip (route blurred)"; mark "blur	route"
iphone swipe up >/dev/null; sleep 0.8; for i in 1 2 3; do iphone tap-label "12:10 PM" >/dev/null 2>&1; sleep 1.2; iphone elements --all 2>/dev/null | grep -q "Review labels" && break; done; sleep 1.6; iphone tap 38 81 >/dev/null; sleep 1.0; mark "unblur	route"
root; mark "cap	Record: checks first"
go 196 248 "Route"; sleep 1.6
mark "cap	Tap a label at each hit"
iphone tap-label "Start" >/dev/null 2>&1; sleep 2
iphone tap 196 402 >/dev/null; sleep 1; iphone tap 104 531 >/dev/null; sleep 1.2
mark "cap	Hold to stop and save"
curl -s -X POST localhost:8100/session/$SID/wda/touchAndHold -H 'Content-Type: application/json' -d '{"x":289,"y":778,"duration":2.5}' >/dev/null; sleep 2.5
mark "cap	The saved drive"; sleep 2
iphone tap 340 81 >/dev/null; sleep 1.2
root; mark "cap	Live detection, 50 Hz"
menu Detect; iphone tap-label "Start" >/dev/null 2>&1; sleep 4.5; hold; sleep 1.4; iphone back >/dev/null; sleep 0.8
root; mark "cap	Sensor check (GPS blurred)"; mark "blur	gps"
menu "Sensor check" "Gravity"; sleep 2.2; iphone back >/dev/null; sleep 0.8; mark "unblur	gps"
root; mark "cap	0.544 ms per window"
menu Performance "Mean per window"; sleep 1.6; mark "cap	Trip log of Auto runs"; iphone swipe up >/dev/null; sleep 2.2; iphone swipe up >/dev/null; sleep 1.8; iphone back >/dev/null; sleep 0.8
root; mark "cap	Settings"
menu Settings "Delete all drives"; sleep 2; iphone back >/dev/null; sleep 1
mark "cap	"
kill -INT $FF 2>/dev/null; wait $FF 2>/dev/null
cp "$RAW" "$OUT"; ls -la "$OUT"; cat "$MARKS"
