# Distributed Web Crawler — Phase 1 report

**Housing rentals in Lebanon, from three real-estate websites**

Mariam Srour · Repository: https://github.com/Mariam-Srour2003/distributed-web-crawler ·
December 2026

> Draft of 3 December 2026. Numbers are those of the stored data after
> the incremental re-crawl of Confidence Real Estate on 3 December.

## Contents

1. Theme and the three sites
2. Architecture and the life of a URL
3. A worker crashing mid-job
4. Data model and versioning
5. Technology choices
6. Fault tolerance and the scaling benchmark
7. Compliance
8. Departures from the brief, and limits
9. How the work was done

---

## 1. Theme and the three sites

**Theme: housing rentals in Lebanon, by area.** Rents in Lebanon have
been quoted in US dollars since the currency crisis and change fast;
no public source says what a two-bedroom apartment asks in Achrafieh
against Jounieh. Three agencies' websites together cover the same kind
of thing, rental listings with a price, an area, rooms and a place, so
Phase 2 can answer questions that combine them ("median rent of a
furnished apartment in the Metn, by site").

| Slot in the brief | Site | What makes it fit | Stored on 3 December |
|---|---|---|---:|
| A — mostly static HTML | iSOLD Real Estate | Listings in plain HTML, with schema.org data | 780 listings |
| B — rendered by JavaScript | Confidence Real Estate | A React application: the HTML sent by the server is an empty frame; 165 list pages of rentals | 1,463 listings |
| C — pagination, 500+ pages | PBM Real Estate | 105 list pages, 1,043 English listings, 100 Arabic versions | 1,143 listings |

Thirteen themes and about forty sites were researched before this
choice (`docs/research/websites.md`); sites with bot protection,
terms that forbid crawling, or a robots.txt that disallows the listings
were dropped (decisions D-009 to D-016).

**What the system adds to the raw pages:** a monthly price in US
dollars where the site's price allows one, the place matched to a table
of Lebanon's 8 governorates, 26 districts and 290 localities, and for
every field whether the site stated it, it was calculated from a stated
value, or it was inferred. On the stored data, 3,239 of 3,386 listings
have a monthly price and 98.1% are matched to a place (iSOLD 100%,
Confidence 99.9%, PBM 94.3%).

## 2. Architecture and the life of a URL

### Containers

Every component is its own container, started by one command
(`docker compose up --build`). Workers are scaled with
`--scale worker=4`; the browser workers with `--scale worker-browser=2`.

![Containers](diagrams/architecture.png)

*Figure 1 — Containers. Mermaid source:
[`diagrams/architecture.mmd`](diagrams/architecture.mmd).*

- **Workers are stateless and share only the queue, the database and
  Redis.** Each worker container runs one Celery process with a
  concurrency of 1, so "four workers" means four containers each doing
  one job, not one container with four processes.
- **Two kinds of worker.** `worker` fetches the static sites over HTTP;
  `worker-browser` carries Chromium and takes only the JavaScript
  site's queue. Chromium adds about 1 GB to an image; the static
  workers do not need it (D-054).
- **The database is the truth; the queue only carries task numbers.**
  A task is a row in PostgreSQL with a state (pending, queued,
  in_progress, retry_wait, done, dead, skipped). Only the scheduler
  publishes; a worker must *claim* a task (queued → in_progress, with
  a fresh lock token) before it works on it, and its final transaction
  commits only if the token is still its own (D-022).
- **Politeness is shared.** One token bucket per website host lives in
  Redis, refilled at 85% of the site's limit; a 429 or 503 pauses the
  host for every worker; a circuit breaker stops a host that keeps
  failing (D-024).
- **An autoscaler** (D-074) adds and stops workers of each kind on the
  queue's backlog (section 6). It is the only container with the
  Docker socket, and it runs as root to reach it. That is a real
  trade-off: whoever controls that container controls the host's
  Docker, so it can start any container. It is accepted because the
  container runs only this project's code, exposes no port and takes
  no input from outside. The safer alternatives, a socket proxy that
  allows only the few calls it makes, or an orchestrator that scales
  services itself, would add a container or a platform.
  `AUTOSCALE_ENABLED=false` turns it off; `--scale` then sets the
  counts as before.
- **A local test site** (`testsite`) serves catalogues that are slow,
  fail, throttle, change between crawls, render with JavaScript, or
  never end, so that every failure can be shown without stressing a
  real website (D-031).

### The life of a URL

![The life of a URL, with retries](diagrams/url-life.png)

*Figure 2 — The life of a URL, with retries. Mermaid source:
[`diagrams/url-life.mmd`](diagrams/url-life.mmd).*

Three rules keep a crawl inside its site:

1. **URLs are normalized** (scheme and host in lower case, default
   ports, fragments and tracking parameters removed, only the query
   parameters a site needs kept) before they become tasks, and a URL is
   one task per crawl (a unique constraint).
2. **Links are followed only from list pages**, through selectors
   written per site, and **never from a listing page**: "similar
   properties" links cannot pull the crawl into sales or other areas.
   That fixes the depth by structure: a list page, then its listings.
3. **Each crawl has a page limit** (1,200 to 1,700 per site) and a
   **depth limit** (2 by default: list pages and their pagination have
   depth 0, listings depth 1; a deeper link becomes a task skipped as
   too deep, D-073), and only follows links to the site's own host. A shared "seen" set in Redis
   records URLs once their result is committed (D-023).

Pagination ends at the last page: when a page number past the end
shows nothing new, or, on Confidence, whose pagination has no links,
when the generated next page number shows page 1 again.

## 3. A worker crashing mid-job

![A worker killed mid-job](diagrams/crash-sequence.png)

*Figure 3 — A worker killed mid-job. Mermaid source:
[`diagrams/crash-sequence.mmd`](diagrams/crash-sequence.mmd).*

Two variants are covered by the same rules. If worker 1 had died
*after* its commit but before acknowledging, the redelivered message
finds the task `done` and is dropped. If worker 1 was only frozen and
wakes up after worker 2 took the task, its transaction finds token B
instead of A and rolls back.

**Measured** (`scripts/scenario-kill-worker.sh`, 2 December): the
worker was killed 3 seconds into a page that takes 12; the sweeper
recovered the task 17 seconds later; another worker finished it;
the website was asked for the page twice; exactly one result was
stored. The same holds for a browser worker killed while Chromium was
loading a page (`scripts/scenario-kill-browser-worker.sh`).

**A real crash.** On 2 December Docker Desktop itself crashed during
the full crawl of Confidence: every container, database included, was
gone for almost ten hours. After the restart the crawl went on by
itself. The 5 tasks that were open at the crash were delivered again
and finished; the crawl had 825 tasks for 825 distinct URLs and one
stored result for each (`docs/evidence/failures.md`).

## 4. Data model and versioning

![Main tables](diagrams/data-model.png)

*Figure 4 — Main tables. Mermaid source:
[`diagrams/data-model.mmd`](diagrams/data-model.mmd); full description in
`docs/architecture/data-model.md`.*

- **Raw data.** Every request is a `fetch`: URL, status, headers, time,
  duration, fetcher, error. Its body is stored once in `raw_bodies`,
  compressed and keyed by its SHA-256, so an unchanged page costs no
  space twice. 4,698 distinct bodies take 401 MB.
- **Documents.** A listing page that passes validation is a
  `document`; what it said at one time is a `document_version`: title,
  content **blocks** in reading order (heading, paragraph, list, table
  as rows and columns), plain text, fields, the source of each field,
  content hash, crawl time, version number, and whether the change came
  from the *site* (`content`) or from *our reading* of it
  (`extractor`).
- **Cleaning** removes scripts, styles, navigation, footers,
  advertisements and "similar properties", and every phone number,
  e-mail address and contact link, before anything is stored.
- **Schema.** Every document is validated with Pydantic (URL, site,
  title, at least one block, text, hash, crawl time, fields within
  bounds, a currency for every price, a source for every field). A
  document that fails is not stored; the page goes to
  `extraction_rejects` with the reason, for example
  `price in a currency other than USD or LBP (AED)`.
- **Extra content type: tables.** Real `<table>` elements and the
  label–value lists of the sites are stored as rows and columns.
  The three real sites use no table markup; a listing of the test site
  has a real table, and every real listing's details are stored as a
  table block (D-035).
- **Links.** Every link of every page: source page, target URL, text,
  internal or external, followed or not (5,273 on the real sites).
- **Versioning.** A re-crawl computes the content hash of the cleaned
  document (title, blocks, fields; not dates that change by
  themselves). Same hash: nothing is written. New hash: a new version;
  the old ones stay. Incremental crawls go further and fetch a listing
  again only when its card on the list page changed; HTTP `ETag` and
  `Last-Modified` are sent where a site supports them (only the test
  site does).
- **Removed pages** are marked, never deleted: a listing missing from
  three complete full crawls in a row is `removed`, and comes back if
  it reappears (D-028).
- **Re-extraction.** Because raw bodies are kept, a better rule can be
  applied to every stored page without one request
  (`crawler.cli extract rerun`); this was used for every rule change
  after the first crawls, and each change is a version marked
  `extractor`.

**Versions on real data.** Between the full crawls of 1–2 December
and the incremental re-crawls, iSOLD gave 3 new listings and PBM none.
The incremental re-crawl of Confidence on 3 December (crawl 86) read
all 165 list pages and fetched only new listings and listings whose
card had changed: 1,480 listings seen, 744 skipped because their card
was unchanged, 709 new ones stored, and **6 listings with a new version
because the site changed them** — all six price cuts:

| Listing (Confidence) | Version 1 | Version 2 |
|---|---:|---:|
| Apartment, 220 m², Batrakieh, Beirut | 1,300 | 1,200 |
| Commercial, 80 m², Achrafieh, Beirut | 900 | 800 |
| Shop, 350 m², Verdun, Beirut | 5,500 | 5,000 |
| Commercial, 120 m², Achrafieh, Beirut | 1,100 | 900 |
| Apartment, 190 m², Sahel Alma, Keserwan | 850 | 800 |
| Shop, 80 m², Jbeil | 900 | 850 |

*Monthly asking rent in USD, before and after; each listing keeps both
versions.* The other versions on real data are changes of our reading
(`extractor`). Changes made by a site on demand are also shown on the
test site, whose listings are edited between two crawls, as the brief
allows (video, part 5).

**Sample export** (`docs/export-sample/`, written on 3 December after
the re-crawl). JSON Lines, one cleaned document per line with the
fields the brief names (ID, URL, site, title, content blocks, content
hash, crawl time, version) and the listing's fields with their sources
and place:

| File | What it holds |
|---|---|
| `documents-isold.jsonl`, `documents-confidence.jsonl`, `documents-pbm.jsonl` | the current version of the 100 newest listings of each site |
| `versions.jsonl` | every version of the 207 documents that have more than one: 431 versions, among them both versions of the six price cuts above (the Verdun shop is document 4441) |
| `manifest.json` | counts, and the checks made: 43,484 texts checked, no contact detail, no raw HTML |

The export checks every text with the contact rules before it writes
anything, and writes nothing if one is found. A second check
(`scripts/check_export.py`) reads the written files again with the
rules and with a wider net: any run of 7 or more digits after a contact
word. It found nothing.

That wider net exists because the rules had missed numbers. A review of
the first export of 3 December found a phone number written as one run
of digits and ending a sentence ("contact us at" and 8 digits, then a
full stop). Searching every stored version for digits after a contact
word then found 27 numbers in 24 Confidence versions in other shapes:
glued to the word, in groups after the country code without "+", or
around a slash. The rules were widened, every stored version was
cleaned, and the export was written again (D-071).

## 5. Technology choices

| Part | Chosen | Rejected alternative, and why |
|---|---|---|
| Language | **Python** | *TypeScript on Node*: as good for the browser and the queue, but parsing and validation are split over more libraries, and the crawler and the API would not share models as directly (D-017). |
| Job queue | **Celery with RabbitMQ** | *Celery with Redis as broker*: RabbitMQ gives an unacknowledged job back as soon as a dead worker's connection drops; Redis only after a visibility timeout. With late acknowledgement, a prefetch of 1 and one process per container, a crash touches one job only (D-018). |
| Storage | **PostgreSQL** (data, raw HTML, full-text search) | *MongoDB with a separate search engine*: unique constraints and transactions are what make job writes idempotent, and PostgreSQL has a real full-text index with snippets; a second database and a search engine would add containers and failure modes for a few thousand pages (D-019). |
| Shared state | **Redis** | *Memory inside each worker*: a rate limit kept per worker is multiplied by the number of workers; the brief's example of 8 workers at 1 request per second needs one shared bucket. |
| Headless browser | **Playwright with Chromium** | *Selenium*: Playwright waits on selectors natively and observes the page's own requests, which the render proof and the 429 detection need (D-021). |
| HTML parsing | **BeautifulSoup with lxml** | *Regular expressions*: not a parser; the brief rules them out. |
| API | **FastAPI** | *Flask*: FastAPI writes the OpenAPI document itself and validates requests with the same Pydantic models as the pipeline (D-020). |
| UI | **React with Vite**, served by nginx | *Pages rendered by the API*: a separate container keeps one component per container, and the two languages with right-to-left layout are easier in one client (D-020). |
| Search | **PostgreSQL full-text search, two configurations** | *`LIKE '%term%'`*: no index, no stemming, no snippets. `english` stems English words; `simple` over normalized text finds Arabic in any spelling (D-030, D-060). |

## 6. Fault tolerance and the scaling benchmark

### Failure scenarios

Each scenario of the brief runs against the local test site, and the
proof is the test site's own log of the requests it received, plus the
database. The suite (69 scenarios) runs in CI on every push.

| Scenario | What the system did | Evidence |
|---|---|---|
| A worker killed mid-task (`docker kill`) | Another worker took the job after the heartbeat expired; one result stored, nothing lost | `scenario-kill-worker.sh`, `scenario-kill-browser-worker.sh` |
| The whole engine down for 10 hours | Every open task finished after the restart; no duplicate | the crash of 2 December |
| Network timeout | Retried with exponential backoff and jitter: a page that times out twice is stored at the third attempt; a page that always fails goes to the dead-letter list after 5 attempts | `test_politeness_and_failures.py` |
| Throttling (429 with `Retry-After`) | The host is paused for every worker for the time asked; no request reaches it before | same file, timed in the site's log |
| A URL that always fails | After 5 attempts it is in the dead-letter list with its URL, last error and attempts; an admin retries it from the UI or the API | same file, `test_api.py` |
| A 403 | Never retried; dead letter at once | same file |
| A browser page whose frame appears before its data | Not stored until its data is there; retried; never stored empty | `test_javascript.py` |

**Idempotent writes.** Every write a job makes is keyed: a fetch by
(task, fetch number), a version by (document, fetch, extractor
version), a link by (source page, target), a page by (site, URL). A
job that runs twice writes the same rows once.

### Scaling benchmark

The same 624 pages of the test site's large catalogue, each answered
after 0.5 s as a real site takes time to answer, crawled three times
each with 1, 2 and 4 workers; the site's rate limit lifted for these
crawls only.

![Pages per minute with 1, 2 and 4 workers](../evidence/benchmark.svg)

*Figure 5 — Pages per minute.*

| Workers | Time for 624 pages (3 runs) | Pages per minute (median) | Speed-up |
|---:|---|---:|---:|
| 1 | 351, 349, 349 s | 107 | 1.00× |
| 2 | 180, 175, 177 s | 212 | 1.98× |
| 4 | 91, 90, 90 s | 416 | 3.88× |

**Where the speed-up stops growing, and why.** Workers spend most of
their time waiting for the website, so they scale almost linearly; the
per-worker loss grows from 1% with two workers to 3% with four, as they
share one PostgreSQL, one Redis and one laptop's processors. Three
limits stop it:

1. **The website's rate limit.** On a real site it sets the pace, not
   the workers: one page every 3 or 4 seconds, which one worker already
   reaches. More workers crawl several sites at once and survive the
   loss of one; they do not make a polite crawl of one site faster.
2. **The shared services.** Each page is a claim, a token from Redis
   and one transaction; with many more workers, PostgreSQL and the
   processors become the limit.
3. **The scheduler** publishes once a second, up to 500 jobs at a time:
   far above 7 pages per second, so not the limit here.

**The rate limit under load.** In ten runs with four workers the rate
never exceeded the limit. On a machine kept busy on purpose, the
smallest gap between two requests *on arrival* was sometimes shorter
than the limit, while the gaps *when sent* were always right: a request
held up for up to 94 ms on its way arrives close to the next. On the
real sites, whose gaps are 3 to 4 seconds, this does not matter
(`docs/evidence/rate-limit.md`).

### Autoscaling on queue length (bonus)

The autoscaler (D-074) checks every 10 seconds, for `worker` and for
`worker-browser` separately:

1. **Backlog:** ready and unacknowledged messages of the kind's site
   queues (RabbitMQ's management API).
2. **Measured rate:** tasks one worker finished per second over the
   last 3 minutes.
3. **Desired workers:** backlog ÷ (rate per worker × target drain
   time, 5 minutes by default).
4. **Rate-limit cap:** for each site with a backlog,
   limit × margin × measured seconds per page workers can be busy at
   once; more would only wait for tokens. This is the same limit as in
   the benchmark above: on iSOLD (one page every 3 s, 8 s a page) it is
   0.33 × 0.85 × 8 ≈ 2.2, so 3 workers. When the cap is what stops it,
   the decision says so.
5. **Bounds and stability:** between each kind's minimum and maximum
   (1–4 and 1–2 by default); up at once to the desired count after a
   30 s cool-down; down one worker at a time, after 3 agreeing checks
   and a 2-minute cool-down, and only a worker with no task in
   progress, stopped gracefully so that Celery finishes what it runs.

Only one copy acts: it holds a lease in Redis and renews it on every
check. It keeps nothing in memory that Docker cannot tell again, so a
restarted autoscaler simply reads the running containers and goes on.
A worker container that exited without the autoscaler stopping it is
removed and replaced. Every decision and its reason are in `/health`.

**Measured** on the test site (`tests/scenarios/test_autoscaler.py`,
`scripts/scenario-kill-autoscaler.sh`, 4 December, timings shortened
for the test: 60 s drain target, 10 s and 20 s cool-downs):

| Scenario | Result |
|---|---|
| The 624-page crawl from 1 worker | 4 workers 39 s after the start; crawl done at 128 s; back to 1 worker at 209 s |
| A crawl limited to 2 pages per second | held at 1 worker: "the rate limits make only 1 useful" |
| The autoscaler killed mid-crawl | the 3 workers kept running; restarted, it took the lease again and went on to 4; 624 of 624 tasks done, every page requested once |

## 7. Compliance

| Site | robots.txt (for every agent) | Terms of use | Limit used | Notes |
|---|---|---|---|---|
| iSOLD | allows `/`, disallows `/Backend/` | none published | 1 page every 3 s | — |
| Confidence | allows `/all-properties` and `/property/`; account pages disallowed | none published; the privacy page says nothing on automated access | 1 page load every 4 s | data host `api.mearealestate.com`: no robots.txt (404); only the loaded pages call it, the crawler never does |
| PBM | disallows `/app_dev.php` | a legal notice that says nothing on automated access | 1 page every 3 s | Arabic pages: a sample of 100 |

- **robots.txt** is read before the first request to a host, cached
  for a day, and checked for every URL; a robots.txt that cannot be
  fetched means "wait", not "allowed". On the JavaScript site the
  browser also refuses any request robots.txt disallows.
- **Terms.** None of the three sites publishes terms of use. The rule
  used (D-016): with no terms, nothing forbids automated access; the
  crawl stays slow, identified and within robots.txt.
- **Identity.** Every request carries
  `lebanon-rentals-crawler/0.1 (+https://github.com/Mariam-Srour2003/distributed-web-crawler)`.
  A personal e-mail address can be set in `.env`, never committed.
- **No login, paywall or CAPTCHA** was met; no bot protection was
  bypassed. The browser loads pages only; it requests no images, fonts
  or media, and no host outside the site's configuration.
- **Personal data.** Phone numbers, e-mail addresses and contact links
  (`tel:`, `mailto:`, WhatsApp, Telegram) are removed from every stored
  text; the export checks every text again and writes nothing if one
  is found. The raw HTML keeps them, as fetched; what the API and the
  UI return of it is masked, and it is never exported (D-064, D-072).
- **Requests made.** 4,120 page requests are recorded with the real
  data: 2,059 for the full crawls of iSOLD and PBM, 886 page loads for
  the full crawl of Confidence and 914 for its incremental re-crawl,
  the pilots of iSOLD and PBM (60 each) and the incremental re-crawls
  of iSOLD and PBM (141). Besides them: the pilot of Confidence (60
  page loads), the research requests of the first phase (at most 20
  per site, 2 seconds apart), 9 page loads to write and check the
  Confidence rules, and 2 single loads of its list page 87. Every one
  at the limits above.

## 8. Departures from the brief, and limits

**Departures, with their reason:**

- `GET /pages/{id}/raw` is a viewer endpoint as the brief asks, but
  what it returns has phone numbers, e-mail addresses and contact links
  masked; the stored page stays as fetched (D-064, D-072).
- **Conditional requests** (`ETag`, `Last-Modified`) are implemented,
  but none of the three real sites sends these headers for listings;
  incremental crawls rely on the card hash and the content hash.

**Possible next steps** (left out of the autoscaler to keep it inside
one day, D-074):

- a drain protocol for scale-down (stop consuming, wait, then remove),
  instead of stopping a worker that has no task in progress at that
  moment and relying on Celery's graceful stop;
- a dashboard card with the current and desired counts and the last
  decisions (they are in `/health` today);
- the 624-page benchmark with autoscaling against 1, 2 and 4 fixed
  workers, with worker-minutes used.

**Limits a reader should know:**

- **Asking rents, not agreed rents**, from three agencies; the same
  apartment can appear on two sites.
- **Price periods.** 379 Confidence listings state no period; their
  price is taken as monthly and marked *inferred*. Prices that cannot
  be one month's rent are kept as stated and held out of comparisons
  (`docs/evidence/price-rules.md`), with one edge case at 98 USD per
  m².
- **Places.** 65 PBM listings (5.7%) match no place: names seen once,
  and one ambiguous village.
- **Confidence is slow and sometimes does not render.** Its full crawl
  of 2 December stopped at list page 87, which did not render in five
  attempts in the evening; on 3 December the same page rendered in 13
  seconds with 9 listings, and the incremental re-crawl went on to the
  end of the list (165 pages). Three listings never show their price
  and stay in the dead-letter list; 18 listings are rejected: 17 priced
  in AED, one with a price and no currency.
- **Docker Desktop on Windows crashed three times** during the work
  (2 December in the morning and in the evening, 3 December in the
  evening), each time on a stale socket file of its own; the data
  survived every time, and the first crash interrupted a running crawl
  that then finished by itself (section 3).
- **Contact rules can miss a new shape.** A phone number written in a
  shape the rules did not know reached the first export of 3 December;
  the rules were widened and a second, wider check now reads every
  export (D-071). A shape neither of them knows could still pass.

## 9. How the work was done

The system was built in nine phases with an AI pair programmer (Claude
Code). Every prompt is recorded word for word with what was done in
response (`docs/ai-log/PROMPT_LOG.md`, entries 1 to 46), every
significant decision with its options and reason (`DECISIONS.md`, D-001
to D-074), and each phase has an issue and a pull request reviewed and
merged by the author. CI runs the linter, 398 unit tests, the UI checks,
the container builds and the scenario suite (69 scenarios; the
autoscaler's 2 slower scenarios and its kill script run apart) on every
push.
