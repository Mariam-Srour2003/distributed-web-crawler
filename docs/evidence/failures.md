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
