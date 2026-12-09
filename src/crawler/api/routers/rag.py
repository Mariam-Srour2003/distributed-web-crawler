"""Hybrid search and cited answers (P14, decisions D-091 to D-093).

No model is called here. `/search/hybrid` reads the query's vector from
the cache or waits for a `query` job; `/ask` adds an `answer` job and
returns at once, and the client reads `/ask/{id}` until it is done.
"""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status

from crawler.api import schemas
from crawler.api.auth import current_user
from crawler.api.routers.deps import NOT_FOUND, AppSettings, Viewer, site_keys
from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.models.registry import embedding_model_name
from crawler.pipeline.outbox import ANSWER
from crawler.rag import query, retrieve

router = APIRouter(tags=["hybrid search and answers"], dependencies=[Depends(current_user)])


@router.get("/search/hybrid", response_model=schemas.HybridPage)
def hybrid_search(
    settings: AppSettings,
    user: Viewer,
    q: Annotated[str, Query(min_length=1, max_length=300, description="English or Arabic.")],
    site: Annotated[str | None, Query(description="Key of one site.")] = None,
    setting: Annotated[
        Literal["large", "small"] | None, Query(description="Chunking setting.")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> dict:
    """Keyword and vector search, fused with reciprocal rank fusion.

    One hit per property. Each hit shows its place and score on both
    sides, so the fusion can be followed: `rrf_score` is the sum over
    the sides of 1 / (k + position). If the query's vector is not ready
    within the wait (no embed worker, the model is down), the search
    runs on keywords only and `vector.used` is false.
    """
    sites = site_keys(settings, site)
    chosen = setting or settings.rag_setting
    found_vector = query.vector_for(settings, q, requested_by=user.username)
    with session_scope() as session:
        found = retrieve.hybrid(
            session,
            q,
            found_vector.vector,
            model_name=embedding_model_name(settings),
            setting=chosen,
            sites=sites,
            candidates=settings.rag_candidates,
            k=settings.rrf_k,
            per_site=settings.rag_site_floor,
            max_distance=settings.rag_max_distance,
            place_names=settings.rag_place_names,
        )
        page = found.hits[:limit]
        documents = retrieve.document_details(session, [hit.document_id for hit in page])
        chunks = retrieve.chunk_details(
            session, [hit.chunk_id for hit in page if hit.chunk_id is not None]
        )
    items = []
    for position, hit in enumerate(page, start=1):
        document = documents[hit.document_id]
        chunk = chunks.get(hit.chunk_id) if hit.chunk_id is not None else None
        items.append(
            {
                "position": position,
                "document_id": hit.document_id,
                "site_key": hit.site_key,
                "url": document["url"],
                "title": document["title"],
                "lang": document["lang"],
                "chunk_id": hit.chunk_id,
                "heading_path": chunk["heading_path"] if chunk else None,
                "excerpt": chunk["text"][:280] if chunk else None,
                "rrf_score": round(hit.rrf_score, 6),
                "keywords": {
                    "position": hit.keyword_position,
                    "score": round(hit.keyword_rank, 6) if hit.keyword_rank is not None else None,
                },
                "vectors": {
                    "position": hit.vector_position,
                    "score": (
                        round(hit.vector_distance, 4) if hit.vector_distance is not None else None
                    ),
                },
            }
        )
    return {
        "query": q,
        "sites": sites,
        "setting": chosen,
        "k": settings.rrf_k,
        "candidates": settings.rag_candidates,
        "vector": {
            "used": found_vector.vector is not None,
            "source": found_vector.source,
            "job_id": found_vector.job_id,
            "waited_seconds": round(found_vector.waited_seconds, 3),
        },
        "keyword_hits": found.keyword_hits,
        "best_distance": round(found.best_distance, 4) if found.best_distance is not None else None,
        "total": len(found.hits),
        "items": items,
    }


def ask_job(job: m.PipelineJob) -> dict:
    payload = job.payload or {}
    return {
        "id": job.id,
        "state": job.state,
        "question": payload.get("question", ""),
        "mode": payload.get("mode", "rag"),
        "sites": payload.get("sites", []),
        "requested_by": job.requested_by,
        "created_at": job.created_at,
        "state_changed_at": job.state_changed_at,
        "attempts": job.attempts,
        "last_error": job.last_error,
        "seconds": job.seconds,
        "result": job.result,
    }


@router.post("/ask", response_model=schemas.AskJob, status_code=status.HTTP_202_ACCEPTED)
def ask(request: schemas.AskRequest, settings: AppSettings, user: Viewer) -> dict:
    """Ask a question. The answer is made by a queued job: read `/ask/{id}`.

    The job retrieves chunks (hybrid search), asks the model for an
    answer with numbered citations, and checks every citation against
    the retrieved chunks. When the chunks do not hold the answer, the
    result is a refusal, not a guess. A model call that fails is
    retried; after the last attempt the job is in the pipeline's
    dead-letter list.

    With `mode: "graph"` the same job takes its sources from the
    knowledge graph: it finds the landmark, project or place the
    question names, follows the edges to the listings, and stores the
    path with the answer (`result.graph`). The checks are the same.
    """
    sites = site_keys(settings, request.site)
    with session_scope() as session:
        job = m.PipelineJob(
            kind=ANSWER,
            setting=request.setting or settings.rag_setting,
            payload={
                "question": " ".join(request.question.split()),
                "mode": request.mode,
                "sites": sites,
                "setting": request.setting or settings.rag_setting,
            },
            requested_by=user.username,
        )
        session.add(job)
        session.flush()
        session.refresh(job)
        return ask_job(job)


@router.get("/ask/{job_id}", response_model=schemas.AskJob, responses=NOT_FOUND)
def ask_result(job_id: int, user: Viewer) -> dict:
    """The state of a question, and its result once the job is done.

    A viewer sees the questions they asked; an admin sees every one.
    """
    with session_scope() as session:
        job = session.get(m.PipelineJob, job_id)
        if (
            job is None
            or job.kind != ANSWER
            or (user.role != "admin" and job.requested_by != user.username)
        ):
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"no question {job_id}")
        return ask_job(job)
