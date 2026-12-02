# Rate limit on a busy machine

**Question (prompt log entries #28 and #30).** Two runs of the
rate-limit scenario on 2 December, on a busy laptop, saw two requests
arrive 0.249 s and 0.248 s apart, against a limit of one request every
0.250 s. Is the limiter wrong, would a wider safety margin (0.80
instead of 0.85) fix it, or is something else at play?

**Answer.** The limiter spaces the requests correctly every time. The
short gaps appear between the worker and the website: a request that
takes longer than usual to reach the site, followed by one that does
not, arrive closer together than they were sent. A wider margin made
the shortest gap rise, but not above 0.250 s, so the margin stays at
0.85 (Mariam's rule in entry #30).

## How it was measured

`scripts/measure_rate.py` runs the rate-limit crawl of the test site
(63 requests, limit 4 per second, four workers) and takes two times
for every page request:

- **sent**: when the worker starts the request, right after it got its
  token (`fetches.fetched_at`);
- **arrived**: when the test site receives it (the site's own log).

All containers run on the same Docker virtual machine and read the
same kernel clock, so the two times are comparable: this is not jitter
between two clocks.

Ten runs with the margin at 0.85, then ten at 0.80, on 2026-12-02
between 22:24 and 22:34, each while four other containers kept a
processor busy. The raw results are in
[`rate-limit-runs.jsonl`](rate-limit-runs.jsonl), one line per run, in
that order.

The field `margin` in those lines reads 0.85 everywhere: it is the
setting of the container that ran the script, not of the workers. The
workers' margin shows in the gaps when sent: about 0.294 s for 0.85
(1 / (4 × 0.85)), about 0.3125 s for 0.80.

## Results

| | Margin 0.85 | Margin 0.80 |
|---|---|---|
| Smallest gap when **sent**, ten runs | 0.289 to 0.294 s | 0.306 to 0.313 s |
| Smallest gap when **arrived**, ten runs | 0.136, 0.236, 0.239, then 0.270 to 0.281 s | **0.250**, then 0.262 to 0.300 s |
| Runs with an arrival gap below 0.250 s | 3 of 10 | 0 of 10 (one exactly 0.2500) |
| Mean gap when arrived | 0.308 s | 0.337 s |
| Longest time from sent to arrived, in a run | up to 93.5 ms | up to 92.9 ms |
| Usual time from sent to arrived (median) | about 10 ms | about 10 ms |

Every short arrival gap has the same shape: the first request of the
pair took long to arrive (73 to 94 ms), the second took the usual 10
to 30 ms. For example, at 0.80 the gap of 0.250 s was sent 0.313 s
apart, with delays of 75.6 ms and 12.1 ms.

The 0.136 s gap of the first run is the same effect, stronger: two
requests overtook each other on their way (their delays computed in
send order come out negative), which only happens when one request is
held back far longer than the other.

## Reading

- The limiter is right: sent gaps never fell below the token spacing,
  apart from a few milliseconds of the worker's own timing.
- The website can see a gap shorter than the limit when the machine
  is so busy that one request is held up for 50 to 100 ms before it
  leaves or before the website handles it. A margin can only absorb
  delays smaller than itself: 0.85 leaves 44 ms, 0.80 leaves 63 ms,
  and the delays seen reach 94 ms.
- On the real websites this matters little: their limits are one
  request every 3 or 4 seconds, with margins of 0.53 to 0.71 s, ten
  times the delays seen here.
- The rate itself was never above the limit in any run.

## What changed

Nothing in the limiter or its margin. The scenario that checks the
smallest arrival gap stays as it is and can fail on a very busy
machine; this document is the explanation of such a failure.
