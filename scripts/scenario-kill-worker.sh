#!/usr/bin/env bash
# Scenario: a worker is killed in the middle of a job.
#
# The test site has a page that takes about 12 seconds to answer. This
# script starts a crawl of it, waits until a worker is fetching that
# page, kills that worker's container with "docker kill", and then
# shows what happened to the task.
#
# Expected: another worker takes the task; it ends as done; exactly one
# result is stored; the website was asked twice (once by the worker that
# died, once by the worker that finished).
#
# Usage (the system must be running with at least two workers):
#   docker compose up -d --build --scale worker=2
#   scripts/scenario-kill-worker.sh
#
# With another compose project name:
#   COMPOSE_PROJECT=my-project scripts/scenario-kill-worker.sh

set -euo pipefail

PROJECT="${COMPOSE_PROJECT:-lebanon-rentals}"
dc() { docker compose -p "$PROJECT" "$@"; }
sql() { dc exec -T postgres psql -U crawler -d crawler -At -F ' | ' -c "$1"; }
stamp() { date -u +%H:%M:%S; }

workers_before=$(docker ps -q --filter "label=com.docker.compose.project=$PROJECT" --filter "label=com.docker.compose.service=worker" | wc -l)
if [ "$workers_before" -lt 2 ]; then
  echo "This scenario needs at least two workers; found $workers_before." >&2
  exit 2
fi

echo "[$(stamp)] workers running: $workers_before"
dc exec -T api python -c "import httpx; httpx.post('http://testsite:8000/__reset').raise_for_status()"

crawl_id=$(dc exec -T api python -m crawler.cli crawl start testsite_slow | python -c "import json,sys; print(json.load(sys.stdin)['crawl_id'])")
echo "[$(stamp)] crawl $crawl_id started"

# Wait until a worker holds the slow page.
task_id=""
for _ in $(seq 1 60); do
  row=$(sql "SELECT id, locked_by FROM crawl_tasks WHERE crawl_id = $crawl_id AND kind = 'listing' AND state = 'in_progress'")
  if [ -n "$row" ]; then
    task_id="${row%% | *}"
    worker_name="${row##* | }"
    break
  fi
  sleep 0.5
done
if [ -z "$task_id" ]; then
  echo "No worker picked up the slow page." >&2
  exit 1
fi

container_id="${worker_name#worker@}"
echo "[$(stamp)] task $task_id is in progress on $worker_name"
sleep 2
killed_at=$(date +%s.%N)
docker kill "$container_id" > /dev/null
echo "[$(stamp)] docker kill $container_id"

# Wait for the task to end.
for _ in $(seq 1 120); do
  state=$(sql "SELECT state FROM crawl_tasks WHERE id = $task_id")
  if [ "$state" != "in_progress" ] && [ "$state" != "queued" ] && [ "$state" != "pending" ]; then
    break
  fi
  sleep 1
done
finished_at=$(date +%s.%N)

echo
echo "--- the task"
sql "SELECT 'state: ' || state || ', outcome: ' || coalesce(outcome, '-') || ', finished by: ' || coalesce(locked_by, '-') || ', attempts: ' || attempts || ', unfinished deliveries: ' || unfinished_deliveries FROM crawl_tasks WHERE id = $task_id"
echo "--- what the sweeper did"
dc logs scheduler 2>&1 | grep "sweeper recovered" | tail -1 | sed 's/^[^|]*| //'
echo "--- results stored for the task (expected: 1)"
sql "SELECT 'fetch ' || fetch_seq || ': HTTP ' || coalesce(status_code::text, 'none') || ', body stored: ' || (body_hash IS NOT NULL) FROM fetches WHERE task_id = $task_id AND purpose = 'page' ORDER BY fetch_seq"
echo "--- pages stored for its URL (expected: 1)"
sql "SELECT count(*) FROM pages p JOIN crawl_tasks t ON t.url_hash = p.url_hash AND t.site_key = p.site_key WHERE t.id = $task_id"
echo "--- how often the website was asked for the slow page (expected: 2)"
dc exec -T api python -c "
import httpx
log = httpx.get('http://testsite:8000/__log', params={'host': 'slow.testsite'}).json()
print(sum(1 for entry in log if entry['path'] == '/slow/item/1'))"
echo "--- time from the kill to the finished task"
python -c "print(f'{$finished_at - $killed_at:.1f} seconds (the page itself takes 12)')"
echo "--- the crawl"
dc exec -T api python -m crawler.cli crawl wait "$crawl_id" --timeout 60 | python -c "import json,sys; d=json.load(sys.stdin); print('status:', d['status'], '| by state:', d['by_state'], '| open dead letters:', d['open_dead_letters'])"

echo
final_state=$(sql "SELECT state || '/' || coalesce(outcome, '-') FROM crawl_tasks WHERE id = $task_id")
stored=$(sql "SELECT count(*) FROM fetches WHERE task_id = $task_id AND purpose = 'page' AND body_hash IS NOT NULL")
if [ "$final_state" = "done/stored" ] && [ "$stored" = "1" ]; then
  echo "RESULT: recovered. The task finished on another worker with exactly one stored result."
  status=0
else
  echo "RESULT: NOT as expected (state $final_state, stored results $stored)."
  status=1
fi

# Bring the killed worker back.
dc up -d --no-recreate --scale worker="$workers_before" > /dev/null 2>&1 || true
exit $status
