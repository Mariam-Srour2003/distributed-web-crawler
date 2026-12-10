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
from crawler.evaluation import judge
from crawler.graph import extract
from crawler.graph import update as graph_update
from crawler.jobs.kinds import PIPELINE
from crawler.jobs.lifecycle import Backoff, LostLock, claim, kill, locked, release, retry
from crawler.models.registry import embedding_model
from crawler.pipeline import embed, index
from crawler.pipeline.outbox import ANSWER, EMBED, EXTRACT, INDEX, JUDGE, QUERY
from crawler.rag import answer, graph_answer, query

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
    started = time.monotonic()
    try:
        if kind == INDEX:
            return run_index(job_id, token, settings, started)
        if kind == EMBED:
            return run_embed(job_id, token, settings, started)
        if kind == QUERY:
            return run_query(job_id, token, settings, started)
        if kind == ANSWER:
            return run_answer(job_id, token, settings, started)
        if kind == JUDGE:
            return run_judge(job_id, token, settings, started)
        if kind == EXTRACT:
            return run_extract(job_id, token, settings, started)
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


def finish(job: m.PipelineJob, started: float, *, outcome: str, detail: str) -> None:
    """Release a job that ended well, keeping its time for the dispatch cap."""
    job.seconds = round(time.monotonic() - started, 3)
    release(job, m.DONE, outcome=outcome, detail=detail)


def run_index(job_id: int, token: str, settings: Settings, started: float) -> str:
    sites = load_sites(settings.sites_file)
    with session_scope() as session:
        job = locked(session, PIPELINE, job_id, token)
        outcome, detail = index.index_version(session, job, sites)
        if outcome == "indexed":
            # The graph follows the document: new fields, old evidence out,
            # chunks read again, bare edges deleted (P16 point 8). No model.
            changed = graph_update.after_index(session, job, settings)
            detail += "; graph " + ", ".join(
                f"{name} {value}" for name, value in changed.items() if value not in (0, {}, "")
            )
        finish(job, started, outcome=outcome, detail=detail[:1000])
    return outcome


def run_embed(job_id: int, token: str, settings: Settings, started: float) -> str:
    model = embedding_model(settings)
    with session_scope() as session:
        job = locked(session, PIPELINE, job_id, token)
        document = session.get(m.Document, job.document_id)
        version = session.get(m.DocumentVersion, job.version_id)
        if document is None or version is None or version.version != document.current_version:
            finish(job, started, outcome="superseded", detail="a newer version exists")
            return "superseded"
        todo, cached = embed.to_do(session, job, model.name)

    embedded = calls = 0
    for batch in embed.batches(todo, settings.embed_batch_size):
        with session_scope() as session:
            locked(session, PIPELINE, job_id, token)
            added, hits = embed.embed_batch(
                session,
                model,
                batch,
                dimensions=settings.embedding_dimensions,
                job_id=job_id,
            )
        embedded += added
        cached += hits
        calls += 1 if len(batch) > hits else 0

    with session_scope() as session:
        job = locked(session, PIPELINE, job_id, token)
        detail = f"embedded {embedded}, cache hits {cached}, calls {calls}, model {model.name}"
        finish(job, started, outcome="embedded", detail=detail)
    return "embedded"


def run_query(job_id: int, token: str, settings: Settings, started: float) -> str:
    """Embed the text of a search into the cache, which the API is reading (D-091)."""
    model = embedding_model(settings)
    with session_scope() as session:
        job = locked(session, PIPELINE, job_id, token)
        text = (job.payload or {}).get("text", "")
        if not text:
            kill(session, PIPELINE, job, "a query job without text")
            return "dead"
        _, cached = query.embed_query(
            session, model, text, dimensions=settings.embedding_dimensions, job_id=job_id
        )
        finish(job, started, outcome="embedded", detail="cache hit" if cached else model.name)
    return "embedded"


def run_answer(job_id: int, token: str, settings: Settings, started: float) -> str:
    """Answer a question with cited sources, or refuse (D-092, D-093)."""
    with session_scope() as session:
        payload = dict(locked(session, PIPELINE, job_id, token).payload or {})
    if payload.get("mode") == "graph":
        result = graph_answer.answer_question(settings, job_id, token, payload)
    else:
        result = answer.answer(settings, job_id, token, payload)
    with session_scope() as session:
        job = locked(session, PIPELINE, job_id, token)
        outcome = answer.store(session, job, result)
        finish(job, started, outcome=outcome.split(":")[0], detail=outcome)
    return outcome.split(":")[0]


def run_judge(job_id: int, token: str, settings: Settings, started: float) -> str:
    """Grade one evaluation answer against its expected answer (P15)."""
    with session_scope() as session:
        payload = dict(locked(session, PIPELINE, job_id, token).payload or {})
    result = judge.judge(settings, job_id, token, payload)
    with session_scope() as session:
        job = locked(session, PIPELINE, job_id, token)
        outcome = judge.store(session, job, result)
        finish(job, started, outcome=outcome, detail=outcome)
    return outcome


def run_extract(job_id: int, token: str, settings: Settings, started: float) -> str:
    """Read one chunk for the graph: model, validation, edges with evidence (P16)."""
    outcome, detail = extract.run(settings, job_id, token)
    with session_scope() as session:
        job = locked(session, PIPELINE, job_id, token)
        finish(job, started, outcome=outcome, detail=detail)
    return outcome
