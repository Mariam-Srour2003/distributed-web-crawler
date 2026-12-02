"""Users, and full-text search over the document versions.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-02

Search (data model, section 9; decision D-030): two vectors per
version, kept by PostgreSQL itself as generated columns, each with a
GIN index.

- `search_en`: the `english` configuration, with stemming.
- `search_simple`: the `simple` configuration over text that went
  through `search_normalize`, for Arabic, names, references and
  numbers.

`search_normalize` lives in the database so that the stored text and
the query are normalized by the same code.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Removed: the short vowels and other marks (U+064B to U+065F), the
# superscript alef (U+0670) and the elongation mark (U+0640).
MARKS = "[ً-ٰٟـ]"
# Unified: the forms of alef; alef maqsura with yaa; taa marbuta with
# haa; Arabic-Indic and Persian digits with Western digits.
UNIFY = {
    "أ": "ا",  # alef with hamza above
    "إ": "ا",  # alef with hamza below
    "آ": "ا",  # alef with madda
    "ٱ": "ا",  # alef wasla
    "ى": "ي",  # alef maqsura -> yaa
    "ة": "ه",  # taa marbuta -> haa
    **{chr(0x0660 + digit): str(digit) for digit in range(10)},
    **{chr(0x06F0 + digit): str(digit) for digit in range(10)},
}
FROM, TO = "".join(UNIFY), "".join(UNIFY.values())

NORMALIZE = f"""
CREATE FUNCTION search_normalize(input text) RETURNS text
LANGUAGE sql IMMUTABLE PARALLEL SAFE
RETURN translate(regexp_replace(coalesce(input, ''), '{MARKS}', '', 'g'), '{FROM}', '{TO}')
"""

VECTORS = """
ALTER TABLE document_versions
  ADD COLUMN search_en tsvector GENERATED ALWAYS AS (
    setweight(to_tsvector('english'::regconfig, coalesce(title, '')), 'A')
    || setweight(to_tsvector('english'::regconfig, coalesce(text, '')), 'B')
  ) STORED,
  ADD COLUMN search_simple tsvector GENERATED ALWAYS AS (
    setweight(to_tsvector('simple'::regconfig, search_normalize(title)), 'A')
    || setweight(to_tsvector('simple'::regconfig, search_normalize(text)), 'B')
  ) STORED
"""


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("username", sa.String(64), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(128), nullable=False),
        sa.Column("role", sa.String(16), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint("role IN ('admin', 'viewer')", name="ck_users_role"),
    )

    op.execute(NORMALIZE)
    # Filled by PostgreSQL for the versions that are already stored.
    op.execute(VECTORS)
    op.execute(
        "CREATE INDEX ix_document_versions_search_en ON document_versions USING gin (search_en)"
    )
    op.execute(
        "CREATE INDEX ix_document_versions_search_simple "
        "ON document_versions USING gin (search_simple)"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE document_versions DROP COLUMN search_simple, DROP COLUMN search_en")
    op.execute("DROP FUNCTION search_normalize(text)")
    op.drop_table("users")
