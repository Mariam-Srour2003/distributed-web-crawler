"""Tables of the crawl engine: crawls, tasks, raw bodies, pages, fetches, dead letters.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-01
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOW = sa.text("now()")


def timestamp(name: str, nullable: bool = False, default: bool = True) -> sa.Column:
    return sa.Column(
        name,
        sa.DateTime(timezone=True),
        nullable=nullable,
        server_default=NOW if default and not nullable else None,
    )


def upgrade() -> None:
    op.create_table(
        "crawls",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("site_key", sa.String(64), nullable=False),
        sa.Column("mode", sa.String(16), nullable=False, server_default="full"),
        sa.Column("status", sa.String(16), nullable=False, server_default="running"),
        timestamp("started_at"),
        timestamp("finished_at", nullable=True),
        sa.Column("max_pages", sa.Integer, nullable=False),
        sa.Column("rate_override", sa.Float),
        sa.Column("published_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("capped", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("complete", sa.Boolean),
        sa.Column("failure_reason", sa.Text),
    )
    op.create_index("ix_crawls_site_key", "crawls", ["site_key"])
    op.create_index("ix_crawls_status", "crawls", ["status"])
    op.create_index(
        "uq_crawls_one_running_per_site",
        "crawls",
        ["site_key"],
        unique=True,
        postgresql_where=sa.text("status = 'running'"),
    )

    op.create_table(
        "crawl_tasks",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column(
            "crawl_id", sa.Integer, sa.ForeignKey("crawls.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("site_key", sa.String(64), nullable=False),
        sa.Column("url", sa.Text, nullable=False),
        sa.Column("url_hash", sa.String(64), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("depth", sa.Integer, nullable=False, server_default="0"),
        sa.Column("discovered_from", sa.BigInteger),
        sa.Column("carried", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("state", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("outcome", sa.String(32)),
        sa.Column("detail", sa.Text),
        timestamp("created_at"),
        timestamp("state_changed_at"),
        sa.Column("lock_token", sa.String(36)),
        sa.Column("locked_by", sa.String(128)),
        sa.Column("attempts", sa.Integer, nullable=False, server_default="0"),
        sa.Column("unfinished_deliveries", sa.Integer, nullable=False, server_default="0"),
        sa.Column("fetch_seq", sa.Integer, nullable=False, server_default="0"),
        sa.Column("times_dead", sa.Integer, nullable=False, server_default="0"),
        timestamp("next_attempt_at", nullable=True),
        sa.Column("last_error", sa.Text),
        sa.UniqueConstraint("crawl_id", "url_hash", name="uq_crawl_tasks_crawl_url"),
    )
    op.create_index("ix_crawl_tasks_state", "crawl_tasks", ["state", "state_changed_at"])
    op.create_index("ix_crawl_tasks_crawl_state", "crawl_tasks", ["crawl_id", "state"])

    op.create_table(
        "raw_bodies",
        sa.Column("hash", sa.String(64), primary_key=True),
        sa.Column("body", sa.LargeBinary, nullable=False),
        sa.Column("size", sa.Integer, nullable=False),
        sa.Column("content_type", sa.String(255)),
        timestamp("first_seen_at"),
    )

    op.create_table(
        "pages",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column("site_key", sa.String(64), nullable=False),
        sa.Column("url", sa.Text, nullable=False),
        sa.Column("url_hash", sa.String(64), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        timestamp("first_seen_at"),
        timestamp("last_seen_at"),
        sa.Column("last_fetch_id", sa.BigInteger),
        sa.Column("last_body_hash", sa.String(64)),
        sa.Column("etag", sa.Text),
        sa.Column("last_modified", sa.Text),
        sa.Column("state", sa.String(16), nullable=False, server_default="active"),
        sa.Column("missing_count", sa.Integer, nullable=False, server_default="0"),
        sa.UniqueConstraint("site_key", "url_hash", name="uq_pages_site_url"),
    )

    op.create_table(
        "fetches",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column(
            "task_id",
            sa.BigInteger,
            sa.ForeignKey("crawl_tasks.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("fetch_seq", sa.Integer, nullable=False),
        sa.Column("crawl_id", sa.Integer, nullable=False),
        sa.Column("page_id", sa.BigInteger),
        sa.Column("purpose", sa.String(16), nullable=False, server_default="page"),
        sa.Column("url", sa.Text, nullable=False),
        sa.Column("final_url", sa.Text),
        sa.Column("fetcher", sa.String(16), nullable=False),
        sa.Column("status_code", sa.Integer),
        sa.Column("request_headers", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("response_headers", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("duration_ms", sa.Integer, nullable=False),
        sa.Column("body_hash", sa.String(64), sa.ForeignKey("raw_bodies.hash")),
        sa.Column("carried", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("error", sa.Text),
        sa.UniqueConstraint("task_id", "fetch_seq", name="uq_fetches_task_seq"),
    )
    op.create_index("ix_fetches_crawl_id", "fetches", ["crawl_id"])

    op.create_table(
        "dead_letters",
        sa.Column("id", sa.BigInteger, primary_key=True),
        sa.Column(
            "task_id",
            sa.BigInteger,
            sa.ForeignKey("crawl_tasks.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("death_no", sa.Integer, nullable=False),
        sa.Column("crawl_id", sa.Integer, nullable=False),
        sa.Column("url", sa.Text, nullable=False),
        sa.Column("last_error", sa.Text),
        sa.Column("attempts", sa.Integer, nullable=False),
        sa.Column("unfinished_deliveries", sa.Integer, nullable=False),
        timestamp("failed_at"),
        sa.Column("status", sa.String(16), nullable=False, server_default="open"),
        timestamp("retried_at", nullable=True),
        sa.Column("retried_by", sa.String(128)),
        sa.UniqueConstraint("task_id", "death_no", name="uq_dead_letters_task_death"),
    )
    op.create_index("ix_dead_letters_crawl_id", "dead_letters", ["crawl_id"])


def downgrade() -> None:
    op.drop_table("dead_letters")
    op.drop_table("fetches")
    op.drop_table("pages")
    op.drop_table("raw_bodies")
    op.drop_table("crawl_tasks")
    op.drop_table("crawls")
