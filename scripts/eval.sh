#!/usr/bin/env bash
# The evaluation (P15) in one command, on the running system:
#
#   scripts/eval.sh prepare                 check the passages, write eval/check-questions.md
#   scripts/eval.sh run --setting large     ask every question (resumable)
#   scripts/eval.sh run --setting small --only S01,M02
#   scripts/eval.sh report eval/results/large-<key> eval/results/small-<key>
#
# It runs inside the api container, which has the database, the API and
# the deployment's model settings (so the run records the models really
# used), and copies eval/ in before and back out after. The commit of this
# checkout is recorded with every run. Set COMPOSE_PROJECT_NAME and
# COMPOSE_FILE as for `docker compose up`.
set -euo pipefail
# Git Bash on Windows would turn /tmp/eval into a Windows path.
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/.."

commit="$(git rev-parse --short HEAD)"
if [ -n "$(git status --porcelain -- src prompts)" ]; then
    commit="${commit}+changes"
fi

# docker compose cp writes as root; the api runs as its own user.
user="$(docker compose exec -T api id -u)"
docker compose exec -T -u root api rm -rf /tmp/eval
docker compose cp eval api:/tmp/eval
docker compose exec -T -u root api chown -R "$user" /tmp/eval
args=("$@")
case "${1:-}" in
    run) args+=(--commit "$commit") ;;
esac
# Paths of runs are given as eval/results/...; inside they live in /tmp/eval/results/.
for i in "${!args[@]}"; do
    args[i]="${args[i]/#eval\//\/tmp\/eval\/}"
done
status=0
docker compose exec -T api python -m crawler.cli eval "${args[@]}" --dir /tmp/eval || status=$?
docker compose cp api:/tmp/eval/. eval/
exit "$status"
