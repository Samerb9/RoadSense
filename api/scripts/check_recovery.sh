#!/usr/bin/env bash
# Repeated use and recovery: builds the image, runs the API in a throwaway container, sends detections and the
# bad-input checks several times, kills the container without warning, starts it again on the same volume, and
# checks that nothing was lost and that sending the same detections again is harmless.
#
#   bash api/scripts/check_recovery.sh        (from the repository root; needs Docker and python3)
set -u
IMG=roadsense-recovery-check; NAME=roadsense-recovery; VOL=roadsense-recovery-data; PORT=8010
URL=http://localhost:$PORT; fail=0
check() { if [ "$2" = "$3" ]; then echo "ok   $1 (expected $3, observed $2)"; else echo "FAIL $1 (expected $3, observed $2)"; fail=1; fi; }
cleanup() { docker rm -f $NAME >/dev/null 2>&1; docker volume rm $VOL >/dev/null 2>&1; }
count() { curl -s $URL/stats | python3 -c "import sys,json;print(json.load(sys.stdin)['detections'])"; }
wait_up() { for i in $(seq 1 30); do curl -sf $URL/health >/dev/null && return 0; sleep 1; done; return 1; }
trap cleanup EXIT
cleanup
docker build -q -t $IMG api >/dev/null || { echo "FAIL docker build"; exit 1; }
docker run -d --name $NAME -p $PORT:8000 -v $VOL:/data $IMG >/dev/null; wait_up || { echo "FAIL server did not start"; exit 1; }

docker exec $NAME python scripts/seed.py >/dev/null
before=$(count); echo "seeded: $before detections"
for run in 1 2 3 4 5; do
  python3 api/scripts/check_failures.py --url $URL >/dev/null; check "bad-input checks, run $run" $? 0
done
after_checks=$(count)

docker kill $NAME >/dev/null; echo "killed the container without warning"
curl -s -m 3 $URL/health >/dev/null; check "server is down while killed" $? 7
docker start $NAME >/dev/null; wait_up || { echo "FAIL did not come back"; exit 1; }
check "detections after restart" "$(count)" "$after_checks"
docker exec $NAME python scripts/seed.py | tail -1
check "re-sent detections stored once" "$(count)" "$after_checks"
python3 api/scripts/check_failures.py --url $URL >/dev/null; check "bad-input checks after recovery" $? 0
exit $fail
