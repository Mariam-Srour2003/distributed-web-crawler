"""The optional link layer (P17, bonus C+): `CO_LISTED` edges from the link table.

The crawler keeps every link it saw (`links`). On the three sites they
are almost all one kind: a list page of all rentals, newest first, that
links to its listings. No page links one listing to another. So the
only edge the table can give between listings is "shown next to each
other on a list page": two listings posted around the same time,
often by the same agent in one batch. That says little about the
property, and the plan expected little from it (readiness plan,
section 2.5).

The layer is not one of the ontology's ten edge types (the brief's
maximum): it is counted apart (`ontology.LINK_EDGE_TYPES`), its origin
is `links`, the graph view does not show it, and graph answers use it
only when `GRAPH_LINK_EDGES` is on. No model is called.
"""

from __future__ import annotations

from itertools import pairwise
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from crawler.graph import ontology, store

# Every listing link of a list page, in the order the crawler stored
# them, which is the order of the page when it was first read.
_SHOWN = """
SELECT l.source_page_id, l.id, n.id
FROM links l
JOIN pages s ON s.id = l.source_page_id AND s.kind = 'list'
JOIN pages t ON t.url_hash = l.target_url_hash AND t.kind = 'listing'
JOIN documents d ON d.page_id = t.id
JOIN kg_nodes n ON n.type = 'Listing' AND n.key = CAST(d.id AS text)
WHERE l.present
ORDER BY l.source_page_id, l.id
"""


def adjacent_pairs(rows: list[tuple[int, int, int]]) -> dict[tuple[int, int], list[int]]:
    """(page, link id, listing node) rows -> {(node, node): the pages}.

    Two listings are a pair when one comes right after the other on the
    same list page. Each pair once, the smaller node first; a listing
    shown twice in a row (its English and Arabic link) is no pair.
    """
    pairs: dict[tuple[int, int], list[int]] = {}
    ordered = sorted(rows)
    for (page, _link, node), (next_page, _next_link, next_node) in pairwise(ordered):
        if page != next_page or node == next_node:
            continue
        key = (min(node, next_node), max(node, next_node))
        pages = pairs.setdefault(key, [])
        if page not in pages:
            pages.append(page)
    return pairs


def remove(session: Session) -> int:
    return session.execute(
        text("DELETE FROM kg_edges WHERE origin = :origin"), {"origin": ontology.LINKS}
    ).rowcount


def build(session: Session) -> dict[str, Any]:
    """Build the layer again from the link table. Returns the counts."""
    removed = remove(session)
    rows = [tuple(row) for row in session.execute(text(_SHOWN)).all()]
    pairs = adjacent_pairs(rows)
    for (first, second), pages in pairs.items():
        store.upsert_edge(
            session,
            ontology.CO_LISTED,
            (first, ontology.LISTING),
            (second, ontology.LISTING),
            origin=ontology.LINKS,
            properties={"pages": pages},
        )
    return {
        "removed": removed,
        "list_page_links": len(rows),
        "list_pages": len({row[0] for row in rows}),
        "listings": len({row[2] for row in rows}),
        "co_listed_edges": len(pairs),
    }


def neighbours(session: Session, listings: list[int]) -> list[tuple[int, int, int]]:
    """(listing, its neighbour on a list page, edge id), both directions."""
    if not listings:
        return []
    return [
        tuple(row)
        for row in session.execute(
            text(
                "SELECT source_id, target_id, id FROM kg_edges "
                "WHERE type = :type AND origin = :origin AND source_id = ANY(:ids) "
                "UNION ALL "
                "SELECT target_id, source_id, id FROM kg_edges "
                "WHERE type = :type AND origin = :origin AND target_id = ANY(:ids) "
                "ORDER BY 1, 2"
            ),
            {"type": ontology.CO_LISTED, "origin": ontology.LINKS, "ids": listings},
        ).all()
    ]
