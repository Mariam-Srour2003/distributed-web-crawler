"""How long each pipeline job took, for the dispatch cap.

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-08

The scheduler queues only as many pipeline jobs of a kind as its workers
can take before the sweeper would think a message lost (P14). It needs
the time one job takes: `seconds`, written when the job ends.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE pipeline_jobs ADD COLUMN seconds double precision")
    op.execute(
        "CREATE INDEX ix_pipeline_jobs_kind_state ON pipeline_jobs (kind, state, state_changed_at)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX ix_pipeline_jobs_kind_state")
    op.execute("ALTER TABLE pipeline_jobs DROP COLUMN seconds")
