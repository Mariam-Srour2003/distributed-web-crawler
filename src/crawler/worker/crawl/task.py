"""A crawl task as a job: its claim and its exits, through the shared lifecycle.

The lifecycle itself (claim, lock check, release, defer, retry, the
dead-letter list) is `crawler.jobs.lifecycle`; this module adds what is
particular to a crawl task: the values read at the claim, and the failed
request recorded with a retry.
"""

from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.fetcher import FetchResult
from crawler.core.settings import Settings
from crawler.core.sites import Site
from crawler.jobs import lifecycle
from crawler.jobs.kinds import CRAWL
from crawler.jobs.lifecycle import LostLock
from crawler.worker.crawl.store import record_fetch

__all__ = ["Claimed", "LostLock", "claim", "defer", "kill", "locked_task", "release", "retry"]


@dataclass
class Claimed:
    """The task as it was at the moment this worker claimed it."""

    id: int
    crawl_id: int
    site_key: str
    url: str
    url_hash: str
    kind: str
    depth: int
    carried: dict[str, Any]
    attempts: int
    unfinished_deliveries: int
    token: str


def claim(task_id: int, worker_name: str) -> Claimed | None:
    taken = lifecycle.claim(CRAWL, task_id, worker_name)
    if taken is None:
        return None
    row, token = taken
    return Claimed(*row, token=token)


def locked_task(session: Session, claimed: Claimed) -> m.CrawlTask:
    """Lock the task row and make sure it is still ours."""
    return lifecycle.locked(session, CRAWL, claimed.id, claimed.token)


release = lifecycle.release


def kill(session: Session, task: m.CrawlTask, reason: str) -> None:
    """Move a task to the dead-letter list."""
    lifecycle.kill(session, CRAWL, task, reason)


def defer(claimed: Claimed, seconds: float, reason: str) -> str:
    """Wait without counting an attempt: the URL itself has not failed."""
    return lifecycle.defer(CRAWL, claimed.id, claimed.token, seconds, reason)


def retry(
    claimed: Claimed,
    settings: Settings,
    error: str,
    pause: float,
    site: Site | None = None,
    result: FetchResult | None = None,
) -> str:
    """Count a failed attempt; retry later, or give up after the last one."""
    before = None
    if site is not None and result is not None:

        def before(session: Session, task: m.CrawlTask) -> None:
            record_fetch(session, task, claimed, site, result, purpose="page", page_id=None)

    backoff = lifecycle.Backoff(
        max_attempts=settings.max_attempts,
        base_seconds=settings.backoff_base_seconds,
        cap_seconds=settings.backoff_cap_seconds,
    )
    return lifecycle.retry(CRAWL, claimed.id, claimed.token, backoff, error, pause, before=before)
