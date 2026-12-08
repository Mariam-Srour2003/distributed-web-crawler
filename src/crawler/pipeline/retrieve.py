"""Finding the chunks closest to a query vector (the first piece of P14).

Only **active** chunks are searched: the chunks of a version that was
replaced are retired by the index job and never come back here. A chunk
is found through its content hash in the embedding cache, for the model
that embedded the query.

This is an exact search: it compares the query with every active chunk
of the setting. With about ten thousand chunks it is fast enough; the
HNSW index on `embeddings` serves searches that do not filter (P14 may
switch to it).
"""

from dataclasses import dataclass

from sqlalchemy import text
from sqlalchemy.orm import Session

from crawler.pipeline.embed import vector_literal


@dataclass(frozen=True)
class Hit:
    chunk_id: int
    document_id: int
    version_id: int
    heading_path: str
    text: str
    distance: float


def nearest(
    session: Session, query: list[float], *, model_name: str, setting: str, limit: int = 10
) -> list[Hit]:
    rows = session.execute(
        text(
            "SELECT c.id, c.document_id, c.version_id, c.heading_path, c.text, "
            "e.vector <=> CAST(:query AS vector) AS distance "
            "FROM chunks c JOIN embeddings e "
            "ON e.content_hash = c.content_hash AND e.model = :model "
            "WHERE c.active AND c.setting = :setting "
            "ORDER BY distance LIMIT :limit"
        ),
        {
            "query": vector_literal(query),
            "model": model_name,
            "setting": setting,
            "limit": limit,
        },
    ).all()
    return [Hit(*row) for row in rows]
