# Benchmark: one, two and four workers

Run on 2026-12-02 from 23:39 to 00:08 with `scripts/benchmark.sh`, on
Mariam's laptop (Windows 11, Docker Desktop), on the test stack. The
raw output is in [`benchmark-runs.txt`](benchmark-runs.txt).

**What was crawled.** The whole large catalogue of the local test
site: the same 624 pages in every run (24 list pages and 600
listings), each answered after 0.5 seconds, as a real website takes
time to answer. The site's rate limit was lifted for these crawls only
(`--rate 1000`), so that the workers, not the limit, set the pace.
Times are taken from the database: from the first to the last page
fetched.

![Pages per minute with 1, 2 and 4 workers](benchmark.svg)

| Workers | Time for 624 pages, three runs | Pages per minute, three runs | Median pages per minute | Speed-up | Per worker |
|--------:|--------------------------------|------------------------------|------------------------:|---------:|-----------:|
| 1 | 351.3 s, 348.9 s, 349.1 s | 106.4, 107.1, 107.1 | 107.1 | 1.00× | 107 |
| 2 | 179.5 s, 175.4 s, 176.7 s | 208.2, 213.0, 211.5 | 211.5 | 1.98× | 106 |
| 4 | 90.9 s, 89.9 s, 89.7 s | 411.2, 415.8, 416.7 | 415.8 | 3.88× | 104 |

**Reading.**

- One worker handles one page at a time. A page costs 0.5 s of waiting
  for the website plus about 0.06 s of our own work (claim, parse,
  store), so one worker reaches 107 pages per minute out of 120.
- Two workers double it. Four workers give 3.88 times one worker: each
  worker loses about 3%, because they share one database, one Redis
  and one laptop's processors.
- **Where the speed-up stops growing.** The workers spend most of
  their time waiting for the website, so adding workers scales almost
  linearly as long as three things hold:
  1. *The website's rate limit.* On a real site it caps the pace, not
     the workers: one page every 3 seconds (iSOLD, PBM) or 4 seconds
     (Confidence). One worker already reaches that, so more workers do
     not crawl one polite site faster; they crawl several sites at
     once and keep a crawl going when a worker dies.
  2. *The shared services.* Every page is one claim, a few writes and
     a token from Redis. The per-worker loss grows from 1% (two
     workers) to 3% (four); with many more workers PostgreSQL and the
     laptop's processors would become the limit.
  3. *The queue's tick.* The scheduler publishes jobs once a second,
     up to 500 at a time; that is far above 7 pages per second, so it
     is not the limit here.
- An earlier run of 200 pages (2 December, 21:29) gave 1.74, 3.37 and
  6.26 pages per second: slightly worse scaling, because the start and
  the end of a short crawl weigh more. The brief asks for 500+ pages;
  this run of 624 replaces it.

**Not measured.** More than four workers; the browser worker (its
pace is set by Chromium and the site, about 8 to 30 seconds per page on
Confidence); a machine other than the laptop.
