"""Where do short gaps between two requests come from?

Runs the rate-limit crawl of the test site (testsite_loop, 63 requests,
limit 4 per second) and compares two clocks for every request:

- sent:    when the worker started the request, after it got its token
           (`fetches.fetched_at`, the worker's clock);
- arrived: when the test site received it (the site's own log).

All containers run on the same Docker virtual machine and read the same
kernel clock, so the two times are comparable. If the smallest gap is
too short only on arrival, the time was lost between the worker and the
website (scheduling, the network stack, the web server), not by the
rate limiter.

Usage, inside the running system (scenarios image):
    docker compose run --rm --no-deps scenarios python scripts/measure_rate.py
"""

import itertools
import json
import statistics
import sys

import httpx
from sqlalchemy import select

from crawler.cli import wait_for_crawl
from crawler.core import models as m
from crawler.core.coordination import Coordinator
from crawler.core.crawls import start_crawl
from crawler.core.db import session_scope
from crawler.core.settings import get_settings

TESTSITE = "http://testsite:8000"
RATE = 4.0


def main() -> None:
    coordinator = Coordinator()
    httpx.post(f"{TESTSITE}/__reset", timeout=10).raise_for_status()
    for pattern in ("bucket:*", "pause:*", "breaker:*", "robots:*", "seen:*"):
        keys = list(coordinator.redis.scan_iter(pattern))
        if keys:
            coordinator.redis.delete(*keys)

    crawl_id = start_crawl("testsite_loop", rate=RATE)
    wait_for_crawl(crawl_id, 180)

    log = httpx.get(f"{TESTSITE}/__log", params={"host": "loop.testsite"}, timeout=10).json()
    arrived = sorted(entry["at"] for entry in log)
    with session_scope() as session:
        sent = sorted(
            row.timestamp()
            for row in session.scalars(
                select(m.Fetch.fetched_at).where(
                    m.Fetch.crawl_id == crawl_id, m.Fetch.purpose == "page"
                )
            )
        )

    def gaps(times: list[float]) -> list[float]:
        return [later - earlier for earlier, later in itertools.pairwise(times)]

    # The robots.txt request is in the site's log but is not a page fetch.
    pages = sorted(entry["at"] for entry in log if not entry["path"].endswith("robots.txt"))
    arrival_gaps, send_gaps = gaps(pages), gaps(sent)
    # Delay from sending to arriving, request by request, in send order.
    delays = [arrive - start for start, arrive in zip(sent, pages, strict=False)]
    shortest = arrival_gaps.index(min(arrival_gaps))
    print(
        json.dumps(
            {
                "margin": get_settings().rate_safety_margin,
                "workers": len(coordinator.alive_workers()),
                "requests_arrived": len(arrived),
                "min_gap_with_robots": round(min(gaps(arrived)), 4),
                "min_gap_sent": round(min(send_gaps), 4),
                "min_gap_arrived": round(min(arrival_gaps), 4),
                "mean_gap_arrived": round(statistics.mean(arrival_gaps), 4),
                "delay_send_to_arrival_ms": {
                    "min": round(min(delays) * 1000, 1),
                    "median": round(statistics.median(delays) * 1000, 1),
                    "max": round(max(delays) * 1000, 1),
                },
                "limit_gap": 1 / RATE,
                # The two requests around the shortest arrival gap.
                "shortest_at_request": shortest + 1,
                "its_send_gap": round(send_gaps[shortest], 4),
                "delays_around_it_ms": [
                    round(delays[shortest] * 1000, 1),
                    round(delays[shortest + 1] * 1000, 1),
                ],
            }
        )
    )


if __name__ == "__main__":
    sys.exit(main())
