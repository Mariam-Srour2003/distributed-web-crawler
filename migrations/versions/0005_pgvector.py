"""The pgvector extension (Phase 2, decisions D-079 and D-086).

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-08

The database runs our image `docker/postgres.Dockerfile`, which has the
extension's files; this migration turns it on in the database. Every
later table with a `vector` column depends on it.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")


def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS vector")
