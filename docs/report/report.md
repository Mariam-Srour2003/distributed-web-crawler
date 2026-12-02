# Distributed Web Crawler — Phase 1 report

**Housing rentals in Lebanon, from three real-estate websites**

Mariam Srour · Repository: https://github.com/Mariam-Srour2003/distributed-web-crawler ·
December 2026

> Draft of 3 December 2026. The numbers of the incremental re-crawl of
> Confidence Real Estate are marked **[RE-CRAWL]** and are filled in
> after that crawl.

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

| Slot in the brief | Site | What makes it fit | Stored on 2 December |
|---|---|---|---:|
| A — mostly static HTML | iSOLD Real Estate | Listings in plain HTML, with schema.org data | 780 listings |
| B — rendered by JavaScript | Confidence Real Estate | A React application: the HTML sent by the server is an empty frame | 754 listings |
| C — pagination, 500+ pages | PBM Real Estate | 105 list pages, 1,043 English listings, 100 Arabic versions | 1,143 listings |

Thirteen themes and about forty sites were researched before this
choice (`docs/research/websites.md`); sites with bot protection,
terms that forbid crawling, or a robots.txt that disallows the listings
were dropped (decisions D-009 to D-016).

**What the system adds to the raw pages:** a monthly price in US
dollars where the site's price allows one, the place matched to a table
of Lebanon's 8 governorates, 26 districts and 266 localities, and for
every field whether the site stated it, it was calculated from a stated
value, or it was inferred. On the stored data, 2,568 of 2,677 listings
have a monthly price and 97.6% are matched to a place (iSOLD and
Confidence 100%, PBM 94.3%).

## 2. Architecture and the life of a URL

### Containers

Every component is its own container, started by one command
(`docker compose up --build`). Workers are scaled with
`--scale worker=4`; the browser workers with `--scale worker-browser=2`.

```mermaid
flowchart LR
    user["Browser"] --> ui["ui<br/>nginx + React"]
    ui -- "/api" --> api["api<br/>FastAPI"]
    api --> pg[("postgres<br/>tasks, pages, raw HTML,<br/>documents, versions, links")]
    api --> redis[("redis<br/>rate limits, seen set,<br/>robots cache, pauses,<br/>breakers, heartbeats")]
    api --> mq
    migrate["migrate<br/>(runs once)"] --> pg
    sched["scheduler<br/>single instance:<br/>publishes, sweeps, retries"] -- "task ids" --> mq[["rabbitmq<br/>one queue per site"]]
    sched --> pg
    sched --> redis
    subgraph http ["worker × N (static sites)"]
      w1["worker"]
      w2["worker"]
    end
    subgraph browser ["worker-browser × M (JavaScript site)"]
      b1["worker-browser<br/>+ Chromium"]
    end
    mq --> w1 & w2
    mq --> b1
    w1 & w2 & b1 --> pg
    w1 & w2 & b1 --> redis
    w1 & w2 --> static["iSOLD, PBM<br/>(HTTP)"]
    b1 --> js["Confidence<br/>(headless browser)"]
    w1 & b1 -.-> test["testsite<br/>(local test website)"]
```

*Figure 1 — Containers. SVG copy: `docs/report/diagrams/architecture.svg`.*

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
- **A local test site** (`testsite`) serves catalogues that are slow,
  fail, throttle, change between crawls, render with JavaScript, or
  never end, so that every failure can be shown without stressing a
  real website (D-031).

### The life of a URL

```mermaid
flowchart TD
    A["URL found on a list page, or a start URL"] --> B["Normalize the URL"]
    B --> C{"Allowed host, depth,<br/>not yet a task in this crawl?"}
    C -- no --> X1["not added"]
    C -- yes --> E["Task inserted: pending"]
    E --> F{"Page limit reached?"}
    F -- yes --> SK["skipped"]
    F -- no --> G["Scheduler publishes the task id: queued"]
    G --> H["A worker receives it"]
    H --> I{"Claim: queued → in_progress,<br/>with a lock token"}
    I -- "already taken or done" --> DROP["acknowledge and drop"]
    I -- claimed --> L{"robots.txt allows it?"}
    L -- no --> SK2["skipped: robots"]
    L -- yes --> M{"Host paused or<br/>circuit breaker open?"}
    M -- yes --> RW["retry_wait until the pause ends"]
    M -- no --> N["Take a token from the host's<br/>shared bucket in Redis"]
    N --> O["Fetch: HTTP or browser, per site"]
    O --> P{"Answer"}
    P -- "429 / 503" --> T["Pause the host for every worker<br/>(Retry-After honoured)"]
    P -- "timeout, connection error,<br/>5xx, page not rendered" --> U["attempts + 1"]
    T --> U
    U --> V{"attempts ≥ 5?"}
    V -- yes --> DEAD["dead: dead-letter list<br/>(URL, last error, attempts)<br/>admin can retry"]
    V -- no --> RB["retry_wait:<br/>exponential backoff with jitter"]
    RB --> G
    RW --> G
    P -- "401 / 403" --> DEAD
    P -- "404 / 410 / not-found page" --> MISS["done: missing"]
    P -- "304" --> NM["done: not modified"]
    P -- "200" --> X["Clean, extract, validate"]
    X -- invalid --> REJ["done: rejected,<br/>reason logged"]
    X -- valid --> Y{"Content hash changed?"}
    Y -- no --> SAME["done: unchanged"]
    Y -- yes --> NEW["done: new version stored"]
    SAME & NEW --> Z["List page: its links become pending tasks"]
    Z & MISS & NM & REJ --> COMMIT["One transaction commits<br/>(only if the lock token is still ours)"]
    COMMIT --> ACK["acknowledge"]
```

*Figure 2 — The life of a URL, with retries. SVG copy:
`docs/report/diagrams/url-life.svg`.*

Three rules keep a crawl inside its site:

1. **URLs are normalized** (scheme and host in lower case, default
   ports, fragments and tracking parameters removed, only the query
   parameters a site needs kept) before they become tasks, and a URL is
   one task per crawl (a unique constraint).
2. **Links are followed only from list pages**, through selectors
   written per site, and **never from a listing page**: "similar
   properties" links cannot pull the crawl into sales or other areas.
   That fixes the depth by structure: a list page, then its listings.
3. **Each crawl has a page limit** (1,200 to 1,700 per site) and only
   follows links to the site's own host. A shared "seen" set in Redis
   records URLs once their result is committed (D-023).

Pagination ends at the last page: when a page number past the end
shows nothing new, or, on Confidence, whose pagination has no links,
when the generated next page number shows page 1 again.

## 3. A worker crashing mid-job

```mermaid
sequenceDiagram
    participant S as scheduler
    participant Q as rabbitmq
    participant W1 as worker 1
    participant W2 as worker 2
    participant R as redis
    participant D as postgres
    S->>D: task 42 is pending
    S->>Q: publish task 42
    S->>D: task 42 → queued
    Q->>W1: deliver (not yet acknowledged)
    W1->>D: claim: queued → in_progress, token A
    W1->>R: take a token for the host
    W1->>W1: fetching the page...
    Note over W1: docker kill worker 1
    Q-->>Q: connection lost: message back in the queue
    Q->>W2: deliver again
    W2->>D: claim fails: task is in_progress
    W2->>Q: acknowledge and drop
    Note over R: worker 1's heartbeat expires (15 s)
    S->>R: sweeper: no heartbeat from worker 1
    S->>D: task 42 → queued, token cleared
    S->>Q: publish task 42
    Q->>W2: deliver
    W2->>D: claim: queued → in_progress, token B
    W2->>R: take a token for the host
    W2->>W2: fetch, clean, validate
    W2->>D: one transaction, checked against token B:<br/>fetch, raw body, version, links, task done
    W2->>Q: acknowledge
    Note over D: one fetch stored, one version: nothing lost, nothing twice
```

*Figure 3 — A worker killed mid-job. SVG copy:
`docs/report/diagrams/crash-sequence.svg`.*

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

```mermaid
erDiagram
    CRAWL ||--o{ CRAWL_TASK : has
    CRAWL_TASK ||--o{ FETCH : "is fetched by"
    CRAWL_TASK ||--o{ DEAD_LETTER : "may end in"
    PAGE ||--o{ FETCH : "is fetched as"
    FETCH }o--|| RAW_BODY : "body stored once"
    PAGE ||--o| DOCUMENT : "becomes"
    DOCUMENT ||--|{ DOCUMENT_VERSION : "has versions"
    DOCUMENT ||--|| LISTING : "current fields"
    LISTING }o--o| PLACE : "is in"
    PLACE ||--o{ PLACE : contains
    PAGE ||--o{ LINK : contains
    PAGE ||--o{ PAGE_EVENT : "missing, removed, back"
```

*Figure 4 — Main tables (full description in
`docs/architecture/data-model.md`).*

- **Raw data.** Every request is a `fetch`: URL, status, headers, time,
  duration, fetcher, error. Its body is stored once in `raw_bodies`,
  compressed and keyed by its SHA-256, so an unchanged page costs no
  space twice. 3,821 distinct bodies take 293 MB.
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
  internal or external, followed or not (4,195 on the real sites).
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

**Versions on real data.** On the real sites nothing changed between
the full crawls of 1–2 December and the incremental re-crawls:
iSOLD gave 3 new listings, PBM none, Confidence **[RE-CRAWL]**. The
245 versions of 122 documents in the sample export are mostly changes
of our reading. Changes made by a site are shown on the test site,
whose listings are edited between two crawls, as the brief allows
(video, part 5).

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
database. The suite (68 scenarios) runs in CI on every push.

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
  is found. The raw HTML keeps them, as fetched; it is readable by
  admins only, masked, and never exported (D-064).
- **Requests made.** About 2,060 requests for the full crawls of iSOLD
  and PBM, 888 page loads for Confidence, the pilots of 60 pages each,
  and the incremental re-crawls; about 3,200 page requests in all,
  every one at the limits above.

## 8. Departures from the brief, and limits

**Departures, with their reason:**

- `GET /pages/{id}/raw` is **admin only**, not viewer, and masks contact
  details in what it returns: the raw pages hold the agencies' phone
  numbers (D-064).
- **Autoscaling (bonus) was not built**, to keep time for the required
  parts (D-050).
- **Depth** is limited by structure (links followed only from list
  pages) and a page limit, not by a numeric depth setting.
- **Conditional requests** (`ETag`, `Last-Modified`) are implemented,
  but none of the three real sites sends these headers for listings;
  incremental crawls rely on the card hash and the content hash.

**Limits a reader should know:**

- **Asking rents, not agreed rents**, from three agencies; the same
  apartment can appear on two sites.
- **Price periods.** 176 Confidence listings state no period; their
  price is taken as monthly and marked *inferred*. Prices that cannot
  be one month's rent are kept as stated and held out of comparisons
  (`docs/evidence/price-rules.md`), with one edge case at 98 USD per
  m².
- **Places.** 65 PBM listings (5.7%) match no place: names seen once,
  and one ambiguous village.
- **Confidence** had 3 dead letters in its full crawl, among them list
  page 87, which did not render; whether the rental list ends at page
  86 is **[RE-CRAWL]**.
- **Docker Desktop on Windows crashed twice** during the work; the
  data survived both times (section 3).

## 9. How the work was done

The system was built in nine phases with an AI pair programmer (Claude
Code). Every prompt is recorded word for word with what was done in
response (`docs/ai-log/PROMPT_LOG.md`, entries 1 to 33), every
significant decision with its options and reason (`DECISIONS.md`, D-001
to D-070), and each phase has an issue and a pull request reviewed and
merged by the author. CI runs the linter, 359 unit tests, the UI checks,
the container builds and the scenario suite on every push.
