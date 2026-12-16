# Distributed Web Crawler — Phase 1 and Phase 2 report

**Housing rentals in Lebanon, from three real-estate websites**

Mariam Srour · Repository: https://github.com/Mariam-Srour2003/distributed-web-crawler ·
December 2026

> Part 1 (sections 1 to 9) is the Phase 1 report of 3 December 2026;
> its numbers are those of the stored data after the incremental
> re-crawl of Confidence Real Estate on 3 December. Part 2 (sections 10
> to 17) adds Phase 2, Track 1 (GraphRAG) with both bonuses, as of
> 11 December 2026.
>
> **Phase 2 video** (9:36, captions on screen, no sound):
> https://github.com/Mariam-Srour2003/distributed-web-crawler/releases/download/v2.0.0/Phase2-Demo-Video-Mariam-Srour.mp4
> (script: `docs/report/video-script-phase2.md`)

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

Part 2 — Phase 2: RAG and GraphRAG

10. Architecture, and from a URL to a cited answer
11. Chunking and the two settings
12. Models, the vector store and the cost of indexing
13. The ontology and the merge check
14. Evaluation: RAG against GraphRAG
15. Three failures examined
16. The two bonuses
17. Phase 1 gaps fixed, and the limits that remain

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
response (`docs/ai-log/PROMPT_LOG.md`, entries 1 to 69; #67 and #68
were left out, with a note in the log), every
significant decision with its options and reason (`DECISIONS.md`, D-001
to D-074), and each phase has an issue and a pull request. A helper
(Claude, in a separate session) reviewed each pull request: it read
the code and ran the tests, the contact scan and CI. The same helper
merged it from Mariam's GitHub account, each time she said so; she
decided each step and read its reports. CI runs the linter, 398 unit tests, the UI checks,
the container builds and the scenario suite (69 scenarios; the
autoscaler's 2 slower scenarios and its kill script run apart) on every
push.

---

# Part 2 — Phase 2: RAG and GraphRAG

Phase 2 answers questions about the stored listings, in English or
Arabic, with citations to the source URLs. Track 1 (GraphRAG) was
chosen, with both bonuses (decision D-075). Every number below names
the run or the document it comes from; the result folders are in
`eval/results/` and the measurements in `docs/evidence/` and
`docs/architecture/`.

Two things hold for every evaluation number in this part:

- **The judge is the model that wrote the answers** (`qwen3:8b`, prompt
  `prompts/judge.v1.md`). It has no second opinion. Where answers were
  also checked by hand, both numbers are given.
- **How the hand checks were made.** Each answer was compared with its
  cited passages and with the expected answer, with a helper (Claude);
  Mariam read the marks and approved them, and the files are committed
  as she marked them. Two runs were checked this way, ten answers each.
  The second graph run and the two re-ranker runs were **not**
  hand-checked; their `hand-check.md` files are written and empty.

## 10. Architecture, and from a URL to a cited answer

![Containers in Phase 2](diagrams/architecture-phase2.png)

*Figure 6. Containers in Phase 2. The crawl side of figure 1 is
unchanged, and it calls no model.*

Phase 2 adds four worker pools. Each is its own compose service, reads
its own queue and is scaled by the same autoscaler:

- `worker-pipeline` cuts a new version into chunks;
- `worker-embed` makes the vectors, and the vector of a search text;
- `worker-answer` writes the answers and runs the judge;
- `worker-extract` reads graph facts, one chunk per job.

Every model call runs in one of these jobs, never in an API request
(D-091): `POST /ask` only stores an `answer` job and returns its id,
and the page reads the job until it is done. Model jobs live in
`pipeline_jobs`, with the same lifecycle as crawl tasks (D-080): the
same claim, lock token, retries with backoff, sweeper and dead-letter
list.

Models run in Ollama on the host (`qwen3:8b`, `bge-m3`; D-078, D-090).
On a machine without it, `docker compose up --build` runs Ollama in a
container on the CPU and pulls both models, so the system still starts
with one command and no key. The re-ranker is a separate, optional
service (profile `rerank`, section 16). All model calls go through one
interface (`crawler/models/`): a setting chooses the provider, and
every call is cached by content hash and counted in `model_calls`
(tokens, seconds, cost).

![From a URL to a cited answer](diagrams/url-to-answer.png)

*Figure 7. From a URL to a cited answer. Steps 1 to 12 run when a page
changes; steps 13 to 24 run when a question is asked.*

- **A new version brings its own work** (steps 1 to 3). The crawl
  worker stores the version and an `index` job in one transaction (an
  outbox), so the job exists if and only if the version does.
- **Only that page is redone** (steps 4 to 12). The index job cuts the
  new version into chunks, retires the old version's chunks so they are
  no longer retrieved, and adds embed and extract jobs; unchanged texts
  are cache hits. Its last step updates the graph (D-114): evidence of
  the old version is removed, and an edge that no page supports any
  more is deleted.
- **An answer** (steps 13 to 24) takes these steps in order:
  1. the question's vector;
  2. hybrid retrieval, or the graph walk;
  3. a refusal before the model when nothing is close enough;
  4. the model, with a versioned prompt file;
  5. checks on its output. Citations to sources the model was not
     given are removed. Figures must appear in the source cited next to
     them (D-096). An answer that says the sources do not hold the
     answer is stored as a refusal (`said_not_found`, P17).

### The web UI

The pages are a React application served by nginx; they read only the
API, and every text is in English and Arabic (right to left). Since
Phase 1 they were rebuilt around the question:

- **Home** asks the question and shows what is stored, in figures and
  hand-drawn charts.
- **Ask** answers in RAG, GraphRAG or **Both** (figure 8): the two
  answers side by side with a strip that compares them, a numbered
  citation that opens the passage beside the answer, and in graph mode
  the path the answer took, drawn.
- **Search** and the **listing page** show the stored data: cards,
  filters, the price as the site gives it, the versions as a timeline,
  and what the graph holds about a listing with the words it rests on.
- **Graph** draws a node's neighbourhood with Cytoscape.js; an edge
  opens its passages and source pages (figure 9).
- **Dashboard** shows the services, the crawls and the dead letters;
  **Results** shows section 14's evaluation from the committed runs
  (its figures are checked against them by a unit test).

![Ask in Both](../screenshots/27-ask-compare.jpg)

*Figure 8. One question in Both: RAG and GraphRAG side by side, with
the comparison strip above them.*

![An edge and its sources](../screenshots/41-graph-edge-sources.jpg)

*Figure 9. The neighbourhood of NDU, drawn; the selected `NEAR` edge
shows the passage it was read from and links to the listing.*

## 11. Chunking and the two settings

**Choice: structure-aware chunks** (`crawler/pipeline/chunker.py`,
`docs/architecture/pipeline.md` section 2). The chunker works on the
blocks Phase 1 stored for every version: headings, paragraphs, lists
and tables, in reading order.

- **Provenance.** Each chunk stores its document, its version, its
  site and its heading path. The path is computed from the heading
  levels, for example `Features > Inside`. The source URL is not
  stored in the chunk: it is joined through the document
  (`documents.url`) when a chunk is cited or shown.
- **Tables.** A table is never cut: it goes whole into one chunk. The
  largest has 8 rows.
- **Sections and paragraphs.** A new section starts a new chunk once
  the current one holds a third of the size. A long paragraph is cut
  at line ends, then at sentence ends (Latin and Arabic marks).
- **Boilerplate** is left out by per-site rules (contact lines,
  brokerage fees, breadcrumbs). So it neither fills chunks nor becomes
  graph facts.
- **Self-contained text.** Every chunk starts with the listing's title
  and heading path, so a chunk read alone says what it is about. Its
  SHA-256 is the cache key.

**Two settings**, which differ only in size:

- `large`: 1,200 characters of body, 5,217 chunks on `lr-dev`;
- `small`: 400 characters, 11,162 chunks.

Both were run on the 30 questions on 2026-12-08, with the same models
and prompts (`docs/evidence/evaluation.md`; runs
`eval/results/large-b5ec7f7997` and `small-b2cd4286a7`):

| Category | n | Recall@5, large | Recall@5, small | Judge's score, large | Judge's score, small |
|---|---|---|---|---|---|
| Single fact | 10 | 90% | 90% | 80% | 45% |
| Multi-source | 6 | 81% | 81% | 25% | 58% |
| Multi-hop | 8 | 68% | 68% | 31% | 12% |
| Listing | 2 | 100% | 100% | 75% | 50% |
| Unanswerable (refused) | 4 | – | – | 4 of 4 | 2 of 4 |
| **All** | 30 | 82% | 82% | **58%** | **40%** |

Seconds per question, mean: 22.4 (`large`) and 16.0 (`small`).

**Retrieval is the same; the answers are not.**

- Recall@5 is equal on every one of the 26 answerable questions,
  although the top five differ for 23 of the 30.
- On `small` the model more often joins a figure to the wrong listing,
  because a small chunk can hold a price without the listing's place
  or size (S05, S07, S10, H06).
- On `small` it also answered one unanswerable question with an
  invented fee (U02), and Arabic questions fell from 50% to 8%.

**`large` was kept** (D-104, Mariam's decision of 2026-12-08). `small`
did better on multi-source (58% against 25%). That is two answers'
difference, which section 14's measure of noise does not count as a
finding.

**Hybrid retrieval** (`docs/architecture/answers.md` section 2):

- the Phase 1 full-text search and exact vector search, 50 candidates
  a side;
- fused by reciprocal rank fusion (k = 60), one hit per property;
- a filter by site, and at most half of the 8 sources from one site
  while another has hits.

`GET /search/hybrid` shows each hit's rank and score on both sides.

**Re-indexing, measured** (`pipeline.md` section 6). Indexing all 3,389
documents took 834.9 s. Indexing them again, with nothing changed,
took 252.9 s and sent **0** texts to the model (16,377 of 16,377 cache
hits). A changed page is re-chunked alone, and its old chunks stop
being retrieved. The video shows it on the test site's editable
listing: rehearsed on 2026-12-11, the rent went from 1,100 to 1,250
dollars and so did the answer.

## 12. Models, the vector store and the cost of indexing

| Role | Used | One alternative | Why the alternative was not used |
|---|---|---|---|
| Language model: graph extraction, answers, judge | `qwen3:8b` through Ollama, 8,192 tokens of context (D-090, D-098) | Claude Haiku 5.5, hosted | Mariam chose local models (entry #74): no key, no cost, and the system works offline from a clean checkout. The price: weaker landmark links in the trial, so landmarks come from a hand-checked seed (D-087). Haiku's quality was never measured, because no paid call was made |
| Embeddings | `bge-m3` through Ollama, 1,024 dimensions, on the CPU on this laptop (D-077, D-097) | `multilingual-e5-large` | It has a 512-token limit, needs a second Python runtime, and has a lower published Arabic score (MIRACL nDCG@10 76.0 against 78.4). `bge-m3` was already on the laptop. On 200 chunks it found the right listings for English and Arabic queries (`phase2-spike.md` section 2) |
| Re-ranker (bonus) | `BAAI/bge-reranker-v2-m3`, revision `953dc6f`, Apache-2.0, in its own CPU container (D-124) | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` (0.47 GB; about five times faster, an estimate) | Mariam asked for the best ranking (entry #84). The smaller model was trained on machine-translated data. It stayed the fallback in case bge could not run here, and bge could |
| Vector store | pgvector in our own `postgres:16-alpine` image (D-079) | Qdrant, as another container | Chunks and vectors stay next to the versions they come from, in one transaction, and are filtered with the same SQL. The same libc keeps the Phase 1 collation, so the existing volume needed no reindex (`docs/evidence/pgvector-switch.md`) |

**The cost of indexing: 0 dollars.** Every model runs locally, and no
paid API was called in Phase 2. The cost is time on one laptop (RTX
3050 6 GB Laptop GPU, 11.7 GB of RAM, Windows 11, Docker Desktop):

| Work | Time | Source |
|---|---|---|
| Embedding every chunk of both settings, 3,389 documents | 834.9 s (13 min 55 s), of which 608.3 s in the model; 1,943,862 input tokens | `pipeline.md` section 6, 2026-12-08 |
| Graph extraction trial, 50 chunks | about 10 min | `graph-extraction.md` section 1, 2026-12-08 |
| Graph extraction, the long run: 1,178 chunks | 4 h 34 min (4.48 h inside the jobs, 13.7 s a chunk). None failed or was dead-lettered; 1 answer was invalid twice | `graph-extraction.md` section 8, 2026-12-09 |
| Graph extraction, the 41 chunks the new seed added | 17 min | `graph-extraction.md` section 18, 2026-12-11 |
| **Total** | **about 5 h 15 min** of the laptop | |

**Graph extraction reads only prefiltered chunks** (D-087). These are
the 1,093 of 5,217 chunks that name a seed entry or a word of place or
distance, plus 84 amenity chunks of listings that name a landmark.
Reading all 4,733 chunks of the P12 spike's count would have taken 28
to 47 hours of the GPU.

**The paid alternative** was not called. The P12 estimate
(`phase2-spike.md` section 5) comes from the tokens measured on 50
chunks, with Claude Haiku 5.5 at $0.10 / $0.50 per million input /
output tokens:

| Scope | Estimated cost |
|---|---|
| All 4,733 chunks | about **$1.36** |
| The same, with the Batch API | $0.68 |
| The same, with 30% more tokens | up to $1.77 |
| The 706 chunks the spike's prefilter kept | about $0.20 |
| The 1,219 chunks actually read (computed here from the measured $0.029 per 100 chunks) | about $0.35 |

The paid run would have taken minutes instead of hours.

## 13. The ontology and the merge check

The ontology is `graph/ontology.md` (D-106), written before the
extraction code.

**7 node types:** `Listing`, `Site`, `Place`, `PropertyType`,
`Landmark`, `Project`, `Amenity`.

**10 edge types**, the brief's maximum:

| Edge | From → to | Made by |
|---|---|---|
| `LISTED_BY` | Listing → Site | Phase 1 fields |
| `LOCATED_IN` | Listing → Place | Phase 1 fields |
| `OF_TYPE` | Listing → PropertyType | Phase 1 fields |
| `PART_OF` | Place → Place | hand-checked seed |
| `LANDMARK_IN` | Landmark → Place | hand-checked seed |
| `PROJECT_IN` | Project → Place | hand-checked seed |
| `NEAR` | Listing → Landmark | the model, validated |
| `IN_PROJECT` | Listing → Project | the model, validated (and one rule, D-120) |
| `HAS_AMENITY` | Listing → Amenity | the model, validated |
| `SAME_PROPERTY_AS` | Listing → Listing | a resolver rule |

**The `CO_LISTED` layer is counted apart** (D-126; ontology section 2,
"The optional link layer (not one of the ten)"). It joins two listings
shown next to each other on a list page (Listing → Listing, origin
`links`), built from the Phase 1 link table by `crawler graph links`.

- It is not one of the ten, and the model never proposes it.
- The graph view does not show it.
- Graph answers use it only when `GRAPH_LINK_EDGES` is on (off by
  default).

Section 16 measures it.

**What the model may do.** Only `NEAR`, `IN_PROJECT` and `HAS_AMENITY`
come from the model, as JSON (`prompts/extract.v1.md`). Every item is
validated:

- the edge type;
- a target from the seed or the vocabulary;
- the evidence, found word for word in the chunk;
- the name, found in the evidence;
- the right endpoint types.

Invalid answers and items are rejected with a reason and stored
(`kg_rejects`). Fields Phase 1 already extracted (site, place, type,
price, size, rooms) are not asked of the model. **Every edge** keeps
its provenance in `kg_evidence`: the document version, the chunk (for
a model edge), the field (for a field edge) and the supporting
passage; the source URL is joined through the document. **Nodes have
no evidence rows.** A node's provenance is its origin and the
evidence of its edges:

- a `Listing` node is one stored page: its key is the document number,
  so its URL and versions are those of the document;
- `Site` and `PropertyType` nodes come from Phase 1's fields;
- `Place`, `Landmark`, `Project` and `Amenity` nodes come from
  hand-checked seed files (the places table, the landmark seed, the
  amenity vocabulary); the model creates no node;
- what a node is linked to, and why, is in the evidence of its edges.

On `lr-dev` on 2026-12-11 (`graph-extraction.md` sections 13 and 18):

- 3,389 listing nodes;
- model edges: `NEAR` 148, `IN_PROJECT` 15, `HAS_AMENITY` 672;
- 1,720 items rejected.

One named rule: a listing typed "commercial" by its site is an office,
shop or warehouse only when its title says so (ontology section 2,
"The commercial rule of `OF_TYPE`").

**Same entity.** Three rules, with no model (D-111;
`docs/architecture/graph.md` section 2):

- `same_name`: two places, landmarks or projects with the same
  normalized name (English or Arabic) under the same parent;
- `same_listing`: a site's English and Arabic page of one listing;
- `same_property`: two sites, the same locality, type, area and
  monthly rent; this one adds a `SAME_PROPERTY_AS` edge and folds
  nothing.

Merges are stored with their rule and reason and can be undone, and
the original names stay as aliases.

**The merge check** (`graph/check-merges.md`): 20 merges chosen by a
rule fixed before reading, marked by Mariam on 2026-12-10. **18 right,
2 wrong.** Both wrong ones (108 and 109) were made by the loosest rule,
`same_property`.

What was done (D-118, `graph-extraction.md` section 16):

1. Mariam read all 16 `same_property` merges: 7 one property, 3 two
   properties (108, 109, 114), 6 undecided.
2. The three wrong ones were undone by hand and are never made again.
3. The rule got one more condition: no field both pages state
   (bedrooms, bathrooms, furnished, floor) may disagree.

What the new condition does, and what it costs:

- It would have caught 108 and 114, but not 109: two flats with the
  same fields that differ only in their texts.
- It also ends two merges Mariam read as one property (120, 121), where
  one site counts a bathroom less. Mariam chose to keep the rule strict
  (entry #82).
- It was written after reading all 16, so its result on them is not a
  fair measure.

Active now: 106 `same_listing`, 18 `same_name`, 10 `same_property`
merges. An answer never states such a pair as a fact: it says
"probably the same property".

**The walk** (D-113) starts from the landmark, project or place a
question names (`crawler/rag/graph_answer.py`), and stores the path
it took with the answer. How many hops it goes depends on the
question:

- **One hop** for a plain landmark or project question: the listings
  come from the `NEAR` or `IN_PROJECT` edges (Landmark ← `NEAR` ←
  Listing). A plain place question is also one edge, `LOCATED_IN`,
  with the places inside it found by walking `PART_OF` down
  (`WITH RECURSIVE`).
- **A second step on the listings** when the question names a property
  type: the listings reached are kept only if they are `OF_TYPE` that
  type. The NDU question of the video stores exactly this path:
  `NEAR` from "Notre Dame University - Louaize (NDU)" to 2 listings,
  then `OF_TYPE` apartment, 2 kept (job 33618, 2026-12-11). The
  listing's place and rent come from its fields, not from another
  edge.
- **Two hops through a place** when the question asks about the
  *area* or *district* (Landmark → `LANDMARK_IN` → Place ←
  `LOCATED_IN` ← Listing; Project → `PROJECT_IN` → Place ←
  `LOCATED_IN` ← Listing; Locality → `PART_OF` → District ←
  `LOCATED_IN` ← Listing), and as a **fallback** when no listing has a
  `NEAR` or `IN_PROJECT` edge to the thing named; the answer then says
  the listings are in the same place, not near it.
- After the listings are chosen, `SAME_PROPERTY_AS` may add one more
  hop to the same property on another site.

`GET /graph/nodes/{id}/neighbors?depth=` returns a node's
neighbourhood, one to three steps, with every edge's evidence. The
graph page draws it with Cytoscape.js (nodes coloured by type, the
start node marked, at most 80 nodes drawn), and clicking an edge shows
its type, passages and source URLs; the same edges are also shown as
a list. `POST /ask` in graph mode returns the path it took.

## 14. Evaluation: RAG against GraphRAG

**The questions** are in `eval/questions.json`:

- 30 questions: 10 single fact, 6 multi-source, 8 multi-hop, 2 listing,
  4 unanswerable; 7 in Arabic;
- each with its expected answer and source URLs: 60 sources with 168
  quoted passages, all found in the stored text by
  `crawler eval prepare`;
- checked with a helper, with the marks approved by Mariam
  (`eval/check-questions.md`: 27 right, 3 fixed; D-103).

The runner asks them through the API (`scripts/eval.sh run`). The
results of every run are in `eval/results/`, listed in
`eval/README.md`.

**Measures:**

- **Recall@5:** the share of expected listings in the top five (Hit@5
  is in each run's report);
- **the judge's score:** correct 1, partly 0.5, wrong 0; a refusal of
  an answerable question counts as wrong;
- **refusals** of the unanswerable questions;
- on the ten hand-checked answers of a checked run, **citation
  precision** and **the period**.

### The comparison

| Run | Folder | Date | Answer prompt |
|---|---|---|---|
| RAG | `eval/results/large-b5ec7f7997` | 2026-12-08 | `answer_rag.v2` |
| Graph 1 | `eval/results/graph-large-d937523658` | 2026-12-09 | `answer_graph.v1` |
| Graph 2, after the fixes of D-118 to D-122 | `eval/results/graph-large-3e8f4b8104` | 2026-12-10 | `answer_graph.v2` |

The code now uses `answer_graph.v3` (the rent note of D-123). It was
used only on the small measurements of section 15 and 16 (five rent
questions, the five link-layer questions). **No full run of the 30
questions was made with `v3`.**

| Category | n | RAG: Recall@5 | RAG: judge | Graph 1: Recall@5 | Graph 1: judge | Graph 2: Recall@5 | Graph 2: judge |
|---|---|---|---|---|---|---|---|
| Single fact | 10 | 90% | 80% | 100% | 95% | 100% | 95% |
| Multi-source | 6 | 81% | 25% | 100% | 42% | 100% | 33% |
| Multi-hop | 8 | 68% | 31% | 83% | 44% | 88% | 56% |
| Listing | 2 | 100% | 75% | 100% | 50% | 100% | 75% |
| Unanswerable, refused | 4 | – | 4 of 4 | – | 3 of 4 | – | 2 of 4 |
| **All** | 30 | 82% | **58%** | 95% | **65%** | 96% | **65%** |
| Answerable questions wrongly refused | 26 | | 4 | | 0 | | 0 |
| Seconds per answer, mean / median | | | 22.4 / 18.9 | | 40.3 / 25.7 | | 39.9 / 25.3 |

**The hand checks** cover the same ten questions in both runs, chosen
by a rule fixed before the runs (D-102):

| | RAG (`large-b5ec7f7997`) | Graph 1 (`graph-large-d937523658`) |
|---|---|---|
| Verdicts by hand | 5 correct, 4 partly, 1 wrong | 8 correct, 2 partly, 0 wrong |
| Hand score | 70% | 90% |
| The judge's score on the same ten | 60% | 70% |
| Citation precision | 18 of 21 (86%) | 16 of 18 (89%) |
| Period right | 8 of 8 | 8 of 9 |
| Judge agrees with the hand check | 6 of the 8 it graded | 5 of the 9 it graded |

The judge and the hand check differed on 2 answers in the RAG run and
4 in the graph run. Every time, the judge was the stricter one: it
marked down a detail left out or worded differently, never a wrong
listing or a wrong figure.

**The second graph run ran on an older graph** (D-125). A `migrate`
container built before the second seed check started again 24 seconds
before the run, and took the 19 new seed entries out of the graph. So
the run used 59 seed entries, `NEAR` 125 and `IN_PROJECT` 10, not
today's 78, 147 and 15. None of the 30 questions names one of the 19
new entries. It was not run again (Mariam's decision, entry #82).

### How much of a difference is noise

**The RAG side is fairly stable.** Two RAG runs of the same `large`
setting gave **58% and 60%**:

- `large-b5ec7f7997`, 2026-12-08;
- `large-2bf7804ddc`, 2026-12-11, three days later, with the Arabic
  place names of D-112 switched on.

The answers were written again, and 29 of the 30 verdicts are the
same. The one that moved (S09, partly to correct) is the question the
place names were made for.

**The graph side is less stable.** Between its two runs 7 verdicts
changed and the score stayed at 65%. One of the changes (H04) is the
judge grading an answer that says the same thing differently.

**So a difference of one or two verdicts is noise.** One verdict moved
by half is worth:

| Scope | Points |
|---|---|
| All 30 questions | 1.7 |
| Single fact | 5 |
| Multi-hop | 6 |
| Multi-source | 8 |
| Listing | 25 |

Differences of that size in the tables of this part are not findings.

### Multi-hop: why GraphRAG did not win on "correct"

By the judge's "correct", GraphRAG did not beat RAG on the eight
multi-hop questions: RAG 1 of 8; graph 0 of 8 in the first run and 1
of 8 in the second. By the judge's score it is ahead (31% against 44%
and 56%): no graph answer is refused, where RAG refused two, and none
is wrong in the second run. There are four reasons, each with its
figures:

1. **The graph found the right listings; the answers left out
   details.** Of the listings the multi-hop answers cite, the expected
   ones are 9 of 25 (36%) for RAG, against 17 of 21 (81%) and 16 of 17
   (94%) for the two graph runs. The graph removed RAG's wrong-place
   citations: a flat in Aamchit cited as "near AUB", and one in Kaslik
   whose text does not mention USEK. The judge then gave "partly" for a
   missing number of bedrooms, for the payment terms, or for "dorm"
   written as "apartment".
2. **By hand, the graph answers are correct.** Three multi-hop
   questions are in the hand check (H01, H02, H04). In the first graph
   run all three are correct by hand and "partly" by the judge. In the
   RAG run they were a wrong refusal and two answers with a listing in
   the wrong place. Three answers are too few to restate the table, so
   the judge's numbers stay in it.
3. **The model edges are incomplete, so the walk cannot reach
   everything.**
   - H08 names two of the five expected listings. The three others have
     no `NEAR hotel-dieu` edge: one sentence the model read as a list
     of travel times, and two pages that give the hospital only in
     their location field.
   - H05 cites three of the five expected apartments in DIYA's area.
   - The recall of the project edges for Samaya is 1 of 5 (section 15).
4. **Our multi-hop questions are short chains.** Most are one edge
   and the listings' own fields: landmark → nearby listings (`NEAR`),
   then their rents from the fields. Only the area and district
   questions go two edges: project or landmark → its place → other
   listings there. Plain RAG already finds most of these listings
   by their text when the landmark's name is in it. It loses them
   mostly on the refusal threshold (section 15) or on a wrong place.
   The brief's example, a chain several pages deep (a prerequisite of a
   prerequisite), has no equivalent in rental listings.

**Graph mode also made two things worse.**

- Answers take about twice as long (40.3 s against 22.4 s mean),
  because the sources are longer.
- It answered unanswerable questions that RAG refused: U02 in both
  graph runs, U03 in the second. U03 is now refused by the
  `said_not_found` rule of P17; this was checked in the re-ranker runs,
  which use the RAG mode.

## 15. Three failures examined

### The yearly rent against the monthly one (H06, M06, M04, M05)

H06 asks whether the 220 m² office in Clemenceau, listed on two sites,
has the same rent on both. Both pages give 18,000 dollars a year.

1. **RAG** was right (judge: correct): the text gives both figures with
   their periods.
2. **Graph run 1** said the rents differ (wrong). Its sources carried a
   "Fields" line with the monthly rent the crawler had computed for one
   page (1,500), and the model set it against the other page's yearly
   figure. M06 went wrong the same way.
3. **Graph run 2** marked the computed figure as computed (D-121). That
   mended H06 and M06 (both partly), but broke M04 and M05: the model
   wrote the computed monthly figure as the price, for example "8,000
   USD per month" for a listing that says US$96,000 a year.
4. **Five new questions** on other pairs, written before any change
   (`docs/evidence/evaluation.md`), gave 0 right, 1 partly, 4 wrong.
   With 3,000 and 3,000 a month in front of it, the model still said
   the Sanayeh rents differ.
5. **What was built** (D-123, Mariam's decision): the computed figure
   left the price line, and the job itself states the comparison in one
   note ("monthly rent, computed: 3,000 and 3,000, the same"). It was
   measured on five more new questions, written before the change
   (`eval/extra/rent-comparison.md`): before, 0 right, 0 partly, 5
   wrong; after, 0 right, 2 partly, 3 wrong.

**Cause:** an 8-billion-parameter model does not reliably compare two
figures with different periods, even when it is told the result.

**Limit kept:** in two of the five, the model wrote the opposite of
the job's note. A fix that does not rely on the model would be for the
job to write that sentence into the answer itself; that was not built.

### Samaya: the recall of the project edges

"Which chalets are for rent in Samaya in Kaslik?" is answered with one
chalet, although five listings name Samaya (`graph-extraction.md`
section 17). All five chunks passed the prefilter and were read by the
model:

| Listing | What happened |
|---|---|
| Confidence 13727 | `IN_PROJECT` by the project rule (D-120): the model called the project a landmark, after "in" |
| Confidence 13725 | the model left the fact out |
| Confidence 4714 | the wording: "Samaya Beach Resort, kaslik" says nothing of the chalet being in it |
| iSOLD 272 | the model's evidence was the single word "Location" |
| iSOLD 2060 | the model named the place (Kaslik), not the project |

**Recall: 1 of 5.** Three losses are the model's, one is the text's.

It is recorded as a limit and not tuned: a rule written to catch these
four would be written on this question. The answer says so when it
falls back to the place (D-121), and mode `rag` still finds the
listings by their text.

### The refusal threshold of 0.38

RAG refuses before calling the model when the best vector distance is
over 0.38 (`RAG_MAX_DISTANCE`). The threshold was set on 24 calibration
questions, not on the 30. In `large-b5ec7f7997` it refused four
answerable questions, although an expected listing was in the top five
each time:

| Question | Best distance | Graph run 1 | Graph run 2 |
|---|---|---|---|
| S08 (Arabic, duplex in Yarzeh) | 0.3813 | correct | correct |
| M06 (office in Mansourieh) | 0.3804 | wrong | partly |
| H08 (near Hôtel-Dieu) | 0.3859 | partly | partly |
| H01 (near NDU) | 0.4474 | partly | partly |

- Three of them miss the limit by at most 0.006.
- The keyword side had found the listing; the rule looks at the vector
  distance only.
- The same four are refused in both re-ranker runs: the threshold acts
  before the re-ranker.
- Graph mode does not use this threshold, which is why it answers all
  four.

**Kept as a named limit** (D-105, Mariam's decision): moving the
threshold to fit these questions would be tuning on the test questions.
The obvious next step is a rule that also counts the keyword side; it
was not built.

## 16. The two bonuses

### Re-ranking (A+)

**What it is** (D-124):

- the model `BAAI/bge-reranker-v2-m3`, revision `953dc6f`, Apache-2.0,
  2.29 GB, downloaded once into a volume;
- behind the model interface, with an on/off setting
  (`RERANKER_PROVIDER`, `none` by default);
- it scores the first 20 fused candidates against the question and
  re-orders them before the context is built;
- it runs on the CPU in its own container with a 4 GB memory limit (it
  peaked at about 1 GB), because the 6 GB GPU holds `qwen3:8b`.

**The two runs** were made on 2026-12-11 at commit `fba8844`, with the
same 30 questions, judge and graph, and the crawl workers stopped. Off:
`eval/results/large-2bf7804ddc`; on: `large-5cfd96b887`. They were not
hand-checked.

| Category | n | Recall@5 off → on | Judge's score off → on | Wrongly refused off / on |
|---|---|---|---|---|
| Single fact | 10 | 100% → 100% | 85% → 85% | 1 / 1 |
| Multi-source | 6 | 86% → 86% | 25% → 42% | 1 / 1 |
| Multi-hop | 8 | 62% → 70% | 31% → 38% | 2 / 2 |
| Listing | 2 | 100% → 100% | 75% → 50% | 0 / 0 |
| Unanswerable, refused | 4 | – | 4 of 4 → 4 of 4 | – |
| **All** | 30 | **85% → 88%** | **60% → 63%** | 4 of 26 both |

**Time:**

| | Off | On |
|---|---|---|
| Time of the job's steps per question, mean | 38.2 s | 61.4 s |
| Of which re-ranking, mean / max | – | 41.6 s / 110.8 s (CPU) |
| Of which the model's answer, mean | 33.4 s | 17.4 s |

The time of the job's steps is the sum of the timings each job stores
(embedding the question, retrieval, re-ranking, the model's answer).
The stored job time of the run without the re-ranker is 39.1 s; it
also counts the job's own work around the steps (0.9 s a question on
average). The step sum is used for both runs, so that the two are
measured the same way and the re-ranking share is part of the total.

**Reading.**

- Recall@5 rose by 3 points, 8 on multi-hop.
- The judge's score rose by 3 points, mostly on multi-source (+17, two
  verdicts).
- Four verdicts improved (H05, H07, M02, M03). Three questions got
  worse: H06 and L02 by their verdicts, M05 by its Recall@5.
- By section 14's measure, a change of one or two verdicts is noise;
  the gain in Recall@5 is the firmer result.
- Re-ranking takes 41.6 seconds a question on this laptop's CPU. The
  time of the job's steps rose by 23.2 s, because the model's answer
  was 16 s shorter in the run with the re-ranker; with one run each,
  the cause of that is not known. It stays **off by default**.

**Next steps, not built** (Mariam's decision: no tuning after seeing
the results):

- re-rank 10 candidates instead of 20, for about half the time;
- skip re-ranking when retrieval refuses anyway: the unanswerable
  questions spent 35 to 111 seconds re-ranking an answer that was then
  refused.

### Link-table edges (C+)

The Phase 1 link table holds list page → listing links. Two listings
next to each other on a list page become a `CO_LISTED` edge (D-126):
**2,976 edges** from 3,288 links on 304 list pages, outside the ten
edge types (section 13). The list pages are "all rentals, newest
first": only 179 of the 2,888 pairs whose two listings both have a
place share it. The plan expected little from them.

Measured on `lr-dev` on 2026-12-11 (`eval/extra/link-layer/`):

| | Layer off | Layer on |
|---|---|---|
| Recall@5, the 26 answerable questions (no model call) | 96% | 96% |
| The five questions it touches (H01, H02, H03, H04, H08): verdicts | H04 correct, four partly | the same |
| Listings cited that came by the layer | – | 0 |
| Seconds per question on those five, mean / median | 44.0 / 33.2 | 58.1 / 54.0 |

**It changes nothing but time.**

- The layer adds 4 to 14 listings to each of the five questions, and
  none of them is an expected listing.
- It stays off by default, and is reported as a negative result.
- A link that would help, PBM's English and Arabic pages of one
  listing, is already used, as the `same_listing` merge.

## 17. Phase 1 gaps fixed, and the limits that remain

### Phase 1 gaps fixed for Phase 2

The readiness audit (`docs/architecture/phase2-readiness.md` section 2)
found the text already stored as structured blocks, not as one flat
string. What was missing, and what was done:

| Gap | Fix |
|---|---|
| No heading path stored | The chunker computes it from the heading levels; each chunk stores it |
| A document hash too coarse for caching (one changed paragraph changes it) | Each chunk has its own content hash; embeddings and extractions are cached by model, prompt and text hash |
| A new version triggered nothing, and old chunks were not marked | An `index` job in the same transaction as the version (outbox); old chunks retired; removed pages indexed again, so they leave retrieval and the graph |
| Boilerplate on most iSOLD and Confidence pages ("Zalka Highway" would have been near 726 listings) | Per-site boilerplate rules in `config/sites.yaml`, applied by the chunker; stored versions unchanged |
| 14 test-site documents in the real database | Only sites marked for indexing are indexed; test sites only with `INDEX_TEST_SITES=true` |
| No pgvector, and a Debian image would have changed the collation | Our own `postgres:16-alpine` image with pgvector; the volume was kept, and Phase 1 search returned the same results (`docs/evidence/pgvector-switch.md`) |
| Two job systems (crawl tasks, and model work to come) | One job lifecycle over two tables (D-080): the same claim, retries, backoff, sweeper and dead letters for model jobs; `worker/job.py` split; a golden extraction test written before the refactor (P11) |

### Limits that remain

- **The evaluation is small.** 30 questions, one run per configuration,
  and the judge is the answering model. Two runs were hand-checked, ten
  answers each. Differences of one or two verdicts are noise
  (section 14).
- **The refusal threshold** (0.38, vector side only) refuses four
  answerable questions (section 15).
- **The graph's recall.**
  - Landmarks and projects exist only if the hand-checked seed has them
    (78 entries); 1,005 names the model gave were refused as not in the
    seed.
  - Amenities were read only in prefiltered chunks: about 2,979 other
    chunks that name one were never read (P16 count).
  - Project edges for Samaya: 1 of 5.
- **Rent periods.** The model can still write the opposite of the
  job's note when it compares a yearly and a monthly rent
  (section 15).
- **`same_property`** can still make a wrong merge of the kind of 109
  (two flats with the same fields), and it no longer joins two pairs
  Mariam read as one property.
- **Arabic.** Questions in Arabic reach English-only pages through a
  hand-written list of Arabic place names (277 localities, D-112); a
  name not in the list is not expanded.
- **Speed.** On this laptop an answer takes about 20 to 60 seconds, and
  re-ranking adds 41.6 seconds of CPU time. Extracting the graph from
  every chunk would take more than a day of the GPU.
- **The second graph run** used the graph without the second seed
  check (section 14), and was not hand-checked.
- **A changed page is shown on the test site.** The real sites cannot
  be changed on demand. Their changes go through the same code path
  (the Phase 1 re-crawls found six real price changes).
- **A changed page is briefly not found.** The index job retires the
  old version's chunks before the new ones have their vectors. In the
  video rehearsal on 2026-12-15 the gap was 13 seconds (06:09:59 to
  06:10:12), and a question asked inside it was refused; asked 30
  seconds after the crawl started, it was answered with the new rent.

### How Phase 2 was done

As in Phase 1, except that the merges had standing permission:

- one issue and one pull request per work phase (P11 to P18, and one
  more for these corrections and the release notes). A helper (Claude,
  in a separate session) reviewed each pull request: it read the code
  and ran the tests, the contact scan and CI. It then merged the pull
  request from Mariam's GitHub account, as she had asked, once its
  review passed. Mariam decided each step and read its reports;
- every prompt in `docs/ai-log/PROMPT_LOG.md` (entries 70 to 95);
- every decision with its options in `DECISIONS.md` (D-075 to D-133).

CI runs the linter, 683 unit tests, the UI checks, the container
builds and the scenario suite, with a fake model
provider and no key.
