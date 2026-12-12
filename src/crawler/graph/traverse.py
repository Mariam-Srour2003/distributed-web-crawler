"""Walking the graph: `WITH RECURSIVE` over `kg_edges` (P16 point 7).

`neighbors` returns what can be reached from one node in at most
`depth` steps, with every edge on the way and the evidence of each
edge. The rules of the walk:

- **Both directions.** An edge is followed from either end: from a
  listing to its landmark, and from a landmark to its listings.
- **Depth limit.** At most `depth` steps, and never more than
  `MAX_DEPTH` (3), whatever is asked.
- **Cycle guard.** The walk carries the path it came by and never
  enters a node that is already on it. The graph has cycles (a listing,
  its place and a landmark of that place form a triangle; two listings
  joined by `SAME_PROPERTY_AS` share their place), so without the
  guard the recursion would not end before the depth limit cut it, and
  would count the same node many times.
- **Hubs are reached, not crossed.** A node with more than `hub` edges
  (a site with 1,400 listings, a district) is shown as a neighbour, but
  the walk does not go on through it: "everything two steps away
  through the site" is every listing of the site, which says nothing.
  The start node is always expanded, hub or not.
- **Folded nodes.** A node that the resolver folded into another
  (`merged_into`) is read as that node: its edges are the kept node's
  edges. Nothing is rewritten, so undoing the merge undoes this.
- **A limit on the answer.** At most `limit` edges are returned, the
  nearest first; `truncated` says that there were more.

`walk` is the same rule in plain Python, on a list of edges. It is the
specification that the unit tests check (depth, cycles, hubs), and a
scenario checks that the SQL gives the same nodes and edges on a real
database.
"""

from collections import defaultdict
from collections.abc import Iterable
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

MAX_DEPTH = 3
DEFAULT_HUB = 50
DEFAULT_LIMIT = 200
MAX_LIMIT = 1000
EVIDENCE_PER_EDGE = 3


def clamp_depth(depth: int) -> int:
    return max(1, min(MAX_DEPTH, depth))


def walk(
    edges: Iterable[tuple[int, int, int]], start: int, depth: int, hub: int = DEFAULT_HUB
) -> tuple[dict[int, int], set[int]]:
    """(node -> steps from the start, ids of the edges on the way).

    `edges` are (id, source, target). The rule is the one of the module
    text: both directions, at most `depth` steps, no node twice on a
    path, no walking on through a hub.
    """
    depth = clamp_depth(depth)
    around: dict[int, list[tuple[int, int]]] = defaultdict(list)
    for edge_id, source, target in edges:
        if source == target:
            continue
        around[source].append((edge_id, target))
        around[target].append((edge_id, source))
    reached = {start: 0}
    used: set[int] = set()
    frontier = [start]
    for step in range(1, depth + 1):
        following: list[int] = []
        for node in frontier:
            if node != start and len(around[node]) > hub:
                continue  # reached, not crossed
            for edge_id, other in around[node]:
                used.add(edge_id)
                if other not in reached:
                    reached[other] = step
                    following.append(other)
        frontier = following
    return reached, used


# The canonical edges (`ce`): every edge between the nodes its ends are
# folded into. `walk` is the recursion; `path` is its cycle guard.
_WALK = """
WITH RECURSIVE
canon AS (
    SELECT id, coalesce(merged_into, id) AS cid FROM kg_nodes
),
ce AS (
    SELECT e.id, e.type, s.cid AS source, t.cid AS target
    FROM kg_edges e
    JOIN canon s ON s.id = e.source_id
    JOIN canon t ON t.id = e.target_id
    WHERE s.cid <> t.cid
      -- The optional link layer (P17) is not part of the graph shown.
      AND e.origin <> 'links'
      AND (CAST(:types AS text[]) IS NULL OR e.type = ANY(:types))
),
degree AS (
    SELECT node, count(*) AS edges
    FROM (SELECT source AS node FROM ce UNION ALL SELECT target FROM ce) ends
    GROUP BY node
),
walk(node, depth, path) AS (
    SELECT CAST(:start AS bigint), 0, ARRAY[CAST(:start AS bigint)]
    UNION ALL
    SELECT CASE WHEN ce.source = w.node THEN ce.target ELSE ce.source END,
           w.depth + 1,
           w.path || CASE WHEN ce.source = w.node THEN ce.target ELSE ce.source END
    FROM walk w
    JOIN ce ON ce.source = w.node OR ce.target = w.node
    WHERE w.depth < :depth
      -- the cycle guard: never enter a node that is already on the path
      AND NOT (CASE WHEN ce.source = w.node THEN ce.target ELSE ce.source END) = ANY(w.path)
      -- a hub is reached, not crossed (the start is always expanded)
      AND (w.depth = 0
           OR coalesce((SELECT d.edges FROM degree d WHERE d.node = w.node), 0) <= :hub)
),
reached AS (
    SELECT w.node, min(w.depth) AS depth,
           coalesce((SELECT d.edges FROM degree d WHERE d.node = w.node), 0) AS edges
    FROM walk w GROUP BY w.node
)
"""

_NODES = _WALK + "SELECT node, depth, edges FROM reached ORDER BY depth, node"  # noqa: S608

_EDGES = (
    _WALK
    + """
SELECT ce.id, ce.type, ce.source, ce.target, least(a.depth, b.depth) + 1 AS depth
FROM ce
JOIN reached a ON a.node = ce.source
JOIN reached b ON b.node = ce.target
WHERE (a.depth < :depth AND (a.depth = 0 OR a.edges <= :hub))
   OR (b.depth < :depth AND (b.depth = 0 OR b.edges <= :hub))
ORDER BY depth, ce.id
LIMIT :limit
"""
)


def canonical(session: Session, node_id: int) -> int | None:
    """The node itself, or the node it is folded into; None if there is no such node."""
    return session.execute(
        text("SELECT coalesce(merged_into, id) FROM kg_nodes WHERE id = :id"), {"id": node_id}
    ).scalar()


def reach(
    session: Session,
    start: int,
    *,
    depth: int = 1,
    types: list[str] | None = None,
    hub: int = DEFAULT_HUB,
) -> dict[int, tuple[int, int]]:
    """node -> (steps from the start, number of edges it has)."""
    rows = session.execute(
        text(_NODES),
        {"start": start, "depth": clamp_depth(depth), "types": types or None, "hub": hub},
    ).all()
    return {row[0]: (row[1], row[2]) for row in rows}


def edges_on_the_way(
    session: Session,
    start: int,
    *,
    depth: int = 1,
    types: list[str] | None = None,
    hub: int = DEFAULT_HUB,
    limit: int = MAX_LIMIT,
) -> list[tuple[int, str, int, int, int]]:
    """(edge id, type, source, target, step at which it is walked), nearest first."""
    rows = session.execute(
        text(_EDGES),
        {
            "start": start,
            "depth": clamp_depth(depth),
            "types": types or None,
            "hub": hub,
            "limit": limit,
        },
    ).all()
    return [tuple(row) for row in rows]


def node_details(session: Session, node_ids: list[int]) -> dict[int, dict[str, Any]]:
    if not node_ids:
        return {}
    rows = (
        session.execute(
            text(
                """
                SELECT n.id, n.type, n.key, n.name, n.name_ar, n.properties, n.origin,
                       coalesce((SELECT array_agg(f.id ORDER BY f.id) FROM kg_nodes f
                                 WHERE f.merged_into = n.id), '{}') AS folded
                FROM kg_nodes n WHERE n.id = ANY(:ids)
                """
            ),
            {"ids": node_ids},
        )
        .mappings()
        .all()
    )
    return {row["id"]: dict(row) for row in rows}


def evidence_of(session: Session, edge_ids: list[int]) -> dict[int, dict[str, Any]]:
    """edge id -> {"origin", "properties", "count", "evidence": the first few pieces}."""
    if not edge_ids:
        return {}
    out: dict[int, dict[str, Any]] = {}
    for row in session.execute(
        text(
            "SELECT e.id, e.origin, e.properties, "
            "(SELECT count(*) FROM kg_evidence v WHERE v.edge_id = e.id) "
            "FROM kg_edges e WHERE e.id = ANY(:ids)"
        ),
        {"ids": edge_ids},
    ):
        out[row[0]] = {"origin": row[1], "properties": row[2], "count": row[3], "evidence": []}
    rows = (
        session.execute(
            text(
                """
                SELECT * FROM (
                    SELECT v.edge_id, v.document_id, v.version_id, v.chunk_id, v.field,
                           v.passage, d.url, d.site_key,
                           row_number() OVER (PARTITION BY v.edge_id ORDER BY v.id) AS place
                    FROM kg_evidence v JOIN documents d ON d.id = v.document_id
                    WHERE v.edge_id = ANY(:ids)
                ) ranked WHERE place <= :each ORDER BY edge_id, place
                """
            ),
            {"ids": edge_ids, "each": EVIDENCE_PER_EDGE},
        )
        .mappings()
        .all()
    )
    for row in rows:
        out[row["edge_id"]]["evidence"].append(
            {
                "document_id": row["document_id"],
                "version_id": row["version_id"],
                "chunk_id": row["chunk_id"],
                "field": row["field"],
                "passage": row["passage"],
                "url": row["url"],
                "site_key": row["site_key"],
            }
        )
    return out


def why(edge: dict[str, Any]) -> str:
    """One line on why an edge with no stored evidence is in the graph."""
    if edge["origin"] == "seed":
        return "from a hand-checked file (the places table or the landmark seed)"
    if edge["origin"] == "rule":
        return f"resolver rule {edge['properties'].get('rule', '')}: " + edge["properties"].get(
            "reason", ""
        )
    return ""


def neighbors(
    session: Session,
    node_id: int,
    *,
    depth: int = 1,
    types: list[str] | None = None,
    hub: int = DEFAULT_HUB,
    limit: int = DEFAULT_LIMIT,
) -> dict[str, Any] | None:
    """The neighbourhood of a node, with the evidence of every edge. None: no such node."""
    start = canonical(session, node_id)
    if start is None:
        return None
    depth = clamp_depth(depth)
    limit = max(1, min(MAX_LIMIT, limit))
    reached = reach(session, start, depth=depth, types=types, hub=hub)
    walked = edges_on_the_way(session, start, depth=depth, types=types, hub=hub, limit=limit + 1)
    truncated = len(walked) > limit
    walked = walked[:limit]
    evidence = evidence_of(session, [edge[0] for edge in walked])
    shown = {start} | {edge[2] for edge in walked} | {edge[3] for edge in walked}
    details = node_details(session, sorted(shown))
    nodes = []
    for node in sorted(shown, key=lambda item: (reached.get(item, (0, 0))[0], item)):
        steps, degree = reached.get(node, (0, 0))
        nodes.append(
            {
                **details[node],
                "depth": steps,
                "degree": degree,
                "hub": node != start and degree > hub,
            }
        )
    edges = []
    for edge_id, type_, source, target, step in walked:
        found = evidence[edge_id]
        edges.append(
            {
                "id": edge_id,
                "type": type_,
                "source": source,
                "target": target,
                "depth": step,
                "origin": found["origin"],
                "properties": found["properties"],
                "evidence_count": found["count"],
                "evidence": found["evidence"],
                "why": why(found),
            }
        )
    return {
        "start": start,
        "asked": node_id,
        "depth": depth,
        "hub_degree": hub,
        "types": types or [],
        "reached": len(reached),
        "truncated": truncated,
        "nodes": nodes,
        "edges": edges,
    }


# The order of the node search: named things before listings.
SEARCH_ORDER = {
    "Landmark": 0,
    "Project": 1,
    "Place": 2,
    "Amenity": 3,
    "PropertyType": 4,
    "Site": 5,
    "Listing": 6,
}


def word_match(name: str, wanted: str) -> bool:
    """True when `wanted` starts a word of `name`, both normalized.

    "NDU" finds "NDU" and "Notre Dame University (NDU)", not
    "iNDUstrial"; an Arabic word is also found after its article
    ("لويزة" in "اللويزة").
    """
    from crawler.core.places import normalize_alias

    if not wanted:
        return False
    padded = " " + normalize_alias(name)
    return f" {wanted}" in padded or f" ال{wanted}" in padded


def search_nodes(
    session: Session, query: str, *, type_: str | None = None, limit: int = 20
) -> list[dict[str, Any]]:
    """Nodes whose name has a word that starts with the query.

    A listing is also found by its document id. Landmarks, projects and
    places come before listings; inside a type, an exact name comes
    before a longer one.
    """
    from crawler.core.places import normalize_alias

    wanted = normalize_alias(query)
    rows = (
        session.execute(
            text(
                """
                SELECT * FROM (
                    SELECT n.id, n.type, n.key, n.name, n.name_ar, n.properties, n.origin,
                           '{}'::bigint[] AS folded,
                           array_remove(array_agg(DISTINCT a.alias_normalized), NULL) AS aliases
                    FROM kg_nodes n
                    LEFT JOIN kg_aliases a ON a.node_id = n.id
                    WHERE n.merged_into IS NULL
                      AND (CAST(:type AS text) IS NULL OR n.type = :type)
                      AND (a.alias_normalized LIKE :part
                           OR (n.type = 'Listing' AND n.key = :exact)
                           OR (n.type IN ('Listing', 'Site', 'PropertyType')
                               AND lower(n.name) LIKE :part))
                    GROUP BY n.id
                ) found
                ORDER BY CASE type WHEN 'Landmark' THEN 0 WHEN 'Project' THEN 1
                                   WHEN 'Place' THEN 2 WHEN 'Amenity' THEN 3
                                   WHEN 'PropertyType' THEN 4 WHEN 'Site' THEN 5
                                   ELSE 6 END,
                         id
                LIMIT 2000
                """
            ),
            {"type": type_, "part": f"%{wanted}%", "exact": query.strip()},
        )
        .mappings()
        .all()
    )
    kept = []
    for row in rows:
        item = dict(row)
        aliases = item.pop("aliases") or []
        by_id = item["type"] == "Listing" and item["key"] == query.strip()
        if by_id or any(word_match(name, wanted) for name in [item["name"], *aliases]):
            kept.append(item)
    ranked = sorted(
        kept,
        key=lambda row: (
            SEARCH_ORDER.get(row["type"], 9),
            normalize_alias(row["name"]) != wanted,
            len(row["name"]),
            row["id"],
        ),
    )
    return ranked[:limit]
