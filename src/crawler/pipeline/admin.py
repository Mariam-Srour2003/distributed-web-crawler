"""Running the pipeline by hand: backfill, re-index, stats, dead letters.

`enqueue_current` adds an `index` job for the current version of every
indexed document. With generation 0 it is the backfill of documents
stored before P13; with a higher generation it is a re-index (after a
change of the chunker or of the boilerplate rules). Chunks that do not
change keep their embeddings: their content hash is already in the
cache, so a re-index of unchanged text calls no model.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert

from crawler.core import models as m
from crawler.core.crawls import ConflictError, NotFoundError
from crawler.core.db import session_scope
from crawler.core.settings import Settings, get_settings
from crawler.core.sites import load_sites
from crawler.pipeline.outbox import INDEX, is_indexed


def enqueue_current(
    *, generation: int = 0, site_key: str | None = None, settings: Settings | None = None
) -> dict[str, int]:
    """One `index` job per indexed document's current version."""
    settings = settings or get_settings()
    sites = load_sites(settings.sites_file)
    keys = [
        key
        for key, site in sites.sites.items()
        if is_indexed(site, settings) and (site_key is None or key == site_key)
    ]
    with session_scope() as session:
        current = (
            select(
                m.Document.id.label("document_id"),
                m.DocumentVersion.id.label("version_id"),
            )
            .join(
                m.DocumentVersion,
                (m.DocumentVersion.document_id == m.Document.id)
                & (m.DocumentVersion.version == m.Document.current_version),
            )
            .where(m.Document.site_key.in_(keys))
        )
        rows = session.execute(current).all()
        added = 0
        if rows:
            new_ids = session.execute(
                insert(m.PipelineJob)
                .values(
                    [
                        {
                            "kind": INDEX,
                            "document_id": row.document_id,
                            "version_id": row.version_id,
                            "setting": "",
                            "generation": generation,
                        }
                        for row in rows
                    ]
                )
                .on_conflict_do_nothing(constraint="uq_pipeline_jobs_once")
                .returning(m.PipelineJob.id)
            ).all()
            added = len(new_ids)
    return {"documents": len(rows), "jobs_added": added, "generation": generation}


def stats() -> dict[str, Any]:
    """What the index holds and what it cost."""
    with session_scope() as session:
        jobs = [
            {"kind": kind, "generation": generation, "state": state, "jobs": count}
            for kind, generation, state, count in session.execute(
                select(
                    m.PipelineJob.kind,
                    m.PipelineJob.generation,
                    m.PipelineJob.state,
                    func.count(),
                )
                .group_by(m.PipelineJob.kind, m.PipelineJob.generation, m.PipelineJob.state)
                .order_by(m.PipelineJob.kind, m.PipelineJob.generation, m.PipelineJob.state)
            )
        ]
        chunks = {
            setting: {"active": active, "retired": total - active, "documents": documents}
            for setting, active, total, documents in session.execute(
                text(
                    "SELECT setting, count(*) FILTER (WHERE active), count(*), "
                    "count(DISTINCT document_id) FILTER (WHERE active) "
                    "FROM chunks GROUP BY setting ORDER BY setting"
                )
            )
        }
        unembedded = dict(
            session.execute(
                text(
                    "SELECT c.setting, count(*) FROM chunks c "
                    "WHERE c.active AND NOT EXISTS (SELECT 1 FROM embeddings e "
                    "WHERE e.content_hash = c.content_hash) GROUP BY c.setting"
                )
            ).all()
        )
        for setting, counts in chunks.items():
            counts["active_without_vector"] = unembedded.get(setting, 0)
        embeddings = dict(
            session.execute(text("SELECT model, count(*) FROM embeddings GROUP BY model")).all()
        )
        calls = [
            {
                "role": role,
                "model": model,
                "calls": count,
                "items": items,
                "input_tokens": tokens,
                "seconds": round(seconds, 1),
                "cost_usd": cost,
            }
            for role, model, count, items, tokens, seconds, cost in session.execute(
                text(
                    "SELECT role, model, count(*), sum(items), sum(input_tokens), "
                    "sum(seconds), sum(cost_usd) FROM model_calls GROUP BY role, model"
                )
            )
        ]
        dead = session.scalar(
            select(func.count())
            .select_from(m.PipelineDeadLetter)
            .where(m.PipelineDeadLetter.status == "open")
        )
    return {
        "jobs": jobs,
        "chunks": chunks,
        "embeddings": embeddings,
        "model_calls": calls,
        "open_dead_letters": dead,
    }


def list_dead_letters(status: str | None = None) -> list[dict[str, Any]]:
    with session_scope() as session:
        query = select(m.PipelineDeadLetter).order_by(m.PipelineDeadLetter.id)
        if status is not None:
            query = query.where(m.PipelineDeadLetter.status == status)
        return [
            {
                "id": row.id,
                "job_id": row.job_id,
                "kind": row.kind,
                "document_id": row.document_id,
                "version_id": row.version_id,
                "setting": row.setting,
                "last_error": row.last_error,
                "attempts": row.attempts,
                "unfinished_deliveries": row.unfinished_deliveries,
                "death_no": row.death_no,
                "status": row.status,
                "failed_at": row.failed_at.isoformat(),
                "retried_at": row.retried_at.isoformat() if row.retried_at else None,
                "retried_by": row.retried_by,
            }
            for row in session.scalars(query)
        ]


def retry_dead_letter(dead_letter_id: int, *, by: str = "cli") -> int:
    """Give a dead pipeline job another chance, as for a crawl task. Returns the job id."""
    with session_scope() as session:
        letter = session.execute(
            select(m.PipelineDeadLetter)
            .where(m.PipelineDeadLetter.id == dead_letter_id)
            .with_for_update()
        ).scalar_one_or_none()
        if letter is None:
            raise NotFoundError(f"no pipeline dead letter {dead_letter_id}")
        if letter.status != "open":
            raise ConflictError(f"pipeline dead letter {dead_letter_id} was already retried")
        job = session.execute(
            select(m.PipelineJob).where(m.PipelineJob.id == letter.job_id).with_for_update()
        ).scalar_one()
        if job.state != m.DEAD:
            raise ConflictError(f"pipeline job {job.id} is {job.state}, not dead")
        now = datetime.now(UTC)
        job.state = m.PENDING
        job.outcome = None
        job.detail = "retried from the dead-letter list"
        job.attempts = 0
        job.unfinished_deliveries = 0
        job.next_attempt_at = None
        job.lock_token = None
        job.state_changed_at = now
        letter.status = "retried"
        letter.retried_at = now
        letter.retried_by = by
        return job.id
