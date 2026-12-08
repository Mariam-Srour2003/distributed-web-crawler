"""What a pipeline worker does with one message: `crawler.pipeline_job`.

The same lifecycle as a crawl task (decision D-080): claim with a
conditional update, write only under the lock token, leave through
`release`, `retry` or `kill`. An error that was not foreseen counts as a
failed attempt; after the last one the job goes to the pipeline's
dead-letter list. A worker that dies leaves the job `in_progress`, and
the scheduler's sweeper gives it back.
"""

import logging
import time

from celery.exceptions import SoftTimeLimitExceeded

from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.core.settings import Settings, get_settings
from crawler.core.sites import load_sites
from crawler.jobs.kinds import PIPELINE
from crawler.jobs.lifecycle import Backoff, LostLock, claim, locked, release, retry
from crawler.models.interface import Usage
from crawler.models.registry import embedding_model
from crawler.pipeline import embed, index
from crawler.pipeline.outbox import EMBED, INDEX

logger = logging.getLogger("crawler.pipeline")


def backoff(settings: Settings) -> Backoff:
    return Backoff(
        max_attempts=settings.max_attempts,
        base_seconds=settings.backoff_base_seconds,
        cap_seconds=settings.backoff_cap_seconds,
    )


def run(job_id: int, worker_name: str) -> str:
    """Process one pipeline job. Returns a short word saying how it ended."""
    settings = get_settings()
    claimed = claim(PIPELINE, job_id, worker_name)
    if claimed is None:
        return "dropped"
    columns, token = claimed
    kind = columns[PIPELINE.claim_columns.index("kind")]
    try:
        if kind == INDEX:
            return run_index(job_id, token, settings)
        if kind == EMBED:
            return run_embed(job_id, token, settings)
        return _retry(job_id, token, settings, f"unknown pipeline job kind {kind!r}")
    except LostLock:
        logger.warning("pipeline job %s: lock lost, result discarded", job_id)
        return "lost-lock"
    except SoftTimeLimitExceeded:
        return _retry(job_id, token, settings, "time limit reached")
    except Exception as error:
        logger.exception("pipeline job %s: unexpected error", job_id)
        return _retry(job_id, token, settings, f"{type(error).__name__}: {error}"[:500])


def _retry(job_id: int, token: str, settings: Settings, error: str) -> str:
    try:
        return retry(PIPELINE, job_id, token, backoff(settings), error, 0.0)
    except LostLock:
        return "lost-lock"


def run_index(job_id: int, token: str, settings: Settings) -> str:
    sites = load_sites(settings.sites_file)
    with session_scope() as session:
        job = locked(session, PIPELINE, job_id, token)
        outcome, detail = index.index_version(session, job, sites)
        release(job, m.DONE, outcome=outcome, detail=detail)
    return outcome


def run_embed(job_id: int, token: str, settings: Settings) -> str:
    model = embedding_model(settings)
    with session_scope() as session:
        job = locked(session, PIPELINE, job_id, token)
        document = session.get(m.Document, job.document_id)
        version = session.get(m.DocumentVersion, job.version_id)
        if document is None or version is None or version.version != document.current_version:
            release(job, m.DONE, outcome="superseded", detail="a newer version exists")
            return "superseded"
        todo, cached = embed.to_do(session, job, model.name)

    embedded = calls = 0
    for batch in embed.batches(todo, settings.embed_batch_size):
        started = time.monotonic()
        result = model.embed([chunk_text for _, chunk_text in batch])
        usage = result.usage
        if not usage.seconds:
            usage = usage + Usage(seconds=time.monotonic() - started)
        with session_scope() as session:
            locked(session, PIPELINE, job_id, token)
            embedded += embed.store_batch(
                session,
                model_name=model.name,
                dimensions=settings.embedding_dimensions,
                hashes=[content_hash for content_hash, _ in batch],
                vectors=result.vectors,
                usage=usage,
                job_id=job_id,
            )
        calls += 1

    with session_scope() as session:
        job = locked(session, PIPELINE, job_id, token)
        detail = f"embedded {embedded}, cache hits {cached}, calls {calls}, model {model.name}"
        release(job, m.DONE, outcome="embedded", detail=detail)
    return "embedded"
