"""Jobs that are not about one document: query vectors and answers (P14).

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-08

A `query` job embeds the text of a search; an `answer` job answers a
question. Both go through the same lifecycle and the same dead-letter
list as the index and embed jobs, so they live in `pipeline_jobs`, where
`document_id` and `version_id` may now be empty. The question and the
answer are kept on the job: `payload` (what was asked) and `result`
(what came out), with `requested_by`, the user who asked.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for table in ("pipeline_jobs", "pipeline_dead_letters"):
        op.execute(f"ALTER TABLE {table} ALTER COLUMN document_id DROP NOT NULL")
        op.execute(f"ALTER TABLE {table} ALTER COLUMN version_id DROP NOT NULL")
    op.execute(
        """
        ALTER TABLE pipeline_jobs
          ADD COLUMN payload jsonb,
          ADD COLUMN result jsonb,
          ADD COLUMN requested_by varchar(64)
        """
    )


def downgrade() -> None:
    op.execute("DELETE FROM pipeline_jobs WHERE version_id IS NULL")
    op.execute("DELETE FROM pipeline_dead_letters WHERE version_id IS NULL")
    op.execute(
        "ALTER TABLE pipeline_jobs DROP COLUMN payload, DROP COLUMN result, "
        "DROP COLUMN requested_by"
    )
    for table in ("pipeline_jobs", "pipeline_dead_letters"):
        op.execute(f"ALTER TABLE {table} ALTER COLUMN document_id SET NOT NULL")
        op.execute(f"ALTER TABLE {table} ALTER COLUMN version_id SET NOT NULL")
