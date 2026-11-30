# Architecture

Work phase P2. This document describes the system before any code is
written. The data model is in [`data-model.md`](data-model.md); every
choice named here has an entry in
[`../ai-log/DECISIONS.md`](../ai-log/DECISIONS.md) (D-017 to D-033).

Nothing in this document has been run yet. Where a behaviour depends on
a library or a broker feature that still has to be proven, it is listed
in section 15, "To prove by test".

## 1. What the system does

It crawls rental listings from three Lebanese real-estate websites,
keeps every fetched page, turns each listing into a cleaned, validated
and versioned document, and serves the result through an authenticated
API and a small web UI.

| Slot | Site | Fetcher | Size to crawl |
|------|------|---------|---------------|
| A, static | iSOLD Real Estate | plain HTTP | 33 list pages, 776 listings |
| B, JavaScript | Confidence Real Estate | headless browser | 163 list pages, 1,466 rentals |
| C, 500+ pages | PBM Real Estate | plain HTTP | 105 list pages, 1,043 listings, plus Arabic pages |

Design goals, in order:

1. **Nothing is lost and nothing is duplicated** when a worker dies.
2. **A site never gets more requests than its limit,** however many
   workers run.
3. **Stored data can always be explained:** every value is either
   stated by the page or marked as inferred, and every document version
   points to the exact bytes it came from.
4. **One command starts everything** from a clean checkout.

## 2. Technology choices

| Area | Choice | Rejected alternative | Why | Decision |
|------|--------|----------------------|-----|----------|
| Language | Python | TypeScript on Node | Mature libraries for parsing, validation, headless browsing and task queues in one language | D-017 |
| Job queue | Celery | BullMQ (Node only) | Works with the chosen language; late acknowledgement and worker-loss rejection are built in | D-018 |
| Broker | RabbitMQ | Redis as broker | A dead worker's job is redelivered as soon as its connection drops; dead-letter queues and a delivery limit are broker features | D-018 |
| Database | PostgreSQL | MongoDB plus a search engine | Constraints make writes idempotent; JSONB holds content blocks; full-text search with snippets is built in | D-019 |
| Cache and coordination | Redis | In-process memory | Shared by all workers: rate limiter, claims, seen set, robots.txt cache, host pauses | D-019 |
| Raw HTML | PostgreSQL, one row per distinct body | Object store (MinIO) | About 4,000 pages; one fewer container; same transaction as the fetch record | D-019 |
| API | FastAPI | Flask | Generates the OpenAPI document; request and response validation with the same models as the pipeline | D-020 |
| UI | React with Vite | Server-rendered pages | Clean split between API and UI; simple language switching and right-to-left layout | D-020 |
| HTTP client | httpx | requests | Timeouts and HTTP/2 in one client; same API for sync and async | D-021 |
| Headless browser | Playwright (Chromium) | Selenium | Waits for selectors natively; official container image | D-021 |
| HTML parser | BeautifulSoup with lxml | Regular expressions (forbidden by the brief) | Tolerant parsing; CSS selectors | D-021 |
| Validation | Pydantic | Database constraints alone | One schema validates documents, API payloads and site configuration | D-021 |
| Migrations | Alembic | Hand-written SQL | Repeatable schema from a clean checkout | D-021 |

Library versions are pinned in P3, when the dependency files are
created.

## 3. Containers

Each component runs in its own container. `docker compose up` starts all
of them; `docker compose up --scale worker=4` adds workers.

| Service | Image | Role | Scales |
|---------|-------|------|--------|
| `postgres` | PostgreSQL | All durable data | no |
| `redis` | Redis | Rate limiter, claims, seen set, robots cache, host pauses, circuit breakers, worker heartbeats | no |
| `rabbitmq` | RabbitMQ | Job transport, dead-letter queue | no |
| `migrate` | project image | Runs the database migrations and seeds the places table, then exits | one-shot |
| `api` | project image | REST API, authentication, OpenAPI | no |
| `worker` | project image with Chromium | Fetches, extracts, validates, stores. Stateless | **yes** |
| `scheduler` | project image | Starts crawls, moves due retries back to the queue, sweeps stuck jobs, records dead letters, runs removal checks | no (single instance) |
| `ui` | nginx serving the built React app | Web UI | no |
| `testsite` | project image | Local website for tests, failure injection, versioning and the benchmark | no |
| `autoscaler` | project image | Bonus: scales `worker` on queue length. Off by default | no |

One worker image handles both fetchers. A worker starts Chromium only
when it receives a job for a JavaScript site, so static pages are never
rendered in a browser (D-021). The alternative, two worker services, was
rejected because the brief asks for `--scale worker=4` on one service.

Workers share nothing but the queue, the database and Redis. They keep
no state between jobs: no local files, no in-memory caches that matter.

```mermaid
flowchart LR
    user["Browser"] --> ui["ui (nginx + React)"]
    ui --> api["api (FastAPI)"]
    api --> pg[("postgres")]
    api --> redis[("redis")]
    api --> mq[["rabbitmq"]]

    sched["scheduler"] --> mq
    sched --> pg
    sched --> redis

    mq --> w1["worker 1"]
    mq --> w2["worker 2"]
    mq --> wn["worker N"]
    w1 --> pg
    w2 --> pg
    wn --> pg
    w1 --> redis
    w2 --> redis
    wn --> redis

    w1 --> sites["iSOLD / Confidence / PBM"]
    w2 --> sites
    wn --> sites
    w1 --> test["testsite"]
    wn --> test

    mq -. "dead-lettered messages" .-> sched
    auto["autoscaler (bonus)"] -. "queue length" .-> mq
    auto -. "scale" .-> wn
```

## 4. Jobs: the database is the truth, the queue is transport

A naive design keeps the job only as a message in the queue. Then a
retry with a delay lives in a worker's memory, and a crash loses the
knowledge of how often the job has failed.

Here, every URL to fetch is a row in the `crawl_tasks` table (D-022).
The row carries the state, the attempt count, the last error and the
time of the next attempt. A queue message holds only the row's id.

| State | Meaning |
|-------|---------|
| `queued` | A message for it is in RabbitMQ |
| `in_progress` | A worker claimed it; `locked_by` and `locked_at` are set |
| `retry_wait` | It failed with a retryable error; `next_attempt_at` is in the future |
| `done` | Its result is committed |
| `skipped` | Disallowed by robots.txt, outside the limits, or a duplicate |
| `dead` | It used up its attempts or its deliveries; it is in the dead-letter list |

Consequences:

- **Delayed retries survive crashes.** A retry is a row with
  `next_attempt_at`. The scheduler queues it when the time comes.
- **Running a job twice is harmless.** A worker starts by reading the
  row. If the state is `done`, `skipped` or `dead`, it acknowledges the
  message and stops.
- **Enqueuing twice is harmless.** `(crawl_id, url_hash)` is unique, so
  a URL discovered by two workers becomes one row.

### 4.1 Celery settings

| Setting | Value | Effect |
|---------|-------|--------|
| `task_acks_late` | true | The message is acknowledged after the job finishes, not when it starts |
| `task_reject_on_worker_lost` | true | If the worker process dies, the message is rejected and requeued |
| `worker_prefetch_multiplier` | 1 | A worker holds one message at a time, so a crash can affect only one job |
| Queue type | quorum queue with a delivery limit | RabbitMQ counts deliveries; a message over the limit goes to the dead-letter exchange |
| Soft and hard time limits | per fetcher type | A hung job is stopped and treated as a failure |
| Publisher confirms | on | A queued job is not marked `queued` unless RabbitMQ confirmed it |

### 4.2 Two counters, two questions

- **`attempts`** counts fetch attempts that ended in a retryable error.
  The worker increases it. At `MAX_ATTEMPTS` the task becomes `dead`.
- **`deliveries`** counts how often the message was handed to a worker.
  The worker increases it in the database at the very start of the job,
  in its own short transaction, before any risky work. RabbitMQ's
  delivery limit counts the same thing independently.

A URL that crashes every worker that touches it never reaches the code
that increases `attempts`. `deliveries` catches it: at
`MAX_DELIVERIES` the next worker marks the task `dead` without fetching,
and if even that is impossible the broker's delivery limit sends the
message to the dead-letter queue, where the scheduler records it.

### 4.3 The sweeper

The scheduler runs a sweeper every 30 seconds (D-022). It handles the
cases that redelivery alone does not:

- `in_progress` longer than the hard time limit plus a margin: the task
  goes back to `queued` and a new message is published. This covers a
  worker that is frozen, not dead, and a message lost between the
  database and the broker.
- `queued` for a long time with an empty queue: the message was lost;
  publish it again.
- `retry_wait` with `next_attempt_at` in the past: publish it.

Publishing twice is safe because of the state check at the start of
every job.

### 4.4 Claims and the seen set

Two different things are often called "seen" (D-023):

- A **claim** says "someone is fetching this URL now". It is a Redis key
  with an expiry, set when a worker starts. It stops two workers from
  fetching the same URL at the same moment. If the worker dies, the
  claim expires by itself.
- The **seen set** says "this URL's result is stored". It is a Redis set
  per crawl. A URL is added **only after the database transaction that
  stores its result has committed.**

So a crash between fetching and committing leaves the URL claimed for a
short time and not seen. After redelivery it is fetched again. There is
no state "seen but never stored".

Redis is a cache of this knowledge, not its source. If Redis is emptied,
the unique constraint on `crawl_tasks` still prevents duplicates, and
the seen set can be rebuilt from the tasks in state `done`.

## 5. The life of a URL

```mermaid
flowchart TD
    A["URL discovered or seeded"] --> B["Normalize URL"]
    B --> C{"Allowed host, depth and page limit?"}
    C -- no --> S1["skipped"]
    C -- yes --> D{"Already a task in this crawl?"}
    D -- yes --> S2["nothing to do"]
    D -- no --> E["Insert task: queued, publish message"]
    E --> F["Worker receives message"]
    F --> G{"Task state done, skipped or dead?"}
    G -- yes --> ACK1["ack and stop"]
    G -- no --> H["deliveries + 1"]
    H --> I{"deliveries over the limit?"}
    I -- yes --> DEAD["dead: recorded in dead-letter list"]
    I -- no --> J{"robots.txt allows it?"}
    J -- no --> S3["skipped: robots"]
    J -- yes --> K{"Host paused or circuit open?"}
    K -- yes --> R1["retry_wait until the pause ends (attempts unchanged)"]
    K -- no --> L["Take a token from the host's bucket"]
    L --> M["Fetch: HTTP or browser, per site configuration"]
    M --> N{"Result"}
    N -- "200 with content" --> O["Store fetch and raw body"]
    N -- "304 not modified" --> P["Store fetch, mark page seen, no new version"]
    N -- "429 or 503" --> Q["Pause the host (Retry-After, capped)"]
    N -- "timeout or connection error" --> T["attempts + 1"]
    N -- "401 or 403" --> U["no retry: failed, counts toward the circuit breaker"]
    N -- "404 or 410" --> V["Page missing: counts toward removal"]
    Q --> T
    T --> W{"attempts over the limit?"}
    W -- yes --> DEAD
    W -- no --> R2["retry_wait: exponential backoff with jitter"]
    R1 --> X["Scheduler queues it when due"]
    R2 --> X
    X --> F
    O --> Y{"Soft 404, noindex or canonical elsewhere?"}
    Y -- yes --> V2["Recorded, no document"]
    Y -- no --> Z["Extract, clean, validate"]
    Z --> AA{"Valid?"}
    AA -- no --> REJ["Rejected with a logged reason"]
    AA -- yes --> AB{"Content changed?"}
    AB -- no --> AC["Mark page seen, no new version"]
    AB -- yes --> AD["New document version, links, place match"]
    AD --> AE["Insert tasks for followed links"]
    AC --> COMMIT["Commit, then add URL to the seen set"]
    AE --> COMMIT
    P --> COMMIT
    COMMIT --> ACK2["ack: done"]
```

## 6. A worker crashes mid-job

```mermaid
sequenceDiagram
    participant S as scheduler
    participant Q as rabbitmq
    participant W1 as worker 1
    participant W2 as worker 2
    participant R as redis
    participant D as postgres

    S->>D: insert task 42 (queued)
    S->>Q: publish message {task 42}
    Q->>W1: deliver (not acknowledged)
    W1->>D: task 42: in_progress, deliveries = 1
    W1->>R: claim URL (expires by itself)
    W1->>R: take a token for the host
    W1->>W1: fetching...
    Note over W1: docker kill worker 1
    Q-->>Q: connection lost, message requeued
    Q->>W2: deliver again
    W2->>D: read task 42: in_progress, locked by worker 1
    W2->>R: worker 1 heartbeat missing, take over the claim
    W2->>D: task 42: in_progress, deliveries = 2
    W2->>R: take a token for the host
    W2->>W2: fetch, extract, validate
    W2->>D: one transaction: fetch, raw body, version, links, task 42 done
    W2->>R: add URL to the seen set
    W2->>Q: acknowledge
    Note over D: one fetch record, one version: nothing lost, nothing duplicated
```

If worker 1 had died **after** its commit and before its acknowledgement,
worker 2 would read task 42 as `done`, acknowledge and stop. That is why
the commit and the state change are one transaction.

## 7. Politeness

### 7.1 robots.txt

- Fetched once per host and cached in Redis for 24 hours, so all workers
  use the same copy.
- Checked for **every** URL before it is fetched, with our own
  User-Agent.
- No robots.txt (404): everything is allowed.
- Server error (5xx) or timeout on robots.txt: the host is treated as
  disallowed until the next check.
- 401 or 403 on robots.txt: treated as disallowed (conservative).
- A `Crawl-delay` for our agent or for `*` is read and used (7.2).

### 7.2 One rate limit per host, shared by all workers (D-024)

A token bucket per host lives in Redis.

- **Atomic:** one Lua script reads the bucket, refills it and takes a
  token. Two workers can never both take the last token.
- **One clock:** the script uses the time of the Redis server (`TIME`),
  not the worker's clock, so workers with different clocks agree.
- **Safety margin:** the bucket refills at 90% of the configured rate,
  so rounding and network delay cannot push the real rate above the
  limit.
- **Burst of one:** the bucket holds one token, so requests are spaced,
  not bunched.
- **Slower of the two:** the effective rate is the slower of the site's
  configured rate and its `Crawl-delay`.
- A worker that gets no token waits for the time the script returns,
  then asks again. It keeps its message; it does not fetch.

With 8 workers and a limit of 1 request per second, the host gets at
most 1 request per second in total.

Default for the real sites: one request every 3 seconds per host. No
site states a limit, so this is our own conservative choice.

### 7.3 Backoff and Retry-After

| Response | Action |
|----------|--------|
| 429, 503 | Retry. If `Retry-After` is present, **pause the whole host for every worker** for that time, capped at 10 minutes. Without it, pause for the backoff delay |
| Timeout, connection error, other 5xx | Retry with exponential backoff and full jitter: a random delay between 0 and `base × 2^attempts`, capped |
| 401, 403 | **Never retried.** The task fails; the event counts toward the circuit breaker |
| 404, 410 | Not retried. The page is recorded as missing (data model, section 6) |
| Other 4xx | Not retried |

A host pause is a Redis key with an expiry. Every worker checks it
before taking a token.

### 7.4 Circuit breaker per host (D-024)

Failures per host are counted in Redis over a sliding window.

- **Closed:** normal.
- **Open:** after too many failures in the window (connection errors,
  5xx, 401, 403), the host is paused for all workers for a cool-down.
  Tasks for it wait in `retry_wait` without using up attempts.
- **Half-open:** after the cool-down one request is let through. Success
  closes the circuit; failure opens it again for longer.

This stops eight workers from hammering a site that is down, and it
stops a blocked crawl (403) from continuing at all.

## 8. Fetching

### 8.1 Two fetchers, chosen per site

- **HTTP fetcher** for static sites.
- **Browser fetcher** for JavaScript sites. It blocks images, fonts and
  media to keep the load on the site low.

The site configuration names the fetcher. A page of a static site is
never opened in a browser.

### 8.2 Conditional requests only for static sites (D-025)

For a static page, the stored `ETag` and `Last-Modified` are sent as
`If-None-Match` and `If-Modified-Since`. A 304 means "unchanged": no
download, no new version.

For a JavaScript site this is **not** done. The validators describe the
empty application shell, which stays the same while the listings behind
it change. A 304 there would say "unchanged" about the wrong thing.
JavaScript pages are always rendered and compared by content hash.

Finding of the P2 checks: neither iSOLD nor PBM sends `ETag` or
`Last-Modified`. On the real sites every re-crawl therefore relies on
the content hash. Conditional requests are still built and are shown
working against the local test site, which sends both headers.

### 8.3 Proof of rendering (D-025)

The browser fetcher does not wait a fixed time. For each page type the
configuration names a selector that exists only when the content has
rendered: a listing card on a list page, the reference field on a
listing page. The fetcher waits for it up to a timeout.

If the selector does not appear, the fetch **fails** and is retried. An
empty shell is never stored as if it were content. The P2 checks showed
why: one list page of Confidence Real Estate needed more than 7 seconds
before its listings appeared.

### 8.4 URL normalization

Lower-case scheme and host; default ports removed; fragment removed;
query parameters sorted; tracking parameters removed; only the
parameters the site configuration lists are kept; trailing slash made
consistent per site; percent-encoding normalized. The hash of the
normalized URL is the URL's identity everywhere.

### 8.5 Pages that are not what they seem

| Case | How it is recognised | What happens |
|------|----------------------|--------------|
| Soft 404 | Status 200 with a per-site "not found" selector or text, or a listing page without its required fields | Treated as missing, like a 404 |
| `noindex` | `<meta name="robots">` or `X-Robots-Tag` with `noindex` | Fetch recorded; no document; links not followed |
| Canonical duplicate | `<link rel="canonical">` points to another URL of the same site | Recorded as an alias of the canonical page; no second document |
| Redirect | 3xx to another URL | The final URL is normalized and checked like a new URL (host, robots) |
| Language variant | `hreflang` alternates | Linked to the same listing; a separate document per language |

### 8.6 Per-site configuration in one file (D-026)

All site knowledge lives in one YAML file, validated at start-up. Code
contains no site names and no selectors. Shape (values for selectors are
set in the phase that builds each extractor, from saved pages):

```yaml
sites:
  isold:
    name: iSOLD Real Estate
    fetcher: http
    allowed_hosts: [www.isoldrealestate.com]
    start_urls:
      - https://www.isoldrealestate.com/real-estate/lebanon/for-rent
    rate:
      requests_per_second: 0.33
    limits:
      max_depth: 2
      max_pages: 900
    conditional_requests: true
    pagination:
      type: query_param
      param: page
      last_page_from: selector
    follow:
      list:
        - selector: <listing card link>
          to: listing
        - selector: <pagination link>
          to: list
      listing: []            # links are stored, never followed
    languages: [en]
    not_found:
      selector: <per site>
    extract:
      listing:
        prefer_json_ld: true
        fields: { ... }

  confidence:
    name: Confidence Real Estate
    fetcher: browser
    allowed_hosts: [confidencerealestate.com]
    start_urls:
      - https://confidencerealestate.com/all-properties?page=1&sortValue=2&saleOrRental=14
    keep_query_params: [page, sortValue, saleOrRental]
    conditional_requests: false
    render:
      list:    { wait_for: <listing card>, timeout_s: 30 }
      listing: { wait_for: <reference field>, timeout_s: 30 }
    limits:
      max_pages: 1700
    carry_from_list:          # values the card states and the page does not
      - offer_type
    ...

  pbm:
    name: PBM Real Estate
    fetcher: http
    allowed_hosts: [pbm-leb.com]
    start_urls:
      - https://pbm-leb.com/en/rent
    languages: [en, ar]
    language_variants: hreflang
    ...
```

`follow` is the rule that keeps the crawl from wandering: links are
followed **only from list pages, and only those matched by the named
selectors**. A listing page shows "similar properties", some of them for
sale; those links are stored in the links table and never followed.

Facts from the P2 checks that the configuration must handle:

- **iSOLD:** the rental list contains listings titled "for sale" that
  are also for rent ("also for rent: $1,700 / month"). A listing can
  carry two offers.
- **Confidence:** the list card states "Rental" or "Sale"; the listing
  page does not. The value is carried from the card, and from the
  filter in the URL. No price period is stated anywhere.
- **PBM:** prices are per year; some listings say "Price on request";
  listings have Arabic and French variants; the structured data includes
  coordinates.

## 9. From page to document

```mermaid
flowchart LR
    A["Fetch"] --> B["Raw body stored once per hash"]
    B --> C["Extract: structured data, selectors, rules"]
    C --> D["Clean: remove scripts, navigation, ads, contact details"]
    D --> E["Blocks: heading, paragraph, list, table, key-value"]
    E --> F["Validate against the schema"]
    F -- invalid --> G["Reject with a logged reason"]
    F -- valid --> H{"Hash differs from the current version?"}
    H -- no --> I["No new version"]
    H -- yes --> J["New version + links + place match"]
```

- **Extraction is a pure function** of the raw body, the site
  configuration and the extractor version. It reads nothing else. This
  is what makes re-extraction possible (data model, section 9).
- **Order of trust for a field:** structured data in the page
  (JSON-LD), then a labelled field in the page, then a value carried
  from the list card. All three are "stated". Only when none exists may
  a rule infer the value, and then it is stored as **inferred**, with
  the rule's name (D-015).
- **No AI** is used anywhere in extraction or cleaning; only selectors,
  parsers and rules.
- **Contact details** are removed during cleaning: phone numbers and
  e-mail addresses in text, and links with `tel:`, `mailto:`, WhatsApp
  or Telegram targets. Those links are not stored in the links table
  either. The P2 checks found `tel:` and WhatsApp links on all three
  sites and `mailto:` links on two.
- **Change detection** hashes the cleaned content, not the raw bytes, so
  a changed advertisement or timestamp does not create a version.

## 10. API

FastAPI, documented with OpenAPI at `/docs`. Every endpoint except
`/health` needs a token. Two roles: `admin` and `viewer`; an admin can
do everything a viewer can.

| Endpoint | Role | Purpose |
|----------|------|---------|
| `POST /auth/login` | public | Returns a signed token |
| `POST /crawls` | admin | Start a crawl of a site, full or incremental |
| `GET /crawls`, `GET /crawls/{id}` | viewer | Progress, counts by task state, errors |
| `GET /pages/{id}/raw` | viewer | Raw HTML and fetch details |
| `GET /documents`, `GET /documents/{id}` | viewer | Cleaned documents; filters by site, place, type, price; paginated |
| `GET /documents/{id}/versions` | viewer | Version history |
| `GET /search?q=` | viewer | Full-text search with highlighted snippets and a site filter |
| `GET /dlq`, `POST /dlq/{id}/retry` | admin | Failed jobs and retry |
| `GET /health` | public | Health, queue length, active workers |

Passwords are stored hashed. The first admin and viewer accounts are
created from environment variables at start-up; `.env.example` holds
safe development defaults.

## 11. Web UI

React with Vite, built into static files and served by nginx.

- **Views:** login; dashboard (crawl progress, queue length, active
  workers, errors, refreshed by polling; start-crawl and retry buttons
  for admins); search with snippets and a site filter; document page
  with cleaned content, source URL and version history.
- **One theme tokens file** holds every visual value: colours, spacing,
  type sizes, radii. Components use tokens only.
- **Language files** hold every visible text, in English and Arabic.
  Arabic switches the layout to right-to-left.
- **CI enforces both** (D-032): one check fails the build if a component
  contains a raw colour or pixel value outside the tokens file; another
  fails it if a component contains visible text that is not a
  translation key, or if the English and Arabic files have different
  keys.

## 12. Delivery

- `docker-compose.yml` sets an explicit project name with the top-level
  `name:` key, so container, network and volume names do not depend on
  the folder name.
- Every setting comes from an environment variable with a safe default
  in the compose file. A clean checkout runs with **one command**,
  `docker compose up`, and no `.env` file. `.env.example` documents the
  variables.
- Start order is enforced with health checks: `postgres`, `redis` and
  `rabbitmq` become healthy, `migrate` runs and exits, then `api`,
  `worker`, `scheduler` and `ui` start.
- The contact address in the User-Agent defaults to the repository URL.
  A real contact e-mail can be set through `.env` only (D-009).

## 13. Local test site

A small web application in its own container (D-031). It serves:

- **Saved copies of real pages** from the three sites, with contact
  details replaced by invented ones, for extractor tests and for a full
  crawl without touching the real sites.
- **A generated catalogue** of more than 500 listing pages with
  pagination, for the scaling benchmark.
- **A JavaScript section** that renders its listings in the browser, to
  test the browser fetcher.
- **Failure endpoints:** a fixed delay, a 429 with `Retry-After`, a 503,
  a page that fails N times then succeeds, a page that always fails.
- **Editable pages** with `ETag` and `Last-Modified`, to show 304
  handling and new versions between two crawls.
- **Its own robots.txt** with disallowed paths and a `Crawl-delay`.

All failure scenarios of the brief are demonstrated against it, never
against the real sites.

## 14. Scaling

- **Benchmark (P10):** the same 500+ pages of the test site with 1, 2
  and 4 workers; time and pages per minute per run. With the rate limit
  raised for the test site, the expected ceiling is the database and the
  per-host limit itself, which is the point of the explanation the brief
  asks for.
- **Autoscaling (bonus):** the `autoscaler` service reads the queue
  length from RabbitMQ and scales the `worker` service between a minimum
  and a maximum, with a cool-down. It is off by default, because it
  needs access to the Docker socket.

## 15. To prove by test

These points are designed but not yet proven. Each gets a test in the
phase named.

| Point | Risk | Phase |
|-------|------|-------|
| Celery with RabbitMQ quorum queues and a delivery limit | The exact Celery and broker settings must be confirmed on the pinned versions. Fallback: classic durable queues, with the `deliveries` counter in the database doing the same job | P5 |
| A killed worker's job is redelivered within seconds | Depends on the settings above | P5 |
| Rate limit holds with 8 workers | The Lua script must be measured, not assumed | P5 |
| Render-proof selectors for Confidence Real Estate | Selectors are not chosen yet; they come from saved rendered pages | P6 |
| Soft-404 detection per site | Each site's "not found" page has not been seen yet | P4 |
| Removal after several missing crawls | Needs several crawls; shown on the test site | P7 |
| Arabic search quality with the `simple` configuration | No stemming; normalization rules must be tested on real Arabic listings | P8 |

## 16. Requirements of the brief, mapped

| Brief | Requirement | Where | Phase |
|-------|-------------|-------|-------|
| Ground rules | No AI extraction | Section 9 | P4, P7 |
| Ground rules | No secrets; `.env.example` | Section 12 | P3 |
| Ground rules | One command starts everything | Sections 3, 12 | P3 |
| Sites | Static, JavaScript, 500+ pages | Section 1 | P4, P6 |
| Compliance | robots.txt, terms, User-Agent with contact | Sections 7.1, 12 | P4 |
| 1.1 | Language justified | Section 2, D-017 | P2 |
| 1.2 | Meaningful Git history | Workflow in `CLAUDE.md` | all |
| 1.3 | CI: linter, unit tests, container builds | CI workflow | P3 |
| 1.4 | One container per component; `--scale worker=4`; settings from environment | Sections 3, 12 | P3 |
| 1.5 | Unit tests on saved HTML: URL normalization, robots, change detection, cleaning | Sections 8.4, 7.1, 9; test site fixtures | P4, P7 |
| 2.1 | HTTP and headless fetching, chosen per site | Section 8.1 | P4, P6 |
| 2.1 | HTML parsing library | Section 2 | P4 |
| 2.1 | URL normalization, shared seen set, limits | Sections 8.4, 4.4, 8.6 | P4, P5 |
| 2.2 | robots.txt before every fetch | Section 7.1 | P4 |
| 2.2 | Per-domain rate limit shared by workers | Section 7.2 | P5 |
| 2.2 | Backoff with jitter; `Retry-After` | Section 7.3 | P5 |
| 2.3 | Content hash; skip known content | Section 9; data model 3 | P7 |
| 2.3 | Only changed pages create versions; `ETag` / `Last-Modified` | Sections 8.2, 9 | P7 |
| 3.1 | Job queue justified | Section 2, D-018 | P2, P5 |
| 3.1 | Stateless worker containers | Section 3 | P5 |
| 3.1 | Idempotent writes | Section 4; data model 10 | P5, P7 |
| 3.2 | Worker killed mid-task | Section 6 | P5, P10 |
| 3.2 | Network timeout | Section 7.3 | P5, P10 |
| 3.2 | Throttling (429) | Section 7.3 | P5, P10 |
| 3.2 | URL that always fails goes to the dead-letter queue | Section 4.2 | P5, P10 |
| 3.2 | Dead-letter queue with URL, error, attempts; admin retry | Section 4; data model 8 | P5, P8 |
| 3.3 | Benchmark with 1, 2, 4 workers | Section 14 | P10 |
| Bonus | Autoscaling on queue length | Section 14 | P10 |
| 4 | Raw HTML, status, fetch time | Data model 3 | P7 |
| 4 | Cleaning that keeps structure as blocks | Section 9; data model 4 | P7 |
| 4 | Schema validation; rejects with a logged reason | Section 9; data model 4 | P7 |
| 4 | Site-specific fields | Data model 5 | P7 |
| 4 | Tables or PDFs | Section 9; open question, D-033 | P7 |
| 4 | Versioning; removed pages marked, not deleted | Data model 4, 6 | P7 |
| 4 | Links (source, target, text) | Data model 7 | P7 |
| 5 | API with OpenAPI, two roles, endpoints, full-text search | Section 10; data model 9 | P8 |
| 6 | UI: login, dashboard, search, document page | Section 11 | P9 |
| Report | Diagrams: architecture, URL flow, crash sequence | Sections 3, 5, 6 | P11 |
| Deliverables | Export of 100+ documents per site, one with several versions | Data model 11 | P11 |
