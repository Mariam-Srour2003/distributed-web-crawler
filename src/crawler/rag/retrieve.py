"""The two rankings of a hybrid search, and their fusion (decision D-093).

**One hit per property.** A listing published in English and in Arabic
is one property (Phase 1's `variant_group`); several chunks of one
listing are one hit too, represented by its closest chunk. Without this,
the chunks of one long listing filled the top places in the P12 spike.

**Keywords.** PostgreSQL full-text search over the current versions,
the same vectors as Phase 1's `/search` (`search_en`, `search_simple`),
ranked by `ts_rank`. Phase 1's search box needs every word (AND); a
question does not contain the exact words of the listing it is about,
so here the words are joined with OR and the rank rewards listings that
match more of them. Arabic words and numbers go to the `simple`
configuration; the `english` one drops English stop words itself.

**Vectors.** The cosine distance between the query's vector and every
active chunk of the chosen chunking setting (an exact search; about
11,000 chunks take a few tens of milliseconds).

Both sides read only the sites asked for and leave out listings the
site no longer shows, like Phase 1. The fusion is `fusion.rrf`.
"""

import re
from collections import Counter
from dataclasses import dataclass
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from crawler.pipeline.embed import vector_literal
from crawler.rag.fusion import rrf_at

KEYWORDS = "keywords"
VECTORS = "vectors"

WORD = re.compile(r"\w+", re.UNICODE)
ARABIC = re.compile(r"[؀-ۿ]")
# Arabic words too common to say anything about a listing.
ARABIC_STOP = {"في", "من", "على", "الى", "إلى", "عن", "مع", "هل", "ما", "ماذا", "كم", "أو", "او"}
MAX_WORDS = 32
PROPERTY = "coalesce(d.variant_group, 'doc:' || d.id)"


def keyword_terms(question: str, spellings: tuple[str, ...] = ()) -> tuple[str, str]:
    """(english, simple): the words of a question joined with OR, per configuration.

    `spellings` are other ways to write a place the question names
    ("Dfouny" for "الدفوني"): each is added as one phrase, on the side
    of its script.
    """
    words = [word for word in WORD.findall(question) if word.lower() != "or"][:MAX_WORDS]
    english = [word for word in words if not ARABIC.search(word)]
    simple = [
        word
        for word in words
        if (ARABIC.search(word) and len(word) > 2 and word not in ARABIC_STOP)
        or any(char.isdigit() for char in word)
    ]
    for spelling in spellings:
        phrase = " ".join(WORD.findall(spelling))
        if not phrase or phrase.lower() == "or":
            continue
        (simple if ARABIC.search(phrase) else english).append(f'"{phrase}"')
    return " or ".join(english), " or ".join(simple)


@dataclass(frozen=True)
class KeywordHit:
    property: str
    document_id: int
    site_key: str
    rank: float


@dataclass(frozen=True)
class VectorHit:
    property: str
    document_id: int
    site_key: str
    chunk_id: int
    distance: float


def keyword_ranking(
    session: Session,
    question: str,
    *,
    sites: list[str],
    limit: int,
    spellings: tuple[str, ...] = (),
    documents: list[int] | None = None,
) -> list[KeywordHit]:
    """`documents`: only these (the graph mode ranks the listings it reached)."""
    english, simple = keyword_terms(question, spellings)
    if not english and not simple:
        return []
    rows = session.execute(
        text(
            f"""
            WITH q AS (
              SELECT websearch_to_tsquery('english', :en) AS en,
                     websearch_to_tsquery('simple', search_normalize(:simple)) AS simple
            ),
            hits AS (
              SELECT {PROPERTY} AS property, d.id AS document_id, d.site_key,
                     ts_rank(v.search_en, q.en) + ts_rank(v.search_simple, q.simple) AS rank
              FROM documents d
              JOIN document_versions v ON v.document_id = d.id AND v.version = d.current_version
              JOIN listings l ON l.document_id = d.id
              JOIN pages pg ON pg.id = d.page_id
              CROSS JOIN q
              WHERE (v.search_en @@ q.en OR v.search_simple @@ q.simple)
                AND d.site_key = ANY(:sites) AND pg.state <> 'removed'
                AND (CAST(:documents AS bigint[]) IS NULL OR d.id = ANY(:documents))
            ),
            best AS (
              SELECT DISTINCT ON (property) * FROM hits
              ORDER BY property, rank DESC, document_id
            )
            SELECT property, document_id, site_key, rank FROM best
            ORDER BY rank DESC, document_id LIMIT :limit
            """
        ),
        {
            "en": english,
            "simple": simple,
            "sites": sites,
            "limit": limit,
            "documents": documents,
        },
    ).all()
    return [KeywordHit(row[0], row[1], row[2], float(row[3])) for row in rows]


def vector_ranking(
    session: Session,
    vector: list[float],
    *,
    model_name: str,
    setting: str,
    sites: list[str],
    documents: list[int] | None = None,
) -> list[VectorHit]:
    """Every property's closest chunk, closest first (all of them, not a top N)."""
    rows = session.execute(
        text(
            f"""
            WITH best AS (
              SELECT DISTINCT ON ({PROPERTY})
                     {PROPERTY} AS property, c.document_id, d.site_key, c.id AS chunk_id,
                     e.vector <=> CAST(:query AS vector) AS distance
              FROM chunks c
              JOIN embeddings e ON e.content_hash = c.content_hash AND e.model = :model
              JOIN documents d ON d.id = c.document_id
              JOIN pages pg ON pg.id = d.page_id
              WHERE c.active AND c.setting = :setting
                AND d.site_key = ANY(:sites) AND pg.state <> 'removed'
                AND (CAST(:documents AS bigint[]) IS NULL OR c.document_id = ANY(:documents))
              ORDER BY {PROPERTY}, distance, c.id
            )
            SELECT property, document_id, site_key, chunk_id, distance FROM best
            ORDER BY distance, chunk_id
            """
        ),
        {
            "query": vector_literal(vector),
            "model": model_name,
            "setting": setting,
            "sites": sites,
            "documents": documents,
        },
    ).all()
    return [VectorHit(row[0], row[1], row[2], row[3], float(row[4])) for row in rows]


@dataclass(frozen=True)
class Hit:
    """One property, with what each side said about it."""

    property: str
    document_id: int
    site_key: str
    # The chunk that represents the property (its closest one); None
    # when the search ran without a vector.
    chunk_id: int | None
    rrf_score: float
    keyword_position: int | None
    keyword_rank: float | None
    vector_position: int | None
    vector_distance: float | None


@dataclass(frozen=True)
class Retrieval:
    hits: list[Hit]
    keyword_hits: int
    # The smallest distance over every chunk searched; None without a vector.
    best_distance: float | None
    # The other spellings of places that the keyword side also searched.
    spellings: tuple[str, ...] = ()


def vector_candidates(
    vectors: list[VectorHit], *, candidates: int, per_site: int, max_distance: float | None
) -> list[tuple[int, str]]:
    """(position, property) of the vector side's candidates.

    The top `candidates`, plus each site's `per_site` closest properties
    within `max_distance` that are further down, at their true
    positions. Without them one site can hold the whole top N (an Arabic
    question on lr-dev: all 50 were Confidence listings, whose titles
    carry Arabic place names) and the sources could never be balanced.
    """
    chosen: list[tuple[int, str]] = []
    per: Counter[str] = Counter()
    for position, hit in enumerate(vectors, start=1):
        if position <= candidates:
            chosen.append((position, hit.property))
            per[hit.site_key] += 1
        elif max_distance is None or hit.distance > max_distance:
            break
        elif per[hit.site_key] < per_site:
            chosen.append((position, hit.property))
            per[hit.site_key] += 1
    return chosen


def fuse(
    keywords: list[KeywordHit],
    vectors: list[VectorHit],
    *,
    candidates: int,
    k: int,
    per_site: int = 0,
    max_distance: float | None = None,
) -> list[Hit]:
    """Fuse the candidates of each side; every fused property is returned."""
    by_keyword = {hit.property: hit for hit in keywords}
    by_vector = {hit.property: hit for hit in vectors}
    fused = rrf_at(
        {
            KEYWORDS: list(enumerate((hit.property for hit in keywords[:candidates]), start=1)),
            VECTORS: vector_candidates(
                vectors, candidates=candidates, per_site=per_site, max_distance=max_distance
            ),
        },
        k=k,
    )
    hits = []
    for item in fused:
        keyword = by_keyword.get(item.key)
        # A property found only by keywords still has a closest chunk,
        # outside the vector side's top N: that chunk represents it.
        near = by_vector.get(item.key)
        chosen: Any = near or keyword
        hits.append(
            Hit(
                property=item.key,
                document_id=chosen.document_id,
                site_key=chosen.site_key,
                chunk_id=near.chunk_id if near else None,
                rrf_score=item.score,
                keyword_position=item.positions.get(KEYWORDS),
                keyword_rank=keyword.rank if keyword else None,
                vector_position=item.positions.get(VECTORS),
                vector_distance=near.distance if near else None,
            )
        )
    return hits


def hybrid(
    session: Session,
    question: str,
    vector: list[float] | None,
    *,
    model_name: str,
    setting: str,
    sites: list[str],
    candidates: int,
    k: int,
    per_site: int = 0,
    max_distance: float | None = None,
    place_names: bool = False,
    documents: list[int] | None = None,
) -> Retrieval:
    """`place_names`: also search the other spellings of the localities named.

    `documents`: rank only these documents (the graph mode).
    """
    spellings = place_spellings(session, question) if place_names else ()
    keywords = keyword_ranking(
        session,
        question,
        sites=sites,
        limit=candidates,
        spellings=spellings,
        documents=documents,
    )
    vectors = (
        vector_ranking(
            session,
            vector,
            model_name=model_name,
            setting=setting,
            sites=sites,
            documents=documents,
        )
        if vector is not None
        else []
    )
    return Retrieval(
        hits=fuse(
            keywords,
            vectors,
            candidates=candidates,
            k=k,
            per_site=per_site,
            max_distance=max_distance,
        ),
        keyword_hits=len(keywords),
        best_distance=vectors[0].distance if vectors else None,
        spellings=spellings,
    )


def place_spellings(session: Session, question: str) -> tuple[str, ...]:
    """The other spellings of the localities a question names (no model)."""
    from crawler.graph import names

    return tuple(names.load(session, ("Place",)).other_spellings(question))


def chunk_details(session: Session, chunk_ids: list[int]) -> dict[int, dict[str, Any]]:
    if not chunk_ids:
        return {}
    rows = (
        session.execute(
            text(
                "SELECT c.id, c.document_id, c.heading_path, c.text, c.lang, "
                "d.url, d.site_key, v.title "
                "FROM chunks c JOIN documents d ON d.id = c.document_id "
                "JOIN document_versions v ON v.id = c.version_id "
                "WHERE c.id = ANY(:ids)"
            ),
            {"ids": chunk_ids},
        )
        .mappings()
        .all()
    )
    return {row["id"]: dict(row) for row in rows}


def document_details(session: Session, document_ids: list[int]) -> dict[int, dict[str, Any]]:
    if not document_ids:
        return {}
    rows = (
        session.execute(
            text(
                "SELECT d.id, d.url, d.site_key, d.lang, v.title "
                "FROM documents d JOIN document_versions v "
                "ON v.document_id = d.id AND v.version = d.current_version "
                "WHERE d.id = ANY(:ids)"
            ),
            {"ids": document_ids},
        )
        .mappings()
        .all()
    )
    return {row["id"]: dict(row) for row in rows}
