"""Starting crawls, reading their state, and retrying dead letters.

Used by the command-line tool now and by the API later.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.core.settings import get_settings
from crawler.core.sites import load_sites
from crawler.core.urls import normalize_url, url_hash


class CrawlError(Exception):
    """The request cannot be carried out; the message says why."""


class NotFoundError(CrawlError):
    """The site, crawl or dead letter does not exist."""


class ConflictError(CrawlError):
    """The request is valid but cannot be carried out now."""


def start_crawl(
    site_key: str,
    *,
    mode: str = "full",
    rate: float | None = None,
    max_pages: int | None = None,
) -> int:
    """Create a crawl and its first tasks. The scheduler publishes them."""
    sites = load_sites(get_settings().sites_file).sites
    if site_key not in sites:
        raise NotFoundError(f"unknown site {site_key!r}; known: {', '.join(sorted(sites))}")
    site = sites[site_key]
    if not site.start_urls:
        raise CrawlError(f"site {site_key!r} has no start URLs configured yet")
    if mode not in ("full", "incremental"):
        raise CrawlError("mode must be 'full' or 'incremental'")

    try:
        with session_scope() as session:
            crawl = m.Crawl(
                site_key=site_key,
                mode=mode,
                status="running",
                max_pages=max_pages or site.limits.max_pages,
                rate_override=rate,
            )
            session.add(crawl)
            session.flush()
            rows = []
            for start_url in site.start_urls:
                url = normalize_url(start_url, keep_params=site.keep_query_params)
                rows.append(
                    {
                        "crawl_id": crawl.id,
                        "site_key": site_key,
                        "url": url,
                        "url_hash": url_hash(url),
                        "kind": "list",
                        "depth": 0,
                        "carried": {},
                        "state": m.PENDING,
                    }
                )
            session.execute(
                insert(m.CrawlTask)
                .values(rows)
                .on_conflict_do_nothing(constraint="uq_crawl_tasks_crawl_url")
            )
            return crawl.id
    except IntegrityError as error:
        raise ConflictError(f"site {site_key!r} already has a crawl running") from error


def crawl_summary(crawl_id: int) -> dict[str, Any]:
    """Progress of a crawl, counted from its tasks so that it cannot drift."""
    with session_scope() as session:
        crawl = session.get(m.Crawl, crawl_id)
        if crawl is None:
            raise NotFoundError(f"no crawl {crawl_id}")
        by_state = dict(
            session.execute(
                select(m.CrawlTask.state, func.count())
                .where(m.CrawlTask.crawl_id == crawl_id)
                .group_by(m.CrawlTask.state)
            ).all()
        )
        by_outcome = dict(
            session.execute(
                select(m.CrawlTask.outcome, func.count())
                .where(m.CrawlTask.crawl_id == crawl_id, m.CrawlTask.outcome.is_not(None))
                .group_by(m.CrawlTask.outcome)
            ).all()
        )
        by_kind = dict(
            session.execute(
                select(m.CrawlTask.kind, func.count())
                .where(m.CrawlTask.crawl_id == crawl_id)
                .group_by(m.CrawlTask.kind)
            ).all()
        )
        fetches = session.scalar(
            select(func.count()).select_from(m.Fetch).where(m.Fetch.crawl_id == crawl_id)
        )
        dead_letters = session.scalar(
            select(func.count())
            .select_from(m.DeadLetter)
            .where(m.DeadLetter.crawl_id == crawl_id, m.DeadLetter.status == "open")
        )
        return {
            "id": crawl.id,
            "site": crawl.site_key,
            "mode": crawl.mode,
            "status": crawl.status,
            "started_at": crawl.started_at.isoformat(),
            "finished_at": crawl.finished_at.isoformat() if crawl.finished_at else None,
            "seconds": (
                (crawl.finished_at or datetime.now(UTC)) - crawl.started_at
            ).total_seconds(),
            "capped": crawl.capped,
            "complete": crawl.complete,
            "failure_reason": crawl.failure_reason,
            "tasks": sum(by_state.values()),
            "by_state": by_state,
            "by_outcome": by_outcome,
            "by_kind": by_kind,
            "fetches": fetches,
            "open_dead_letters": dead_letters,
        }


def list_crawls(
    *, site_key: str | None = None, status: str | None = None, limit: int = 20
) -> list[dict[str, Any]]:
    """The latest crawls, newest first, each with its progress."""
    with session_scope() as session:
        query = select(m.Crawl.id).order_by(m.Crawl.id.desc()).limit(limit)
        if site_key is not None:
            query = query.where(m.Crawl.site_key == site_key)
        if status is not None:
            query = query.where(m.Crawl.status == status)
        crawl_ids = list(session.scalars(query))
    return [crawl_summary(crawl_id) for crawl_id in crawl_ids]


def list_dead_letters(
    crawl_id: int | None = None,
    *,
    site_key: str | None = None,
    status: str | None = None,
    limit: int | None = None,
    newest_first: bool = False,
) -> list[dict[str, Any]]:
    """Dead letters, each with the site of its task."""
    with session_scope() as session:
        query = (
            select(m.DeadLetter, m.CrawlTask.site_key)
            .join(m.CrawlTask, m.CrawlTask.id == m.DeadLetter.task_id)
            .order_by(m.DeadLetter.id.desc() if newest_first else m.DeadLetter.id)
        )
        if crawl_id is not None:
            query = query.where(m.DeadLetter.crawl_id == crawl_id)
        if site_key is not None:
            query = query.where(m.CrawlTask.site_key == site_key)
        if status is not None:
            query = query.where(m.DeadLetter.status == status)
        if limit is not None:
            query = query.limit(limit)
        return [
            {
                "id": row.id,
                "task_id": row.task_id,
                "crawl_id": row.crawl_id,
                "site": site,
                "url": row.url,
                "last_error": row.last_error,
                "attempts": row.attempts,
                "unfinished_deliveries": row.unfinished_deliveries,
                "death_no": row.death_no,
                "status": row.status,
                "failed_at": row.failed_at.isoformat(),
                "retried_at": row.retried_at.isoformat() if row.retried_at else None,
                "retried_by": row.retried_by,
            }
            for row, site in session.execute(query)
        ]


def retry_dead_letter(dead_letter_id: int, *, by: str = "cli") -> int:
    """Give a dead task another chance. Returns the task id.

    The same task is reset, because its URL can have only one task per
    crawl. Its history stays: the dead-letter row is marked `retried`,
    and the fetch counter keeps counting.
    """
    with session_scope() as session:
        letter = session.execute(
            select(m.DeadLetter).where(m.DeadLetter.id == dead_letter_id).with_for_update()
        ).scalar_one_or_none()
        if letter is None:
            raise NotFoundError(f"no dead letter {dead_letter_id}")
        if letter.status != "open":
            raise ConflictError(f"dead letter {dead_letter_id} was already retried")
        task = session.execute(
            select(m.CrawlTask).where(m.CrawlTask.id == letter.task_id).with_for_update()
        ).scalar_one()
        if task.state != m.DEAD:
            raise ConflictError(f"task {task.id} is {task.state}, not dead")

        crawl = session.get(m.Crawl, task.crawl_id)
        if crawl is not None and crawl.status != "running":
            # A finished crawl is reopened for this one task.
            crawl.status = "running"
            crawl.finished_at = None

        task.state = m.PENDING
        task.outcome = None
        task.detail = "retried from the dead-letter list"
        task.attempts = 0
        task.unfinished_deliveries = 0
        task.next_attempt_at = None
        task.lock_token = None
        task.state_changed_at = datetime.now(UTC)
        letter.status = "retried"
        letter.retried_at = datetime.now(UTC)
        letter.retried_by = by
        return task.id
