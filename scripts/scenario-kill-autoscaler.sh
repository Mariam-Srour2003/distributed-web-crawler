#!/usr/bin/env bash
# Scenario: the autoscaler is killed in the middle of a crawl.
#
# Expected: the workers keep running at the count they had; the crawl
# goes on and every page is fetched exactly once; when the autoscaler
# is started again it reads the current state from Docker, takes the
# lease again, and goes on deciding.
#
# Usage (the system must run with the autoscaler and short timings):
#   AUTOSCALE_TARGET_SECONDS=60 AUTOSCALE_UP_COOLDOWN_SECONDS=10 \
#   AUTOSCALE_DOWN_COOLDOWN_SECONDS=20 docker compose up -d --scale worker=1
#   scripts/scenario-kill-autoscaler.sh
#
# With another compose project name:
#   COMPOSE_PROJECT=my-project scripts/scenario-kill-autoscaler.sh

set -euo pipefail

PROJECT="${COMPOSE_PROJECT:-lebanon-rentals}"
dc() { docker compose -p "$PROJECT" "$@"; }
py() { dc exec -T api python -c "$1"; }
stamp() { date -u +%H:%M:%S; }
workers() { docker ps -q --filter "label=com.docker.compose.project=$PROJECT" --filter "label=com.docker.compose.service=worker" | wc -l; }
state() { py "import json,httpx; s=httpx.get('http://localhost:8000/health').json()['autoscaler'].get('worker',{}); print(s.get('current'), s.get('desired'), s.get('action'), '|', s.get('decision'))"; }

py "import httpx; httpx.post('http://testsite:8000/__reset').raise_for_status(); httpx.post('http://testsite:8000/__bench_delay', params={'seconds': 0.5}).raise_for_status()"
py "from crawler.core.coordination import Coordinator; Coordinator().redis.set('autoscaler:enabled', '1')"
trap 'py "import httpx; httpx.post(\"http://testsite:8000/__bench_delay\", params={\"seconds\": 0})" > /dev/null 2>&1 || true' EXIT

crawl_id=$(dc exec -T api python -m crawler.cli crawl start testsite_bench --rate 1000 | python -c "import json,sys; print(json.load(sys.stdin)['crawl_id'])")
echo "[$(stamp)] crawl $crawl_id started; workers: $(workers)"

# Wait until the autoscaler has added workers.
for _ in $(seq 1 60); do
  [ "$(workers)" -ge 3 ] && break
  sleep 2
done
# The autoscaler may still be starting the last containers of the same
# step: count only once the number has not changed for 6 seconds.
before=$(workers)
for _ in $(seq 1 20); do
  sleep 6
  now=$(workers)
  [ "$now" -eq "$before" ] && break
  before=$now
done
echo "[$(stamp)] workers before the kill: $before; autoscaler: $(state)"

container=$(docker ps -q --filter "label=com.docker.compose.project=$PROJECT" --filter "label=com.docker.compose.service=autoscaler")
docker kill "$container" > /dev/null
echo "[$(stamp)] docker kill autoscaler"

sleep 30
during=$(workers)
echo "[$(stamp)] workers 30 s after the kill: $during (expected: $before)"

docker start "$container" > /dev/null
echo "[$(stamp)] autoscaler started again"
sleep 25
echo "[$(stamp)] autoscaler after its restart: $(state)"
holder=$(py "from crawler.core.coordination import Coordinator; print(Coordinator().redis.get('autoscaler:lease'))")
echo "[$(stamp)] lease held by: $holder"

dc exec -T api python -m crawler.cli crawl wait "$crawl_id" --timeout 900 > /dev/null || true
echo "--- the crawl"
dc exec -T postgres psql -U crawler -d crawler -At -c "SELECT 'status ' || status || ', tasks ' || (SELECT count(*) FROM crawl_tasks WHERE crawl_id = $crawl_id) || ', done ' || (SELECT count(*) FROM crawl_tasks WHERE crawl_id = $crawl_id AND state = 'done') || ', page fetches ' || (SELECT count(*) FROM fetches WHERE crawl_id = $crawl_id AND purpose = 'page') FROM crawls WHERE id = $crawl_id"
echo "--- requests per page at the test site (expected: every page once)"
asked=$(py "
import collections, httpx
log = httpx.get('http://testsite:8000/__log', params={'host': 'bench.testsite'}).json()
c = collections.Counter(e['path'] + ('?' + e['query'] if e['query'] else '') for e in log if e['path'] != '/robots.txt')
print(len(c), max(c.values()))")
echo "distinct pages, most requests for one page: $asked"

py "from crawler.core.coordination import Coordinator; Coordinator().redis.set('autoscaler:enabled', '0')"

if [ "$during" -eq "$before" ] && [ "${asked##* }" = "1" ] && [ "$holder" != "None" ]; then
  echo "RESULT: the workers kept running, every page was fetched once, the autoscaler resumed."
  exit 0
fi
echo "RESULT: NOT as expected."
exit 1
