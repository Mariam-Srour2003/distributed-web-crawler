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
from sqlalchemy.orm import Session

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


def _release_retries(model, route: str) -> list[tuple[int, str]]:
    """Jobs of one table whose waiting time is over become `queued` again."""
    with session_scope() as session:
        return [
            tuple(row)
            for row in session.execute(
                update(model)
                .where(model.state == m.RETRY_WAIT, model.next_attempt_at <= func.now())
                .values(state=m.QUEUED, state_changed_at=func.now(), next_attempt_at=None)
                .returning(model.id, getattr(model, route))
            ).all()
        ]


def release_due_retries(publish: Publisher) -> int:
    """Tasks whose waiting time is over go back to the queue."""
    rows = _release_retries(m.CrawlTask, "site_key")
    for task_id, site_key in rows:
        publish(task_id, site_key)
    return len(rows)


def too_long(job: object, settings: Settings) -> timedelta:
    """How long a running job may hold its lock before the sweeper takes it back.

    The time limit of the worker that runs it, plus a margin. An
    `extract` job has its own, longer limit (up to two slow model
    calls): with the common limit the sweeper took back a chunk that
    needed 220 s while its worker was still on it, the worker's result
    was thrown away as a lost lock, and the job started again, with no
    end (seen in the long run of P16, entry #79).
    """
    limit = {
        "extract": settings.extract_hard_time_limit_seconds,
        # An answer is up to two model calls too (seen 2026-12-10, entry #81).
        "answer": settings.answer_hard_time_limit_seconds,
        # The answer worker also runs the judge jobs, under the same limit.
        "judge": settings.answer_hard_time_limit_seconds,
    }.get(getattr(job, "kind", None), settings.task_hard_time_limit_seconds)
    return timedelta(seconds=limit + 30)


def _sweep_jobs(
    model, route: str, settings: Settings, coordinator: Coordinator
) -> tuple[list[tuple[int, str]], list[tuple[int, str]]]:
    """Stuck jobs of one table: (recovered, republished), each (id, route)."""
    recovered: list[tuple[int, str]] = []
    republished: list[tuple[int, str]] = []
    now = datetime.now(UTC)

    with session_scope() as session:
        # 1. A worker took the job and never came back.
        in_progress = session.execute(
            select(model).where(model.state == m.IN_PROGRESS).with_for_update(skip_locked=True)
        ).scalars()
        alive: dict[str, bool] = {}
        for job in in_progress:
            worker = job.locked_by or ""
            if worker not in alive:
                alive[worker] = coordinator.is_alive(worker)
            if alive[worker] and now - job.state_changed_at < too_long(job, settings):
                continue
            reason = "its worker stopped" if not alive[worker] else "it ran too long"
            job.state = m.QUEUED
            job.lock_token = None
            job.detail = f"recovered by the sweeper: {reason} ({worker})"
            job.state_changed_at = now
            recovered.append((job.id, getattr(job, route)))

        # 2. A job is `queued` but its message never arrived.
        lost_after = timedelta(seconds=settings.queued_republish_after_seconds)
        stale = session.execute(
            select(model)
            .where(model.state == m.QUEUED, model.state_changed_at < now - lost_after)
            .with_for_update(skip_locked=True)
        ).scalars()
        recovered_ids = {job_id for job_id, _ in recovered}
        for job in stale:
            if job.id in recovered_ids:
                continue
            job.state_changed_at = now
            republished.append((job.id, getattr(job, route)))
    return recovered, republished


def sweep(settings: Settings, coordinator: Coordinator, publish: Publisher) -> dict[str, int]:
    """Recover tasks that are stuck."""
    recovered, republished = _sweep_jobs(m.CrawlTask, "site_key", settings, coordinator)
    for task_id, site_key in recovered + republished:
        publish(task_id, site_key)
    if recovered:
        logger.warning("sweeper recovered %d task(s): %s", len(recovered), recovered[:10])
    return {"recovered": len(recovered), "republished": len(republished)}


# --- Pipeline jobs (Phase 2, decision D-089) ---
# The same three steps for `pipeline_jobs`: publish the pending ones (the
# outbox), release the retries that are due, recover the stuck ones.

PIPELINE_TASK_NAME = "crawler.pipeline_job"


def pipeline_queue(kind: str) -> str:
    return f"pipeline.{kind}"


def celery_pipeline_publisher() -> Publisher:
    """publish(job_id, kind) puts one message on the kind's queue."""
    from crawler.worker.app import celery_app

    def publish(job_id: int, kind: str) -> None:
        celery_app.send_task(PIPELINE_TASK_NAME, args=[job_id], queue=pipeline_queue(kind))

    return publish


# The dispatch cap (P14). A job that waits `queued` longer than
# `queued_republish_after_seconds` is taken for a lost message and sent
# again; on a long backlog of slow jobs (answers, extraction at about
# 36 s each) every waiting job would be sent twice or more, and the
# copies would inflate the queue the autoscaler reads. So only as many
# jobs of a kind are queued as its workers can start within half of that
# window; the rest stay `pending` in the database until there is room.
MEASURE_SECONDS = 600  # how far back finished jobs are measured
WINDOW_SHARE = 0.5  # the share of the lost-message window a queued job may wait
UNMEASURED_ROOM = 10  # jobs queued per kind before any of its jobs was measured


def queue_room(
    *,
    workers: int,
    mean_seconds: float | None,
    queued: int,
    window_seconds: float,
    batch: int,
) -> int:
    """How many more jobs of one kind may be queued now.

    `workers` is the number of workers that finished a job of the kind
    recently, `mean_seconds` the mean time of those jobs (None if none
    was measured), `queued` the jobs of the kind already queued.
    """
    if mean_seconds is None:
        capacity = UNMEASURED_ROOM
    else:
        per_worker = window_seconds * WINDOW_SHARE / max(mean_seconds, 0.001)
        capacity = max(1, int(max(workers, 1) * per_worker))
    return max(0, min(capacity - queued, batch))


def pipeline_room(settings: Settings, session: Session) -> dict[str, int]:
    """kind -> how many pending jobs of that kind may be queued now."""
    since = datetime.now(UTC) - timedelta(seconds=MEASURE_SECONDS)
    measured = {
        kind: (workers, mean)
        for kind, workers, mean in session.execute(
            select(
                m.PipelineJob.kind,
                func.count(func.distinct(m.PipelineJob.locked_by)),
                func.avg(m.PipelineJob.seconds),
            )
            .where(
                m.PipelineJob.state == m.DONE,
                m.PipelineJob.seconds.is_not(None),
                m.PipelineJob.state_changed_at > since,
            )
            .group_by(m.PipelineJob.kind)
        )
    }
    queued = dict(
        session.execute(
            select(m.PipelineJob.kind, func.count())
            .where(m.PipelineJob.state == m.QUEUED)
            .group_by(m.PipelineJob.kind)
        ).all()
    )
    pending = session.scalars(
        select(m.PipelineJob.kind).where(m.PipelineJob.state == m.PENDING).distinct()
    ).all()
    room = {}
    for kind in pending:
        workers, mean = measured.get(kind, (0, None))
        room[kind] = queue_room(
            workers=workers,
            mean_seconds=float(mean) if mean is not None else None,
            queued=queued.get(kind, 0),
            window_seconds=settings.queued_republish_after_seconds,
            batch=settings.dispatch_batch_size,
        )
    return room


def dispatch_pipeline(settings: Settings, publish: Publisher) -> int:
    """Publish `pending` pipeline jobs, as many per kind as there is room for.

    Each kind gets its own room, so that a long backlog of index jobs
    (a backfill) does not hold the embed jobs back: both pools work at
    the same time. Crawl tasks are not capped (their sites' rate limits
    already pace them).
    """
    with session_scope() as session:
        room = pipeline_room(settings, session)
        now = datetime.now(UTC)
        to_publish = []
        for kind in sorted(room):
            if room[kind] <= 0:
                continue
            jobs = session.execute(
                select(m.PipelineJob)
                .where(m.PipelineJob.state == m.PENDING, m.PipelineJob.kind == kind)
                .order_by(m.PipelineJob.id)
                .limit(room[kind])
                .with_for_update(skip_locked=True)
            ).scalars()
            for job in jobs:
                job.state = m.QUEUED
                job.state_changed_at = now
                to_publish.append((job.id, job.kind))
    for job_id, kind in to_publish:
        publish(job_id, kind)
    return len(to_publish)


def release_pipeline_retries(publish: Publisher) -> int:
    rows = _release_retries(m.PipelineJob, "kind")
    for job_id, kind in rows:
        publish(job_id, kind)
    return len(rows)


def sweep_pipeline(
    settings: Settings, coordinator: Coordinator, publish: Publisher
) -> dict[str, int]:
    recovered, republished = _sweep_jobs(m.PipelineJob, "kind", settings, coordinator)
    for job_id, kind in recovered + republished:
        publish(job_id, kind)
    if recovered:
        logger.warning("sweeper recovered %d pipeline job(s): %s", len(recovered), recovered[:10])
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
