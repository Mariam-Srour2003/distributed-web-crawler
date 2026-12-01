"""Database tables of the crawl engine (data model, sections 2 to 4).

Only the tables this phase needs: crawls, tasks, fetches, raw bodies,
pages and dead letters. Documents, versions, links, listings and places
arrive with the storage phase.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Task states (architecture, section 4.1).
PENDING = "pending"
QUEUED = "queued"
IN_PROGRESS = "in_progress"
RETRY_WAIT = "retry_wait"
DONE = "done"
DEAD = "dead"
SKIPPED = "skipped"
CANCELLED = "cancelled"

ACTIVE_STATES = (PENDING, QUEUED, IN_PROGRESS, RETRY_WAIT)
FINAL_STATES = (DONE, DEAD, SKIPPED, CANCELLED)


class Base(DeclarativeBase):
    pass


class Crawl(Base):
    __tablename__ = "crawls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    site_key: Mapped[str] = mapped_column(String(64), index=True)
    mode: Mapped[str] = mapped_column(String(16), default="full")
    status: Mapped[str] = mapped_column(String(16), default="running", index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    max_pages: Mapped[int] = mapped_column(Integer)
    # Pages per second for this crawl only; empty means the site's own rate.
    rate_override: Mapped[float | None] = mapped_column(Float)
    published_count: Mapped[int] = mapped_column(Integer, default=0)
    capped: Mapped[bool] = mapped_column(Boolean, default=False)
    complete: Mapped[bool | None] = mapped_column(Boolean)
    failure_reason: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        # At most one crawl of a site may be running.
        Index(
            "uq_crawls_one_running_per_site",
            "site_key",
            unique=True,
            postgresql_where=text("status = 'running'"),
        ),
    )


class CrawlTask(Base):
    __tablename__ = "crawl_tasks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    crawl_id: Mapped[int] = mapped_column(ForeignKey("crawls.id", ondelete="CASCADE"))
    site_key: Mapped[str] = mapped_column(String(64))
    url: Mapped[str] = mapped_column(Text)
    url_hash: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(16))
    depth: Mapped[int] = mapped_column(Integer, default=0)
    discovered_from: Mapped[int | None] = mapped_column(BigInteger)
    carried: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)

    state: Mapped[str] = mapped_column(String(16), default=PENDING)
    outcome: Mapped[str | None] = mapped_column(String(32))
    detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    state_changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    lock_token: Mapped[str | None] = mapped_column(String(36))
    locked_by: Mapped[str | None] = mapped_column(String(128))

    attempts: Mapped[int] = mapped_column(Integer, default=0)
    unfinished_deliveries: Mapped[int] = mapped_column(Integer, default=0)
    fetch_seq: Mapped[int] = mapped_column(Integer, default=0)
    times_dead: Mapped[int] = mapped_column(Integer, default=0)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        # A URL found twice in one crawl is one task.
        UniqueConstraint("crawl_id", "url_hash", name="uq_crawl_tasks_crawl_url"),
        Index("ix_crawl_tasks_state", "state", "state_changed_at"),
        Index("ix_crawl_tasks_crawl_state", "crawl_id", "state"),
    )


class RawBody(Base):
    """Each distinct response body, stored once."""

    __tablename__ = "raw_bodies"

    hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    body: Mapped[bytes] = mapped_column(LargeBinary)  # zlib-compressed
    size: Mapped[int] = mapped_column(Integer)
    content_type: Mapped[str | None] = mapped_column(String(255))
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Page(Base):
    """One row per URL per site, across all crawls."""

    __tablename__ = "pages"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    site_key: Mapped[str] = mapped_column(String(64))
    url: Mapped[str] = mapped_column(Text)
    url_hash: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(16))
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_fetch_id: Mapped[int | None] = mapped_column(BigInteger)
    last_body_hash: Mapped[str | None] = mapped_column(String(64))
    etag: Mapped[str | None] = mapped_column(Text)
    last_modified: Mapped[str | None] = mapped_column(Text)
    state: Mapped[str] = mapped_column(String(16), default="active")
    missing_count: Mapped[int] = mapped_column(Integer, default=0)

    __table_args__ = (UniqueConstraint("site_key", "url_hash", name="uq_pages_site_url"),)


class Fetch(Base):
    """Every request that was made, with its answer."""

    __tablename__ = "fetches"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("crawl_tasks.id", ondelete="CASCADE"))
    fetch_seq: Mapped[int] = mapped_column(Integer)
    crawl_id: Mapped[int] = mapped_column(Integer, index=True)
    page_id: Mapped[int | None] = mapped_column(BigInteger)
    purpose: Mapped[str] = mapped_column(String(16), default="page")  # page | robots
    url: Mapped[str] = mapped_column(Text)
    final_url: Mapped[str | None] = mapped_column(Text)
    fetcher: Mapped[str] = mapped_column(String(16))
    status_code: Mapped[int | None] = mapped_column(Integer)
    request_headers: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    response_headers: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int] = mapped_column(Integer)
    body_hash: Mapped[str | None] = mapped_column(ForeignKey("raw_bodies.hash"))
    carried: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    error: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        # A job that runs twice for the same fetch writes one row.
        UniqueConstraint("task_id", "fetch_seq", name="uq_fetches_task_seq"),
    )


class DeadLetter(Base):
    """One row each time a task reaches the state `dead`."""

    __tablename__ = "dead_letters"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("crawl_tasks.id", ondelete="CASCADE"))
    death_no: Mapped[int] = mapped_column(Integer)
    crawl_id: Mapped[int] = mapped_column(Integer, index=True)
    url: Mapped[str] = mapped_column(Text)
    last_error: Mapped[str | None] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer)
    unfinished_deliveries: Mapped[int] = mapped_column(Integer)
    failed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    status: Mapped[str] = mapped_column(String(16), default="open")
    retried_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    retried_by: Mapped[str | None] = mapped_column(String(128))

    __table_args__ = (UniqueConstraint("task_id", "death_no", name="uq_dead_letters_task_death"),)
