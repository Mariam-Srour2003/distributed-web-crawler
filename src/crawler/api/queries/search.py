"""Full-text search with highlighted snippets (decision D-059)."""

import html
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from crawler.api.queries.common import (
    CURRENT,
    HEADLINE_OPTIONS,
    MARK_END,
    MARK_START,
    PROPERTY,
    SUMMARY_COLUMNS,
    ListingFilter,
    summary_of,
    variants_of,
)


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
    variants = variants_of(session, rows)
    results = []
    for row in rows:
        result = summary_of(row)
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
