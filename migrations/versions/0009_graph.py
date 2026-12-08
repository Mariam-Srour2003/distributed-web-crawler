"""The knowledge graph: nodes, aliases, edges, evidence, extractions, rejects (P16).

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-08

Plain tables, as the brief asks (Part C, item 4); traversal is
`WITH RECURSIVE` over `kg_edges`.

- `kg_nodes`: one row per entity. `(type, key)` is its identity
  (`graph/ontology.md`). `merged_into` points to the node a resolver
  merge folded this one into; clearing it undoes the merge.
- `kg_aliases`: the names a node is found under, normalized like the
  place aliases.
- `kg_edges`: one row per (type, source, target).
- `kg_evidence`: why an edge exists: the document version, the chunk
  when the edge comes from text, and the passage. An edge of a listing
  lives as long as it has evidence; seed edges (`PART_OF`,
  `LANDMARK_IN`, `PROJECT_IN`) need none.
- `kg_extractions`: the cache of the `extract` job, one row per
  (model, prompt version, chunk text): the same text is never sent to
  the model twice.
- `kg_rejects`: every model output, or item of one, that validation
  refused, with the reason.
- `kg_merges`: the resolver's merges, each with its rule and reason.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE kg_nodes (
            id bigserial PRIMARY KEY,
            type varchar(16) NOT NULL,
            key varchar(200) NOT NULL,
            name text NOT NULL,
            name_ar text,
            properties jsonb NOT NULL DEFAULT '{}',
            origin varchar(16) NOT NULL,
            merged_into bigint REFERENCES kg_nodes(id) ON DELETE SET NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_kg_nodes_type_key UNIQUE (type, key)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE kg_aliases (
            id bigserial PRIMARY KEY,
            node_id bigint NOT NULL REFERENCES kg_nodes(id) ON DELETE CASCADE,
            alias text NOT NULL,
            alias_normalized varchar(200) NOT NULL,
            lang varchar(8),
            source varchar(32) NOT NULL,
            CONSTRAINT uq_kg_aliases_once UNIQUE (node_id, alias_normalized)
        )
        """
    )
    op.execute("CREATE INDEX ix_kg_aliases_alias_normalized ON kg_aliases (alias_normalized)")
    op.execute(
        """
        CREATE TABLE kg_edges (
            id bigserial PRIMARY KEY,
            type varchar(24) NOT NULL,
            source_id bigint NOT NULL REFERENCES kg_nodes(id) ON DELETE CASCADE,
            target_id bigint NOT NULL REFERENCES kg_nodes(id) ON DELETE CASCADE,
            properties jsonb NOT NULL DEFAULT '{}',
            origin varchar(16) NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_kg_edges_once UNIQUE (type, source_id, target_id)
        )
        """
    )
    op.execute("CREATE INDEX ix_kg_edges_source_id ON kg_edges (source_id)")
    op.execute("CREATE INDEX ix_kg_edges_target_id ON kg_edges (target_id)")
    op.execute(
        """
        CREATE TABLE kg_extractions (
            id bigserial PRIMARY KEY,
            cache_key varchar(64) NOT NULL UNIQUE,
            content_hash varchar(64) NOT NULL,
            model varchar(128) NOT NULL,
            prompt_version varchar(64) NOT NULL,
            valid boolean NOT NULL,
            calls integer NOT NULL DEFAULT 1,
            output jsonb,
            raw_text text,
            created_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        """
        CREATE TABLE kg_evidence (
            id bigserial PRIMARY KEY,
            edge_id bigint NOT NULL REFERENCES kg_edges(id) ON DELETE CASCADE,
            document_id bigint NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            version_id bigint NOT NULL REFERENCES document_versions(id) ON DELETE CASCADE,
            chunk_id bigint REFERENCES chunks(id) ON DELETE CASCADE,
            extraction_id bigint REFERENCES kg_extractions(id) ON DELETE SET NULL,
            field varchar(32),
            passage text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX uq_kg_evidence_once ON kg_evidence "
        "(edge_id, version_id, chunk_id) NULLS NOT DISTINCT"
    )
    op.execute("CREATE INDEX ix_kg_evidence_document_id ON kg_evidence (document_id)")
    op.execute("CREATE INDEX ix_kg_evidence_chunk_id ON kg_evidence (chunk_id)")
    op.execute(
        """
        CREATE TABLE kg_rejects (
            id bigserial PRIMARY KEY,
            extraction_id bigint REFERENCES kg_extractions(id) ON DELETE CASCADE,
            chunk_id bigint REFERENCES chunks(id) ON DELETE SET NULL,
            document_id bigint REFERENCES documents(id) ON DELETE CASCADE,
            version_id bigint REFERENCES document_versions(id) ON DELETE CASCADE,
            level varchar(8) NOT NULL,
            reason varchar(48) NOT NULL,
            detail text NOT NULL DEFAULT '',
            item jsonb,
            created_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute("CREATE INDEX ix_kg_rejects_reason ON kg_rejects (reason)")
    op.execute("CREATE INDEX ix_kg_rejects_chunk_id ON kg_rejects (chunk_id)")
    op.execute(
        """
        CREATE TABLE kg_merges (
            id bigserial PRIMARY KEY,
            kept_id bigint NOT NULL REFERENCES kg_nodes(id) ON DELETE CASCADE,
            merged_id bigint NOT NULL REFERENCES kg_nodes(id) ON DELETE CASCADE,
            rule varchar(48) NOT NULL,
            reason text NOT NULL,
            active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT now(),
            undone_at timestamptz
        )
        """
    )
    # An extract job is about one chunk: "large#3" in `setting` keeps
    # (kind, version, setting, generation) unique per chunk.
    op.execute("ALTER TABLE pipeline_jobs ALTER COLUMN setting TYPE varchar(48)")
    op.execute("ALTER TABLE pipeline_dead_letters ALTER COLUMN setting TYPE varchar(48)")


def downgrade() -> None:
    op.execute("DELETE FROM pipeline_jobs WHERE kind = 'extract'")
    op.execute("DELETE FROM pipeline_dead_letters WHERE kind = 'extract'")
    for table in (
        "kg_merges",
        "kg_rejects",
        "kg_evidence",
        "kg_extractions",
        "kg_edges",
        "kg_aliases",
        "kg_nodes",
    ):
        op.execute(f"DROP TABLE {table}")
