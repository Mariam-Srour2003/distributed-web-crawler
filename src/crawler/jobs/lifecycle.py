"""The life of one job, for every kind of job (architecture, section 5).

A job is a row with the lifecycle columns: `state`, `lock_token`,
`locked_by`, `attempts`, `unfinished_deliveries`, `times_dead`,
`last_error`, `next_attempt_at`, `state_changed_at`, `outcome`, `detail`.
Today only crawl tasks (`crawl_tasks`) are jobs; Phase 2 adds model jobs
that go through the same functions (decision D-080).

1. **Claim** with one conditional update from `queued` to `in_progress`,
   with a fresh lock token. A message for a job in any other state is
   dropped.
2. **Write** only inside a transaction that first locks the row and
   checks the token (`locked`): a worker that lost its lock cannot
   write.
3. **Leave** through one of the controlled exits, which clear the crash
   counter: `release` (a final state), `defer` (wait, no attempt
   counted), `retry` (an attempt counted, backoff, the dead-letter list
   after the last one) or `kill` (the dead-letter list now).

A worker that dies leaves the job `in_progress`; the scheduler's sweeper
gives it back, and `unfinished_deliveries` counts how often that
happened.
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.core.retry import backoff_delay


class LostLock(Exception):
    """The job was given to another worker while this one was busy."""


@dataclass(frozen=True)
class JobKind:
    """What the lifecycle needs to know about one table of jobs."""

    name: str
    # The ORM class of the jobs' table; it has the lifecycle columns.
    model: type[Any]
    # Columns read at the moment of the claim, in this order.
    claim_columns: tuple[str, ...]
    # Writes the dead-letter row of a job that is given up.
    write_dead_letter: Callable[[Session, Any, str], None]


@dataclass(frozen=True)
class Backoff:
    max_attempts: int
    base_seconds: float
    cap_seconds: float


def claim(kind: JobKind, job_id: int, worker_name: str) -> tuple[tuple[Any, ...], str] | None:
    """Take a queued job. Returns (the claim columns, the lock token), or None."""
    model = kind.model
    token = str(uuid.uuid4())
    with session_scope() as session:
        row = session.execute(
            update(model)
            .where(model.id == job_id, model.state == m.QUEUED)
            .values(
                state=m.IN_PROGRESS,
                lock_token=token,
                locked_by=worker_name,
                unfinished_deliveries=model.unfinished_deliveries + 1,
                state_changed_at=func.now(),
            )
            .returning(*(getattr(model, column) for column in kind.claim_columns))
        ).first()
    if row is None:
        return None
    return tuple(row), token


def locked(session: Session, kind: JobKind, job_id: int, token: str) -> Any:
    """Lock the job's row and make sure it is still ours."""
    model = kind.model
    job = session.execute(select(model).where(model.id == job_id).with_for_update()).scalar_one()
    if job.state != m.IN_PROGRESS or job.lock_token != token:
        raise LostLock
    return job


def release(job: Any, state: str, *, outcome: str | None = None, detail: str | None) -> None:
    """A controlled exit: the worker came back, so the crash counter is cleared."""
    job.state = state
    job.outcome = outcome
    job.detail = detail
    job.lock_token = None
    job.unfinished_deliveries = 0
    job.state_changed_at = datetime.now(UTC)


def kill(session: Session, kind: JobKind, job: Any, reason: str) -> None:
    """Move a job to the dead-letter list."""
    job.times_dead += 1
    job.last_error = reason
    kind.write_dead_letter(session, job, reason)
    release(job, m.DEAD, detail=reason)


def defer(kind: JobKind, job_id: int, token: str, seconds: float, reason: str) -> str:
    """Wait without counting an attempt: the job itself has not failed."""
    with session_scope() as session:
        job = locked(session, kind, job_id, token)
        job.next_attempt_at = datetime.now(UTC) + timedelta(seconds=max(seconds, 0.1))
        release(job, m.RETRY_WAIT, detail=reason)
    return "deferred"


def retry(
    kind: JobKind,
    job_id: int,
    token: str,
    backoff: Backoff,
    error: str,
    pause: float,
    *,
    before: Callable[[Session, Any], None] | None = None,
) -> str:
    """Count a failed attempt; retry later, or give up after the last one.

    `before` runs first in the same transaction, on the locked job (the
    crawl job records the failed request there).
    """
    with session_scope() as session:
        job = locked(session, kind, job_id, token)
        if before is not None:
            before(session, job)
        job.attempts += 1
        job.last_error = error
        if job.attempts >= backoff.max_attempts:
            kill(session, kind, job, f"{error} (after {job.attempts} attempts)")
            return "dead"
        delay = max(
            pause,
            backoff_delay(job.attempts, base=backoff.base_seconds, cap=backoff.cap_seconds),
        )
        job.next_attempt_at = datetime.now(UTC) + timedelta(seconds=delay)
        release(job, m.RETRY_WAIT, detail=f"retry after: {error}")
    return "retry"
