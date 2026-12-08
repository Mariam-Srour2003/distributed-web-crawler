# Failures, shown

Each section is one failure, how it was caused, and what the system did,
with the real output. The design behind it is in
[`architecture.md`](../architecture/architecture.md), sections 4 to 7.

The scenario suite (`tests/scenarios/`) checks most of this on every
push in CI. The two kills need a real `docker kill`, so they are
scripts, run by hand on 2026-12-02 on a stack with two workers and two
browser workers.

## 1. A worker is killed in the middle of a page

```sh
scripts/scenario-kill-worker.sh
```

The test site has a page that answers after 12 seconds. The script
starts a crawl, waits until a worker holds that page, and kills the
worker's container.

```text
[18:39:53] task 8746 is in progress on worker@626ba9652eb7
[18:39:56] docker kill 626ba9652eb7

--- the task
state: done, outcome: stored, finished by: worker@f3e02d6f476c, attempts: 0, unfinished deliveries: 0
--- what the sweeper did
2026-12-02 18:40:13,910 crawler.scheduler sweeper recovered 1 task(s): [(8746, 'testsite_slow')]
--- results stored for the task (expected: 1)
fetch 1: HTTP 200, body stored: true
--- pages stored for its URL (expected: 1)
1
--- how often the website was asked for the page (expected: 2)
2
--- time from the kill to the finished task
31.4 seconds (the page itself takes 12)
--- the crawl
status: completed | by state: {'done': 2} | open dead letters: 0

RESULT: recovered. The task finished on another worker with exactly one stored result.
```

The dead worker's heartbeat stopped; after its time to live the
sweeper gave its task back to the queue; another worker claimed it
with a new lock token. The dead worker had stored nothing, because
nothing is written before the answer is complete.

## 2. A browser worker is killed while Chromium loads a page

```sh
scripts/scenario-kill-browser-worker.sh
```

The JavaScript catalogue of the test site has a listing whose frame
appears two seconds before its data. The script kills the browser
worker that is loading it; the worker and its Chromium die together.

```text
[18:38:20] task 8744 is in progress on worker@007cb4725713
[18:38:22] docker kill 007cb4725713

--- the task
state: done, outcome: unchanged, finished by: worker@d4ab65b9b5fc, attempts: 0, unfinished deliveries: 0
--- what the sweeper did
2026-12-02 18:38:39,047 crawler.scheduler sweeper recovered 1 task(s): [(8744, 'testsite_js')]
--- results stored for the task (expected: 1)
fetch 1: HTTP 200, body stored: true
--- pages stored for its URL (expected: 1)
1
--- how often the website was asked for the page (expected: 2)
2
--- time from the kill to the finished task
27.8 seconds (the page shows its data after 2 seconds)
--- the crawl
status: completed | by state: {'dead': 1, 'done': 13} | open dead letters: 1

RESULT: recovered. The task finished on another worker with exactly one stored result.
```

"unchanged": this listing had been stored by an earlier crawl and said
the same. The open dead letter is item 11 of the catalogue, whose data
never arrives, on purpose.

The first run of this script reported "NOT as expected" although the
task had recovered: the script accepted only the outcome "stored". It
now accepts "unchanged" too. The second run is the one above.

## 3. The whole engine goes down: a real crash

Not planned. On 2026-12-02 Docker Desktop crashed at about 09:00 (a
stale socket file in its run directory) while crawl 83, the full crawl
of Confidence Real Estate, was running with two browser workers.
PostgreSQL, Redis, RabbitMQ, the scheduler and every worker were gone
until Mariam restarted Docker Desktop at 18:56.

What the database shows afterwards:

| | |
|---|---|
| Last page load before the crash | 09:00:47 |
| First page load after the restart | 18:56:58, with no command from anyone |
| Tasks done before the crash | 763 |
| Tasks unfinished at the crash (4661 to 4665) | 5: all delivered again and finished |
| Tasks in the crawl / distinct URLs | 825 / 825 at that time: nothing ran twice |
| Stored results for each of the five | exactly one |

Four of the five needed one page load after the restart. The fifth,
list page 78, did not render within 30 seconds twice and succeeded at
the third load: an ordinary retry.

Why: the tasks live in PostgreSQL, not in the queue. After the
restart the scheduler published again what was not finished; a task
whose worker had vanished was recovered by the sweeper; a worker can
only finish a task it has claimed. RabbitMQ lost nothing that
mattered, because it only carries task numbers.

Not shown by this event: a page load that was half done at the moment
of the crash. No fetch record is written before the answer, so it
leaves nothing behind; sections 1 and 2 show that case on purpose.

## 4. Retries, dead letters, a throttling website, a host that fails

These run in the scenario suite on every push:

| Scenario | File |
|---|---|
| A page that fails five times goes to the dead-letter list; a 403 is never retried | `test_politeness_and_failures.py` |
| A 429 pauses the whole host for every worker | `test_politeness_and_failures.py` |
| An admin retries a dead letter, through the API too | `test_politeness_and_failures.py`, `test_api.py` |
| The circuit breaker opens, closes and lets one probe through | `test_politeness_and_failures.py` |
| Two messages for one task: only one worker gets it | `test_claims.py` |
| A browser page whose frame appears before its data is not stored | `test_javascript.py` |
| A throttled data request of a page pauses the host | `test_javascript.py` |

## 5. Phase 2 (P13): the kill scripts again, and an embed worker killed

Run on 2026-12-08, on a throwaway project (`lr-p13`) set up as in CI:
- the fake model provider, with the test sites indexed;
- the browser image with only the Chromium headless shell
  (`--only-shell`).

All 76 scenarios passed, and the four kill scripts below.

**Browser worker** (`scenario-kill-browser-worker.sh`).
- **First run:** it did not test what it should. The worker had just
  deferred the task (a rate-limit wait, a controlled exit) 0.3 s before
  `docker kill`, so it was killed while idle. The task finished anyway.
- **Second run:** killed while loading. The sweeper recovered the task
  14 s after the kill; another worker finished it (`done/unchanged`).
  One stored result; the site was asked twice; 20.0 s from the kill to
  the finished task. `--only-shell` changed nothing.

**HTTP worker** (`scenario-kill-worker.sh`). Recovered: one stored
result, the page asked twice, 27.1 s.

**Autoscaler** (`scenario-kill-autoscaler.sh`).
- **First run:** "NOT as expected", 4 workers after the kill where 3
  were expected. The script had counted while the autoscaler was still
  starting the last container of one step (three containers created at
  10:46:56–57, counted at 10:46:58). No container was created after
  the kill.
- **The fix:** the script now counts once the number has been steady
  for 6 seconds.
- **Second run:** 4 workers before, 4 after; 624 pages, each fetched
  once; the autoscaler resumed with the lease.

**Embed worker** (`scenario-kill-embed-worker.sh`, new). A slow fake
model (1.5 s per call, one chunk per call). One listing gets twelve
new notes; its embed job (`small` setting) has 26 distinct chunks. The
worker is killed in the middle of its fifth call.

```text
[11:29:53] docker kill 4c63a4a2aad8 (worker@4c63a4a2aad8), after 4 stored batches

--- the job
state: done, outcome: embedded, finished by: worker@97364b0cf266, attempts: 0
  detail: embedded 20, cache hits 6, calls 20, model fake:embed-1024
--- what the sweeper did
2026-12-08 11:30:04,305 crawler.scheduler sweeper recovered 1 pipeline job(s): [(1024, 'embed')]
--- chunks of the job with a vector (expected: 26 of 26, nothing lost)
26 of 26
--- the job's model calls
24 chunks in 24 calls: 4 before the kill, 20 after;
the other 2 were cache hits (texts embedded by the version's other embed job)
--- every embedded text stored once and counted once (expected: the two numbers equal)
new vectors: 31, items counted by model calls: 31
--- vectors per chunk text (expected: 1 for each)
most vectors for one text: 1
--- time from the kill to the finished job
44.0 seconds

RESULT: recovered. Another embed worker finished the job; nothing lost, nothing embedded twice.
```

- The 4 batches stored before the kill were not sent again: they are
  4 of the second worker's 6 cache hits.
- The batch in flight at the kill was sent again, because its first
  result was never stored; it was stored and counted once.
- **An earlier version of this check failed** ("counted 25 of 26"). It
  compared the job's own calls with all of its chunks. But a chunk
  that the version's other embed job had already embedded is rightly a
  cache hit. The check now compares new vectors with counted items
  over all jobs.
