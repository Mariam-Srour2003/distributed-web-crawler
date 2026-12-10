"""The resolver's merges: what kind, who undid one, each pair once (P16 point 5).

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-09

- `kind`: `merge` (the node is folded into another: `merged_into`) or
  `edge` (the two nodes stay and a `SAME_PROPERTY_AS` edge joins them).
- `undone_by`: `hand` (a person undid it: the resolver never makes it
  again) or `rule` (the rule no longer holds, for example because a
  price changed: it comes back if the rule holds again).
- one row per (kept, merged, rule): running the resolver twice changes
  nothing.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE kg_merges ADD COLUMN kind varchar(8) NOT NULL DEFAULT 'merge'")
    op.execute("ALTER TABLE kg_merges ADD COLUMN undone_by varchar(8)")
    op.execute(
        "ALTER TABLE kg_merges ADD CONSTRAINT uq_kg_merges_once UNIQUE (kept_id, merged_id, rule)"
    )
    op.execute(
        "CREATE INDEX ix_kg_nodes_merged_into ON kg_nodes (merged_into) "
        "WHERE merged_into IS NOT NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX ix_kg_nodes_merged_into")
    op.execute("ALTER TABLE kg_merges DROP CONSTRAINT uq_kg_merges_once")
    op.execute("ALTER TABLE kg_merges DROP COLUMN undone_by")
    op.execute("ALTER TABLE kg_merges DROP COLUMN kind")
