"""The `index` job: cut a document version into chunks (decision D-089).

It runs in one transaction that first locks the job (the lock token) and
the document row, so two index jobs of one document never interleave:

1. A version that is no longer the document's current one is skipped
   (`superseded`): a newer version has its own job.
2. For each chunking setting, the version's chunks are written. If the
   version already has the same chunks (a job delivered twice), nothing
   changes; if they differ (a re-index after the chunker changed), they
   are replaced.
3. The chunks of every other version of the document are retired:
   `active` becomes false, so they are never retrieved again. They stay
   in the table, for history.
4. One `embed` job per setting is added, in the same transaction.

No model is called here. A page that did not change has no new version,
so no index job and no model call at all.
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.sites import SitesConfig
from crawler.pipeline.chunker import SETTINGS, ChunkPiece, chunk_version
from crawler.pipeline.outbox import EMBED


def same_chunks(existing: list[tuple[int, str]], pieces: list[ChunkPiece]) -> bool:
    """True if the stored (position, content hash) pairs are exactly the new ones."""
    return sorted(existing) == [(piece.position, piece.content_hash) for piece in pieces]


def index_version(session: Session, job: Any, sites: SitesConfig) -> tuple[str, str]:
    """Do the work of one locked `index` job. Returns (outcome, detail)."""
    document = session.execute(
        select(m.Document).where(m.Document.id == job.document_id).with_for_update()
    ).scalar_one()
    version = session.get(m.DocumentVersion, job.version_id)
    if version is None or version.version != document.current_version:
        return "superseded", "a newer version of the document exists"

    site = sites.sites.get(document.site_key)
    boilerplate = site.index.boilerplate if site is not None and site.index else []
    now = datetime.now(UTC)
    counts: list[str] = []
    for setting in SETTINGS.values():
        pieces = chunk_version(version.title, version.blocks, setting, boilerplate)
        existing = session.execute(
            select(m.Chunk.position, m.Chunk.content_hash).where(
                m.Chunk.version_id == version.id, m.Chunk.setting == setting.name
            )
        ).all()
        if not same_chunks([tuple(row) for row in existing], pieces):
            session.execute(
                delete(m.Chunk).where(
                    m.Chunk.version_id == version.id, m.Chunk.setting == setting.name
                )
            )
            if pieces:
                session.execute(
                    insert(m.Chunk).values(
                        [
                            {
                                "document_id": document.id,
                                "version_id": version.id,
                                "site_key": document.site_key,
                                "lang": version.lang,
                                "setting": setting.name,
                                "position": piece.position,
                                "heading_path": piece.heading_path,
                                "first_block": piece.first_block,
                                "last_block": piece.last_block,
                                "text": piece.text,
                                "content_hash": piece.content_hash,
                                "active": True,
                            }
                            for piece in pieces
                        ]
                    )
                )
        else:
            # Already written by an earlier delivery: make sure they count.
            session.execute(
                update(m.Chunk)
                .where(
                    m.Chunk.version_id == version.id,
                    m.Chunk.setting == setting.name,
                    m.Chunk.active.is_(False),
                )
                .values(active=True, retired_at=None)
            )
        session.execute(
            update(m.Chunk)
            .where(
                m.Chunk.document_id == document.id,
                m.Chunk.setting == setting.name,
                m.Chunk.version_id != version.id,
                m.Chunk.active.is_(True),
            )
            .values(active=False, retired_at=now)
        )
        session.execute(
            insert(m.PipelineJob)
            .values(
                kind=EMBED,
                document_id=document.id,
                version_id=version.id,
                setting=setting.name,
                generation=job.generation,
            )
            .on_conflict_do_nothing(constraint="uq_pipeline_jobs_once")
        )
        counts.append(f"{setting.name}: {len(pieces)}")
    return "indexed", "chunks " + ", ".join(counts)
