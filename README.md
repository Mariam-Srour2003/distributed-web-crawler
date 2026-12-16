# Distributed Web Crawler

A distributed, fault-tolerant web crawler that extracts, cleans, versions
and serves rental listings from three Lebanese real-estate websites,
through an authenticated API and a basic web UI.

Built as Phase 1 of a course assignment. The report is in
[`docs/report/report.md`](docs/report/report.md).

## Phase 2 track

**Track 1: GraphRAG**, with both bonuses (re-ranking, and the Phase 1
link table as extra graph edges). Phase 2 answers questions about the
listings with citations to their source URLs, using hybrid retrieval
and a knowledge graph stored in PostgreSQL. The plan is in
[`docs/architecture/phase2-readiness.md`](docs/architecture/phase2-readiness.md)
(decision D-075). The submitted Phase 1 version is the tag `v1.1.0`.

Models are local, through Ollama: `bge-m3` for embeddings and
`qwen3:8b` for the language model (decision D-090). No key is needed.
`docker compose up --build` runs Ollama in a container on the CPU and
pulls both models once (about 6.2 GB). With an NVIDIA GPU, add
`-f docker-compose.gpu.yml`. To use an Ollama already installed on the
computer instead, put two lines in `.env`:

```
COMPOSE_FILE=docker-compose.yml;docker-compose.host-ollama.yml
OLLAMA_BASE_URL=http://host.docker.internal:11434
```

(`;` on Windows, `:` on Linux and macOS.) The pipeline that builds the
search index is described in
[`docs/architecture/pipeline.md`](docs/architecture/pipeline.md).

### Run Phase 2

`docker compose up --build` starts everything Phase 2 needs; nothing
more is run by hand for the normal path:

1. **The index follows the crawl.** Every stored version adds an
   `index` job: its chunks, their vectors, and an `extract` job for each
   chunk that passes the graph's prefilter. The `migrate` service loads
   the graph's seed (places, landmarks, projects, amenities) at every
   start.
2. **Ask** on the Ask page (http://localhost:8080), in English or
   Arabic, with the RAG / GraphRAG switch, or with `POST /ask`.
3. **The graph** on the Graph page, or with
   `GET /graph/nodes/{id}/neighbors?depth=`.

Commands for data that was crawled before the pipeline existed, or to
run the evaluation (in the api container):

```sh
docker compose exec api python -m crawler.cli pipeline backfill   # index every current version
docker compose exec api python -m crawler.cli graph extract       # an extract job per prefiltered chunk
docker compose exec api python -m crawler.cli graph resolve       # merge rules, no model
docker compose exec api python -m crawler.cli graph stats         # nodes, edges, rejects, model time
scripts/eval.sh run --setting large                               # the 30 questions, then the judge
scripts/eval.sh run --setting large --mode graph
```

The two bonuses are off by default:

- **Re-ranker:** it downloads `BAAI/bge-reranker-v2-m3` (about 2.3 GB)
  once. Start it with `docker compose --profile rerank up -d reranker`
  and set `RERANKER_PROVIDER=bge-reranker` in `.env`.
- **Link-table edges:** build them with
  `docker compose exec api python -m crawler.cli graph links`, and set
  `GRAPH_LINK_EDGES=true` in `.env`.

Prompt templates are in [`prompts/`](prompts/), the ontology in
[`graph/ontology.md`](graph/ontology.md), the questions and every run's
results in [`eval/`](eval/).

## What it does

| Site | Kind | How it is fetched | Listings stored (3 December 2026) |
|------|------|-------------------|----------------------------------:|
| [iSOLD Real Estate](https://www.isoldrealestate.com) | mostly static HTML | HTTP | 780 |
| [Confidence Real Estate](https://confidencerealestate.com) | drawn by JavaScript | headless Chromium | 1,463 |
| [PBM Real Estate](https://pbm-leb.com) | 500+ pages of pagination | HTTP | 1,143 (100 in Arabic) |

- Several worker containers crawl together through a job queue, share
  one rate limit per website, and survive a worker killed mid-job.
- Each listing becomes a cleaned, validated document made of blocks
  (headings, paragraphs, lists, tables), with its fields (price,
  period, area, rooms, place) and where each field comes from. Phone
  numbers and e-mail addresses are removed.
- A re-crawl stores a new version only when a listing changed; old
  versions are kept, and listings that disappear are marked removed.
- An API with two roles and a web UI in English and Arabic serve the
  documents, full-text search and the median rent by place.

## Run it

You need Docker with Docker Compose. Nothing else: no `.env` file, no
local Python or Node.

```sh
docker compose up --build
```

The first build downloads Chromium for the browser worker and takes
20 to 30 minutes on a home connection; later starts take under a
minute.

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

`GET /health` then reports `"active_workers": 5` and lists them: the
four workers and the browser worker.

Sites that draw their content with JavaScript are fetched by a second
kind of worker, `worker-browser`, which loads each page in a headless
Chromium. It takes only those sites' jobs, and the other workers never
take them. It is scaled the same way:

```sh
docker compose up --build --scale worker=4 --scale worker-browser=2
```

## Autoscaling

The `autoscaler` service, started by the same command, adds and stops
workers of each kind on the queue's backlog, within the limits that the
sites' rate limits make useful (decision D-074). `GET /health` shows,
for each pool (`worker`, `worker-browser`, `worker-pipeline`,
`worker-embed`) the current and desired counts and the last decision
with its reason.

| Setting | Default | |
|---|---|---|
| `AUTOSCALE_ENABLED` | `true` | `false` keeps the counts set with `--scale` |
| `AUTOSCALE_WORKER_MIN`, `AUTOSCALE_WORKER_MAX` | 1, 4 | bounds for `worker` |
| `AUTOSCALE_BROWSER_MIN`, `AUTOSCALE_BROWSER_MAX` | 1, 2 | bounds for `worker-browser` |
| `AUTOSCALE_PIPELINE_MIN`, `AUTOSCALE_PIPELINE_MAX` | 1, 2 | bounds for `worker-pipeline` |
| `AUTOSCALE_EMBED_MIN`, `AUTOSCALE_EMBED_MAX` | 1, 2 | bounds for `worker-embed` |
| `AUTOSCALE_TARGET_SECONDS` | 300 | how fast the backlog should drain |
| `AUTOSCALE_UP_COOLDOWN_SECONDS`, `AUTOSCALE_DOWN_COOLDOWN_SECONDS` | 30, 120 | waits between changes |

The autoscaler is the only container with the Docker socket, and runs
as root to reach it; the report (section 2) explains the trade-off.

```sh
AUTOSCALE_ENABLED=false docker compose up -d --scale worker=4   # fixed counts
```

## Start a crawl

The three real websites are configured: `isold` (iSOLD Real Estate,
static), `pbm` (PBM Real Estate, static) and `confidence` (Confidence
Real Estate, a JavaScript application loaded in a browser). Crawls
are started from the Dashboard (for admins), through the API or from
the command line:

```sh
docker compose exec api python -m crawler.cli crawl start isold --max-pages 60
docker compose exec api python -m crawler.cli crawl start isold --mode incremental
docker compose exec api python -m crawler.cli crawl status 1
docker compose exec api python -m crawler.cli dlq list
docker compose exec api python -m crawler.cli dlq retry 1
```

Every crawl is limited to the site's own host, to a number of pages
(`limits.max_pages`) and to a depth (`max_depth`, 2 by default) set
per site in [`config/sites.yaml`](config/sites.yaml): list pages and
their pagination have depth 0, the listings found on them depth 1, and
a link deeper than the limit is recorded as skipped, never fetched.

A real site is fetched at one page every three seconds at most (four
on the JavaScript site, where one page load causes several requests),
after its robots.txt was read, with a User-Agent that names this
repository. On the JavaScript site only pages are loaded: the crawler
never calls the site's data service itself.

- A **full** crawl fetches every listing; a listing that is missing
  from three complete full crawls in a row is marked as removed, and
  comes back if it reappears.
- An **incremental** crawl reads the list pages and fetches only the
  listings that are new or whose card on the list page changed.

Each listing becomes a cleaned document: headings, paragraphs, lists
and tables, with phone numbers and e-mail addresses removed. A new
version is stored only when the content changed; old versions are
kept.

Jobs that work on stored pages and send no request to any website:

```sh
docker compose exec api python -m crawler.cli extract rerun --site pbm   # after the extraction rules changed
docker compose exec api python -m crawler.cli places rematch             # after the places table grew
docker compose exec api python -m crawler.cli places unmatched           # location texts that match no place
docker compose exec api python -m crawler.cli prices                     # prices per site, type and period
docker compose exec api python -m crawler.cli contacts clean-versions    # once, after the contact rules improved
```

## Use the web UI

Open http://localhost:8080 and sign in as `admin` or `viewer` (the
development-only passwords are in [`.env.example`](.env.example)). The
side bar leads to every page; at its foot are the switch between
English and Arabic (Arabic turns the layout right to left), the
signed-in user and Sign out. On a narrow screen the side bar becomes a
top bar with a menu button.

- **Home:** one question box with the choice RAG | GraphRAG | Both,
  example questions in both languages, what is stored (listings,
  sites, passages, graph nodes and edges, landmarks and projects, the
  last crawl), charts of listings per site and per district and of the
  median monthly rent, the newest listings, a small drawn neighbourhood
  of one landmark, and three figures of the evaluation.
- **Ask** (Phase 2): a question in English or Arabic, answered by the
  language model from the listings found, with a numbered citation
  after every statement, or refused when the listings do not hold the
  answer. RAG takes its sources from the text search, GraphRAG from the
  knowledge graph; **Both** asks once in each mode and shows the two
  answers side by side, with a strip that compares them (answered or
  refused, seconds, sources, the listings cited by both or by one). A
  citation opens a side panel with the passage and the listing; the
  source page opens from "Open on the site". In graph mode the path the
  answer took is drawn. The page's address keeps the job numbers, so an
  answer can be opened again without asking again.
- **Search:** words in English or Arabic, by words or by words and
  meaning; results as cards or as a compact table; filters (site,
  place, type, rent, bedrooms) in a side column, shown as removable
  chips; everything kept in the address.
- **Listing page:** the title, the price as the site gives it and the
  facts; the cleaned text; what the graph holds about it (landmarks
  near it, its project, amenities, "probably the same property on
  another site", each with the words it rests on); the versions as a
  timeline that says what changed; similar listings; and, folded, every
  field with where it comes from and the raw page with contact details
  masked.
- **Graph** (Phase 2): find a place, landmark, project or amenity by
  name and see its neighbourhood drawn, one to three steps deep, with
  nodes coloured by type. Clicking an edge shows its type, its passages
  and the pages they were taken from; clicking a listing opens it. The
  same neighbourhood is also given as a list.
- **Dashboard:** the health of each service, the crawl running now
  with its pages by state, the last ten crawls with a chart of their
  requests, a form for admins to start a crawl (on a test site or a
  real one, at the site's own rate), the dead letters with a retry
  button, and a card per site. It refreshes every five seconds.
- **Results** (Phase 2): the evaluation of RAG against GraphRAG from
  the runs committed in [`eval/results/`](eval/results/): the judge's
  score by question type, Recall@5, refusals, seconds, the hand checks,
  the two bonuses, and each of the 30 questions with its stored answers.

**The dead letters on `lr-dev`.** Sixteen are open, none of them
retried or deleted:

- ten come from the test sites, which fail on purpose: eight from
  `testsite_fail` (two in each of crawls 75, 76, 77 and 92: a page
  answering HTTP 500 five times, and one answering HTTP 403, which is
  never retried), one from `testsite_js` (crawl 91, a page that never
  shows its price) and one from crawl 41, which a scenario test made on
  1 December (`test_a_task_that_keeps_stopping_workers_goes_to_the_dead_letter_list`
  in `tests/scenarios/test_claims.py`, run once against `lr-dev`'s
  database): a made-up address, `claims.scenario`, whose task stopped
  its worker three times;
- six come from Confidence Real Estate (crawls 83 and 86, on 2 and 3
  December): listing and list pages that were not rendered in a browser
  within 30 seconds after five attempts. Two of the listings failed in
  both crawls.

| | |
|---|---|
| ![Home](docs/screenshots/40-home.jpg) Home | ![Ask in Both](docs/screenshots/27-ask-compare.jpg) Ask, in Both |
| ![Search](docs/screenshots/31-search-cards.jpg) Search | ![Listing page](docs/screenshots/32-listing-page.jpg) A listing |
| ![Graph](docs/screenshots/41-graph-edge-sources.jpg) Graph, an edge and its sources | ![Dashboard](docs/screenshots/36-dashboard.jpg) Dashboard |
| ![Results](docs/screenshots/37-results.jpg) Results | ![Ask in Arabic](docs/screenshots/29-arabic-ask-compare.jpg) Ask in Arabic, in Both |

## Use the API

Every endpoint is described at http://localhost:8000/docs. Only
`GET /health` and `POST /auth/login` are public.

1. Sign in with `POST /auth/login`. A clean checkout has two accounts,
   `admin` and `viewer`; their development-only passwords are in
   [`.env.example`](.env.example). The answer holds a token that is
   valid for eight hours.
2. On the documentation page, press **Authorize** and paste the token.
   Other clients send it as `Authorization: Bearer <token>`.

| Endpoint | Role | What it does |
|----------|------|--------------|
| `POST /crawls` | admin | Starts a crawl of a site, `full` or `incremental`. 409 while that site has a crawl running |
| `GET /crawls`, `GET /crawls/{id}` | viewer | Progress, counts by task state, latest failed requests |
| `GET /documents` | viewer | Cleaned documents; filters by site, place, type, price, bedrooms, language; paginated |
| `GET /documents/{id}` | viewer | One document: content blocks, fields, and where each field comes from. `?version=N` opens an older version |
| `GET /documents/{id}/versions` | viewer | Version history with the fields that changed each time |
| `GET /pages/{id}/raw` | viewer | Raw HTML and fetch details, with phone numbers, e-mail addresses and contact links masked. The stored page stays as fetched; raw HTML is never exported |
| `GET /search?q=` | viewer | Full-text search with highlighted snippets, in English and Arabic |
| `GET /stats/rents` | viewer | Median monthly asking rent per place and property type |
| `GET /stats/overview` | viewer | What is stored, for the Home page: listings per site and in the ten largest districts, passages, graph nodes and edges, landmarks, projects, the last completed crawl. Counts only, no listing text |
| `GET /search/hybrid?q=` | viewer | Phase 2: keyword and vector search fused; calls no language model |
| `POST /ask`, `GET /ask/{id}` | viewer | Phase 2: adds a question as a queued job (`mode`: `rag` or `graph`) and reads its state and its answer with citations |
| `GET /graph/nodes?q=`, `GET /graph/nodes/{id}/neighbors` | viewer | Phase 2: finds nodes of the knowledge graph by name; walks from a node to depth 1 to 3, with the evidence of every edge |
| `GET /dlq`, `POST /dlq/{id}/retry` | admin | Jobs that failed for good, and another chance for one of them |
| `GET /sites`, `GET /places`, `GET /auth/me` | viewer | Lists for the filters; who the token belongs to |

The search is PostgreSQL full-text search over GIN indexes, not a
`LIKE` scan. It runs in two configurations at once: `english` finds
"apartment" for "apartments"; `simple`, over normalized text, finds an
Arabic word in any of its spellings, and references and numbers as
written. A query may hold words, `"a phrase"` and `-excluded` words.

A property that a site publishes in English and in Arabic is one search
result and counts once in the rents. The catalogues of the local test
site stay out of the lists, the search and the rents unless one is
asked for with `?site=`.

The local test site has catalogues for testing: `testsite_bench` (600
listings on 24 pages), `testsite_edit` (listings that can be changed,
removed and restored) and others in
[`config/sites.yaml`](config/sites.yaml).

## Services

| Service | Role |
|---------|------|
| `postgres` | All stored data |
| `redis` | Shared state of the workers (rate limits, seen URLs) |
| `rabbitmq` | Job queue, one queue per website |
| `migrate` | Applies the database migrations, loads the places and the graph's seed, then exits |
| `api` | REST API |
| `worker` | Fetches and processes pages of static sites; the service you scale |
| `worker-browser` | The same, for JavaScript sites: loads each page in a headless Chromium |
| `worker-pipeline` | Cuts each new document version into chunks (Phase 2) |
| `worker-embed` | Embeds the chunks, through the cache (Phase 2) |
| `worker-answer` | Answers questions and judges evaluation answers with the language model (Phase 2) |
| `worker-extract` | Reads chunks for the knowledge graph, one model call at a time (Phase 2) |
| `ollama`, `ollama-pull` | Local models, pulled once (left out with Ollama on the host) |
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

The scenario tests run real crawls of the test site against the running
system, with at least two workers, and check the database, Redis and
the test site's own log of the requests it received:

```sh
AUTOSCALE_ENABLED=false BACKOFF_BASE_SECONDS=0.3 BACKOFF_CAP_SECONDS=2 BREAKER_FAILURES=1000   EMBEDDING_PROVIDER=fake LLM_PROVIDER=fake INDEX_TEST_SITES=true   COMPOSE_FILE=docker-compose.yml:docker-compose.host-ollama.yml   docker compose up -d --build --scale worker=2
docker compose run --rm scenarios
```

The first three variables shorten the waits between retries so that
the scenarios finish in about seven minutes. The next three give the
pipeline the fake model (no download) and index the test sites; the
compose file list leaves Ollama out, as in CI. Without them the system uses
the values of the design.

Four scenarios need a real `docker kill` and are scripts:

```sh
scripts/scenario-kill-worker.sh            # a worker, while it waits for a slow page
scripts/scenario-kill-browser-worker.sh    # a browser worker, while Chromium loads a page
scripts/scenario-kill-autoscaler.sh        # the autoscaler, in the middle of a crawl
scripts/scenario-kill-embed-worker.sh      # an embed worker, in the middle of a batch
```

The autoscaler's own scenarios take minutes and run apart, on a stack
with short timings:

```sh
AUTOSCALE_TARGET_SECONDS=60 AUTOSCALE_UP_COOLDOWN_SECONDS=10 AUTOSCALE_DOWN_COOLDOWN_SECONDS=20 docker compose up -d --scale worker=1
docker compose run --rm scenarios pytest tests/scenarios/test_autoscaler.py -m slow -s
```

Each kills a worker in the middle of a page and shows that another
worker finished the task and that exactly one result is stored.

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

## Evidence

- [`docs/evidence/failures.md`](docs/evidence/failures.md): killed
  workers, a real crash of the whole engine, retries and dead letters,
  with their real output.
- [`docs/evidence/benchmark.md`](docs/evidence/benchmark.md): the same
  624 pages with one, two and four workers, with a chart
  (`scripts/benchmark.sh`, `scripts/benchmark_chart.py`).
- [`docs/evidence/price-rules.md`](docs/evidence/price-rules.md): which
  prices count as monthly rents, and an edge case.
- [`docs/evidence/rate-limit.md`](docs/evidence/rate-limit.md): the
  shared rate limit on a busy machine, when sent and when arrived
  (`scripts/measure_rate.py`).
- [`docs/export-sample/`](docs/export-sample/): the sample export of
  3 December 2026, JSON Lines: the 100 newest cleaned documents of
  each site (`documents-<site>.jsonl`), and every version of the 207
  documents that have more than one (`versions.jsonl`, 431 versions).
  Six of them were changed by the site itself: Confidence price cuts,
  for example the shop of 350 m² in Verdun (document 4441), version 1
  at 5,500 USD a month and version 2 at 5,000. `manifest.json` says
  what was checked: 43,484 texts, no contact detail, no raw HTML.
  `scripts/check_export.py` checks the written files again, and also
  searches for any run of 7 or more digits after a contact word.
  Written with
  `docker compose exec api python -m crawler.cli export --out /tmp/export`;
  the export checks every text for contact details and writes nothing
  if it finds one.
- [`docs/screenshots/`](docs/screenshots/): the views of the UI, in English
  and Arabic. 23 to 41 show the pages as they are now (the eight above
  among them); 01 to 22 show the pages before the redesign and are
  kept for the record.
- [`docs/evidence/evaluation.md`](docs/evidence/evaluation.md)
  (Phase 2): 30 questions, answered with the text search and with the
  graph, by question type.
- [`docs/evidence/graph-extraction.md`](docs/evidence/graph-extraction.md)
  (Phase 2): the extraction run of the knowledge graph, what was
  refused and why, and a hand reading of 60 edges. The ontology is in
  [`graph/ontology.md`](graph/ontology.md); how the graph is used is in
  [`docs/architecture/graph.md`](docs/architecture/graph.md).

## Report and video

- [`docs/report/report.md`](docs/report/report.md): the report,
  Phase 1 in Part 1 and Phase 2 in Part 2 (Markdown; exported to PDF
  for submission).
- [`docs/report/video-script.md`](docs/report/video-script.md): the
  script of the Phase 1 demonstration video, with every command.
- [`docs/report/video-script-phase2.md`](docs/report/video-script-phase2.md):
  the script of the Phase 2 video.
- **Phase 2 video** (9:36, captions on screen, no sound):
  [`Phase2-Demo-Video-Mariam-Srour.mp4`](https://github.com/Mariam-Srour2003/distributed-web-crawler/releases/download/v2.0.0/Phase2-Demo-Video-Mariam-Srour.mp4),
  attached to the `v2.0.0` release.
- **Report as a PDF** (Parts 1 and 2):
  [`Phase2-Report-Mariam-Srour.pdf`](https://github.com/Mariam-Srour2003/distributed-web-crawler/releases/download/v2.0.0/Phase2-Report-Mariam-Srour.pdf),
  attached to the `v2.0.0` release.
- [`docs/report/release-v2.0.0.md`](docs/report/release-v2.0.0.md):
  the release notes of `v2.0.0`.
- **Database dump** (Phase 2 deliverable): not in the repository; it is
  attached to the
  [`v2.0.0` release](https://github.com/Mariam-Srour2003/distributed-web-crawler/releases/tag/v2.0.0)
  as an asset (decision D-129). Made with `pg_dump -Fc`, without the raw HTML (which keeps contact details
  as fetched) and without the accounts (decision D-127). To make it
  again from the running `lr-dev` stack (PowerShell; the dump is
  written inside the container, so no shell re-encodes it):

  ```powershell
  docker exec lr-dev-postgres-1 pg_dump -U crawler -Fc --exclude-table-data=raw_bodies --exclude-table-data=users -f /tmp/lr-dev-submission.dump crawler
  docker cp lr-dev-postgres-1:/tmp/lr-dev-submission.dump backups/lr-dev-submission.dump
  docker exec lr-dev-postgres-1 rm /tmp/lr-dev-submission.dump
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
