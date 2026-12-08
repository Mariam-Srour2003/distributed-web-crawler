"""The `embed` job: give every chunk of one version and setting a vector.

The cache is the `embeddings` table, keyed by (model, content hash): a
text that was embedded once, for any document, is never sent to the
model again. The job reads which of its chunks still miss a vector and
sends them in batches. Each batch is one transaction, after checking
that the job is still locked by this worker:

1. take a transaction-scoped advisory lock on each text of the batch
   (model and hash, in sorted order, so two batches never deadlock);
2. read the cache again: another job may have embedded a text since;
3. call the model for the texts still missing, and store their vectors
   with the `model_calls` row of that call;
4. commit, which releases the locks.

Two jobs that share a text (the same chunk in both settings, or two
copies of one listing) so never both send it: the second waits for
the first, then finds it in the cache. Without the locks, the first
full index of `lr-dev` sent 93 of 16,002 texts twice.

If the worker dies in the middle, the batches already stored stay; the
job is given back by the sweeper and the next worker sends only what is
still missing. A batch whose call was running at the moment of the kill
is sent again, but stored once (`ON CONFLICT DO NOTHING`), and only the
call that was stored is counted.
"""

import time
from collections.abc import Iterator
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.models.cache import cache_key
from crawler.models.interface import EmbeddingModel, Usage
from crawler.models.meter import write_call

ROLE = "embed"


def missing(rows: list[tuple[str, str]], cached: set[str]) -> list[tuple[str, str]]:
    """(hash, text) pairs still to embed: not cached, each hash once, in order."""
    seen = set(cached)
    todo = []
    for content_hash, chunk_text in rows:
        if content_hash in seen:
            continue
        seen.add(content_hash)
        todo.append((content_hash, chunk_text))
    return todo


def batches(items: list[Any], size: int) -> Iterator[list[Any]]:
    for start in range(0, len(items), size):
        yield items[start : start + size]


def to_do(session: Session, job: Any, model_name: str) -> tuple[list[tuple[str, str]], int]:
    """What the job still has to embed, and how many of its chunks are cached."""
    rows = session.execute(
        select(m.Chunk.content_hash, m.Chunk.text)
        .where(m.Chunk.version_id == job.version_id, m.Chunk.setting == job.setting)
        .order_by(m.Chunk.position)
    ).all()
    hashes = sorted({row[0] for row in rows})
    cached: set[str] = set()
    if hashes:
        cached = set(
            session.execute(
                text(
                    "SELECT content_hash FROM embeddings "
                    "WHERE model = :model AND content_hash = ANY(:hashes)"
                ),
                {"model": model_name, "hashes": hashes},
            ).scalars()
        )
    todo = missing([(row[0], row[1]) for row in rows], cached)
    return todo, len(hashes) - len(todo)


def vector_literal(vector: list[float]) -> str:
    return "[" + ",".join(repr(float(value)) for value in vector) + "]"


def store_batch(
    session: Session,
    *,
    model_name: str,
    dimensions: int,
    hashes: list[str],
    vectors: list[list[float]],
    usage: Usage,
    job_id: int,
    role: str = ROLE,
) -> int:
    """Store one batch of vectors and its call. Returns the rows really added."""
    if len(vectors) != len(hashes):
        raise ValueError(f"the model returned {len(vectors)} vectors for {len(hashes)} texts")
    for vector in vectors:
        if len(vector) != dimensions:
            raise ValueError(f"a vector has {len(vector)} dimensions, not {dimensions}")
    added = 0
    for content_hash, vector in zip(hashes, vectors, strict=True):
        added += session.execute(
            text(
                "INSERT INTO embeddings (cache_key, model, content_hash, vector) "
                "VALUES (:key, :model, :hash, CAST(:vector AS vector)) "
                "ON CONFLICT DO NOTHING"
            ),
            {
                "key": cache_key(ROLE, model_name, content_hash),
                "model": model_name,
                "hash": content_hash,
                "vector": vector_literal(vector),
            },
        ).rowcount
    write_call(session, role=role, model=model_name, items=len(hashes), usage=usage, job_id=job_id)
    return added


def lock_texts(session: Session, model_name: str, hashes: list[str]) -> None:
    """Hold a lock on each text until the transaction ends (see the module)."""
    for content_hash in sorted(set(hashes)):
        session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": f"embed|{model_name}|{content_hash}"},
        )


def cached_among(session: Session, model_name: str, hashes: list[str]) -> set[str]:
    return set(
        session.execute(
            text(
                "SELECT content_hash FROM embeddings "
                "WHERE model = :model AND content_hash = ANY(:hashes)"
            ),
            {"model": model_name, "hashes": sorted(set(hashes))},
        ).scalars()
    )


def embed_batch(
    session: Session,
    model: EmbeddingModel,
    batch: list[tuple[str, str]],
    *,
    dimensions: int,
    job_id: int | None,
    role: str = ROLE,
) -> tuple[int, int]:
    """Embed one batch of (hash, text) under the text locks.

    Returns (vectors added, cache hits). Runs inside the caller's
    transaction, which must be committed to release the locks.
    """
    hashes = [content_hash for content_hash, _ in batch]
    lock_texts(session, model.name, hashes)
    already = cached_among(session, model.name, hashes)
    todo = [
        (content_hash, chunk_text)
        for content_hash, chunk_text in batch
        if content_hash not in already
    ]
    if not todo:
        return 0, len(batch)
    started = time.monotonic()
    result = model.embed([chunk_text for _, chunk_text in todo])
    usage = result.usage
    if not usage.seconds:
        usage = usage + Usage(seconds=time.monotonic() - started)
    added = store_batch(
        session,
        model_name=model.name,
        dimensions=dimensions,
        hashes=[content_hash for content_hash, _ in todo],
        vectors=result.vectors,
        usage=usage,
        job_id=job_id,
        role=role,
    )
    return added, len(batch) - len(todo)
