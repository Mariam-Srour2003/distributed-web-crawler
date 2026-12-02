#!/usr/bin/env bash
# Scenario: a browser worker is killed while Chromium loads a page.
#
# The JavaScript catalogue of the test site has a listing whose frame
# appears two seconds before its data. This script starts a crawl of
# that catalogue, waits until a browser worker is loading that listing,
# and kills that worker's container with "docker kill": the worker and
# the Chromium it started die together.
#
# Expected: the other browser worker takes the task; it ends as done;
# exactly one result is stored; the listing was requested twice.
#
# Usage (the system must be running with at least two browser workers):
#   docker compose up -d --build --scale worker-browser=2
#   scripts/scenario-kill-browser-worker.sh

set -euo pipefail

export KILL_SERVICE="worker-browser"
export KILL_SITE="testsite_js"
export KILL_URL_LIKE="%/js/item/10"
export KILL_LOG_HOST="js.testsite"
export KILL_LOG_PATH="/js/item/10"
export KILL_AFTER_SECONDS="0.3"
export KILL_PAGE_NOTE="the page shows its data after 2 seconds"

exec "$(dirname "$0")/scenario-kill-worker.sh"
