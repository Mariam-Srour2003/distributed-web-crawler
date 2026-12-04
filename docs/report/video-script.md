# Video script — Phase 1 demonstration

At most 10 minutes, narrated. The brief asks the video to show: the
system starting with one command, crawls of all three sites, scaling
workers up, each failure scenario of Task 3.2, an incremental re-crawl
with a page's version history, and the UI.

**Before recording**

- Docker Desktop running; the images built once already
  (`docker compose build`, 20 to 30 minutes the first time), so the
  start on camera takes under a minute.
- Shorter waits between retries, so the failure demos fit:
  in PowerShell, `$env:BACKOFF_BASE_SECONDS="0.3"; $env:BACKOFF_CAP_SECONDS="2"`.
  In Git Bash: `export BACKOFF_BASE_SECONDS=0.3 BACKOFF_CAP_SECONDS=2`.
- Two windows: a terminal (Git Bash, in the repository folder) and a
  browser. Font large enough to read.
- The real crawls run slowly on purpose (one page every 3 to 4
  seconds). The video shows them starting and progressing, then cuts
  to the data already stored by the full crawls of 1 and 2 December.

Times are targets; the total is 9 min 30 s.

---

## 1. One command (0:00 – 0:50)

**Show:** the terminal, the repository.

```sh
docker compose up -d
docker compose ps
```

**Say:** "This is a distributed crawler for rental listings in Lebanon,
from three real-estate websites. One command starts every component in
its own container: PostgreSQL, Redis, RabbitMQ, the API, the
scheduler, the workers, the browser worker, the web UI and a local test
website. No .env file is needed; the defaults are for a local demo."

**Show:** http://localhost:8000/health in the browser.

**Say:** "The health check is public: database, Redis and the queue are
up, and it counts the active workers."

## 2. Scaling the workers (0:50 – 1:40)

```sh
docker compose up -d --scale worker=4 --scale worker-browser=2
docker compose ps
```

**Show:** `/health` again: `"active_workers": 6`.

**Say:** "Each worker is a separate, stateless container with one
process. Four workers are four containers. They share only the queue,
the database and Redis. The browser workers carry Chromium and take
only the JavaScript site."

**Show** for 10 seconds: `docs/evidence/benchmark.svg`.

**Say:** "On the same 624 pages of the test site, one worker does 107
pages a minute, two do 212, four do 416. On the real sites the pace is
set by each site's rate limit, shared by all workers."

## 3. Crawls of the three sites (1:40 – 3:00)

**Show:** the UI at http://localhost:8080, sign in as `admin`.

**Do:** on the dashboard, start a crawl of each site with a page limit
of 20: iSOLD, PBM, Confidence.

**Say:** "iSOLD is static HTML, PBM has more than 500 pages of
pagination, and Confidence is a JavaScript application, loaded in a
headless browser. Every request reads robots.txt first, carries a
User-Agent that names this repository, and waits for a token from one
shared bucket per website: one page every 3 seconds, or 4 on
Confidence."

**Show:** the dashboard refreshing: progress bars, jobs waiting,
workers. Open the details of one crawl.

**Say:** "The dashboard refreshes every five seconds. A crawl can be
full or incremental; a second crawl of a site that is already being
crawled is refused."

**Cut to:** the Search page, no words, site filter on each site in turn.

**Say:** "From the crawls of 1 to 3 December: 780 listings from
iSOLD, 1,463 from Confidence, 1,143 from PBM."

## 4. Failure scenarios (3:00 – 6:30)

All on the local test website, so no real site is stressed.

### 4a. A worker killed mid-task (3:00 – 4:15)

```sh
scripts/scenario-kill-worker.sh
```

**Say while it runs:** "The test site has a page that takes 12
seconds. The script waits until a worker is fetching it, then kills
that worker's container with docker kill."

**Show** the result lines: the task finished by another worker; the
sweeper's line; one result stored; the site asked twice.

**Say:** "The task lives in the database, not in the queue. When the
dead worker's heartbeat expired, the scheduler gave the task back, and
another worker finished it. Exactly one result is stored: nothing lost,
nothing duplicated."

### 4b. Network timeout, throttling, and a URL that always fails (4:15 – 5:45)

```sh
docker compose exec api python -m crawler.cli crawl start testsite_fail
docker compose exec api python -m crawler.cli crawl wait <id>
```

**Show:** in the UI, the crawl's details (failed requests), then the
dead-letter list on the dashboard.

**Say:** "This test catalogue times out twice before it answers, sends
a 429 with Retry-After, a 503 once, a 500 forever, and a 403. The
timeouts are retried with exponential backoff and jitter, and the page
is stored at the third attempt. The 429 pauses the host for every
worker for as long as it asks. The page that always fails reaches the
dead-letter list after five attempts, with its URL, its last error and
its attempt count. The 403 is never retried."

**Do:** press **Retry** on the dead letter `/fail/always`.

**Say:** "An admin can send it back to the queue. A viewer sees the
number of dead letters but not this list."

### 4c. The rate limit shared by all workers (5:45 – 6:30)

```sh
docker compose run --rm scenarios pytest tests/scenarios/test_politeness_and_failures.py -k rate_limit_is_shared -s
```

**Show:** the printed line: four workers, 63 requests, observed rate
below the limit of 4 per second.

**Say:** "With four workers the website still gets at most four
requests a second, measured in the website's own log: the limit is one
token bucket in Redis, not a delay inside each worker."

## 5. Incremental re-crawl and a version history (6:30 – 8:00)

On the test site's editable catalogue, as the brief allows.

```sh
docker compose exec api python -m crawler.cli crawl start testsite_edit
docker compose exec api python -c "import httpx; print(httpx.post('http://testsite:8000/__edit', params={'item': 1, 'rent': 975, 'bedrooms': 3}).json())"
docker compose exec api python -m crawler.cli crawl start testsite_edit --mode incremental
```

**Say:** "A first crawl stores four listings. Then the website changes
one of them: rent from 900 to 975, two bedrooms to three. The
incremental crawl reads the list pages, sees that only this listing's
card changed, and fetches only that listing."

**Show:** Search with site "Test site, listings that change", open
"Apartment 1", scroll to the version history.

**Say:** "A new version was stored only for the listing that changed;
the old version is kept and can be opened; the fields that changed are
listed. The other listings still have one version."

**Show briefly:** a real listing changed by its site: search
"350 SQM Prime Shop Verdun", open the Confidence listing, scroll to the
version history.

**Say:** "The same on a real site: the incremental re-crawl of
Confidence on 3 December found six listings whose price had dropped.
This shop in Verdun went from 5,500 to 5,000 dollars a month; both
versions are kept."

## 6. The UI (8:00 – 9:30)

**Do:** Search "furnished apartment", then "شقة مفروشة".

**Say:** "Search uses PostgreSQL full-text indexes, in English with
stemming and in Arabic in any spelling, with the found words marked. A
property published in two languages is one result."

**Do:** scroll to "Monthly asking rent by place"; click a row.

**Say:** "Asking rents by place: the median and the middle half, per
property type, in US dollars; a property counts once."

**Do:** open a document.

**Say:** "The document page shows the cleaned content block by block,
with tables kept as rows and columns, the source URL, every field and
where it comes from — stated on the site, calculated, or inferred —
and the version history. Phone numbers and e-mail addresses were
removed before anything was stored."

**Do:** "Show the raw HTML".

**Say:** "The raw page is there too, as the site served it, with
contact details masked."

**Do:** switch to العربية.

**Say:** "Every text is in English and Arabic; Arabic switches the
layout to right to left."

**Do:** sign out, sign in as `viewer`.

**Say:** "A viewer reads everything but cannot start crawls or retry
failed jobs. The API behind all this is documented at /docs."

## 6b. Autoscaling (bonus, add 0:45 if time allows; cut part 4c to make room)

```sh
docker compose up -d --scale worker=1
docker compose exec api python -m crawler.cli crawl start testsite_bench --rate 1000
```

**Show:** `/health` refreshed every few seconds: `autoscaler.worker`
going from current 1 to 4, with its reason; then `docker compose ps`.

**Say:** "The autoscaler measures the backlog and how fast one worker
works, and adds workers to drain it in time, but never more than the
sites' rate limits make useful. When the queue is empty it removes them
one at a time, only workers that have nothing in progress."

## 7. Close (9:30 – 9:45)

**Say:** "Every prompt, decision and test result of this project is in
the repository, under docs/ai-log."
