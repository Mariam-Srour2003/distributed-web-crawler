#!/usr/bin/env bash
# Benchmark: how the crawl rate grows with the number of workers.
#
# Crawls the large catalogue of the test site (testsite_bench: 24 list
# pages, 600 listings, each page answered after DELAY seconds, 0.5 by
# default, as a real website takes time to answer) with 1, 2 and 4
# workers, three times each, and prints pages per second. The site's rate limit is lifted for this crawl only
# (--rate), so that the workers, not the limit, set the pace.
#
# Usage (any running system; the workers are scaled by the script):
#   scripts/benchmark.sh
#   COMPOSE_PROJECT=my-project RUNS=3 PAGES=200 scripts/benchmark.sh
#
# Output: one line per run, then a table. Times come from the database
# (first fetch to last fetch of the crawl), not from this script.

set -euo pipefail

PROJECT="${COMPOSE_PROJECT:-lebanon-rentals}"
RUNS="${RUNS:-3}"
PAGES="${PAGES:-200}"
RATE="${RATE:-1000}"
DELAY="${DELAY:-0.5}"
WORKERS="${WORKERS:-1 2 4}"
dc() { docker compose -p "$PROJECT" "$@"; }
sql() { dc exec -T postgres psql -U crawler -d crawler -At -F ' ' -c "$1"; }

set_delay() {
  dc exec -T api python -c "import httpx; httpx.post('http://testsite:8000/__bench_delay', params={'seconds': $1}).raise_for_status()"
}
set_delay "$DELAY"
trap 'set_delay 0' EXIT

results=()
for workers in $WORKERS; do
  dc up -d --no-build --no-recreate --scale "worker=$workers" worker > /dev/null 2>&1
  # Wait until exactly that many workers send heartbeats.
  for _ in $(seq 1 60); do
    alive=$(dc exec -T api python -c "from crawler.core.coordination import Coordinator; print(len(Coordinator().alive_workers()))")
    running=$(docker ps -q --filter "label=com.docker.compose.project=$PROJECT" --filter "label=com.docker.compose.service=worker" | wc -l)
    [ "$running" -eq "$workers" ] && [ "$alive" -ge "$workers" ] && break
    sleep 1
  done
  for run in $(seq 1 "$RUNS"); do
    crawl_id=$(dc exec -T api python -m crawler.cli crawl start testsite_bench --max-pages "$PAGES" --rate "$RATE" \
      | python -c "import json,sys; print(json.load(sys.stdin)['crawl_id'])")
    dc exec -T api python -m crawler.cli crawl wait "$crawl_id" --timeout 900 > /dev/null || true
    line=$(sql "SELECT count(*), extract(epoch FROM max(fetched_at) - min(fetched_at)) FROM fetches WHERE crawl_id = $crawl_id AND purpose = 'page'")
    pages=${line%% *}
    seconds=${line##* }
    rate=$(python -c "print(f'{($pages - 1) / $seconds:.2f}')")
    echo "workers=$workers run=$run crawl=$crawl_id pages=$pages seconds=$(printf '%.1f' "$seconds") pages_per_second=$rate"
    results+=("$workers $rate")
  done
done

echo
echo "workers | pages per second (each run) | median"
for workers in $WORKERS; do
  rates=$(printf '%s\n' "${results[@]}" | awk -v w="$workers" '$1 == w {print $2}' | sort -n | tr '\n' ' ')
  median=$(printf '%s\n' "${results[@]}" | awk -v w="$workers" '$1 == w {print $2}' | sort -n \
    | awk '{a[NR]=$1} END {print (NR % 2) ? a[(NR+1)/2] : (a[NR/2] + a[NR/2+1]) / 2}')
  echo "$workers | $rates| $median"
done
