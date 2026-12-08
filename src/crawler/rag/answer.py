"""The `answer` job, mode `rag` (decisions D-092 and D-093).

1. The question's vector: from the cache, or embedded here (a job may
   call a model).
2. Hybrid retrieval over the sites asked for (`retrieve.hybrid`).
3. Refusal before the model when no chunk is close enough
   (`refusal.refuse_before_model`): no model call at all.
4. The sources: the best fused hits, one chunk per property, balanced
   across sites (`context.pick_balanced`), numbered [1] to [n].
5. The model, with the prompt file `prompts/answer_rag.v1.md` and a
   JSON schema. Its call runs outside any transaction.
6. The citation check (`citations.check_citations`), then the refusal
   after the model (`refusal.refusal_after_model`).
7. The result is stored on the job, with the model call, in one
   transaction under the job's lock.

A failed model call (an error, a time-out, JSON that does not fit the
schema) is an exception: the job is retried with backoff, and after the
last attempt it goes to the pipeline's dead-letter list, like every
other pipeline job.
"""

import time
from typing import Any

from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.core.settings import Settings
from crawler.jobs.kinds import PIPELINE
from crawler.jobs.lifecycle import locked
from crawler.models.interface import Usage
from crawler.models.meter import write_call
from crawler.models.registry import embedding_model, language_model
from crawler.rag import prompts, query, refusal, retrieve
from crawler.rag.citations import check_citations
from crawler.rag.context import pick_balanced

ROLE = "answer"
PROMPT_VERSION = "answer_rag.v1"
EXCERPT = 280

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "found": {"type": "boolean"},
        "answer": {"type": "string"},
        "citations": {"type": "array", "items": {"type": "integer"}},
    },
    "required": ["found", "answer", "citations"],
}


class BadModelAnswer(ValueError):
    """The model's JSON does not have the asked shape: the attempt failed."""


def parse_answer(data: dict[str, Any] | None) -> tuple[bool, str, list[int]]:
    if not isinstance(data, dict):
        raise BadModelAnswer("the model gave no JSON object")
    found, text, cited = data.get("found"), data.get("answer"), data.get("citations", [])
    if not isinstance(found, bool) or not isinstance(text, str) or not isinstance(cited, list):
        raise BadModelAnswer(f"the model's JSON does not fit the schema: {str(data)[:200]}")
    numbers = [int(number) for number in cited if isinstance(number, int | float)]
    return found, text.strip(), numbers


def source_block(number: int, source: dict[str, Any]) -> str:
    heading = f" · Section: {source['heading_path']}" if source["heading_path"] else ""
    return (
        f"[{number}] Website: {source['site_key']} · Title: {source['title']}{heading}\n"
        f"{source['text']}"
    )


def describe(number: int, hit: retrieve.Hit, chunk: dict[str, Any]) -> dict[str, Any]:
    """A source as stored with the answer and shown to the reader."""
    return {
        "n": number,
        "chunk_id": hit.chunk_id,
        "document_id": chunk["document_id"],
        "site_key": chunk["site_key"],
        "url": chunk["url"],
        "title": chunk["title"],
        "lang": chunk["lang"],
        "heading_path": chunk["heading_path"],
        "excerpt": chunk["text"][:EXCERPT],
        "rrf_score": round(hit.rrf_score, 6),
        "keyword_position": hit.keyword_position,
        "vector_position": hit.vector_position,
        "vector_distance": (
            round(hit.vector_distance, 4) if hit.vector_distance is not None else None
        ),
    }


def question_vector(settings: Settings, job_id: int, token: str, question: str) -> list[float]:
    model = embedding_model(settings)
    with session_scope() as session:
        locked(session, PIPELINE, job_id, token)
        content_hash, _ = query.embed_query(
            session, model, question, dimensions=settings.embedding_dimensions, job_id=job_id
        )
    with session_scope() as session:
        vector = query.cached_vector(session, model.name, content_hash)
    if vector is None:
        raise RuntimeError("the question's vector is not in the cache after embedding it")
    return vector


def answer(settings: Settings, job_id: int, token: str, payload: dict[str, Any]) -> dict[str, Any]:
    """Do the work of one locked `answer` job. Returns the result to store."""
    timings: dict[str, float] = {}
    clock = time.monotonic()
    question = payload["question"]
    sites = payload["sites"]
    setting = payload.get("setting") or settings.rag_setting

    vector = question_vector(settings, job_id, token, question)
    timings["embed"] = time.monotonic() - clock
    clock = time.monotonic()

    with session_scope() as session:
        found = retrieve.hybrid(
            session,
            question,
            vector,
            model_name=embedding_model(settings).name,
            setting=setting,
            sites=sites,
            candidates=settings.rag_candidates,
            k=settings.rrf_k,
            per_site=settings.rag_site_floor,
            max_distance=settings.rag_max_distance,
        )
        usable = [hit for hit in found.hits if hit.chunk_id is not None]
        picked = pick_balanced(
            usable,
            lambda hit: hit.site_key,
            settings.rag_context_chunks,
            settings.rag_max_site_share,
        )
        chunks = retrieve.chunk_details(session, [hit.chunk_id for hit in picked])
    sources = [
        describe(number, hit, chunks[hit.chunk_id])
        for number, hit in enumerate(picked, start=1)
        if hit.chunk_id in chunks
    ]
    timings["retrieve"] = time.monotonic() - clock
    base: dict[str, Any] = {
        "mode": "rag",
        "question": question,
        "setting": setting,
        "sites": sites,
        "prompt": PROMPT_VERSION,
        "retrieval": {
            "keyword_hits": found.keyword_hits,
            "fused_hits": len(found.hits),
            "best_distance": (
                round(found.best_distance, 4) if found.best_distance is not None else None
            ),
            "max_distance": settings.rag_max_distance,
            "sources_per_site": _per_site(sources),
        },
        "sources": sources,
    }

    if not sources or refusal.refuse_before_model(found.best_distance, settings.rag_max_distance):
        timings["model"] = 0.0
        return {
            **base,
            "status": "refused",
            "refusal": refusal.RETRIEVAL,
            "answer": None,
            "citations": [],
            "model": None,
            "seconds": _rounded(timings),
        }

    clock = time.monotonic()
    llm = language_model(settings)
    prompt = prompts.load(settings.prompts_dir, PROMPT_VERSION)
    filled = prompt.fill(
        question=question,
        sources="\n\n".join(source_block(s["n"], chunks[s["chunk_id"]]) for s in sources),
    )
    completion = llm.complete(
        prompt.system, filled, schema=SCHEMA, max_tokens=settings.answer_max_tokens
    )
    timings["model"] = time.monotonic() - clock
    model_found, text, listed = parse_answer(completion.data)
    checked = check_citations(text, listed, len(sources))
    reason = refusal.refusal_after_model(model_found, checked.supported)
    usage = completion.usage
    if not usage.seconds:
        usage = usage + Usage(seconds=timings["model"])
    return {
        **base,
        "status": "refused" if reason else "answered",
        "refusal": reason,
        "answer": checked.text if not reason else None,
        "model_text": text,
        "citations": list(checked.cited) if not reason else [],
        "dropped_citations": checked.dropped,
        "model": llm.name,
        "usage": {
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
            "seconds": round(usage.seconds, 3),
        },
        "seconds": _rounded(timings),
        "_usage": usage,
    }


def store(session: Any, job: m.PipelineJob, result: dict[str, Any]) -> str:
    """Keep the result (and its model call) on the job. Returns the outcome."""
    usage = result.pop("_usage", None)
    if usage is not None:
        write_call(session, role=ROLE, model=result["model"], items=1, usage=usage, job_id=job.id)
    job.result = result
    return "answered" if result["status"] == "answered" else f"refused: {result['refusal']}"


def _per_site(sources: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for source in sources:
        counts[source["site_key"]] = counts.get(source["site_key"], 0) + 1
    return counts


def _rounded(timings: dict[str, float]) -> dict[str, float]:
    return {name: round(value, 3) for name, value in timings.items()}
