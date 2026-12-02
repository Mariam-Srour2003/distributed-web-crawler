# Benchmark: one, two and four workers

Run on 2026-12-02 at 21:29 with `scripts/benchmark.sh`, on Mariam's
laptop (Windows 11, Docker Desktop), on the test stack.

**What was crawled.** The large catalogue of the local test site:
200 pages per run (list pages and listings), each answered after 0.5
seconds, as a real website takes time to answer. The site's rate
limit was lifted for these crawls only (`--rate 1000`), so that the
workers, not the limit, set the pace. Times are taken from the
database: from the first to the last page fetched.

| Workers | Pages per second, three runs | Median | Speed-up | Per worker |
|--------:|------------------------------|-------:|---------:|-----------:|
| 1 | 1.73, 1.74, 1.76 | 1.74 | 1.0× | 1.74 |
| 2 | 3.35, 3.37, 3.39 | 3.37 | 1.9× | 1.69 |
| 4 | 5.98, 6.26, 6.59 | 6.26 | 3.6× | 1.57 |

**Reading.**

- One worker handles one page at a time. A page costs 0.5 s of waiting
  for the website plus about 0.07 s of our own work (claim, parse,
  store), so one worker reaches 1.74 pages per second out of 2.
- Two workers almost double it. Four workers give 3.6 times one
  worker: each worker loses about 10%, because they share one
  database, one Redis and one laptop's processors, and the scheduler
  publishes in ticks of one second.
- On the real websites the rate limit sets the pace, not the workers:
  one page every 3 seconds (iSOLD, PBM) or 4 seconds (Confidence). More
  workers would not make a polite crawl of one site faster; they let
  several sites be crawled at once, and they keep a crawl going when a
  worker dies.

**Not measured.** More than four workers; the browser worker (its
pace is set by Chromium and the site, about 8 to 30 seconds per page on
Confidence); a machine other than the laptop.
