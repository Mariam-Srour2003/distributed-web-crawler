"""The `answer` job, mode `rag` (decisions D-092, D-093, D-095 and D-096).

1. The question's vector: from the cache, or embedded here (a job may
   call a model).
2. Hybrid retrieval over the sites asked for (`retrieve.hybrid`).
3. Refusal before the model when no chunk is close enough
   (`refusal.refuse_before_model`): no model call at all.
4. The sources: the best fused hits, one chunk per property, balanced
   across sites (`context.pick_balanced`), numbered [1] to [n].
5. The model, with the prompt file `prompts/answer_rag.v2.md` and a
   JSON schema. Its call runs outside any transaction.
6. The review of its answer: contact details removed (the Phase 1
   rules, a second guard besides rule 7 of the prompt), the markers
   checked (`citations.check_citations`), every figure checked against
   the sources cited in its sentence (`figures.check_figures`).
7. If the answer has no valid marker or a figure no cited source holds,
   the model is asked once more with the problems named (the prompt's
   `retry` part). After that, an answer with no valid marker is refused
   (`no_valid_citation`); one with unsupported figures is shown with a
   warning that names them (D-096).
8. The result is stored on the job, with the model calls, in one
   transaction under the job's lock.

A failed model call (an error, a time-out, JSON that does not fit the
schema) is an exception: the job is retried with backoff, and after the
last attempt it goes to the pipeline's dead-letter list, like every
other pipeline job.
"""

import time
from collections.abc import Callable
from typing import Any

from crawler.core import models as m
from crawler.core.contacts import remove_contacts
from crawler.core.db import session_scope
from crawler.core.settings import Settings
from crawler.jobs.kinds import PIPELINE
from crawler.jobs.lifecycle import locked
from crawler.models.interface import Usage
from crawler.models.meter import write_call
from crawler.models.registry import embedding_model, language_model
from crawler.rag import prompts, query, refusal, rerank, retrieve
from crawler.rag.citations import Checked, check_citations
from crawler.rag.context import pick_balanced
from crawler.rag.figures import Unsupported, check_figures

ROLE = "answer"
PROMPT_VERSION = "answer_rag.v2"
EXCERPT = 280
RANKING = 10  # properties of the fused ranking kept with the result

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


def source_heading(source: dict[str, Any]) -> str:
    """The first line of a source, after its number."""
    heading = f" · Section: {source['heading_path']}" if source.get("heading_path") else ""
    return f"Website: {source['site_key']} · Title: {source['title']}{heading}"


def source_block(number: int, source: dict[str, Any]) -> str:
    return f"[{number}] {source_heading(source)}\n{source['text']}"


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
            place_names=settings.rag_place_names,
        )
        usable = [hit for hit in found.hits if hit.chunk_id is not None]
        # The re-ranker (off by default) reorders the first candidates
        # before the context is built and before the ranking is recorded.
        timings["retrieve"] = time.monotonic() - clock
        reranked = rerank.rerank_hits(session, settings, question, usable)
        if reranked.info:
            timings["rerank"] = reranked.info["seconds"]
        clock = time.monotonic()
        usable = reranked.hits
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
    timings["retrieve"] = timings["retrieve"] + time.monotonic() - clock
    # Hits with no chunk keep their place after the re-ranked ones in the
    # recorded ranking; with the re-ranker off this is the fused order.
    ranked = usable + [hit for hit in found.hits if hit.chunk_id is None]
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
            "place_spellings": list(found.spellings),
            "sources_per_site": _per_site(sources),
            # The fused order before the sources are balanced across
            # sites: what Recall@5 is measured on (P15).
            "ranking": [
                {"property": hit.property, "document_id": hit.document_id, "site_key": hit.site_key}
                for hit in ranked[:RANKING]
            ],
            "reranker": reranked.info or None,
        },
        "sources": sources,
    }

    if not sources or refusal.refuse_before_model(found.best_distance, settings.rag_max_distance):
        return {**base, **refused_before_model(refusal.RETRIEVAL, timings)}

    texts = {s["n"]: chunks[s["chunk_id"]]["text"] for s in sources}
    return {**base, **ask_model(settings, PROMPT_VERSION, question, sources, texts, timings)}


def ask_model(
    settings: Settings,
    prompt_version: str,
    question: str,
    sources: list[dict[str, Any]],
    texts: dict[int, str],
    timings: dict[str, float],
    headings: dict[int, str] | None = None,
    extra: dict[str, str] | None = None,
    more_problems: Callable[[str], list[str]] | None = None,
) -> dict[str, Any]:
    """Ask the model, review its answer, ask once more if needed (both modes).

    `texts` is what the model is shown of each source and what the
    figures are checked against. Returns the part of the result that
    comes from the model: status, answer, citations, warnings, usage.
    `extra` fills further placeholders of the prompt's user part (the
    notes of the graph walk). `more_problems` names further faults of an
    answer text that are worth asking again for (graph mode: a rule's
    match given as a fact).
    """
    clock = time.monotonic()
    llm = language_model(settings)
    prompt = prompts.load(settings.prompts_dir, prompt_version)
    blocks = []
    for source in sources:
        heading = (headings or {}).get(source["n"]) or source_heading(source)
        blocks.append(f"[{source['n']}] {heading}\n{texts[source['n']]}")
    filled = prompt.fill(question=question, sources="\n\n".join(blocks), **(extra or {}))
    completion = llm.complete(
        prompt.system, filled, schema=SCHEMA, max_tokens=settings.answer_max_tokens
    )
    usage = _usage(completion.usage, time.monotonic() - clock)
    model_found, raw, _listed = parse_answer(completion.data)
    review = review_answer(raw, texts)
    retry: dict[str, Any] | None = None
    problems = review.problems + (more_problems(review.text) if more_problems else [])
    if model_found and problems and prompt.retry:
        retry = {"problems": problems, "first_answer": review.text}
        clock_retry = time.monotonic()
        completion = llm.complete(
            prompt.system,
            filled
            + "\n\n"
            + prompt.fill_retry(
                previous=review.text, problems="\n".join(f"- {p}" for p in problems)
            ),
            schema=SCHEMA,
            max_tokens=settings.answer_max_tokens,
        )
        usage = usage + _usage(completion.usage, time.monotonic() - clock_retry)
        model_found, raw, _listed = parse_answer(completion.data)
        review = review_answer(raw, texts, contacts_before=review.contacts_removed)
    timings["model"] = time.monotonic() - clock
    reason = refusal.refusal_after_model(model_found, review.checked.supported, review.checked.text)
    return {
        "status": "refused" if reason else "answered",
        "refusal": reason,
        "answer": review.checked.text if not reason else None,
        "model_text": review.text,
        "citations": list(review.checked.cited) if not reason else [],
        "dropped_citations": review.checked.dropped,
        "figure_warnings": [u.as_dict() for u in review.unsupported] if not reason else [],
        "contacts_removed": review.contacts_removed,
        "retry": retry,
        "model": llm.name,
        "model_calls": 2 if retry else 1,
        "usage": {
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
            "seconds": round(usage.seconds, 3),
        },
        "seconds": _rounded(timings),
        "_usage": usage,
    }


def refused_before_model(reason: str, timings: dict[str, float]) -> dict[str, Any]:
    """The model part of a result when the job refuses without calling the model."""
    timings["model"] = 0.0
    return {
        "status": "refused",
        "refusal": reason,
        "answer": None,
        "citations": [],
        "model": None,
        "seconds": _rounded(timings),
    }


class Review:
    """What the checks found in one model answer."""

    def __init__(
        self, text: str, checked: Checked, unsupported: list[Unsupported], contacts_removed: int
    ) -> None:
        self.text = text
        self.checked = checked
        self.unsupported = unsupported
        self.contacts_removed = contacts_removed

    @property
    def problems(self) -> list[str]:
        """The problems to name when the model is asked again."""
        found = []
        if not self.checked.supported:
            found.append(
                "The answer text has no valid source marker such as [1]: "
                "every sentence must end with the number of its source."
            )
        for item in self.unsupported:
            where = (
                "the source(s) " + "".join(f"[{n}]" for n in item.cited)
                if item.cited
                else "no source: its sentence has no marker"
            )
            found.append(
                f'The figure "{item.figure}" is not in {where}. Sentence: "{item.sentence}"'
            )
        return found


def review_answer(raw: str, texts: dict[int, str], *, contacts_before: int = 0) -> Review:
    """Remove contact details, then check the markers and the figures of an answer."""
    text, removed = remove_contacts(raw)
    checked = check_citations(text, len(texts))
    unsupported = check_figures(checked.text, texts) if checked.supported else []
    return Review(text, checked, unsupported, contacts_before + removed)


def _usage(usage: Usage, seconds: float) -> Usage:
    return usage if usage.seconds else usage + Usage(seconds=seconds)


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
