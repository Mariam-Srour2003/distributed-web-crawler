"""The `extract` job: facts about a listing from one chunk, validated (P16).

One job is one chunk. The steps:

1. **Prefilter** (`commands.prefiltered`), when jobs are added: only
   chunks that name a seed entry or use a word of nearness or of a
   project reach the model, and the amenity chunks of the listings
   that name a seed entry. The other chunks are not read.
2. **Cache**: the model's answer is kept per (model, prompt version,
   chunk text). The same text is never sent twice, for any document.
3. **Model call** through the model interface, with the JSON schema.
   An answer that is not JSON of the asked shape is asked for once
   more, then stored as invalid and rejected (`invalid_output`).
4. **Validation** (`validate`): every fact is checked against the
   ontology, the landmark seed, the amenity vocabulary and the chunk's
   own text. A fact that fails goes to `kg_rejects` with its reason;
   nothing is dropped silently.
5. **Store**: accepted facts become edges from the listing's node, each
   with its evidence: the chunk, the document version and the passage.

Two rules of `validate` correct what the model is known to get wrong
(D-119, D-120). Both read the model's own evidence; neither calls it:

- **A road is not a landmark** (`only_in_a_road_name`): a `NEAR` is
  refused (`road_name`) when the landmark's name stands in the
  evidence only as part of a road's name: "NDU highway", "Mall
  street", "طريق المطار".
- **A project given as a landmark** (`said_to_be_in`): the model
  labels most seed projects as landmarks, and the ontology has no
  `NEAR` to a project. When the name is a project of the seed and the
  evidence says the listing is in or at it ("for rent in Samaya"),
  the fact is read as `IN_PROJECT`; the edge carries `rule:
  project_in`.

`validate` and `needs_model` are pure: no model, no database.
"""

import re
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.contacts import remove_contacts
from crawler.core.db import session_scope
from crawler.core.places import normalize_alias
from crawler.core.settings import Settings
from crawler.graph import build, ontology, seed, store
from crawler.jobs.kinds import PIPELINE
from crawler.jobs.lifecycle import locked
from crawler.models.cache import cache_key
from crawler.models.interface import Usage
from crawler.models.meter import write_call
from crawler.models.registry import language_model
from crawler.rag import prompts

ROLE = "extract"
PROMPT_VERSION = "extract.v1"

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "facts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "edge": {"type": "string", "enum": sorted(ontology.MODEL_EDGES)},
                    "target_type": {
                        "type": "string",
                        "enum": sorted(set(ontology.MODEL_EDGES.values())),
                    },
                    "name": {"type": "string"},
                    "distance": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["edge", "target_type", "name", "distance", "evidence"],
            },
        }
    },
    "required": ["facts"],
}

# --- 1. The prefilter ---------------------------------------------------------------

# Words that can introduce a landmark or a project (English, French
# spellings the sites use, Arabic). A rule, not a model.
HINTS = re.compile(
    r"(?i)\b(?:near|nearby|next to|close to|closeby|minutes?|mins?|walking distance|"
    r"steps (?:from|away)|opposite|facing|behind|across from|adjacent|proximity|"
    r"project|tower|towers|resort|compound|residence|complex)\b"
    r"|بالقرب|قرب|بجانب|مقابل|خلف|دقائق|دقيقة|دقيقتان|مسافة|مشروع|برج|منتجع|مجمع"
)


def needs_model(chunk_text: str, matcher: seed.Matcher) -> bool:
    """Whether a chunk can hold a fact only the model supplies."""
    return bool(HINTS.search(chunk_text)) or bool(matcher.mentions(chunk_text))


def select_chunks(chunks: list[Any], matcher: seed.Matcher) -> list[tuple[Any, bool]]:
    """The chunks the model should read, each with "names a seed entry".

    `chunks` have `id`, `document_id` and `text`. Three kinds are kept:

    1. a chunk that names a seed entry;
    2. a chunk with a word of nearness or of a project (`HINTS`);
    3. a chunk that names an amenity of the vocabulary, when another
       chunk of the same listing names a seed entry. A listing that the
       graph can reach through a landmark then has its amenities read
       too. The amenities of the other listings are not read: a limit
       stated in `graph/ontology.md`, section 3.
    """
    named = {chunk.id for chunk in chunks if matcher.mentions(chunk.text)}
    named_documents = {chunk.document_id for chunk in chunks if chunk.id in named}
    out = []
    for chunk in chunks:
        if chunk.id in named or HINTS.search(chunk.text):
            out.append((chunk, chunk.id in named))
        elif chunk.document_id in named_documents and names_any_amenity(chunk.text):
            out.append((chunk, False))
    return out


# --- 4. Validation ------------------------------------------------------------------

_SPACE = re.compile(r"\s+")
_AMENITY_NAMES = {
    normalize_alias(alias): name
    for name, synonyms in ontology.AMENITIES.items()
    for alias in (name, *synonyms)
}


def _squash(value: str) -> str:
    """Folded, with every run of spaces and punctuation marks as one space."""
    return _SPACE.sub(" ", re.sub(r"[^\w]+", " ", seed.fold(value))).strip()


# What an Arabic word may carry in front: "the", "and", "with the", "for the".
_ARABIC_PREFIX = re.compile(r"^(?:وال|بال|لل|ال|و)(?=\w{2})")
_AMENITY_WORDS = {
    name: [tuple(_squash(alias).split()) for alias in (name, *synonyms)]
    for name, synonyms in ontology.AMENITIES.items()
}


def names_amenity(evidence: str, amenity: str) -> bool:
    """Whether the passage says the amenity, by its name or one of its synonyms.

    Whole words only ("ac" is not in "space"); an Arabic word may carry
    its article. Found in the trial: five amenities given with one
    sentence that named none of them.
    """
    words = _squash(evidence).split()
    bare = [_ARABIC_PREFIX.sub("", word) for word in words]
    for alias in _AMENITY_WORDS[amenity]:
        size = len(alias)
        for start in range(len(words) - size + 1):
            if tuple(words[start : start + size]) == alias:
                return True
            if tuple(bare[start : start + size]) == alias:
                return True
    return False


def names_any_amenity(chunk_text: str) -> bool:
    """Whether the text says at least one amenity of the vocabulary."""
    return any(names_amenity(chunk_text, name) for name in ontology.AMENITIES)


# --- Two rules on the evidence (no model) -------------------------------------------

# A road named after what it leads to. In English the word follows the
# name ("NDU highway"); in Arabic it stands before it ("طريق المطار").
_ROAD_AFTER = re.compile(
    r"^[\s\W]{0,3}(?:highway|hwy|autostrade?|road|street|"
    r"اوتوستراد|الاوتوستراد|طريق|الطريق|شارع|الشارع)(?!\w)"
)
_ROAD_BEFORE = re.compile(r"(?<!\w)(?:اوتوستراد|طريق|شارع)[\s\W]{0,3}(?:ال)?$")


def only_in_a_road_name(evidence: str, entry: seed.SeedEntry, matcher: seed.Matcher) -> bool:
    """Whether every place the evidence names the entry is the name of a road."""
    folded = seed.fold(evidence)
    spans = [(mn.start, mn.end) for mn in matcher.mentions(evidence) if mn.entry.key == entry.key]
    if not spans:
        return False
    return all(
        _ROAD_AFTER.match(folded[end:]) or _ROAD_BEFORE.search(folded[:start])
        for start, end in spans
    )


# "In" or "at" the thing, and the words that make it nearness instead.
_IN = re.compile(r"(?<!\w)(?:in|at|inside|within)(?!\w)|(?<!\w)(?:في|ضمن|داخل)(?!\w)")
_NOT_IN = re.compile(
    r"(?<!\w)(?:near|nearby|next|close|closeby|minutes?|mins?|away|from|walk|walking|steps|"
    r"opposite|facing|behind|across|adjacent|proximity|beside|view|views|overlooking|towards?)"
    r"(?!\w)|قرب|بالقرب|بجانب|مقابل|خلف|دقائق|دقيقه|مسافه|مطل|(?<!\w)من(?!\w)"
)


def said_to_be_in(evidence: str, entries: list[seed.SeedEntry], matcher: seed.Matcher) -> bool:
    """Whether the evidence says the listing is in or at one of the entries.

    A word of being in ("in", "at", "inside", "within", "في", "ضمن")
    stands before the name, with no word of nearness between the two:
    "for rent in Samaya", "in Down town/Damac Tower"; not "in Kaslik,
    5 minutes from Samaya".
    """
    keys = {entry.key for entry in entries}
    folded = seed.fold(evidence)
    for mention in matcher.mentions(evidence):
        if mention.entry.key not in keys:
            continue
        before = folded[: mention.start]
        words = list(_IN.finditer(before))
        if words and not _NOT_IN.search(before[words[-1].end() :]):
            return True
    return False


@dataclass(frozen=True)
class Fact:
    edge: str
    target_type: str
    target_key: str
    target_name: str
    passage: str
    distance: str = ""
    resolved: str = ""
    rule: str = ""  # the rule that corrected the model's fact, if one did


@dataclass(frozen=True)
class Reject:
    reason: str
    detail: str
    item: dict[str, Any] | None = None
    level: str = "item"


@dataclass
class Validated:
    facts: list[Fact] = field(default_factory=list)
    rejects: list[Reject] = field(default_factory=list)


class BadOutput(ValueError):
    """The model's answer is not JSON of the asked shape."""


def check_shape(data: Any) -> list[dict[str, Any]]:
    """The list of facts, or `BadOutput`."""
    if not isinstance(data, dict) or not isinstance(data.get("facts"), list):
        raise BadOutput("no object with a list of facts")
    return data["facts"]


def validate(
    data: Any, chunk_text: str, place_chain: list[str], matcher: seed.Matcher
) -> Validated:
    """Check every fact of one model answer. Never raises."""
    out = Validated()
    try:
        items = check_shape(data)
    except BadOutput as error:
        out.rejects.append(Reject("invalid_output", str(error), level="output"))
        return out
    haystack = _squash(chunk_text)
    seen: set[tuple[str, str]] = set()

    def reject(reason: str, detail: str, item: Any) -> None:
        out.rejects.append(
            Reject(reason, detail, item if isinstance(item, dict) else {"raw": item})
        )

    for item in items:
        if not isinstance(item, dict) or not all(
            isinstance(item.get(name), str) for name in ("edge", "target_type", "name", "evidence")
        ):
            reject("bad_item", "a fact needs edge, target_type, name and evidence as text", item)
            continue
        edge, target_type = item["edge"], item["target_type"]
        name, evidence = item["name"].strip(), item["evidence"].strip()
        distance = item.get("distance") if isinstance(item.get("distance"), str) else ""
        # The ontology: the edge type, then its endpoints.
        if edge not in ontology.MODEL_EDGES:
            reject("unknown_edge_type", f"{edge!r} is not an edge the model may propose", item)
            continue
        # A project of the seed given as a landmark, or with NEAR: read as
        # IN_PROJECT when the evidence says the listing is in it.
        by_rule = ""
        if target_type != ontology.AMENITY and (edge, target_type) != (
            ontology.IN_PROJECT,
            ontology.PROJECT,
        ):
            known = matcher.by_name(name) or [mn.entry for mn in matcher.mentions(name)]
            projects = [entry for entry in known if entry.node_type == ontology.PROJECT]
            if (
                projects
                and len(projects) == len(known)
                and said_to_be_in(evidence, projects, matcher)
            ):
                edge, target_type, by_rule = ontology.IN_PROJECT, ontology.PROJECT, "project_in"
        try:
            ontology.check_edge(edge, ontology.LISTING, target_type)
        except ontology.OntologyError as error:
            reject("wrong_endpoint", str(error), item)
            continue
        if not name:
            reject("bad_item", "the name is empty", item)
            continue
        # The evidence must be a passage of the chunk.
        quoted = _squash(evidence)
        if not quoted or quoted not in haystack:
            reject("evidence_not_in_chunk", "the evidence is not a passage of the chunk", item)
            continue

        if target_type == ontology.AMENITY:
            amenity = _AMENITY_NAMES.get(normalize_alias(name))
            if amenity is None:
                reject("amenity_not_in_vocabulary", f"{name!r} is not in the vocabulary", item)
                continue
            if not names_amenity(evidence, amenity):
                reject("name_not_in_evidence", f"the evidence does not say {amenity!r}", item)
                continue
            key, target_name, resolved = amenity, amenity, "vocabulary"
        else:
            candidates = matcher.by_name(name) or [
                mention.entry for mention in matcher.mentions(name)
            ]
            candidates = [entry for entry in candidates if entry.node_type == target_type]
            if not candidates:
                kind = "landmark" if target_type == ontology.LANDMARK else "project"
                reject(f"{kind}_not_in_seed", f"{name!r} is not a name of the seed", item)
                continue
            entry, resolved = seed.resolve(candidates, place_chain)
            if entry is None:
                where = ", ".join(place_chain) or "an unknown place"
                reject(resolved, f"{name!r} cannot be resolved for a listing in {where}", item)
                continue
            named = {mention.entry.key for mention in matcher.mentions(evidence)}
            if entry.key not in named:
                reject(
                    "name_not_in_evidence",
                    f"the evidence does not name {entry.en!r}",
                    item,
                )
                continue
            if edge == ontology.NEAR and only_in_a_road_name(evidence, entry, matcher):
                reject(
                    "road_name",
                    f"the evidence names {entry.en!r} only as part of a road's name",
                    item,
                )
                continue
            key, target_name = entry.key, entry.en
        if (edge, key) in seen:
            reject("duplicate", f"{edge} to {target_name!r} was already given", item)
            continue
        seen.add((edge, key))
        # A distance is kept only in the chunk's own words: in the trial the
        # model wrote "walking distance" where the text gave none.
        said = _squash(distance)
        if edge != ontology.NEAR or not said or said not in haystack:
            distance = ""
        out.facts.append(
            Fact(
                edge=edge,
                target_type=target_type,
                target_key=key,
                target_name=target_name,
                passage=evidence,
                distance=distance.strip(),
                resolved=resolved,
                rule=by_rule,
            )
        )
    return out


# --- 2 and 3. The cache and the model call --------------------------------------------


def amenity_list() -> str:
    return ", ".join(f'"{name}"' for name in ontology.AMENITIES)


def call_model(settings: Settings, chunk_text: str) -> dict[str, Any]:
    """Ask the model, once more if the answer has not the asked shape.

    Returns {"valid", "output", "raw_text", "calls", "usage", "model"}.
    """
    llm = language_model(settings)
    prompt = prompts.load(settings.prompts_dir, PROMPT_VERSION)
    system = prompt.system.replace("{amenities}", amenity_list())
    usage = Usage()
    raw = ""
    for attempt in (1, 2):
        user = prompt.fill(text=chunk_text) if attempt == 1 else prompt.fill_retry(text=chunk_text)
        completion = llm.complete(
            system, user, schema=SCHEMA, max_tokens=settings.extract_max_tokens
        )
        usage = usage + completion.usage
        raw = completion.text
        try:
            check_shape(completion.data)
        except BadOutput:
            continue
        return {
            "valid": True,
            "output": completion.data,
            "raw_text": None,
            "calls": attempt,
            "usage": usage,
            "model": llm.name,
        }
    return {
        "valid": False,
        "output": None,
        "raw_text": raw[:20000],
        "calls": 2,
        "usage": usage,
        "model": llm.name,
    }


def model_name(settings: Settings) -> str:
    return language_model(settings).name


def cached(session: Session, model: str, content_hash: str) -> m.KgExtraction | None:
    key = cache_key(ROLE, model, content_hash, PROMPT_VERSION)
    return session.scalar(select(m.KgExtraction).where(m.KgExtraction.cache_key == key))


def keep_extraction(
    session: Session, job_id: int, content_hash: str, result: dict[str, Any]
) -> m.KgExtraction:
    """Store a model answer and its cost in one transaction; first writer wins."""
    key = cache_key(ROLE, result["model"], content_hash, PROMPT_VERSION)
    session.execute(text("SELECT pg_advisory_xact_lock(hashtext(:key))"), {"key": key})
    row = session.scalar(select(m.KgExtraction).where(m.KgExtraction.cache_key == key))
    if row is not None:
        return row
    row = m.KgExtraction(
        cache_key=key,
        content_hash=content_hash,
        model=result["model"],
        prompt_version=PROMPT_VERSION,
        valid=result["valid"],
        calls=result["calls"],
        output=result["output"],
        raw_text=remove_contacts(result["raw_text"])[0] if result["raw_text"] else None,
    )
    session.add(row)
    write_call(
        session,
        role=ROLE,
        model=result["model"],
        items=result["calls"],
        usage=result["usage"],
        job_id=job_id,
    )
    session.flush()
    return row


# --- 5. Storing what validation accepted ------------------------------------------------


def apply(
    session: Session,
    chunk: m.Chunk,
    extraction: m.KgExtraction,
    matcher: seed.Matcher,
) -> tuple[int, int]:
    """Replace what this chunk gave the graph. Returns (facts, rejects)."""
    listing = session.get(m.Listing, chunk.document_id)
    chain = build.place_chain(session, listing.place_id if listing else None)
    if extraction.valid:
        result = validate(extraction.output, chunk.text, chain, matcher)
    else:
        result = Validated(
            rejects=[
                Reject(
                    "invalid_output",
                    f"no JSON of the asked shape after {extraction.calls} calls",
                    level="output",
                )
            ]
        )

    source = store.node_id(session, ontology.LISTING, str(chunk.document_id))
    if source is None:
        build.sync_listing(session, chunk.document_id)
        source = store.node_id(session, ontology.LISTING, str(chunk.document_id))
    store.drop_evidence(session, document_id=chunk.document_id, chunk_id=chunk.id)
    session.execute(delete(m.KgReject).where(m.KgReject.chunk_id == chunk.id))

    if source is not None:
        for fact in result.facts:
            target = store.node_id(session, fact.target_type, fact.target_key)
            if target is None:
                result.rejects.append(
                    Reject(
                        "target_not_in_graph",
                        f"no {fact.target_type} node {fact.target_key!r}: run `graph seed`",
                        {"edge": fact.edge, "name": fact.target_name},
                    )
                )
                continue
            properties = {"distance": fact.distance} if fact.distance else {}
            if fact.rule:
                properties["rule"] = fact.rule
            edge = store.upsert_edge(
                session,
                fact.edge,
                (source, ontology.LISTING),
                (target, fact.target_type),
                origin=ontology.MODEL,
                properties=properties,
            )
            store.add_evidence(
                session,
                edge,
                document_id=chunk.document_id,
                version_id=chunk.version_id,
                chunk_id=chunk.id,
                extraction_id=extraction.id,
                passage=remove_contacts(fact.passage)[0],
            )
    stored = len(result.facts) - sum(
        1 for reject in result.rejects if reject.reason == "target_not_in_graph"
    )
    if result.rejects:
        session.execute(
            insert(m.KgReject).values(
                [
                    {
                        "extraction_id": extraction.id,
                        "chunk_id": chunk.id,
                        "document_id": chunk.document_id,
                        "version_id": chunk.version_id,
                        "level": reject.level,
                        "reason": reject.reason,
                        "detail": reject.detail,
                        "item": reject.item,
                    }
                    for reject in result.rejects
                ]
            )
        )
    # An edge this chunk supported before and no longer does may be bare now.
    if source is not None:
        session.execute(
            text(
                "DELETE FROM kg_edges e WHERE e.source_id = :source AND e.origin = 'model' "
                "AND NOT EXISTS (SELECT 1 FROM kg_evidence v WHERE v.edge_id = e.id)"
            ),
            {"source": source},
        )
    return stored, len(result.rejects)


def run(settings: Settings, job_id: int, token: str) -> tuple[str, str]:
    """Do one claimed `extract` job. Returns (outcome, detail)."""
    with session_scope() as session:
        job = locked(session, PIPELINE, job_id, token)
        chunk_id = (job.payload or {}).get("chunk_id")
        chunk = session.get(m.Chunk, chunk_id) if chunk_id else None
        if chunk is None or not chunk.active:
            return "superseded", "the chunk is no longer active"
        chunk_text, content_hash = chunk.text, chunk.content_hash
        model = model_name(settings)
        hit = cached(session, model, content_hash) is not None

    result = None if hit else call_model(settings, chunk_text)

    with session_scope() as session:
        locked(session, PIPELINE, job_id, token)
        chunk = session.get(m.Chunk, chunk_id)
        if chunk is None or not chunk.active:
            return "superseded", "the chunk is no longer active"
        if result is None:
            extraction = cached(session, model, content_hash)
        else:
            extraction = keep_extraction(session, job_id, content_hash, result)
        matcher = seed.Matcher(build.seed_entries(session))
        facts, rejects = apply(session, chunk, extraction, matcher)
        calls = 0 if result is None else result["calls"]
        outcome = "extracted" if extraction.valid else "rejected"
        return outcome, f"facts {facts}, rejects {rejects}, model calls {calls}, model {model}"
