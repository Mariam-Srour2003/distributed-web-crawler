# Distributed Web Crawler

A distributed, fault-tolerant web crawler that extracts, cleans, versions
and serves rental listings from three Lebanese real-estate websites,
through an authenticated API and a basic web UI.

> **Status: work in progress.** The project skeleton runs: every
> container starts, the workers take jobs, and CI checks every push.
> Crawling, storage, the API endpoints and the UI views are built in the
> next phases. See [`docs/ai-log/PROGRESS.md`](docs/ai-log/PROGRESS.md).

## Run it

You need Docker with Docker Compose. Nothing else: no `.env` file, no
local Python or Node.

```sh
docker compose up --build
```

Then open:

| What | Address |
|------|---------|
| Web UI | http://localhost:8080 |
| API health | http://localhost:8000/health |
| API documentation (OpenAPI) | http://localhost:8000/docs |
| RabbitMQ management | http://localhost:15672 |

Stop and remove everything, including the data:

```sh
docker compose down -v
```

## Scale the workers

Each worker is its own container and runs one job at a time. To run
four:

```sh
docker compose up --build --scale worker=4
```

`GET /health` then reports `"active_workers": 4` and lists them.

## Services

| Service | Role |
|---------|------|
| `postgres` | All stored data |
| `redis` | Shared state of the workers (rate limits, seen URLs) |
| `rabbitmq` | Job queue, one queue per website |
| `migrate` | Applies the database migrations, then exits |
| `api` | REST API |
| `worker` | Fetches and processes pages; the service you scale |
| `scheduler` | Publishes jobs and recovers stuck ones |
| `ui` | Web UI, served by nginx |
| `testsite` | A local website to test the crawler against |

The design is described in
[`docs/architecture/architecture.md`](docs/architecture/architecture.md)
and [`docs/architecture/data-model.md`](docs/architecture/data-model.md).

## Settings

Every setting is an environment variable with a default, listed in
[`.env.example`](.env.example). The defaults that start with `dev-only-`
are for a local demo only; the API logs a warning while they are in
use. To change a setting, copy `.env.example` to `.env` and edit it. The
`.env` file is never committed.

## Checks

CI runs these on every push. To run them yourself inside containers:

```sh
docker compose run --rm --build tests       # linter and unit tests
docker compose run --rm --build ui-checks   # UI checks
```

The UI has two rules that CI enforces:

- every colour, font size, spacing, border and shadow is defined once in
  `ui/src/theme/tokens.css` and used elsewhere as a variable;
- the English and Arabic language files in `ui/src/i18n/locales/` have
  exactly the same keys.

With Python 3.12 and [uv](https://docs.astral.sh/uv/) installed, the
backend checks also run directly:

```sh
uv sync
uv run ruff check .
uv run pytest
```

## How this project is built

This is a course assignment built with an AI pair programmer (Claude
Code), in phases, with one issue and one pull request per phase. The
whole collaboration is recorded in [`docs/ai-log/`](docs/ai-log/):

- [`PROMPT_LOG.md`](docs/ai-log/PROMPT_LOG.md): every prompt, word for
  word, with what was done in response;
- [`PROGRESS.md`](docs/ai-log/PROGRESS.md): the phases and their status;
- [`DECISIONS.md`](docs/ai-log/DECISIONS.md): every significant decision
  and its reason.

The working rules are in [`CLAUDE.md`](CLAUDE.md). The research behind
the choice of websites is in
[`docs/research/websites.md`](docs/research/websites.md).
