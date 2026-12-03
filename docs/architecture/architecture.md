# Architecture

Work phase P2. This document describes the system before any code is
written. The data model is in [`data-model.md`](data-model.md); every
choice named here has an entry in
[`../ai-log/DECISIONS.md`](../ai-log/DECISIONS.md) (D-017 to D-037, and D-044 to D-047 for what building the engine
changed).

Nothing in this document has been run yet. Where a behaviour depends on
a library or a broker feature that still has to be proven, it is listed
in section 15, "To prove by test". The first draft was reviewed
independently; section 17 lists what the review changed.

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
2. **A site never gets more page fetches than its limit,** however many
   workers run. For the browser fetcher the limit counts page loads;
   one page load causes several requests (section 8.3).
3. **Stored data can always be explained:** every value is either
   stated by the page or marked as inferred, and every document version
   points to the exact bytes it came from.
4. **One command starts everything** from a clean checkout.

## 2. Technology choices

| Area | Choice | Rejected alternative | Why | Decision |
|------|--------|----------------------|-----|----------|
| Language | Python | TypeScript on Node | Mature libraries for parsing, validation, headless browsing and task queues in one language | D-017 |
| Job queue | Celery | BullMQ (Node only) | Works with the chosen language; late acknowledgement is built in | D-018 |
| Broker | RabbitMQ | Redis as broker | A dead worker's unacknowledged message is requeued as soon as its connection drops, not after a timeout | D-018 |
| Database | PostgreSQL | MongoDB plus a search engine | Constraints and transactions make writes idempotent; JSONB holds content blocks; full-text search with snippets is built in | D-019 |
| Cache and coordination | Redis | In-process memory | Shared by all workers: rate limiter, seen set, robots.txt cache, host pauses, heartbeats | D-019 |
| Raw HTML | PostgreSQL, one row per distinct body | Object store (MinIO) | About 4,000 pages; one fewer container; same transaction as the fetch record | D-019 |
| API | FastAPI | Flask | Generates the OpenAPI document; validates with the same models as the pipeline | D-020 |
| UI | React with Vite | Server-rendered pages | Clean split between API and UI; simple language switching and right-to-left layout | D-020 |
| HTTP client | httpx | requests | Explicit timeouts; redirects off by default | D-021 |
| Headless browser | Playwright (Chromium) | Selenium | Waits for selectors natively; can observe the page's own requests | D-021 |
| HTML parser | BeautifulSoup with lxml | Regular expressions (forbidden by the brief) | Tolerant parsing; CSS selectors | D-021 |
| Validation | Pydantic | Database constraints alone | One kind of model validates documents, API payloads and site configuration | D-021 |
| Migrations | Alembic | Hand-written SQL | Repeatable schema from a clean checkout | D-021 |

Library versions are pinned in P3, when the dependency files are
created.

## 3. Containers

Each component runs in its own container. `docker compose up` starts all
of them; `docker compose up --scale worker=4` adds workers.

| Service | Image | Role | Scales |
|---------|-------|------|--------|
| `postgres` | PostgreSQL | All durable data | no |
| `redis` | Redis | Rate limiter, seen set, robots cache, host pauses, circuit breakers, worker heartbeats | no |
| `rabbitmq` | RabbitMQ, with a fixed host name and a volume | Job transport | no |
| `migrate` | project image | Runs the database migrations and seeds the places table, then exits | one-shot |
| `api` | project image | REST API, authentication, OpenAPI | no |
| `worker` | project image | Fetches static sites over HTTP, extracts, validates, stores. Stateless. **One Celery process per container** | **yes** |
| `worker-browser` | project image with Chromium | The same for JavaScript sites: loads each page in a headless browser. Takes only those sites' queues (D-054) | **yes** |
| `scheduler` | project image | The only publisher of jobs; runs the sweeper, the retry clock, crawl completion and removal checks | no (single instance) |
| `ui` | nginx serving the built React app | Web UI | no |
| `testsite` | project image | Local website for tests, failure injection, versioning and the benchmark | no |
| `autoscaler` | project image | Bonus: scales `worker` on queue length. Off by default | no |

- **One process per worker container.** Celery starts one process per
  CPU core by default. Each worker is started with a concurrency of 1,
  so "four workers" means four containers doing one job each. Processes
  inside one container do not count as distribution in the brief, and
  they would falsify the benchmark.
- **Two worker services, one per fetcher (D-054, which changes this
  part of D-037).** The first design had one worker image that also
  contained Chromium. Building it showed the cost: Chromium and its
  libraries add about 1 GB to every worker container. `worker` takes
  the queues of the static sites and `worker-browser` those of the
  JavaScript sites; neither takes the other's.
  `--scale worker=4` still gives four workers, as the brief asks;
  `--scale worker-browser=2` scales the browser side.
- **Workers share nothing** but the queue, the database and Redis. They
  keep no state between jobs.
- **The scheduler is a single instance.** If it stops, no new jobs are
  published and no retries are released, but nothing is lost: all of it
  is rows in the database, and it resumes when the scheduler restarts.

```mermaid
flowchart LR
    user["Browser"] --> ui["ui (nginx + React)"]
    ui --> api["api (FastAPI)"]
    api --> pg[("postgres")]
    api --> redis[("redis")]

    sched["scheduler"] -- "publishes job ids" --> mq[["rabbitmq"]]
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

    auto["autoscaler (bonus)"] -. "queue length" .-> mq
    auto -. "scale" .-> wn
```

## 4. Jobs: the database is the truth, the queue is transport

A naive design keeps the job only as a message in the queue. Then a
delayed retry lives in a worker's memory, and a crash loses the
knowledge of how often the job has failed.

Here, every URL to fetch is a row in the `crawl_tasks` table (D-022).
The row carries the state, the counters, the last error and the time of
the next attempt. A queue message holds only the row's id.

### 4.1 Task states

| State | Meaning | Who moves it on |
|-------|---------|-----------------|
| `pending` | The row exists; no message has been published yet | scheduler |
| `queued` | A message was published and confirmed by RabbitMQ | a worker, by claiming it |
| `in_progress` | One worker holds it, with a lock token | that worker, or the sweeper |
| `retry_wait` | It failed with a retryable error, or its host is paused; `next_attempt_at` is set | scheduler, when due |
| `done` | Finished; the `outcome` column says how | final |
| `dead` | Out of attempts, crashed workers too often, or refused (401, 403). In the dead-letter list | an admin, by retrying |
| `skipped` | Disallowed by robots.txt, outside the limits | final |
| `cancelled` | Its crawl was failed or cancelled | final |

Outcomes of `done`: `stored` (new version), `unchanged`, `not_modified`
(304), `missing` (404, 410 or a "not found" page), `no_document`
(noindex), `alias` (canonical elsewhere), `rejected` (failed
validation), `redirected` (a new task was created for the target).

Every path in the flowchart of section 5 ends in one of these.

### 4.2 Only the scheduler publishes

Workers never publish. A worker that discovers links inserts `pending`
rows in the same transaction as its result. The scheduler's dispatcher
loop publishes `pending` rows and marks them `queued` once RabbitMQ has
confirmed the message.

This removes two failure windows:

- **Publish before commit:** a worker could receive a message for a row
  that does not exist yet. Now the row is always committed first. A
  message whose row is missing is acknowledged and dropped.
- **Commit, then die before publishing:** the rows would exist with no
  message. Now publishing is not the worker's job; the dispatcher
  publishes every `pending` row it finds, however old.

The dispatcher also enforces the page limit exactly: it stops
publishing for a crawl once the limit is reached, marks the remaining
`pending` tasks `skipped`, and flags the crawl as capped.

### 4.3 Claiming a task

A worker that receives a message runs one conditional update: set the
task to `in_progress`, with a new lock token and its own name, **only if
the state is `queued`**. If the update changes no row, the message is
acknowledged and dropped. That covers every duplicate:

| The message arrives when the task is | Result |
|--------------------------------------|--------|
| `queued` | Claimed; the job runs |
| `in_progress` (another worker has it) | Dropped |
| `retry_wait` (not yet due) | Dropped; the backoff is respected |
| `done`, `dead`, `skipped`, `cancelled` | Dropped |
| Missing | Dropped |

The result is written in one transaction that begins by locking the
task row and checking that the lock token is still the worker's own. If
the sweeper has given the task to someone else in the meantime, the
transaction is rolled back and nothing is written. Two workers can
therefore never both store a result for one task.

### 4.4 Celery settings

| Setting | Value | Effect |
|---------|-------|--------|
| Concurrency | 1 process per container | One job at a time per worker |
| `worker_prefetch_multiplier` | 1 | A worker holds one message at a time |
| `task_acks_late` | true | The message is acknowledged after the job, not before. If the container is killed, the connection drops and RabbitMQ requeues the message |
| `task_reject_on_worker_lost` | true | If the job's process dies inside a running container, the message is rejected and requeued |
| Soft time limit | per fetcher type | Caught inside the job, which records the failure itself |
| Hard time limit | above the soft limit | Last resort; the sweeper recovers the task |
| Publisher confirms | on | The dispatcher marks a task `queued` only after confirmation |
| Result backend | off | Results live in the database |
| Queues | one durable queue per site; every worker consumes all | One slow site cannot hold up the others |

### 4.5 Counting failures and crashes

- **`attempts`** counts fetch attempts that ended in a retryable error.
  At `MAX_ATTEMPTS` the task becomes `dead`.
- **`unfinished_deliveries`** counts how often a worker claimed the task
  and never came back. It is increased by the claim itself and **reset
  to zero on every controlled exit**: done, retry, deferral for a
  paused host. So it grows only when workers die or freeze on the task.
  At `MAX_UNFINISHED` the next claim marks the task `dead` without
  fetching.

A URL that crashes every worker that touches it never reaches the code
that increases `attempts`; `unfinished_deliveries` catches it. Waiting
for a paused host is a controlled exit, so a long pause can never push a
task into the dead-letter list.

### 4.6 The sweeper

The scheduler runs it every 5 seconds (D-022).

| It finds | It does |
|----------|---------|
| `in_progress`, and the worker's heartbeat is gone, or the hard time limit plus a margin has passed | Sets it back to `queued` with no lock token and publishes a message |
| `retry_wait` with `next_attempt_at` in the past | Sets it to `queued` and publishes |
| `queued` for longer than a threshold | Publishes again; the message was lost |
| `pending` | Publishes (the dispatcher) |

Publishing twice is safe because of the claim in 4.3. Each worker writes
a heartbeat key in Redis every few seconds, with a short expiry.

After `docker kill` on a worker, the task is back in `queued` within
about 20 seconds: the heartbeat expires, the sweeper notices, another
worker claims it.

### 4.7 The seen set

The brief asks for a "seen" set shared by all workers. It is a Redis set
per crawl, and a URL is added **only after the database transaction
that stores its result has committed** (D-023).

- A worker consults it before inserting a task for a discovered link, as
  a fast filter.
- The real guard against duplicates is the unique key
  `(crawl_id, url_hash)` in the database.
- A crash between fetching and committing leaves the URL **not** seen.
  It is fetched again. There is no state "seen but never stored".
- If Redis is emptied, the set is rebuilt from the tasks in state
  `done`.

"Being fetched now" is not in Redis at all: it is the `in_progress`
state and the lock token of 4.3.

### 4.8 Dead letters

The dead-letter queue of the brief is the set of tasks in state `dead`,
shown through the `dead_letters` table with the URL, the last error and
the counters. An admin retry resets the same task to `pending` with
fresh counters; the history stays (data model, section 2).

### 4.9 What running the engine changed

Sections 4.1 to 4.8 were written before any code. Building and running
the engine against the test site, with four workers, confirmed most of
it and corrected four things (decisions D-046 and D-047).

**A deadlock between workers.** Each worker locks its own task row, and
then inserts tasks for the links it found. Inserting a URL that already
has a task makes the database wait for whoever holds that task's row.
Two list pages that link to each other, handled by two workers at the
same moment, then wait for each other. PostgreSQL detected 274
deadlocks in one run of the 624-page catalogue. The fix: before
inserting, a worker reads which of the URLs already have a task (a
plain read waits for nobody) and inserts only the new ones. New URLs
are inserted in one fixed order, so two workers that discover the same
new URL wait in turn. After the fix: zero deadlocks in every run.

**An error nobody foresaw left a task stuck.** The deadlock raised an
exception that no branch of the job handled, and the task stayed
`in_progress` until the sweeper's time limit. Now any unforeseen error
in a job ends as a counted, retried attempt, and after the last attempt
the URL is in the dead-letter list with the error's name.

**The scheduler's lock on the crawl row.** The scheduler took a full
`FOR UPDATE` lock on the crawl while workers held a "key share" lock on
it through the foreign key. It now takes `FOR NO KEY UPDATE`, which does
not conflict with the workers.

**The test runner removed workers.** `docker compose run` brings the
services a container depends on back to one instance each. The scenario
runner therefore declares no dependencies; the system is started first.

Also changed: `GET /health` reads the workers' heartbeats from Redis
instead of asking each worker over the queue, which made every health
check wait two seconds.

Measured on the test site (the numbers of the pull request of this
phase): a killed worker's task was back in the queue 11 seconds after
`docker kill`; with a limit of 4 pages per second and four workers, the
smallest gap between two requests in the website's own log was 0.261
seconds, against a limit of 0.250. That was with a 90% margin; it is
now 85% (section 7.2).

## 5. The life of a URL

```mermaid
flowchart TD
    A["URL discovered or seeded"] --> B["Normalize URL"]
    B --> C{"Allowed host and depth?"}
    C -- no --> S1["not inserted"]
    C -- yes --> D{"Already a task in this crawl?"}
    D -- yes --> S2["nothing to do"]
    D -- no --> E["Insert task: pending"]
    E --> F{"Page limit reached?"}
    F -- yes --> SK1["skipped: limit"]
    F -- no --> G["Scheduler publishes: queued"]
    G --> H["Worker receives the message"]
    H --> I{"Claim succeeds? (state was queued)"}
    I -- no --> ACK1["ack and drop"]
    I -- yes --> J{"unfinished_deliveries over the limit?"}
    J -- yes --> DEAD["dead: in the dead-letter list"]
    J -- no --> K{"robots.txt known?"}
    K -- "fetch failed" --> R0["retry_wait: robots unavailable"]
    K -- yes --> L{"robots.txt allows the URL?"}
    L -- no --> SK2["skipped: robots"]
    L -- yes --> M{"Host paused or circuit open?"}
    M -- yes --> R1["retry_wait until the pause ends (a controlled exit)"]
    M -- no --> N["Wait for a token from the host's bucket"]
    N --> O["Fetch: HTTP or browser, per site configuration"]
    O --> P{"Result"}
    P -- "200 with content" --> Q["Check page: not found marker, noindex, canonical"]
    P -- "304 not modified" --> D1["done: not_modified"]
    P -- "301, 302, 307, 308" --> D2["done: redirected + new pending task for the target"]
    P -- "404 or 410" --> D3["done: missing"]
    P -- "401 or 403" --> DEAD2["dead: refused, never retried; counts toward the circuit breaker"]
    P -- "429 or 503" --> T["Pause the host for all workers (Retry-After, capped)"]
    P -- "timeout, connection error, 5xx, render proof missing" --> U["attempts + 1"]
    T --> U
    U --> V{"attempts over the limit?"}
    V -- yes --> DEAD
    V -- no --> R2["retry_wait: exponential backoff with jitter"]
    R0 --> W["Scheduler publishes when due"]
    R1 --> W
    R2 --> W
    W --> H
    Q -- "not found marker" --> D3
    Q -- "noindex" --> D4["done: no_document"]
    Q -- "canonical is another known URL" --> D5["done: alias"]
    Q -- ok --> X["Extract, clean, validate"]
    X -- invalid --> D6["done: rejected, reason logged"]
    X -- valid --> Y{"Content hash changed?"}
    Y -- no --> D7["done: unchanged"]
    Y -- yes --> D8["done: stored (new version)"]
    D7 --> Z["If a list page: insert pending tasks for its links"]
    D8 --> Z
    Z --> COMMIT["One transaction commits; then the URL joins the seen set"]
    D1 --> COMMIT
    D2 --> COMMIT
    D3 --> COMMIT
    D4 --> COMMIT
    D5 --> COMMIT
    D6 --> COMMIT
    COMMIT --> ACK2["ack"]
```

Two things the chart makes explicit:

- **A list page always yields its links**, whether or not its content
  changed. Otherwise an unchanged list page would hide its listings from
  the crawl.
- **List pages are never fetched conditionally**, so a 304 can only
  occur for a listing page of a static site.

## 6. A worker crashes mid-job

```mermaid
sequenceDiagram
    participant S as scheduler
    participant Q as rabbitmq
    participant W1 as worker 1
    participant W2 as worker 2
    participant R as redis
    participant D as postgres

    S->>D: task 42 is pending
    S->>Q: publish {task 42}, confirmed
    S->>D: task 42 becomes queued
    Q->>W1: deliver (not acknowledged)
    W1->>D: claim: queued to in_progress, token A, unfinished_deliveries = 1
    W1->>R: take a token for the host
    W1->>W1: fetching...
    Note over W1: docker kill worker 1
    Q-->>Q: connection lost, message requeued
    Q->>W2: deliver again
    W2->>D: claim fails: state is in_progress
    W2->>Q: ack and drop
    Note over R: worker 1's heartbeat expires
    S->>R: sweeper: worker 1 has no heartbeat
    S->>D: task 42 back to queued, token cleared
    S->>Q: publish {task 42}
    Q->>W2: deliver
    W2->>D: claim: queued to in_progress, token B, unfinished_deliveries = 2
    W2->>R: take a token for the host
    W2->>W2: fetch, extract, validate
    W2->>D: one transaction: check token B, fetch, raw body, version, links, task done, unfinished_deliveries = 0
    W2->>R: add URL to the seen set
    W2->>Q: ack
    Note over D: one fetch record, one version: nothing lost, nothing duplicated
```

Two variants:

- **Worker 1 died after its commit, before its acknowledgement.** The
  redelivered message finds task 42 `done` and is dropped.
- **Worker 1 was frozen, not dead, and wakes up after the sweeper gave
  the task to worker 2.** Its transaction checks token A, finds token
  B, and rolls back. Only worker 2's result is stored.

## 7. Politeness

### 7.1 robots.txt

- Fetched once per host and cached in Redis for 24 hours, so all workers
  use the same copy. The fetch is made by one worker at a time (a lock)
  and takes a token from the host's bucket like any request. It is
  recorded in `fetches`.
- Checked for **every** URL before it is fetched, with our own
  User-Agent, including the target of a redirect.
- No robots.txt (404): everything is allowed.
- Server error (5xx) or timeout on robots.txt: nothing is fetched from
  the host. The failure is cached for 5 minutes only, and the tasks wait
  in `retry_wait`; they are not skipped for good.
- 401 or 403 on robots.txt: treated as disallowed (conservative).
- A `Crawl-delay` for our agent or for `*` is read and used (7.2).

### 7.2 One rate limit per host, shared by all workers (D-024)

A token bucket per host lives in Redis.

- **Atomic:** one Lua script reads the bucket, refills it and takes a
  token. Two workers can never both take the last token.
- **One clock:** the script uses the time of the Redis server (`TIME`),
  not the worker's clock, so workers with different clocks agree.
- **Safety margin:** the bucket refills at 85% of the configured rate,
  so rounding and network delay cannot push the real rate above the
  limit. It was 90% at first; measured at the test site, jitter used
  about 60% of that margin, so it was widened before it could fail
  (D-048). The test stays strict: no gap under the limit itself.
- **Burst of one:** the bucket holds one token, so requests are spaced,
  not bunched.
- **Slower of the two:** the effective rate is the slower of the site's
  configured rate and its `Crawl-delay`.
- A worker that gets no token waits for the time the script returns,
  then asks again. It does not fetch.

With 8 workers and a limit of 1 request per second, the host gets at
most 1 request per second in total. Because each site has its own queue
and workers take from all queues, a worker waiting for one host's token
does not stop the other sites.

Default for the real sites: one page every 3 seconds per host. No site
states a limit, so this is our own conservative choice.

If Redis is emptied, a bucket starts full: at most one extra request.
A pause (7.3) is lost too; the next 429 sets it again.

### 7.3 Backoff and Retry-After

| Response | Action |
|----------|--------|
| 429, 503 | Retry. If `Retry-After` is present, **pause the whole host for every worker** for that time, capped at 10 minutes. Without it, pause for the backoff delay |
| Timeout, connection error, other 5xx, render proof missing | Retry with exponential backoff and full jitter: a random delay between 0 and `base × 2^attempts`, capped |
| 401, 403 | **Never retried.** The task goes to the dead-letter list with the reason; an admin may retry it by hand. The event counts toward the circuit breaker |
| 404, 410 | Not retried. `done: missing` |
| Other 4xx | Not retried. Dead-letter list |

A host pause is a Redis key with an expiry. Every worker checks it
before asking for a token.

### 7.4 Circuit breaker per host (D-024)

Failures per host are counted in Redis over a sliding window.

- **Closed:** normal.
- **Open:** after too many failures in the window (connection errors,
  5xx, 401, 403), the host is paused for all workers for a fixed
  cool-down. Its tasks wait in `retry_wait`; that is a controlled exit,
  so no counter grows.
- **Probe:** after the cool-down, one request is allowed. The permit is
  taken atomically, so only one worker probes. Success closes the
  circuit; failure opens it again.
- **Giving up:** after a set number of openings in a row, the scheduler
  marks the crawl `failed` with the reason and its remaining tasks
  `cancelled`. A blocked crawl ends; it does not wait for ever.

## 8. Fetching

### 8.1 Two fetchers, chosen per site

- **HTTP fetcher** for static sites. It does not follow redirects by
  itself.
- **Browser fetcher** for JavaScript sites. It blocks images, fonts and
  media to keep the load on the site low.

The site configuration names the fetcher. A page of a static site is
never opened in a browser.

### 8.2 Conditional requests: static sites, listing pages only (D-025)

For a listing page of a static site, the stored `ETag` and
`Last-Modified` are sent as `If-None-Match` and `If-Modified-Since`. A
304 means "unchanged": no download, no new version.

This is **not** done:

- for a JavaScript site, because the validators describe the empty
  application shell, which stays the same while the listings behind it
  change;
- for list pages, because the crawl must always read which listings a
  list page shows.

Finding of the P2 checks: neither iSOLD nor PBM sends `ETag` or
`Last-Modified`. On the real sites every re-crawl therefore relies on
the content hash. Conditional requests are still built and are shown
working against the local test site, which sends both headers.

### 8.3 The browser fetcher (D-025)

**Proof of rendering.** The fetcher does not wait a fixed time. For each
page type the configuration names two selectors: one that exists only
when the content has rendered (a listing card; the reference field of a
listing), and one that the site shows for a listing that no longer
exists. The fetcher waits for whichever appears first, up to a timeout.

| What appears | Result |
|--------------|--------|
| The content selector | The rendered HTML is stored |
| The "not found" selector | `done: missing` |
| Neither, before the timeout | The fetch **fails** and is retried. An empty shell is never stored as content |

The P2 checks showed why a fixed delay is wrong: one list page of
Confidence Real Estate needed more than 7 seconds before its listings
appeared.

**The page's own requests.** A rendered page loads its data with
requests of its own, to its own back end. The fetcher listens to their
responses. A 429, a 503, a 401 or a 403 on one of them is treated
exactly like the same status on the page itself: host pause,
`Retry-After`, circuit breaker.

**What the rate limit means here.** One token buys one page load. A page
load causes several requests (the shell, scripts, data). So for site B
the limit is "one page every 3 seconds", not "one request". The report
must say this plainly.

**Hosts.** The research found that the application reads its data from
a second host name of the same operator. We never call that host
ourselves; the page does, as it would for any visitor. Its robots.txt
is checked like any host's before the first crawl, and it is listed in
the site's configuration.

**What building it added (P6).**

- *The proof is the data, not the frame.* The rule names an element
  that holds the page's data and a list of values that must not be
  empty. On Confidence Real Estate the frame of a listing page, with
  an empty price element, is there at once; a list page shows grey
  placeholders for several seconds. Both were caught while saving
  pages and are kept as test fixtures.
- *Only allowed requests leave the browser.* Images, fonts and media
  are not requested. A request to a host that is not the site's own
  or one of its `page_request_hosts` is not sent (advertisements,
  trackers, maps). Nor is a request that the host's robots.txt
  disallows.
- *A missing listing.* Confidence answers the data request of a
  listing that does not exist with 400 and leaves the frame empty.
  The rule lists such statuses (`data_missing_statuses`); the task
  ends as `missing` instead of being retried.
- *Pagination without links.* Confidence paginates with buttons. The
  next list page is the same address with the page number increased
  (`next_page`). A number past the end shows page 1 again; the
  existing rule "a list page that brings nothing new ends the
  pagination" stops the crawl there.
- *Links are followed from list pages only*, and on Confidence only
  from cards that say "Rental". A listing page's "Similar
  Properties" mix sales in and are never followed.
- *One browser per page load.* Chromium is started and closed for
  each task. It costs about a second and leaves nothing behind: no
  cookies, no cache, no process.

### 8.4 URL normalization### 8.4 URL normalization

Lower-case scheme and host; default ports removed; fragment removed;
query parameters sorted; tracking parameters removed; only the
parameters the site configuration lists are kept; trailing slash made
consistent per site; percent-encoding normalized. The hash of the
normalized URL is the URL's identity everywhere.

### 8.5 Pages that are not what they seem

| Case | How it is recognised | What happens |
|------|----------------------|--------------|
| Soft 404 | Status 200 **and** the site's "not found" marker (a selector or text named in the configuration) | `done: missing` |
| Missing required fields | A listing page without a price block, title or reference, and no "not found" marker | A validation **reject**, never "missing". A broken selector must not look like a removed listing |
| `noindex` | `<meta name="robots">` or `X-Robots-Tag` with `noindex` | No document. Links are still followed unless `nofollow` is also present |
| `nofollow` | The same sources, with `nofollow` | Links are not followed |
| Canonical elsewhere | `<link rel="canonical">`, after normalization, is a **different known URL in the same language** | `done: alias`; no second document |
| Canonical unknown, or in another language | | Ignored; the page is treated as its own canonical |
| Redirect | 301, 302, 307, 308 | `done: redirected`; a new task is created for the target, which passes the host, robots.txt and rate checks like any URL. Chains are limited |
| Language variant | `hreflang` alternates | Section 8.6 |

Checked on the saved pages: iSOLD and PBM declare themselves as
canonical and carry no robots meta tag; Confidence declares
`index, follow` and no canonical.

### 8.6 Per-site configuration in one file (D-026)

All site knowledge lives in one YAML file, validated at start-up. Code
contains no site names and no selectors. Shape (selector values are set
in the phase that builds each extractor, from saved pages):

```yaml
sites:
  isold:
    name: iSOLD Real Estate
    fetcher: http
    allowed_hosts: [www.isoldrealestate.com]
    start_urls:
      - https://www.isoldrealestate.com/real-estate/lebanon/for-rent
    rate:
      pages_per_second: 0.33
    limits:
      max_pages: 1200          # above the expected 809, so a normal crawl is never capped
    conditional_requests: listing_only
    pagination:
      type: query_param
      param: page
    follow:
      list:
        - { selector: <listing card link>, to: listing }
        - { selector: <pagination link>,   to: list }
      listing: []              # links are stored, never followed
    languages: [en]
    not_found: { selector: <per site> }
    extract:
      listing:
        prefer_json_ld: true
        fields: { ... }

  confidence:
    name: Confidence Real Estate
    fetcher: browser
    allowed_hosts: [confidencerealestate.com]
    page_request_hosts: [<the application's data host>]
    start_urls:
      - https://confidencerealestate.com/all-properties?page=1&sortValue=2&saleOrRental=14
    keep_query_params: [page, sortValue, saleOrRental]
    conditional_requests: never
    render:
      list:    { wait_for: <listing card>,     not_found: <per site>, timeout_s: 30 }
      listing: { wait_for: <reference field>,  not_found: <per site>, timeout_s: 30 }
    limits:
      max_pages: 2000
    carry_from_list: [offer_type]   # the card states it; the page does not
    ...

  pbm:
    name: PBM Real Estate
    fetcher: http
    allowed_hosts: [pbm-leb.com]
    start_urls:
      - https://pbm-leb.com/en/rent
    languages: [en, ar]
    language_variants:
      from: hreflang
      allow: [ar]              # French is ignored
    ...
```

**Which links are followed.** Only links on list pages, and only those
matched by the named selectors. A listing page shows "similar
properties", some of them for sale; those links are stored and never
followed.

**The one exception: language variants.** For a site with
`language_variants`, a listing page's `hreflang` alternate in an allowed
language becomes a task. Nothing else is followed from a listing page.

**Depth.** Start URLs are depth 0. A pagination link keeps the depth. A
link from a list page to a listing adds 1. A language variant keeps its
listing's depth. So the crawl is two levels deep by construction, and
the page limit is what bounds it.

**Limits and completeness.** `max_pages` is set above the expected size.
A crawl that reaches it is flagged as capped and counts as incomplete
(data model, section 6).

Facts from the P2 checks that the configuration must handle:

- **iSOLD:** the rental list contains listings titled "for sale" that
  are also for rent ("also for rent: $1,700 / month"). A listing can
  carry two offers.
- **Confidence:** the rental filter works by URL (`saleOrRental=14`,
  1,466 results, 9 per page). The list card states "Rental" or "Sale";
  the listing page does not. No price period is stated anywhere.
- **PBM:** prices are per year; some listings say "Price on request";
  listings have Arabic and French variants; the structured data includes
  coordinates.

### 8.7 Full and incremental crawls

| | Full crawl | Incremental crawl |
|---|-----------|-------------------|
| List pages | All fetched | All fetched (this is how new and vanished listings are noticed) |
| Listing pages | All fetched | Fetched only if the listing is **new**, or its **card changed** since the last crawl, or it has not been fetched for a set number of days. On a static site with validators, a conditional request is sent |
| Feeds removal counting | Yes, if complete | No |
| Cost on the real sites | About 4,000 page fetches | About 300 list pages plus the changed listings |

"Card changed" compares a hash of the text of the listing's card on the
list page (title, price, size) with the hash stored at the last crawl.
This is how "re-crawls of changed pages only" works on sites that send
no validators.

## 9. From page to document

```mermaid
flowchart LR
    A["Fetch"] --> B["Raw body stored once per hash"]
    B --> C["Extract: structured data, selectors, rules"]
    C --> D["Clean: remove scripts, navigation, ads, contact details"]
    D --> E["Blocks: heading, paragraph, list, table"]
    E --> F["Validate against the schema"]
    F -- invalid --> G["Reject with a logged reason"]
    F -- valid --> H{"Hash differs from the current version?"}
    H -- no --> I["No new version"]
    H -- yes --> J["New version + links + place match"]
```

- **Extraction is a pure function of four inputs:** the raw body, the
  values carried from the list card, the site configuration and the
  extractor version. All four are stored with the fetch, so extraction
  can be repeated later (data model, section 9).
- **Order of trust for a field:** structured data in the page
  (JSON-LD), then a labelled field in the page, then a value carried
  from the list card. All three are "stated". Only when none exists may
  a rule infer the value, and then it is stored as **inferred**, with
  the rule's name (D-015).
- **No AI** is used anywhere in extraction or cleaning; only selectors,
  parsers and rules.
- **Contact details** are removed during cleaning from **every stored
  text**: blocks, title, location text, link text, and values copied
  from structured data (which carries `telephone` and `email` keys).
  Phone numbers are recognised in Western and Arabic-Indic digits.
  Links with `tel:`, `mailto:`, WhatsApp or Telegram targets are
  dropped and are not stored in the links table. The P2 checks found
  `tel:` and WhatsApp links on all three sites and `mailto:` links on
  two.
- **Change detection** hashes the cleaned content and the stable fields.
  Raw bytes are not compared, and volatile values such as "listed 3 days
  ago" or a view counter are left out of the hash, so they do not create
  a version on every crawl.

## 10. API

FastAPI, documented with OpenAPI at `/docs`. Every endpoint except
`/health` needs a token. Two roles: `admin` and `viewer`; an admin can
do everything a viewer can.

| Endpoint | Role | Purpose |
|----------|------|---------|
| `POST /auth/login` | public | Returns a signed token |
| `POST /crawls` | admin | Start a crawl of a site, `full` or `incremental`. Refused while that site has a crawl running |
| `GET /crawls`, `GET /crawls/{id}` | viewer | Progress, counts by task state, errors |
| `GET /pages/{id}/raw` | viewer (D-072) | Raw HTML and fetch details of the page's latest body, with contact details masked |
| `GET /documents`, `GET /documents/{id}` | viewer | Cleaned documents; filters by site, place, type, price; paginated |
| `GET /documents/{id}/versions` | viewer | Version history |
| `GET /search?q=` | viewer | Full-text search with highlighted snippets and a site filter |
| `GET /dlq`, `POST /dlq/{id}/retry` | admin | Failed jobs and retry |
| `GET /health` | public | Health, queue length, active workers |

Passwords are stored hashed. The first admin and viewer accounts are
created from environment variables at start-up.

`GET /pages/{id}/raw` is required by the brief. The page is stored as
the site served it, so it contains the agency's contact details. Since
D-064 the endpoint masks phone numbers, e-mail addresses and contact
links in what it returns; the stored page is not changed. It needed the
admin role from D-064 to D-072, and is a viewer endpoint again, as the
brief lists it. Raw HTML is never part of an export, and the report states
this.

### 10.1 What building it added (P7)

Recorded in decisions D-059 to D-061.

- **Three more endpoints:** `GET /sites` and `GET /places`, which the
  UI needs for its filters, and `GET /auth/me`. `GET /stats/rents`
  gives the median and the quartiles of the monthly asking rent per
  place and property type: the comparison this project is about.
- **Tokens:** JWT signed with HS256, valid for eight hours, no refresh
  token. Passwords are bcrypt hashes. A wrong username and a wrong
  password get the same answer.
- **The request rate cannot be changed through the API.** A crawl is
  started with a site, a mode and a page limit only.
- **Search:** two generated `tsvector` columns kept by PostgreSQL,
  each with a GIN index. The Arabic normalization is a database
  function applied to the stored text and to the query alike. Found
  words are marked by PostgreSQL with private-use characters; the API
  escapes the snippet and only then turns the marks into `<mark>`.
- **One property, two languages:** a listing with an English and an
  Arabic page is one search result and counts once in the rents.
- **Test catalogues** are marked in the sites file and stay out of the
  lists, the search and the rents unless asked for by name.
- **For the dashboard:** `GET /crawls/{id}` also returns the latest
  failed requests; `GET /dlq` returns the site, the URL, the reason
  and the attempts of each dead letter.

- **Raw pages and earlier versions (D-064):** see the paragraph above
  the table's notes; a one-off job removes contact details from
  versions stored under older rules, the one exception to versions
  never changing.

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

### 11.1 What building it added (P7)

Recorded in decision D-065. The views have addresses (`/login`, `/`,
`/search`, `/documents/{id}`), and the filters and the version shown
are part of the address. The rent table lives in the search view. The
dead letters are listed on the dashboard, with a retry button for
admins. The token is kept for the browser tab only. Snippets are
rendered from escaped text and `<mark>` elements, never as HTML of a
website. Text that comes from a website carries its own direction.

## 12. Delivery

- `docker-compose.yml` sets an explicit project name with the top-level
  `name:` key, so container, network and volume names do not depend on
  the folder name.
- Every setting comes from an environment variable. A clean checkout
  runs with **one command**, `docker compose up`, and no `.env` file,
  because the compose file gives each variable a default.
- Those defaults include a development password and a development
  signing key. They are named as such (`dev-only-…`), documented in
  `.env.example` as values that must be replaced outside a local demo,
  and the API logs a warning at start-up while they are in use. They
  are not secrets: they protect nothing but a local demo.
- Start order is enforced with health checks: `postgres`, `redis` and
  `rabbitmq` become healthy, `migrate` runs and exits, then `api`,
  `worker`, `scheduler` and `ui` start.
- RabbitMQ gets a fixed host name and a volume, so its queues survive a
  restart of the container. Workers run with an init process, so a
  killed worker leaves no orphan browser processes.
- The contact address in the User-Agent defaults to the repository URL,
  which is public. A contact e-mail can be set through `.env` only
  (D-009).

## 13. Local test site

A small web application in its own container (D-031). It is reachable
under several host names, so that one scenario cannot pause another:

| Host name | Serves | Site entry |
|-----------|--------|------------|
| `static.testsite` | Saved copies of real pages, with contact details replaced by invented ones; **a page with a real HTML `<table>`** (D-035); editable pages with `ETag` and `Last-Modified`; its own robots.txt with a disallowed path and a `Crawl-delay` | static, HTTP fetcher |
| `js.testsite` | A section that renders its listings in the browser | JavaScript, browser fetcher |
| `bench.testsite` | A generated catalogue of more than 500 listing pages with pagination, and a small fixed delay per page | static, high rate limit |
| `fail.testsite` | A fixed delay; a 429 with a short `Retry-After`; a 503; a page that fails N times then succeeds; a page that always fails; a page that returns 403 | static |

All failure scenarios of the brief are demonstrated against it, never
against the real sites.

## 14. Scaling

- **Benchmark (P10):** the same 500+ pages of `bench.testsite` with 1, 2
  and 4 workers; time and pages per minute per run. The crawl data is
  reset between runs, so each run does the same work. Each page costs a
  small fixed delay, so there is work to share out. The rate limit for
  the benchmark host is set above what four workers can do, and then the
  expected ceilings are the scheduler's publishing loop and the
  database. A second series with the limit set low shows the other
  ceiling: the per-host limit itself, where more workers change
  nothing. Explaining both is what the brief asks for.
- **Autoscaling (bonus):** the `autoscaler` service reads the queue
  length from RabbitMQ and scales the `worker` service between a minimum
  and a maximum, with a cool-down. It is off by default, because it
  needs access to the Docker socket. It is built last.

## 15. To prove by test

These points are designed but not yet proven. Each gets a test in the
phase named.

| Point | Risk | Phase |
|-------|------|-------|
| Celery settings behave as section 4.4 says on the pinned versions | In particular what Celery does with a message when a job hits its time limit; the design does not depend on it, because the sweeper recovers the task, but the wording must match reality | P5 |
| A killed worker's task is running again within about 20 seconds | Heartbeat expiry and sweeper interval | P5 |
| Rate limit holds with several workers | The Lua script must be measured, not assumed | P5 |
| Two workers never store one task twice | The lock-token check | P5 |
| Render-proof and "not found" selectors for Confidence Real Estate | Not chosen yet; they come from saved rendered pages. How the site shows a removed listing has not been seen | P6 |
| Observing the page's own requests in the browser fetcher | Which statuses the data host returns under load is unknown | P6 |
| "Not found" marker per static site | Each site's page for a removed listing has not been seen yet | P4 |
| Removal after several missing crawls | Needs several crawls; shown on the test site | P7 |
| Arabic search: `simple` with our normalization, against PostgreSQL's own `arabic` configuration | Which finds more of what users type | P8 |
| Highlighted snippets for Arabic terms that matched after normalization | The headline function works on the original text | P8 |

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
| 1.5 | Unit tests on saved HTML: URL normalization, robots, change detection, cleaning | Sections 8.4, 7.1, 9, 13 | P4, P7 |
| 2.1 | HTTP and headless fetching, chosen per site | Section 8.1 | P4, P6 |
| 2.1 | HTML parsing library | Section 2 | P4 |
| 2.1 | URL normalization, shared seen set, limits | Sections 8.4, 4.7, 4.2, 8.6 | P4, P5 |
| 2.2 | robots.txt before every fetch | Section 7.1 | P4 |
| 2.2 | Per-domain rate limit shared by workers | Section 7.2 | P5 |
| 2.2 | Backoff with jitter; `Retry-After` | Section 7.3 | P5 |
| 2.3 | Content hash; skip known content | Section 9; data model 3, 4 | P7 |
| 2.3 | Only changed pages create versions; `ETag` / `Last-Modified` | Sections 8.2, 8.7, 9 | P7 |
| 3.1 | Job queue justified | Section 2, D-018 | P2, P5 |
| 3.1 | Stateless worker containers | Section 3 | P5 |
| 3.1 | Idempotent writes | Sections 4.3; data model 10 | P5, P7 |
| 3.2 | Worker killed mid-task | Section 6 | P5, P10 |
| 3.2 | Network timeout | Section 7.3 | P5, P10 |
| 3.2 | Throttling (429) | Section 7.3 | P5, P10 |
| 3.2 | URL that always fails goes to the dead-letter queue | Sections 4.5, 4.8 | P5, P10 |
| 3.2 | Dead-letter queue with URL, error, attempts; admin retry | Section 4.8; data model 2 | P5, P8 |
| 3.3 | Benchmark with 1, 2, 4 workers | Section 14 | P10 |
| Bonus | Autoscaling on queue length | Section 14 | P10 |
| 4 | Raw HTML, status, fetch time | Data model 3 | P7 |
| 4 | Cleaning that keeps structure as blocks | Section 9; data model 4 | P7 |
| 4 | Schema validation; rejects with a logged reason | Section 9; data model 4 | P7 |
| 4 | Site-specific fields | Data model 5 | P7 |
| 4 | Tables or PDFs | Tables (D-035): data model 4; a real HTML table on the test site, section 13 | P7 |
| 4 | Versioning; removed pages marked, not deleted | Data model 4, 6 | P7 |
| 4 | Links (source, target, text) for every page | Data model 7 | P7 |
| 5 | API with OpenAPI, two roles, endpoints, full-text search | Section 10; data model 9 | P8 |
| 6 | UI: login, dashboard, search, document page | Section 11 | P9 |
| Report | Diagrams: architecture, URL flow, crash sequence | Sections 3, 5, 6 | P11 |
| Video | Incremental re-crawl with a version history | Section 8.7; data model 4 | P7, P11 |
| Deliverables | Export of 100+ documents per site, one with several versions | Data model 11 | P11 |

## 17. What the independent review changed

A second reviewer (a sub-agent that had not written the design) read the
first draft against the brief and reported 24 findings. This is what
changed; the full list is in decision D-034.

| Finding | Change |
|---------|--------|
| The delivery counter also counted deferrals, so a paused host would have sent a whole crawl to the dead-letter list | The counter is reset on every controlled exit (4.5) |
| Duplicate messages could run a task twice or ignore a backoff | A task is claimed by one conditional update and written under a lock token (4.3) |
| New tasks could be stored without a message, or published before they were stored | Only the scheduler publishes; new tasks start as `pending` (4.2) |
| Retrying a dead letter collided with the unique key | Retry resets the same task (4.8) |
| Celery's default of one process per core | Concurrency fixed at 1 per container (3, 4.4) |
| Unchanged or 304 list pages enqueued no listings | List pages always yield their links and are never fetched conditionally (5, 8.2) |
| A broken selector would have looked like removed listings | Missing fields are a reject; "missing" needs a positive sign (8.5) |
| Incremental crawls were not defined | Section 8.7 |
| Some outcomes had no state; a blocked host never ended | Outcomes of `done`; the crawl fails after repeated circuit openings (4.1, 7.4) |
| A removed listing on the JavaScript site would have been retried for ever; the page's own requests were invisible | Two selectors; response listener (8.3) |
| Redirects were followed before robots.txt was checked | Redirects become new tasks (8.5) |
| `noindex` stopped link following; canonical handling could drop pages | Section 8.5 |
| A robots.txt error was cached for 24 hours and skipped tasks for good | 5 minutes, and `retry_wait` (7.1) |
| One queue made every worker wait for one host | One queue per site (4.4) |
| Test-site scenarios would have paused each other | Separate host names (13) |
| Extraction was not a pure function of the raw body alone | Carried values are a stored input (9) |
| Language variants contradicted "nothing is followed from a listing" | Named exception (8.6) |
| "PostgreSQL has no Arabic stemmer" | Corrected; see data model, section 9 |
