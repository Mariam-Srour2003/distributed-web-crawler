"""The vector of a search's text, without a model call in the API (decision D-091).

`CLAUDE.md` allows model calls only in queued pipeline jobs, never inside
an API request. A hybrid search needs the vector of its text, so:

1. The API looks the text up in the embedding cache (`embeddings`, by
   model and text hash): a text searched before costs nothing.
2. On a miss it adds a `query` job and waits for the vector to appear
   in the cache, reading the database every 100 ms. The job goes
   through the scheduler to the `pipeline.query` queue, which the embed
   workers read, with the same retries and dead-letter list as every
   other job.
3. If no vector came within `query_wait_seconds` (no embed worker, a
   model that is down, a job that died), the search answers with
   keywords only and says so (`vector_used` false). It is never blocked.

The text is normalized first (spaces), so two spellings of one search
share their vector.
"""

import json
import time
from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.core.settings import Settings
from crawler.models.cache import text_hash
from crawler.models.interface import EmbeddingModel
from crawler.models.registry import embedding_model_name
from crawler.pipeline import embed
from crawler.pipeline.outbox import QUERY

ROLE = "query"
POLL_SECONDS = 0.1


def normalize(query: str) -> str:
    return " ".join(query.split())


def cached_vector(session: Session, model_name: str, content_hash: str) -> list[float] | None:
    row = session.execute(
        text("SELECT vector::text FROM embeddings WHERE model = :model AND content_hash = :hash"),
        {"model": model_name, "hash": content_hash},
    ).scalar()
    return json.loads(row) if row is not None else None


@dataclass(frozen=True)
class QueryVector:
    vector: list[float] | None
    # "cache" (found at once), "job" (a query job made it), "timeout",
    # or "failed" (the job ended in the dead-letter list).
    source: str
    job_id: int | None
    waited_seconds: float


def vector_for(settings: Settings, query: str, *, requested_by: str | None) -> QueryVector:
    """The query's vector from the cache, or from a `query` job (API side)."""
    started = time.monotonic()
    query = normalize(query)
    model_name = embedding_model_name(settings)
    content_hash = text_hash(query)
    with session_scope() as session:
        vector = cached_vector(session, model_name, content_hash)
        if vector is not None:
            return QueryVector(vector, "cache", None, time.monotonic() - started)
        job = m.PipelineJob(
            kind=QUERY,
            setting="",
            payload={"text": query, "content_hash": content_hash, "model": model_name},
            requested_by=requested_by,
        )
        session.add(job)
        session.flush()
        job_id = job.id
    deadline = started + settings.query_wait_seconds
    while time.monotonic() < deadline:
        time.sleep(POLL_SECONDS)
        with session_scope() as session:
            vector = cached_vector(session, model_name, content_hash)
            if vector is not None:
                return QueryVector(vector, "job", job_id, time.monotonic() - started)
            state = session.get(m.PipelineJob, job_id).state
        if state == m.DEAD:
            return QueryVector(None, "failed", job_id, time.monotonic() - started)
    return QueryVector(None, "timeout", job_id, time.monotonic() - started)


def embed_query(
    session: Session, model: EmbeddingModel, query: str, *, dimensions: int, job_id: int
) -> tuple[str, bool]:
    """Embed one text into the cache (worker side). Returns (hash, was it cached)."""
    query = normalize(query)
    content_hash = text_hash(query)
    added, hits = embed.embed_batch(
        session, model, [(content_hash, query)], dimensions=dimensions, job_id=job_id, role=ROLE
    )
    return content_hash, hits > 0 and added == 0
