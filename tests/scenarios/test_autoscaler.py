"""The autoscaler, watched from outside: worker heartbeats and /health.

Marked slow: they wait for real scaling steps, so they run apart from
the suite, on a stack started with short autoscaler timings:

    AUTOSCALE_TARGET_SECONDS=60 AUTOSCALE_UP_COOLDOWN_SECONDS=10 \\
    AUTOSCALE_DOWN_COOLDOWN_SECONDS=20 docker compose up -d --scale worker=1
    docker compose run --rm scenarios pytest tests/scenarios/test_autoscaler.py -m slow -s

The test site's large catalogue answers every page after 0.5 s, as a
real site takes time to answer (scripts/benchmark.sh sets the same).
"""

import time

import httpx
import pytest

from crawler.cli import wait_for_crawl
from crawler.core.crawls import start_crawl

pytestmark = pytest.mark.slow

API = "http://api:8000"
TESTSITE = "http://testsite:8000"


def health() -> dict:
    return httpx.get(f"{API}/health", timeout=10).json()


def workers_now(system) -> int:
    return sum(1 for name in system.coordinator.alive_workers() if name)


def static_state() -> dict:
    return health()["autoscaler"].get("worker", {})


@pytest.fixture
def autoscaling(system):
    client = system.coordinator.redis
    httpx.post(f"{TESTSITE}/__bench_delay", params={"seconds": 0.5}, timeout=10).raise_for_status()
    client.set("autoscaler:enabled", "1")
    yield system
    client.set("autoscaler:enabled", "0")
    httpx.post(f"{TESTSITE}/__bench_delay", params={"seconds": 0}, timeout=10)


def wait_for(condition, timeout: float, every: float = 2.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = condition()
        if value:
            return value
        time.sleep(every)
    return None


def test_a_large_crawl_grows_the_workers_to_the_maximum_and_back(autoscaling):
    started = time.monotonic()
    timeline = []

    def note(label):
        state = static_state()
        timeline.append(
            (round(time.monotonic() - started), label, state.get("current"), state.get("desired"))
        )

    crawl_id = start_crawl("testsite_bench", rate=1000)
    note("crawl started")

    grown = wait_for(lambda: static_state().get("current", 0) >= 4, timeout=150)
    note("at the maximum" if grown else "did not reach the maximum")
    assert grown, timeline
    assert "backlog" in static_state()["decision"]

    summary = wait_for_crawl(crawl_id, 600)
    note("crawl ended")
    assert summary["status"] == "completed"
    assert summary["by_state"].get("done", 0) >= 600

    shrunk = wait_for(lambda: static_state().get("current") == 1, timeout=300)
    note("back to the minimum" if shrunk else "did not shrink")
    print("\ntimeline (seconds, event, current, desired):")
    for row in timeline:
        print("  ", row)
    assert shrunk, timeline


def test_a_site_with_a_low_rate_limit_gets_no_more_workers_than_useful(autoscaling):
    # 2 pages per second at most, 0.5 s a page: one worker keeps up.
    crawl_id = start_crawl("testsite_bench", rate=2, max_pages=150)

    capped = wait_for(lambda: static_state().get("capped_by_rate_limit"), timeout=90)
    state = static_state()
    assert capped, state
    assert state["desired"] == 1
    assert "rate limits make only 1 useful" in state["decision"]
    # It stays there while the backlog lasts.
    for _ in range(6):
        time.sleep(5)
        assert static_state()["current"] == 1
    wait_for_crawl(crawl_id, 300)
