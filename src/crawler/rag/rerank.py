"""Re-ranking of the hybrid candidates (P17, bonus A+, decision D-124).

When `RERANKER_PROVIDER` is not `none`, the first `RERANK_CANDIDATES`
hits of the fused hybrid ranking are scored by a cross-encoder against
the question, each on the text of its closest chunk, and put in the
order of those scores. The hits after them keep their fused order.
Everything after this step (the balance across sites, the context, the
ranking that Recall@5 is measured on) reads the new order.

Mode `rag` only: in mode `graph` the sources are chosen by the graph
walk, and re-ranking them is not what the bonus asks.

The step runs inside the queued `answer` job, like every model call.
"""

import time
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from crawler.core.settings import Settings
from crawler.models.registry import reranker
from crawler.rag import retrieve


@dataclass
class Reranked:
    hits: list[retrieve.Hit]
    # What the result records: the model, the candidates scored, the
    # scores in the new order, and the seconds. Empty when switched off.
    info: dict[str, Any] = field(default_factory=dict)


def reorder(hits: list[retrieve.Hit], scores: list[float]) -> list[retrieve.Hit]:
    """The first len(scores) hits by score, highest first; the rest after. Pure.

    Equal scores keep the fused order.
    """
    head = list(zip(hits[: len(scores)], scores, strict=True))
    order = sorted(range(len(head)), key=lambda i: (-head[i][1], i))
    return [head[i][0] for i in order] + list(hits[len(scores) :])


def rerank_hits(
    session: Session, settings: Settings, question: str, hits: list[retrieve.Hit]
) -> Reranked:
    """Re-rank the first candidates of `hits` (those with a chunk), or leave them."""
    model = reranker(settings)
    if model is None or not hits:
        return Reranked(hits=hits)
    clock = time.monotonic()
    head = hits[: settings.rerank_candidates]
    chunks = retrieve.chunk_details(session, [hit.chunk_id for hit in head])
    texts = [chunks[hit.chunk_id]["text"] if hit.chunk_id in chunks else "" for hit in head]
    ranking = model.rerank(question, texts)
    reordered = reorder(hits, ranking.scores)
    scored = sorted(zip(head, ranking.scores, strict=True), key=lambda pair: -pair[1])
    return Reranked(
        hits=reordered,
        info={
            "model": model.name,
            "candidates": len(head),
            "scores": [
                {"document_id": hit.document_id, "score": round(score, 4)} for hit, score in scored
            ],
            "seconds": round(time.monotonic() - clock, 3),
            "usage": {
                "input_tokens": ranking.usage.input_tokens,
                "seconds": round(ranking.usage.seconds, 3),
            },
        },
    )
