#!/usr/bin/env bash
# Scenario: an embed worker is killed in the middle of a batch (P13).
#
# The script gives the embed workers a slow fake model (1.5 seconds per
# call, one chunk per call), adds twelve long notes to one listing of
# the test site's editable catalogue, and crawls it. The new version
# gets an index job, then an embed job with many chunks. When that job
# has stored a few batches, the worker that holds it is killed with
# "docker kill", in the middle of its next call.
#
# Expected: the sweeper gives the job back; the other embed worker
# finishes it; every chunk has its vector (nothing lost); every text
# was stored and counted once (nothing embedded twice); the batches
# stored before the kill are not sent again. The one batch whose call
# was running at the kill is sent again by the next worker: its first
# result was never stored, so it is stored and counted once.
#
# Usage (the system must be running, with the fake embedding model and
# the test sites indexed):
#   EMBEDDING_PROVIDER=fake LLM_PROVIDER=fake INDEX_TEST_SITES=true \
#     docker compose up -d --build
#   scripts/scenario-kill-embed-worker.sh
#
# With another compose project name:
#   COMPOSE_PROJECT=my-project scripts/scenario-kill-embed-worker.sh
#
# The script recreates worker-embed twice: with the slow model for the
# test, then as it was. Run it with the same environment variables as
# the "docker compose up" that started the system.

set -euo pipefail

PROJECT="${COMPOSE_PROJECT:-lebanon-rentals}"
SITE="testsite_edit"
SETTING="small"
SEED="kill-$(date +%s)"
dc() { docker compose -p "$PROJECT" "$@"; }
sql() { dc exec -T postgres psql -U crawler -d crawler -At -F ' | ' -c "$1"; }
stamp() { date -u +%H:%M:%S; }

echo "[$(stamp)] two embed workers with a slow fake model (1.5 s per call, 1 chunk per call)"
FAKE_EMBED_SECONDS=1.5 EMBED_BATCH_SIZE=1 dc up -d --no-deps --scale worker-embed=2 worker-embed > /dev/null 2>&1
for _ in $(seq 1 60); do
  running=$(docker ps -q --filter "label=com.docker.compose.project=$PROJECT" --filter "label=com.docker.compose.service=worker-embed" | wc -l)
  [ "$running" -ge 2 ] && sleep 5 && break
  sleep 1
done
echo "[$(stamp)] worker-embed containers running: $running"

# Totals before anything is embedded: vectors stored, items counted.
vectors_before=$(sql "SELECT count(*) FROM embeddings")
items_before=$(sql "SELECT coalesce(sum(items), 0) FROM model_calls WHERE role = 'embed'")
dc exec -T api python -c "import httpx; httpx.post('http://testsite:8000/__reset').raise_for_status(); httpx.post('http://testsite:8000/__edit', params={'item': 2, 'notes': 12, 'seed': '$SEED'}).raise_for_status()"
crawl_id=$(dc exec -T api python -m crawler.cli crawl start "$SITE" | python -c "import json,sys; print(json.load(sys.stdin)['crawl_id'])")
echo "[$(stamp)] crawl $crawl_id started; listing 2 now has 12 new notes"
dc exec -T api python -m crawler.cli crawl wait "$crawl_id" --timeout 120 > /dev/null

# The embed job of the new version of listing 2, small chunks.
job_id=""
for _ in $(seq 1 600); do
  job_id=$(sql "SELECT j.id FROM pipeline_jobs j JOIN documents d ON d.id = j.document_id JOIN document_versions v ON v.id = j.version_id WHERE d.site_key = '$SITE' AND d.url LIKE '%/edit/item/2' AND v.version = d.current_version AND j.kind = 'embed' AND j.setting = '$SETTING' AND v.text LIKE '%$SEED%' ORDER BY j.id DESC LIMIT 1")
  [ -n "$job_id" ] && break
  sleep 0.2
done
if [ -z "$job_id" ]; then
  echo "No embed job was created for the edited listing." >&2
  exit 1
fi
total=$(sql "SELECT count(DISTINCT content_hash) FROM chunks c JOIN pipeline_jobs j ON j.version_id = c.version_id AND j.setting = c.setting WHERE j.id = $job_id")
echo "[$(stamp)] embed job $job_id: $total distinct chunks to embed"

# Wait until it has stored at least three batches, then kill its worker.
worker_name=""
for _ in $(seq 1 600); do
  row=$(sql "SELECT j.locked_by, (SELECT count(*) FROM model_calls c WHERE c.job_id = j.id) FROM pipeline_jobs j WHERE j.id = $job_id AND j.state = 'in_progress'")
  if [ -n "$row" ] && [ "${row##* | }" -ge 3 ]; then
    worker_name="${row%% | *}"
    break
  fi
  sleep 0.1
done
if [ -z "$worker_name" ]; then
  echo "The job never reached three stored batches while in progress." >&2
  sql "SELECT state, detail FROM pipeline_jobs WHERE id = $job_id"
  exit 1
fi
sleep 0.7   # inside the next 1.5-second call
container_id="${worker_name#worker@}"
stored_before=$(sql "SELECT count(*) FROM model_calls WHERE job_id = $job_id")
killed_at=$(date +%s.%N)
docker kill "$container_id" > /dev/null
echo "[$(stamp)] docker kill $container_id ($worker_name), after $stored_before stored batches"

for _ in $(seq 1 240); do
  state=$(sql "SELECT state FROM pipeline_jobs WHERE id = $job_id")
  [ "$state" = "done" ] || [ "$state" = "dead" ] && break
  sleep 1
done
finished_at=$(date +%s.%N)

echo
echo "--- the job"
sql "SELECT 'state: ' || state || ', outcome: ' || coalesce(outcome, '-') || ', finished by: ' || coalesce(locked_by, '-') || ', attempts: ' || attempts || E'\n  detail: ' || coalesce(detail, '-') FROM pipeline_jobs WHERE id = $job_id"
echo "--- what the sweeper did"
dc logs scheduler 2>&1 | grep "sweeper recovered .* pipeline" | tail -1 | sed 's/^[^|]*| //'
echo "--- chunks of the job with a vector (expected: $total of $total, nothing lost)"
with_vector=$(sql "SELECT count(DISTINCT c.content_hash) FROM chunks c JOIN pipeline_jobs j ON j.version_id = c.version_id AND j.setting = c.setting JOIN embeddings e ON e.content_hash = c.content_hash WHERE j.id = $job_id")
echo "$with_vector of $total"
echo "--- the job's model calls"
counted=$(sql "SELECT coalesce(sum(items), 0) FROM model_calls WHERE job_id = $job_id")
calls=$(sql "SELECT count(*) FROM model_calls WHERE job_id = $job_id")
echo "$counted chunks in $calls calls: $stored_before before the kill, $((calls - stored_before)) after;"
echo "the other $((total - counted)) were cache hits (texts embedded by the version's other embed job)"
# Every embed job of this crawl must have ended before the totals are compared.
for _ in $(seq 1 240); do
  open=$(sql "SELECT count(*) FROM pipeline_jobs WHERE state IN ('pending', 'queued', 'in_progress', 'retry_wait')")
  [ "$open" = "0" ] && break
  sleep 1
done
echo "--- every embedded text stored once and counted once (expected: the two numbers equal)"
new_vectors=$(( $(sql "SELECT count(*) FROM embeddings") - vectors_before ))
new_items=$(( $(sql "SELECT coalesce(sum(items), 0) FROM model_calls WHERE role = 'embed'") - items_before ))
echo "new vectors: $new_vectors, items counted by model calls: $new_items"
echo "--- vectors per chunk text (expected: 1 for each)"
sql "SELECT 'most vectors for one text: ' || coalesce(max(n), 0) FROM (SELECT count(*) AS n FROM embeddings e JOIN chunks c ON c.content_hash = e.content_hash JOIN pipeline_jobs j ON j.version_id = c.version_id AND j.setting = c.setting WHERE j.id = $job_id GROUP BY e.model, e.content_hash) t"
echo "--- time from the kill to the finished job"
python -c "print(f'{$finished_at - $killed_at:.1f} seconds')"

echo
final=$(sql "SELECT state || '/' || coalesce(outcome, '-') || '/' || coalesce(locked_by, '-') FROM pipeline_jobs WHERE id = $job_id")
if [ "${final%%/*}" = "done" ] && [ "$with_vector" = "$total" ] && [ "$new_vectors" = "$new_items" ] \
  && [ "${final##*/}" != "$worker_name" ]; then
  echo "RESULT: recovered. Another embed worker finished the job; nothing lost, nothing embedded twice."
  status=0
else
  echo "RESULT: NOT as expected (job $final, with vector $with_vector of $total, new vectors $new_vectors, counted $new_items)."
  status=1
fi

echo "[$(stamp)] embed workers back to their normal settings"
dc up -d --no-deps --scale worker-embed=2 worker-embed > /dev/null 2>&1 || true
exit $status
