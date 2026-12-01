"""What the scheduler does on every tick (architecture, sections 4.2 and 4.6).

The scheduler is the only publisher of jobs. Each step first changes the
task rows and commits, and only then publishes the messages. If the
scheduler dies between the two, the tasks are `queued` without a
message; the sweeper notices tasks that stay `queued` too long and
publishes them again. Publishing twice is harmless, because a worker
claims a task only if it is `queued`, and only one claim can win.
"""

import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, update

from crawler.core import models as m
from crawler.core.coordination import Coordinator
from crawler.core.db import session_scope
from crawler.core.documents import apply_removals
from crawler.core.settings import Settings
from crawler.core.sites import SitesConfig, queue_name
from crawler.core.urls import origin_of

logger = logging.getLogger("crawler.scheduler")

Publisher = Callable[[int, str], None]
"""publish(task_id, site_key) puts one message on the site's queue."""

TASK_NAME = "crawler.process_task"

# How the scheduler locks a crawl row: FOR NO KEY UPDATE, not FOR UPDATE.
#
# A worker that inserts tasks holds a "key share" lock on the crawl row
# (the foreign key) and may wait for a task row that the scheduler is
# updating. If the scheduler then asked for a full FOR UPDATE lock on
# the crawl row, it would wait for the worker: a deadlock. The scheduler
# never changes the crawl's key, so the weaker lock is enough, and it
# does not conflict with the workers' key share.
CRAWL_LOCK = {"key_share": True}


def celery_publisher() -> Publisher:
    from crawler.worker.app import celery_app

    def publish(task_id: int, site_key: str) -> None:
        celery_app.send_task(TASK_NAME, args=[task_id], queue=queue_name(site_key))

    return publish


def dispatch_pending(settings: Settings, publish: Publisher) -> int:
    """Publish `pending` tasks, up to each crawl's page limit."""
    to_publish: list[tuple[int, str]] = []
    with session_scope() as session:
        tasks = session.execute(
            select(m.CrawlTask)
            .where(m.CrawlTask.state == m.PENDING)
            .order_by(m.CrawlTask.id)
            .limit(settings.dispatch_batch_size)
            .with_for_update(skip_locked=True)
        ).scalars()
        crawls: dict[int, m.Crawl] = {}
        now = datetime.now(UTC)
        for task in tasks:
            if task.crawl_id not in crawls:
                crawls[task.crawl_id] = session.execute(
                    select(m.Crawl).where(m.Crawl.id == task.crawl_id).with_for_update(**CRAWL_LOCK)
                ).scalar_one()
            crawl = crawls[task.crawl_id]
            task.state_changed_at = now
            if crawl.status != "running":
                task.state = m.CANCELLED
                task.detail = f"crawl is {crawl.status}"
            elif crawl.published_count >= crawl.max_pages:
                task.state = m.SKIPPED
                task.detail = "page limit of the crawl reached"
                crawl.capped = True
            else:
                task.state = m.QUEUED
                crawl.published_count += 1
                to_publish.append((task.id, task.site_key))
    for task_id, site_key in to_publish:
        publish(task_id, site_key)
    return len(to_publish)


def release_due_retries(publish: Publisher) -> int:
    """Tasks whose waiting time is over go back to the queue."""
    with session_scope() as session:
        rows = session.execute(
            update(m.CrawlTask)
            .where(m.CrawlTask.state == m.RETRY_WAIT, m.CrawlTask.next_attempt_at <= func.now())
            .values(state=m.QUEUED, state_changed_at=func.now(), next_attempt_at=None)
            .returning(m.CrawlTask.id, m.CrawlTask.site_key)
        ).all()
    for task_id, site_key in rows:
        publish(task_id, site_key)
    return len(rows)


def sweep(settings: Settings, coordinator: Coordinator, publish: Publisher) -> dict[str, int]:
    """Recover tasks that are stuck."""
    recovered: list[tuple[int, str]] = []
    republished: list[tuple[int, str]] = []
    now = datetime.now(UTC)

    with session_scope() as session:
        # 1. A worker took the task and never came back.
        too_long = timedelta(seconds=settings.task_hard_time_limit_seconds + 30)
        in_progress = session.execute(
            select(m.CrawlTask)
            .where(m.CrawlTask.state == m.IN_PROGRESS)
            .with_for_update(skip_locked=True)
        ).scalars()
        alive: dict[str, bool] = {}
        for task in in_progress:
            worker = task.locked_by or ""
            if worker not in alive:
                alive[worker] = coordinator.is_alive(worker)
            if alive[worker] and now - task.state_changed_at < too_long:
                continue
            reason = "its worker stopped" if not alive[worker] else "it ran too long"
            task.state = m.QUEUED
            task.lock_token = None
            task.detail = f"recovered by the sweeper: {reason} ({worker})"
            task.state_changed_at = now
            recovered.append((task.id, task.site_key))

        # 2. A task is `queued` but its message never arrived.
        lost_after = timedelta(seconds=settings.queued_republish_after_seconds)
        stale = session.execute(
            select(m.CrawlTask)
            .where(m.CrawlTask.state == m.QUEUED, m.CrawlTask.state_changed_at < now - lost_after)
            .with_for_update(skip_locked=True)
        ).scalars()
        recovered_ids = {task_id for task_id, _ in recovered}
        for task in stale:
            if task.id in recovered_ids:
                continue
            task.state_changed_at = now
            republished.append((task.id, task.site_key))

    for task_id, site_key in recovered + republished:
        publish(task_id, site_key)
    if recovered:
        logger.warning("sweeper recovered %d task(s): %s", len(recovered), recovered[:10])
    return {"recovered": len(recovered), "republished": len(republished)}


def fail_blocked_crawls(settings: Settings, sites: SitesConfig, coordinator: Coordinator) -> int:
    """A crawl whose host keeps refusing or failing ends; it does not wait for ever."""
    failed = 0
    with session_scope() as session:
        running = session.execute(
            select(m.Crawl)
            .where(m.Crawl.status == "running")
            .with_for_update(skip_locked=True, **CRAWL_LOCK)
        ).scalars()
        for crawl in running:
            site = sites.sites.get(crawl.site_key)
            if site is None:
                continue
            origins = {origin_of(url) for url in site.start_urls}
            opens = max((coordinator.breaker_opens(origin) for origin in origins), default=0)
            if opens < settings.breaker_max_opens:
                continue
            crawl.status = "failed"
            crawl.complete = False
            crawl.finished_at = datetime.now(UTC)
            crawl.failure_reason = (
                f"the host kept failing or refusing requests: "
                f"the circuit breaker opened {opens} times in a row"
            )
            session.execute(
                update(m.CrawlTask)
                .where(m.CrawlTask.crawl_id == crawl.id, m.CrawlTask.state.in_(m.ACTIVE_STATES))
                .values(
                    state=m.CANCELLED,
                    detail="crawl failed: host blocked",
                    lock_token=None,
                    state_changed_at=func.now(),
                )
            )
            failed += 1
    return failed


def finish_crawls(settings: Settings | None = None) -> int:
    """A crawl with no task left to do is completed."""
    finished = 0
    with session_scope() as session:
        running = session.execute(
            select(m.Crawl)
            .where(m.Crawl.status == "running")
            .with_for_update(skip_locked=True, **CRAWL_LOCK)
        ).scalars()
        for crawl in running:
            counts = dict(
                session.execute(
                    select(m.CrawlTask.state, func.count())
                    .where(m.CrawlTask.crawl_id == crawl.id)
                    .group_by(m.CrawlTask.state)
                ).all()
            )
            if not counts or any(counts.get(state, 0) for state in m.ACTIVE_STATES):
                continue
            unfinished_lists = session.scalar(
                select(func.count())
                .select_from(m.CrawlTask)
                .where(
                    m.CrawlTask.crawl_id == crawl.id,
                    m.CrawlTask.kind == "list",
                    m.CrawlTask.state != m.DONE,
                )
            )
            crawl.status = "completed"
            crawl.finished_at = datetime.now(UTC)
            # Complete: not cut short by the page limit, and every list
            # page was read. Only complete crawls may count listings as
            # missing (data model, section 6).
            crawl.complete = not crawl.capped and unfinished_lists == 0
            finished += 1
            # Only a complete full crawl may say that a listing is missing.
            if settings is not None and crawl.complete and crawl.mode == "full":
                counts = apply_removals(session, crawl, settings.removal_missing_crawls)
                if counts["missing"]:
                    logger.info(
                        "crawl %s: %d listing(s) missing, %d marked removed",
                        crawl.id,
                        counts["missing"],
                        counts["removed"],
                    )
    return finished
