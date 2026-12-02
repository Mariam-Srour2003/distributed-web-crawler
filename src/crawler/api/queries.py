"""What the API reads from the database.

Every query here reads the *current* version of each document: the
version whose number is `documents.current_version`. Removed listings
are left out unless they are asked for (data model, section 6).

A property that a site publishes in two languages is two documents
with one `variant_group`. The search and the rent comparison count it
once (decision D-059).
"""

import html
import zlib
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from crawler.core import models as m

# Marks around a found word, put there by PostgreSQL. They are private-use
# characters, which no listing contains; they become <mark> only after
# the snippet was escaped, so text of a website can never become HTML.
MARK_START, MARK_END = "", ""
HEADLINE_OPTIONS = (
    f"StartSel={MARK_START}, StopSel={MARK_END}, "
    "MaxFragments=2, MaxWords=28, MinWords=8, FragmentDelimiter= … "
)

CURRENT = """
FROM documents d
JOIN document_versions v ON v.document_id = d.id AND v.version = d.current_version
JOIN listings l ON l.document_id = d.id
JOIN pages pg ON pg.id = d.page_id
LEFT JOIN places p ON p.id = l.place_id
LEFT JOIN places p1 ON p1.id = p.parent_id
LEFT JOIN places p2 ON p2.id = p1.parent_id
"""

SUMMARY_COLUMNS = """
  d.id, d.site_key, d.url, d.lang, d.site_ref, d.variant_group, d.current_version, d.page_id,
  v.title, v.created_at AS updated_at,
  l.property_type, l.price_amount, l.price_currency, l.price_period, l.price_monthly,
  l.field_sources ->> 'price_period' AS price_period_source,
  l.bedrooms, l.bathrooms, l.area_m2, l.furnished, l.location_text,
  (pg.state = 'removed') AS removed,
  p.id AS place_id, p.level AS place_level, p.name_en AS place_en, p.name_ar AS place_ar,
  p1.level AS p1_level, p1.name_en AS p1_en, p1.name_ar AS p1_ar,
  p2.name_en AS p2_en, p2.name_ar AS p2_ar
"""

# One row per property: the key that language versions share.
PROPERTY = "coalesce(d.variant_group, 'doc:' || d.id)"

SORTS = {
    "newest": "v.created_at DESC, d.id DESC",
    "price_asc": "l.price_monthly ASC NULLS LAST, d.id",
    "price_desc": "l.price_monthly DESC NULLS LAST, d.id",
}


@dataclass
class ListingFilter:
    """The filters that the document list, the search and the rents share."""

    sites: list[str]
    place_id: int | None = None
    property_type: str | None = None
    min_price: float | None = None
    max_price: float | None = None
    bedrooms: int | None = None
    lang: str | None = None
    include_removed: bool = False
    params: dict[str, Any] = field(default_factory=dict)

    def where(self) -> str:
        clauses = ["d.site_key = ANY(:sites)"]
        self.params["sites"] = self.sites
        if not self.include_removed:
            clauses.append("pg.state <> 'removed'")
        if self.place_id is not None:
            # The place itself and every place inside it.
            clauses.append(
                """l.place_id IN (
                     WITH RECURSIVE inside AS (
                       SELECT id FROM places WHERE id = :place_id
                       UNION ALL
                       SELECT child.id FROM places child JOIN inside ON child.parent_id = inside.id
                     ) SELECT id FROM inside)"""
            )
            self.params["place_id"] = self.place_id
        if self.property_type is not None:
            clauses.append("l.property_type = :property_type")
            self.params["property_type"] = self.property_type
        if self.min_price is not None:
            clauses.append("l.price_monthly >= :min_price")
            self.params["min_price"] = self.min_price
        if self.max_price is not None:
            clauses.append("l.price_monthly <= :max_price")
            self.params["max_price"] = self.max_price
        if self.bedrooms is not None:
            clauses.append("l.bedrooms = :bedrooms")
            self.params["bedrooms"] = self.bedrooms
        if self.lang is not None:
            clauses.append("d.lang = :lang")
            self.params["lang"] = self.lang
        return " AND ".join(clauses)


def _place(row: Any) -> dict[str, Any] | None:
    """The matched place with the district and governorate it lies in."""
    if row["place_id"] is None:
        return None
    chain = [
        (row["place_level"], row["place_en"], row["place_ar"]),
        (row["p1_level"], row["p1_en"], row["p1_ar"]),
        ("governorate" if row["p2_en"] else None, row["p2_en"], row["p2_ar"]),
    ]
    names = {level: {"en": en, "ar": ar} for level, en, ar in chain if level}
    return {
        "id": row["place_id"],
        "level": row["place_level"],
        "name_en": row["place_en"],
        "name_ar": row["place_ar"],
        "district": names.get("district", {}).get("en"),
        "district_ar": names.get("district", {}).get("ar"),
        "governorate": names.get("governorate", {}).get("en"),
        "governorate_ar": names.get("governorate", {}).get("ar"),
    }


def _summary(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "site": row["site_key"],
        "url": row["url"],
        "lang": row["lang"],
        "reference": row["site_ref"],
        "title": row["title"],
        "version": row["current_version"],
        "updated_at": row["updated_at"],
        "removed": row["removed"],
        "page_id": row["page_id"],
        "property_type": row["property_type"],
        "price_amount": row["price_amount"],
        "price_currency": row["price_currency"],
        "price_period": row["price_period"],
        "price_period_source": row["price_period_source"],
        "price_monthly": row["price_monthly"],
        "bedrooms": row["bedrooms"],
        "bathrooms": row["bathrooms"],
        "area_m2": row["area_m2"],
        "furnished": row["furnished"],
        "location_text": row["location_text"],
        "place": _place(row),
    }


def _variants(session: Session, rows: list[Any]) -> dict[int, list[dict[str, Any]]]:
    """For each document, the same property in its other languages."""
    groups = sorted({row["variant_group"] for row in rows if row["variant_group"]})
    if not groups:
        return {}
    others = session.execute(
        select(m.Document.id, m.Document.variant_group, m.Document.lang, m.Document.url).where(
            m.Document.variant_group.in_(groups)
        )
    ).all()
    found: dict[int, list[dict[str, Any]]] = {}
    for row in rows:
        found[row["id"]] = [
            {"id": other.id, "lang": other.lang, "url": other.url}
            for other in others
            if other.variant_group == row["variant_group"] and other.id != row["id"]
        ]
    return found


def list_documents(
    session: Session, filters: ListingFilter, *, sort: str, limit: int, offset: int
) -> tuple[int, list[dict[str, Any]]]:
    where = filters.where()
    total = session.execute(text(f"SELECT count(*) {CURRENT} WHERE {where}"), filters.params)
    rows = (
        session.execute(
            text(
                f"SELECT {SUMMARY_COLUMNS} {CURRENT} WHERE {where} "
                f"ORDER BY {SORTS[sort]} LIMIT :limit OFFSET :offset"
            ),
            {**filters.params, "limit": limit, "offset": offset},
        )
        .mappings()
        .all()
    )
    return total.scalar_one(), [_summary(row) for row in rows]


def get_document(
    session: Session, document_id: int, version: int | None = None
) -> dict[str, Any] | None:
    """One document with its content: the current version, or a given one."""
    row = (
        session.execute(
            text(f"SELECT {SUMMARY_COLUMNS} {CURRENT} WHERE d.id = :id"), {"id": document_id}
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        return None
    shown = session.scalar(
        select(m.DocumentVersion).where(
            m.DocumentVersion.document_id == document_id,
            m.DocumentVersion.version == (version or row["current_version"]),
        )
    )
    if shown is None:
        return None
    document = _summary(row)
    document.update(
        {
            # The list fields above are those of the current version; the
            # content below is that of the version shown.
            "shown_version": shown.version,
            "is_current": shown.version == row["current_version"],
            "title": shown.title,
            "blocks": shown.blocks,
            "fields": shown.fields,
            "field_sources": shown.field_sources,
            "content_hash": shown.content_hash,
            "crawl_time": shown.created_at,
            "crawl_id": shown.crawl_id,
            "extractor_version": shown.extractor_version,
            "change_source": shown.change_source,
            "variants": _variants(session, [row]).get(row["id"], []),
        }
    )
    return document


def changed_fields(before: dict[str, Any], after: dict[str, Any]) -> list[dict[str, Any]]:
    """The fields whose value differs between two versions, by name."""
    return [
        {"field": name, "before": before.get(name), "after": after.get(name)}
        for name in sorted(set(before) | set(after))
        if before.get(name) != after.get(name)
    ]


def list_versions(session: Session, document_id: int) -> list[dict[str, Any]] | None:
    """Every version, newest first, each with what changed since the one before."""
    if session.get(m.Document, document_id) is None:
        return None
    versions = list(
        session.scalars(
            select(m.DocumentVersion)
            .where(m.DocumentVersion.document_id == document_id)
            .order_by(m.DocumentVersion.version)
        )
    )
    history = []
    for earlier, version in zip([None, *versions], versions, strict=False):
        history.append(
            {
                "version": version.version,
                "crawl_time": version.created_at,
                "crawl_id": version.crawl_id,
                # "content": the website changed. "extractor": our reading changed.
                "change_source": version.change_source,
                "extractor_version": version.extractor_version,
                "content_hash": version.content_hash,
                "title": version.title,
                "first": earlier is None,
                "title_changed": earlier is not None and earlier.title != version.title,
                "text_changed": earlier is not None and earlier.text != version.text,
                "changed_fields": (
                    [] if earlier is None else changed_fields(earlier.fields, version.fields)
                ),
            }
        )
    return history[::-1]


def highlight(snippet: str | None) -> str:
    """Escape a snippet, then turn PostgreSQL's marks into <mark> tags."""
    escaped = html.escape(snippet or "", quote=False)
    return escaped.replace(MARK_START, "<mark>").replace(MARK_END, "</mark>")


def search(
    session: Session, query: str, filters: ListingFilter, *, limit: int, offset: int
) -> tuple[int, list[dict[str, Any]]]:
    """Full-text search over the current versions (data model, section 9).

    The query runs against both vectors and the ranks are added:
    `english` finds "apartment" for "apartments"; `simple`, over
    normalized text, finds Arabic words in any of their spellings,
    references and numbers. `websearch_to_tsquery` reads the query the
    way a search box is used: words, "a phrase", -excluded.
    """
    where = filters.where()
    params = {**filters.params, "q": query, "limit": limit, "offset": offset}
    rows = (
        session.execute(
            text(
                f"""
                WITH q AS (
                  SELECT websearch_to_tsquery('english', :q) AS en,
                         websearch_to_tsquery('simple', search_normalize(:q)) AS simple
                ),
                hits AS (
                  SELECT d.id AS hit_id, {PROPERTY} AS property,
                         ts_rank(v.search_en, q.en) + ts_rank(v.search_simple, q.simple) AS rank
                  {CURRENT} CROSS JOIN q
                  WHERE (v.search_en @@ q.en OR v.search_simple @@ q.simple) AND {where}
                ),
                -- One result per property: its best-ranked language version.
                best AS (
                  SELECT DISTINCT ON (property) hit_id, rank
                  FROM hits ORDER BY property, rank DESC, hit_id
                ),
                page AS (
                  SELECT hit_id, rank, count(*) OVER () AS total
                  FROM best ORDER BY rank DESC, hit_id LIMIT :limit OFFSET :offset
                )
                SELECT {SUMMARY_COLUMNS}, page.rank, page.total,
                  CASE
                    WHEN to_tsvector('english', prose.text) @@ q.en
                      THEN ts_headline('english', prose.text, q.en, '{HEADLINE_OPTIONS}')
                    WHEN to_tsvector('simple', search_normalize(prose.text)) @@ q.simple
                      THEN ts_headline('simple', search_normalize(prose.text), q.simple,
                                       '{HEADLINE_OPTIONS}')
                    WHEN v.search_en @@ q.en
                      THEN ts_headline('english', v.text, q.en, '{HEADLINE_OPTIONS}')
                    ELSE ts_headline('simple', search_normalize(v.text), q.simple,
                                     '{HEADLINE_OPTIONS}')
                  END AS snippet,
                  CASE WHEN v.search_en @@ q.en
                    THEN ts_headline('english', v.title, q.en,
                                     'StartSel={MARK_START}, StopSel={MARK_END}, HighlightAll=true')
                    ELSE ts_headline('simple', search_normalize(v.title), q.simple,
                                     'StartSel={MARK_START}, StopSel={MARK_END}, HighlightAll=true')
                  END AS title_marked
                {CURRENT} JOIN page ON page.hit_id = d.id CROSS JOIN q
                -- The snippet is cut from the listing's own words (headings,
                -- paragraphs, lists) when they hold the found words, so that
                -- it does not start inside a table of rooms and area.
                CROSS JOIN LATERAL (
                  SELECT coalesce(string_agg(
                    coalesce(block ->> 'text',
                             (SELECT string_agg(item, ' ')
                              FROM jsonb_array_elements_text(block -> 'items') AS item)),
                    E'
' ORDER BY position), '') AS text
                  FROM jsonb_array_elements(v.blocks) WITH ORDINALITY AS b(block, position)
                  WHERE block ->> 'type' IN ('heading', 'paragraph', 'list')
                ) AS prose
                ORDER BY page.rank DESC, d.id
                """
            ),
            params,
        )
        .mappings()
        .all()
    )
    if not rows:
        return 0, []
    variants = _variants(session, rows)
    results = []
    for row in rows:
        result = _summary(row)
        result.update(
            {
                "rank": round(float(row["rank"]), 4),
                "title_html": highlight(row["title_marked"]),
                "snippet_html": highlight(row["snippet"]),
                "variants": variants.get(row["id"], []),
            }
        )
        results.append(result)
    return rows[0]["total"], results


RENT_LEVELS = {
    # For each level: the place a listing counts for, from the matched
    # place (p), its parent (p1) and its grandparent (p2).
    "locality": "CASE WHEN p.level = 'locality' THEN p.id END",
    "district": "CASE p.level WHEN 'district' THEN p.id WHEN 'locality' THEN p1.id END",
    "governorate": (
        "CASE p.level WHEN 'governorate' THEN p.id WHEN 'district' THEN p1.id "
        "WHEN 'locality' THEN p2.id END"
    ),
}


def rents(
    session: Session, filters: ListingFilter, *, level: str, min_listings: int
) -> list[dict[str, Any]]:
    """Monthly asking rent per place and property type.

    Counts each property once, only listings with a monthly price in US
    dollars. A stated monthly price that is not plausible has no
    monthly price and so stays out (decision D-053).
    """
    where = filters.where()
    rows = (
        session.execute(
            text(
                f"""
                WITH properties AS (
                  SELECT DISTINCT ON ({PROPERTY})
                         {RENT_LEVELS[level]} AS area_id, l.property_type, l.price_monthly,
                         d.site_key
                  {CURRENT}
                  WHERE {where} AND l.price_monthly IS NOT NULL AND l.price_currency = 'USD'
                  ORDER BY {PROPERTY}, d.lang = 'en' DESC, d.id
                )
                SELECT area.id, area.level, area.name_en, area.name_ar,
                       parent.name_en AS parent_en, parent.name_ar AS parent_ar,
                       x.property_type, count(*) AS listings,
                       count(DISTINCT x.site_key) AS sites,
                       percentile_cont(0.5) WITHIN GROUP (ORDER BY x.price_monthly) AS median,
                       percentile_cont(0.25) WITHIN GROUP (ORDER BY x.price_monthly) AS low,
                       percentile_cont(0.75) WITHIN GROUP (ORDER BY x.price_monthly) AS high
                FROM properties x
                JOIN places area ON area.id = x.area_id
                LEFT JOIN places parent ON parent.id = area.parent_id
                WHERE x.property_type IS NOT NULL
                GROUP BY area.id, parent.id, x.property_type
                HAVING count(*) >= :min_listings
                ORDER BY count(*) DESC, area.name_en, x.property_type
                """
            ),
            {**filters.params, "min_listings": min_listings},
        )
        .mappings()
        .all()
    )
    return [
        {
            "place": {
                "id": row["id"],
                "level": row["level"],
                "name_en": row["name_en"],
                "name_ar": row["name_ar"],
                "parent_en": row["parent_en"],
                "parent_ar": row["parent_ar"],
            },
            "property_type": row["property_type"],
            "listings": row["listings"],
            "sites": row["sites"],
            "median_monthly": round(row["median"]),
            "quarter_low": round(row["low"]),
            "quarter_high": round(row["high"]),
            "currency": "USD",
        }
        for row in rows
    ]


def list_places(session: Session, sites: list[str]) -> list[dict[str, Any]]:
    """Every place, with the number of current listings matched to it."""
    rows = session.execute(
        text(
            """
            SELECT p.id, p.level, p.name_en, p.name_ar, p.parent_id,
                   (SELECT count(*) FROM listings l
                    JOIN documents d ON d.id = l.document_id
                    JOIN pages pg ON pg.id = d.page_id
                    WHERE l.place_id = p.id AND pg.state <> 'removed'
                      AND d.site_key = ANY(:sites)) AS listings
            FROM places p
            ORDER BY p.name_en
            """
        ),
        {"sites": sites},
    ).mappings()
    return [dict(row) for row in rows]


def raw_page(session: Session, page_id: int) -> dict[str, Any] | None:
    """The page as the website served it at its latest fetch with a body."""
    page = session.get(m.Page, page_id)
    if page is None:
        return None
    fetch = session.scalar(
        select(m.Fetch)
        .where(m.Fetch.page_id == page_id, m.Fetch.body_hash.is_not(None))
        .order_by(m.Fetch.fetched_at.desc(), m.Fetch.id.desc())
        .limit(1)
    )
    if fetch is None:
        return {"page": page, "fetch": None, "html": None, "size": None, "content_type": None}
    body = session.get(m.RawBody, fetch.body_hash)
    return {
        "page": page,
        "fetch": fetch,
        "html": zlib.decompress(body.body).decode("utf-8", errors="replace"),
        "size": body.size,
        "content_type": body.content_type,
    }


def recent_errors(session: Session, crawl_id: int, limit: int = 20) -> list[dict[str, Any]]:
    """The latest requests of a crawl that failed or were refused."""
    rows = session.scalars(
        select(m.Fetch)
        .where(
            m.Fetch.crawl_id == crawl_id,
            m.Fetch.purpose == "page",
            (m.Fetch.error.is_not(None)) | (m.Fetch.status_code >= 400),
        )
        .order_by(m.Fetch.fetched_at.desc())
        .limit(limit)
    )
    return [
        {
            "url": row.url,
            "status_code": row.status_code,
            "error": row.error,
            "at": row.fetched_at,
            "purpose": row.purpose,
        }
        for row in rows
    ]
