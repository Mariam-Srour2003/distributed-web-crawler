"""The Phase 2 pipeline: jobs, chunks, the embedding cache, model calls.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-08

- `pipeline_jobs`: model jobs, with the lifecycle columns of
  `crawl_tasks` (decision D-080). A row is also the outbox entry: the
  crawler writes an `index` job in the same transaction that stores a
  new document version, and the scheduler publishes it.
- `pipeline_dead_letters`: one row each time a pipeline job is given up.
- `chunks`: the pieces of a document version, one set per chunking
  setting. `active` is true only for the chunks of the current version;
  older ones stay, for history, but are never retrieved.
- `embeddings`: the cache. One vector per (model, content hash): the same
  text is never embedded twice.
- `model_calls`: every call to a model, for the cost report.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# bge-m3. Another embedding model with other dimensions needs a migration.
DIMENSIONS = 1024


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE pipeline_jobs (
            id bigserial PRIMARY KEY,
            kind varchar(16) NOT NULL,
            document_id bigint NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            version_id bigint NOT NULL REFERENCES document_versions(id) ON DELETE CASCADE,
            setting varchar(32) NOT NULL DEFAULT '',
            generation integer NOT NULL DEFAULT 0,
            state varchar(16) NOT NULL DEFAULT 'pending',
            outcome varchar(32),
            detail text,
            created_at timestamptz NOT NULL DEFAULT now(),
            state_changed_at timestamptz NOT NULL DEFAULT now(),
            lock_token varchar(36),
            locked_by varchar(128),
            attempts integer NOT NULL DEFAULT 0,
            unfinished_deliveries integer NOT NULL DEFAULT 0,
            times_dead integer NOT NULL DEFAULT 0,
            next_attempt_at timestamptz,
            last_error text,
            CONSTRAINT uq_pipeline_jobs_once
                UNIQUE (kind, version_id, setting, generation)
        )
        """
    )
    op.execute("CREATE INDEX ix_pipeline_jobs_state ON pipeline_jobs (state, state_changed_at)")
    op.execute("CREATE INDEX ix_pipeline_jobs_document ON pipeline_jobs (document_id)")
    op.execute(
        """
        CREATE TABLE pipeline_dead_letters (
            id bigserial PRIMARY KEY,
            job_id bigint NOT NULL REFERENCES pipeline_jobs(id) ON DELETE CASCADE,
            death_no integer NOT NULL,
            kind varchar(16) NOT NULL,
            document_id bigint NOT NULL,
            version_id bigint NOT NULL,
            setting varchar(32) NOT NULL,
            last_error text,
            attempts integer NOT NULL,
            unfinished_deliveries integer NOT NULL,
            failed_at timestamptz NOT NULL DEFAULT now(),
            status varchar(16) NOT NULL DEFAULT 'open',
            retried_at timestamptz,
            retried_by varchar(128),
            CONSTRAINT uq_pipeline_dead_letters_job_death UNIQUE (job_id, death_no)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE chunks (
            id bigserial PRIMARY KEY,
            document_id bigint NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
            version_id bigint NOT NULL REFERENCES document_versions(id) ON DELETE CASCADE,
            site_key varchar(64) NOT NULL,
            lang varchar(8),
            setting varchar(32) NOT NULL,
            position integer NOT NULL,
            heading_path text NOT NULL DEFAULT '',
            first_block integer NOT NULL,
            last_block integer NOT NULL,
            text text NOT NULL,
            content_hash varchar(64) NOT NULL,
            active boolean NOT NULL DEFAULT true,
            created_at timestamptz NOT NULL DEFAULT now(),
            retired_at timestamptz,
            CONSTRAINT uq_chunks_version_setting_position UNIQUE (version_id, setting, position)
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_chunks_active ON chunks (setting, document_id) WHERE active"
    )
    op.execute("CREATE INDEX ix_chunks_content_hash ON chunks (content_hash)")
    op.execute(
        f"""
        CREATE TABLE embeddings (
            cache_key varchar(64) PRIMARY KEY,
            model varchar(128) NOT NULL,
            content_hash varchar(64) NOT NULL,
            vector vector({DIMENSIONS}) NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT uq_embeddings_model_content UNIQUE (model, content_hash)
        )
        """
    )
    op.execute(
        "CREATE INDEX ix_embeddings_vector ON embeddings USING hnsw (vector vector_cosine_ops)"
    )
    op.execute(
        """
        CREATE TABLE model_calls (
            id bigserial PRIMARY KEY,
            role varchar(16) NOT NULL,
            model varchar(128) NOT NULL,
            job_id bigint REFERENCES pipeline_jobs(id) ON DELETE SET NULL,
            items integer NOT NULL,
            input_tokens integer NOT NULL,
            output_tokens integer NOT NULL,
            seconds double precision NOT NULL,
            cost_usd double precision NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )
    op.execute("CREATE INDEX ix_model_calls_job ON model_calls (job_id)")


def downgrade() -> None:
    for table in ("model_calls", "embeddings", "chunks", "pipeline_dead_letters", "pipeline_jobs"):
        op.execute(f"DROP TABLE {table}")
