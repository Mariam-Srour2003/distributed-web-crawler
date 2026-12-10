"""Scenario tests run against the real system: the containers must be up.

    docker compose up -d --build --scale worker=2
    docker compose run --rm scenarios

They start real crawls of the local test site and then check three
things: the database, Redis, and above all the test site's own request
log. What a website saw is the proof of how the crawler behaved.
"""

import itertools
import time
from collections import Counter

import httpx
import pytest
from sqlalchemy import delete, select, text, update
from sqlalchemy.exc import OperationalError

from crawler.cli import wait_for_crawl
from crawler.core import models as m
from crawler.core.coordination import Coordinator
from crawler.core.crawls import start_crawl
from crawler.core.db import session_scope

TESTSITE = "http://testsite:8000"
FORGET_ATTEMPTS = 4
TRANSIENT_KEYS = ("bucket:*", "pause:*", "breaker:*", "robots:*", "seen:*")


class SiteLog:
    """The test site's record of the requests it received."""

    def __init__(self, entries: list[dict]):
        self.entries = sorted(entries, key=lambda entry: entry["at"])

    def paths(self) -> Counter:
        return Counter(
            entry["path"] + ("?" + entry["query"] if entry["query"] else "")
            for entry in self.entries
        )

    def gaps(self) -> list[float]:
        """Seconds between each request and the one before it."""
        times = [entry["at"] for entry in self.entries]
        return [later - earlier for earlier, later in itertools.pairwise(times)]

    def times_of(self, path: str) -> list[float]:
        return [entry["at"] for entry in self.entries if entry["path"] == path]

    def user_agents(self) -> set[str]:
        return {entry["user_agent"] for entry in self.entries}


class System:
    def __init__(self):
        self.coordinator = Coordinator()

    def reset(self) -> None:
        """Forget what earlier scenarios left behind.

        Worker heartbeats are kept: without them the sweeper would take
        running tasks for abandoned ones.
        """
        httpx.post(f"{TESTSITE}/__reset", timeout=10).raise_for_status()
        for pattern in TRANSIENT_KEYS:
            keys = list(self.coordinator.redis.scan_iter(pattern))
            if keys:
                self.coordinator.redis.delete(*keys)

    def quiet(self, site_key: str, timeout: float = 90) -> bool:
        """Wait until no pipeline job of the site's documents is still to be done.

        A crawl ends before the pipeline has finished with its pages:
        the `index`, `embed` and `extract` jobs of the last documents
        may still be running. Returns whether they all ended in time.
        """
        waiting = text(
            "SELECT count(*) FROM pipeline_jobs j JOIN documents d ON d.id = j.document_id "
            "WHERE d.site_key = :site AND j.state = ANY(:active)"
        )
        deadline = time.monotonic() + timeout
        while True:
            with session_scope() as session:
                left = session.execute(
                    waiting, {"site": site_key, "active": list(m.ACTIVE_STATES)}
                ).scalar()
            if not left:
                return True
            if time.monotonic() > deadline:
                return False
            time.sleep(0.5)

    def forget(self, site_key: str) -> None:
        """Delete what earlier scenarios stored about a site.

        Pages take their documents, versions, links and events with
        them. Places that were learned from the site are removed too.

        The pipeline is given time to finish with the site first
        (`quiet`). Deleting the pages while a pipeline job of one of
        their documents is being written takes the same rows in the
        other order, and PostgreSQL ends one of the two as a deadlock:
        that was an error of this cleanup in one full run of P16. If a
        scenario left jobs that never end, the wait runs out and the
        delete is tried again after a deadlock, which the database has
        then already resolved by ending this transaction.
        """
        self.quiet(site_key)
        for attempt in range(1, FORGET_ATTEMPTS + 1):
            try:
                self._forget(site_key)
                return
            except OperationalError as error:
                if "deadlock" not in str(error).lower() or attempt == FORGET_ATTEMPTS:
                    raise
                time.sleep(attempt)

    def _forget(self, site_key: str) -> None:
        with session_scope() as session:
            session.execute(delete(m.Page).where(m.Page.site_key == site_key))
            session.execute(delete(m.Crawl).where(m.Crawl.site_key == site_key))
            learned = select(m.Place.id).where(m.Place.source == site_key)
            session.execute(
                update(m.Listing).where(m.Listing.place_id.in_(learned)).values(place_id=None)
            )
            session.execute(delete(m.Place).where(m.Place.source == site_key))

    def crawl(self, site_key: str, *, timeout: float = 180, **options) -> dict:
        crawl_id = start_crawl(site_key, **options)
        summary = wait_for_crawl(crawl_id, timeout)
        assert summary["status"] != "running", f"crawl did not end in {timeout} s: {summary}"
        return summary

    def log(self, host: str) -> SiteLog:
        response = httpx.get(f"{TESTSITE}/__log", params={"host": host}, timeout=10)
        return SiteLog(response.json())

    def tasks(self, crawl_id: int) -> list[m.CrawlTask]:
        with session_scope() as session:
            return list(
                session.scalars(
                    select(m.CrawlTask)
                    .where(m.CrawlTask.crawl_id == crawl_id)
                    .order_by(m.CrawlTask.id)
                )
            )

    def task_for(self, crawl_id: int, path: str) -> m.CrawlTask:
        matches = [task for task in self.tasks(crawl_id) if task.url.endswith(path)]
        assert len(matches) == 1, f"expected one task for {path}, found {len(matches)}"
        return matches[0]

    def fetches(self, task_id: int) -> list[m.Fetch]:
        with session_scope() as session:
            return list(
                session.scalars(
                    select(m.Fetch)
                    .where(m.Fetch.task_id == task_id, m.Fetch.purpose == "page")
                    .order_by(m.Fetch.fetch_seq)
                )
            )


@pytest.fixture(scope="session", autouse=True)
def autoscaler_off():
    """The scenarios count on the workers they started: no autoscaling.

    The autoscaler reads this switch before every check; the scenarios
    of the autoscaler turn it on for themselves.
    """
    client = Coordinator().redis
    client.set("autoscaler:enabled", "0")
    yield
    client.delete("autoscaler:enabled")


@pytest.fixture
def system() -> System:
    system = System()
    system.reset()
    return system


@pytest.fixture(scope="module")
def module_system() -> System:
    """For scenarios that share one crawl, because the crawl is slow."""
    system = System()
    system.reset()
    return system
