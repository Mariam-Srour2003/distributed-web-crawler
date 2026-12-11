"""The `answer` job, mode `graph` (P16 point 9, decision D-115).

Same queued job as mode `rag`, same model step and the same checks
(`answer.ask_model`: markers, figures, contact scan, one retry). What
differs is where the sources come from:

1. **The entities of the question** are found by their names
   (`graph.names`): landmarks, projects, places, amenities, property
   types, in English or Arabic. No model.
2. **The plan** (`plan`, pure) says what each entity is used for:
   - a landmark or a project is an *anchor*: the listings come from its
     `NEAR` or `IN_PROJECT` edges;
   - a place is an anchor when the question names no landmark and no
     project: the listings `LOCATED_IN` it or in a place inside it
     (`PART_OF`, walked down with `WITH RECURSIVE`). Next to a landmark
     it only tells two landmarks of one name apart ("LAU" in Beirut);
   - when the question asks about the *area* or *district* of the thing
     it names, one more hop is followed: from a project or a landmark
     to its place (`PROJECT_IN`, `LANDMARK_IN`) and on to the listings
     there; from a locality up to its district and down again;
   - an amenity never selects listings. `HAS_AMENITY` is incomplete
     (only prefiltered chunks were read), so a question about amenities
     is not answered from that edge alone: the listings come from the
     other anchors or from the text search, and the edge only *marks*
     the listings that are known to have the amenity;
   - a property type the question names is kept (`fits_type`, D-121):
     only the listings of that type are sources. A listing is of the
     type when its type field says so, or when the field says only
     "commercial" (Confidence's coarse type) and its title names the
     type. If none of the listings reached is of the type, they are
     shown and the answer says first that none is;
   - a number of bedrooms and "furnished" are preferences: listings
     that fit come first, none is left out.
3. **The listings reached** are ranked by the hybrid search of mode
   `rag`, run on those listings only. Each becomes one source: its
   fields, the edges that led to it with their evidence, and its chunk
   closest to the question.
   A listing and the pages folded into it (`same_listing`: its Arabic
   page) are one source, never two.
4. **One more hop after the choice**: a listing that the resolver
   joined to a chosen one (`SAME_PROPERTY_AS`) is added as a source,
   worded as "probably the same property": the rule matched fields.
5. **The path** is stored with the answer: the entities, every step
   with its edge type and how many listings it gave, and for each
   source whether the graph or the text search found it.

**What the job says itself** (`said_first`, D-121): when no listing has
an edge to the project or landmark the question names and the walk
went on to the listings of its place, and when no listing reached is of
the type asked for, the job writes that as the first sentence of the
answer. It is a fact of the walk, so it is not left to the model.

When the question names nothing the graph knows, or the graph reaches
no listing through an amenity-only question, the sources come from the
text search and the path says so; the refusal rule of mode `rag`
(distance over `rag_max_distance`) then applies unchanged. When the
graph does reach the thing the question names and no listing hangs on
it ("apartments in Tyre"), the job refuses without calling the model:
`refusal` is `graph`. When the graph gives the sources, the distance
rule is not used: the edge and its evidence are the reason a listing
is a source.
"""

import re
import time
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from crawler.core.db import session_scope
from crawler.core.places import normalize_alias
from crawler.core.settings import Settings
from crawler.graph import links as graph_links
from crawler.graph import names as graph_names
from crawler.graph import ontology
from crawler.models.registry import embedding_model
from crawler.rag import answer, refusal, retrieve
from crawler.rag.context import pick_balanced

PROMPT_VERSION = "answer_graph.v3"
GRAPH = "graph"  # the refusal reason: the graph reaches the entity, no listing hangs on it
PARTNERS = 2  # SAME_PROPERTY_AS partners added after the choice, at most

# Words that say a place is only where to look for something near it.
NEARNESS = re.compile(
    r"(?i)\b(?:near|nearby|close to|next to|within reach of|around|walking distance|"
    r"minutes? from|opposite|facing)\b|قرب|بالقرب|بجانب|مقابل|قريب"
)
# Words that ask about the area or district a named thing is in ("in which
# area is ...", "in that district"). "The total area of the warehouse" is a
# size, not a place: the word alone is not enough.
_ASKS = r"(?:which|what|that|this|same)"
AREA = re.compile(
    rf"(?i)\b{_ASKS} (?:area|district|neighbou?rhood|region)\b|أي منطقة|تلك المنطقة|أي قضاء|نفس"
)
DISTRICT = re.compile(rf"(?i)\b{_ASKS} district\b|أي قضاء|نفس القضاء")
BEDROOMS = re.compile(
    r"(?i)\b(\d+|one|two|three|four|five)[- ]?bed(?:room)?s?\b|(\d+)\s*غرف|غرفتي نوم|غرفة نوم"
)
FURNISHED = re.compile(r"(?i)\bfurnished\b|مفروش")
UNFURNISHED = re.compile(r"(?i)\bunfurnished\b|\bnot furnished\b|غير مفروش")
NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}


@dataclass(frozen=True)
class Entity:
    node_id: int
    type: str
    key: str
    name: str
    said: str  # the words of the question that named it
    role: str  # anchor | tells apart | mark | preference | not used
    level: str | None = None


@dataclass
class Plan:
    entities: list[Entity] = field(default_factory=list)
    # Each inner list is one thing the question names; its nodes are
    # alternatives ("LAU" when nothing tells the two campuses apart).
    landmarks: list[list[int]] = field(default_factory=list)
    projects: list[list[int]] = field(default_factory=list)
    places: list[list[int]] = field(default_factory=list)
    amenities: list[int] = field(default_factory=list)
    property_types: list[str] = field(default_factory=list)
    bedrooms: int | None = None
    furnished: bool | None = None
    area_hop: bool = False
    district_hop: bool = False
    notes: list[str] = field(default_factory=list)

    @property
    def anchored(self) -> bool:
        return bool(self.landmarks or self.projects or self.places)


def bedrooms_asked(question: str) -> int | None:
    match = BEDROOMS.search(question)
    if not match:
        return None
    if match.group(1):
        word = match.group(1).lower()
        return NUMBER_WORDS.get(word) or int(word)
    if match.group(2):
        return int(match.group(2))
    return 2 if "غرفتي" in match.group(0) else 1


def plan(question: str, names: graph_names.Names, place_of: dict[int, str]) -> Plan:
    """What the question names and what each thing is used for. Pure.

    `place_of`: landmark or project node id -> its place as the seed
    writes it ("Koraytem, Beirut"), to tell two landmarks of one name
    apart by a place the question names.
    """
    out = Plan(
        bedrooms=bedrooms_asked(question),
        furnished=(
            False if UNFURNISHED.search(question) else True if FURNISHED.search(question) else None
        ),
        area_hop=bool(AREA.search(question)),
        district_hop=bool(DISTRICT.search(question)),
    )
    spans: dict[tuple[int, int], list[graph_names.Found]] = {}
    for found in names.find(question):
        spans.setdefault((found.start, found.end), []).append(found)
    near = bool(NEARNESS.search(question))

    def keep(found: graph_names.Found, role: str) -> None:
        node = found.node
        if any(entity.node_id == node.id for entity in out.entities):
            return
        out.entities.append(
            Entity(node.id, node.type, node.key, node.name, found.alias, role, node.level)
        )

    place_spans: list[list[graph_names.Found]] = []
    thing_spans: list[tuple[str, list[graph_names.Found]]] = []
    for group in spans.values():
        things = [f for f in group if f.node.type in (ontology.LANDMARK, ontology.PROJECT)]
        places = [f for f in group if f.node.type == ontology.PLACE]
        if things and places and not near:
            # "Hotel Dieu" is a hospital and a neighbourhood: without a word
            # of nearness the question means the place.
            for found in things:
                keep(found, "not used")
            things = []
        elif things and places:
            for found in places:
                keep(found, "not used")
            places = []
        if things:
            kind = things[0].node.type
            same_kind = [f for f in things if f.node.type == kind]
            ids = {f.node.id for f in same_kind}
            if not any({f.node.id for f in seen} == ids for _kind, seen in thing_spans):
                thing_spans.append((kind, same_kind))
        if places:
            ids = {f.node.id for f in places}
            if not any({f.node.id for f in seen} == ids for seen in place_spans):
                place_spans.append(places)
        for found in group:
            if found.node.type == ontology.AMENITY:
                out.amenities.append(found.node.id)
                keep(found, "mark")
            elif found.node.type == ontology.PROPERTY_TYPE:
                out.property_types.append(found.node.key)
                keep(found, "preference")

    named_places = {normalize_alias(found.node.name) for group in place_spans for found in group}
    for kind, group in thing_spans:
        chosen = group
        if len(group) > 1 and named_places:
            fitting = [
                found
                for found in group
                if named_places
                & {normalize_alias(part) for part in place_of.get(found.node.id, "").split(",")}
            ]
            if fitting:
                chosen = fitting
        for found in group:
            keep(found, "anchor" if found in chosen else "not used")
        if len(chosen) > 1:
            out.notes.append(
                f"{chosen[0].alias!r} names {len(chosen)} things and the question does not "
                "say which: the listings of each are taken"
            )
        target = out.landmarks if kind == ontology.LANDMARK else out.projects
        target.append([found.node.id for found in chosen])

    for group in place_spans:
        # Next to a landmark or a project, a place only tells apart.
        role = "tells apart" if thing_spans else "anchor"
        for found in group:
            keep(found, role)
        if not thing_spans:
            out.places.append([found.node.id for found in group])
    if out.amenities:
        out.notes.append(
            "HAS_AMENITY is incomplete (only some chunks were read): it marks listings, "
            "it does not select them"
        )
    return out


# --- Walking from the anchors ------------------------------------------------------------

# Listings are returned as canonical nodes: a folded page counts as the
# page it was folded into.
_BY_EDGE = """
SELECT coalesce(l.merged_into, l.id) AS listing, e.id AS edge_id, e.type, e.target_id,
       e.properties,
       (SELECT v.passage FROM kg_evidence v WHERE v.edge_id = e.id ORDER BY v.id LIMIT 1)
FROM kg_edges e JOIN kg_nodes l ON l.id = e.source_id
WHERE e.type = :type AND e.target_id = ANY(:targets)
"""

# The places inside a place: PART_OF walked down, with a depth limit and
# a path as the cycle guard (the places table is a tree; the guard costs
# nothing and holds if it ever stops being one).
_INSIDE = """
WITH RECURSIVE canon AS (
    SELECT id, coalesce(merged_into, id) AS cid FROM kg_nodes WHERE type = 'Place'
),
inside(node, depth, path) AS (
    SELECT c.cid, 0, ARRAY[c.cid] FROM canon c WHERE c.id = ANY(:places)
    UNION ALL
    SELECT s.cid, i.depth + 1, i.path || s.cid
    FROM inside i
    JOIN canon t ON t.cid = i.node
    JOIN kg_edges e ON e.type = 'PART_OF' AND e.target_id = t.id
    JOIN canon s ON s.id = e.source_id
    WHERE i.depth < 3 AND NOT s.cid = ANY(i.path)
)
SELECT DISTINCT c.id FROM inside i JOIN canon c ON c.cid = i.node
"""


@dataclass
class Reached:
    """One listing the graph reached, and the edges that led to it."""

    listing: int  # canonical node id
    facts: list[dict[str, Any]] = field(default_factory=list)
    hops: int = 1


def _names(session: Session, node_ids: list[int]) -> dict[int, str]:
    if not node_ids:
        return {}
    return dict(
        session.execute(
            text("SELECT id, name FROM kg_nodes WHERE id = ANY(:ids)"), {"ids": node_ids}
        ).all()
    )


def places_inside(session: Session, place_nodes: list[int]) -> list[int]:
    """The place nodes themselves and every place inside them (also folded ones)."""
    if not place_nodes:
        return []
    return [row[0] for row in session.execute(text(_INSIDE), {"places": place_nodes})]


def by_edge(session: Session, edge_type: str, targets: list[int]) -> list[tuple[Any, ...]]:
    if not targets:
        return []
    return [
        tuple(row)
        for row in session.execute(text(_BY_EDGE), {"type": edge_type, "targets": targets})
    ]


def place_of_thing(session: Session, node_ids: list[int]) -> dict[int, int]:
    """landmark or project node -> the place node it stands in (seed edges)."""
    if not node_ids:
        return {}
    return dict(
        session.execute(
            text(
                "SELECT e.source_id, e.target_id FROM kg_edges e "
                "WHERE e.type IN ('LANDMARK_IN', 'PROJECT_IN') AND e.source_id = ANY(:ids)"
            ),
            {"ids": node_ids},
        ).all()
    )


def parent_place(session: Session, place_node: int) -> int | None:
    return session.execute(
        text(
            "SELECT coalesce(t.merged_into, t.id) FROM kg_edges e "
            "JOIN kg_nodes s ON s.id = e.source_id JOIN kg_nodes t ON t.id = e.target_id "
            "WHERE e.type = 'PART_OF' AND coalesce(s.merged_into, s.id) = :node LIMIT 1"
        ),
        {"node": place_node},
    ).scalar()


# The link layer's listings come after those reached by an edge or a place.
LINK_HOPS = 3


def walk(
    session: Session, planned: Plan, *, link_edges: bool = False
) -> tuple[dict[int, Reached], list[dict[str, Any]]]:
    """(listing -> how it was reached, the steps taken). Only when `planned.anchored`.

    With `link_edges` (P17, D-126), the listings shown next to one that
    has a NEAR or IN_PROJECT edge are taken too, three hops away, so
    after every other.
    """
    steps: list[dict[str, Any]] = []
    sets: list[dict[int, Reached]] = []

    def add(found: dict[int, Reached], listing: int, fact: dict[str, Any], hops: int) -> None:
        reached = found.setdefault(listing, Reached(listing, hops=hops))
        reached.hops = min(reached.hops, hops)
        if fact not in reached.facts:
            reached.facts.append(fact)

    def located_in(found: dict[int, Reached], places: list[int], via: str, hops: int) -> int:
        labels = _names(session, places)
        before = len(found)
        for listing, edge_id, _type, target, _props, passage in by_edge(
            session, ontology.LOCATED_IN, places
        ):
            add(
                found,
                listing,
                {
                    "edge": ontology.LOCATED_IN,
                    "edge_id": edge_id,
                    "target": labels.get(target, ""),
                    "evidence": passage or "",
                    "via": via,
                },
                hops,
            )
        return len(found) - before

    things = [(ontology.NEAR, group) for group in planned.landmarks] + [
        (ontology.IN_PROJECT, group) for group in planned.projects
    ]
    for edge_type, group in things:
        labels = _names(session, group)
        found: dict[int, Reached] = {}
        for listing, edge_id, _type, target, props, passage in by_edge(session, edge_type, group):
            add(
                found,
                listing,
                {
                    "edge": edge_type,
                    "edge_id": edge_id,
                    "target": labels.get(target, ""),
                    "evidence": passage or "",
                    "distance": (props or {}).get("distance", ""),
                    "via": "",
                },
                1,
            )
        label = " or ".join(labels[node] for node in group if node in labels)
        steps.append({"edge": edge_type, "from": label, "to": "listings", "listings": len(found)})
        # The hop through the place: asked for ("which area ... in that
        # area"), or the only way left when no listing has the edge.
        if planned.area_hop or not found:
            stands = place_of_thing(session, group)
            place_nodes = sorted(set(stands.values()))
            place_labels = _names(session, place_nodes)
            seed_edge = ontology.LANDMARK_IN if edge_type == ontology.NEAR else ontology.PROJECT_IN
            via = "; ".join(
                f"{labels.get(thing, '')} {seed_edge} {place_labels.get(place, '')}"
                for thing, place in stands.items()
            ) + (
                "; the listing is in the same place and is not said to be near it"
                if edge_type == ontology.NEAR
                else "; the listing is in the same place and is not said to be in the project"
            )
            inside = places_inside(session, place_nodes)
            fell_back = not planned.area_hop and not found
            gained = located_in(found, inside, via, 2)
            steps.append(
                {
                    "edge": f"{seed_edge}, then {ontology.LOCATED_IN}",
                    "from": label,
                    "to": ", ".join(place_labels.values()),
                    "listings": gained,
                    # No listing has the edge: the answer must name the place.
                    **(
                        {
                            "fallback": {
                                "edge": edge_type,
                                "things": list(group),
                                "places": place_nodes,
                            }
                        }
                        if fell_back and gained
                        else {}
                    ),
                    "why": (
                        "the question asks about the area"
                        if planned.area_hop
                        else f"no listing has a {edge_type} edge to it: listings in the same "
                        "place are shown instead, and are not said to be "
                        + ("near it" if edge_type == ontology.NEAR else "in it")
                    ),
                }
            )
        sets.append(found)

    levels = {entity.node_id: entity.level for entity in planned.entities}
    for group in planned.places:
        labels = _names(session, group)
        label = " or ".join(labels[node] for node in group if node in labels)
        found = {}
        localities = [node for node in group if levels.get(node) == "locality"]
        parents = {node: parent_place(session, node) for node in localities}
        parents = {node: parent for node, parent in parents.items() if parent is not None}
        parent_labels = _names(session, sorted(set(parents.values())))
        if planned.district_hop and parents:
            # "In which district is X, and what else is in that district":
            # from the locality up to its district, and down to every place of it.
            via = "; ".join(
                f"{labels.get(node, '')} PART_OF {parent_labels.get(parent, '')}"
                for node, parent in parents.items()
            )
            inside = places_inside(session, sorted(set(parents.values())))
            located_in(found, inside, via, 2)
            steps.append(
                {
                    "edge": f"{ontology.PART_OF}, then {ontology.LOCATED_IN}",
                    "from": f"{label} ({via})",
                    "to": "listings",
                    "listings": len(found),
                    "places_inside": len(inside),
                    "why": "the question asks about the district",
                }
            )
        else:
            inside = places_inside(session, list(group))
            located_in(found, inside, "", 1)
            steps.append(
                {
                    "edge": ontology.LOCATED_IN,
                    "from": label,
                    "to": "listings",
                    "listings": len(found),
                    "places_inside": len(inside),
                }
            )
            # A site may give only the district as the location of a listing
            # in this locality: those listings are taken too, after the others.
            for node, parent in parents.items():
                via = (
                    f"{labels.get(node, '')} PART_OF {parent_labels.get(parent, '')}; the "
                    "site names only the district as this listing's location"
                )
                gained = located_in(found, [parent], via, 2)
                if gained:
                    steps.append(
                        {
                            "edge": f"{ontology.PART_OF}, then {ontology.LOCATED_IN}",
                            "from": labels.get(node, ""),
                            "to": parent_labels.get(parent, ""),
                            "listings": gained,
                            "why": "listings whose location field names only the district",
                        }
                    )
        sets.append(found)

    # Different things the question names must all hold; if nothing holds
    # them all (two places to compare), each is taken.
    common = set(sets[0]) if sets else set()
    for found in sets[1:]:
        common &= set(found)
    merged: dict[int, Reached] = {}
    if len(sets) > 1 and not common:
        steps.append(
            {
                "edge": "union",
                "why": "no listing is reached from all the things named: each is taken",
            }
        )
    for found in sets:
        for listing, reached in found.items():
            if len(sets) > 1 and common and listing not in common:
                continue
            kept = merged.setdefault(listing, Reached(listing, hops=reached.hops))
            kept.hops = min(kept.hops, reached.hops)
            kept.facts += [fact for fact in reached.facts if fact not in kept.facts]
    if link_edges:
        anchors = {
            listing: fact
            for listing, how in merged.items()
            if how.hops == 1
            for fact in how.facts
            if fact["edge"] in (ontology.NEAR, ontology.IN_PROJECT)
        }
        if anchors:
            added = 0
            for listing, neighbour, edge_id in graph_links.neighbours(session, sorted(anchors)):
                if neighbour in merged and merged[neighbour].hops < LINK_HOPS:
                    continue
                anchor = anchors[listing]
                added += neighbour not in merged
                add(
                    merged,
                    neighbour,
                    {
                        "edge": ontology.CO_LISTED,
                        "edge_id": edge_id,
                        "target": f"{anchor['edge']} {anchor['target']}",
                        "evidence": "",
                        "via": "",
                    },
                    LINK_HOPS,
                )
            steps.append(
                {
                    "edge": ontology.CO_LISTED,
                    "from": f"{len(anchors)} listings with a NEAR or IN_PROJECT edge",
                    "to": "listings",
                    "listings": added,
                    "why": "the optional link layer: listings shown next to them on a site's "
                    "list page, not said to be near the thing or in it",
                }
            )
    return merged, steps


def listing_documents(session: Session, listings: list[int]) -> dict[int, dict[str, Any]]:
    """canonical listing node -> its fields and the documents of it and its folded pages."""
    if not listings:
        return {}
    rows = session.execute(
        text(
            """
            SELECT coalesce(n.merged_into, n.id) AS listing, n.id = coalesce(n.merged_into, n.id),
                   n.key::bigint, n.properties, n.name
            FROM kg_nodes n
            WHERE n.type = 'Listing' AND coalesce(n.merged_into, n.id) = ANY(:ids)
            """
        ),
        {"ids": listings},
    ).all()
    out: dict[int, dict[str, Any]] = {}
    for listing, is_kept, document_id, properties, title in rows:
        entry = out.setdefault(listing, {"documents": [], "properties": {}, "title": ""})
        entry["documents"].append(document_id)
        if is_kept:
            entry["properties"] = properties or {}
            entry["title"] = title or ""
    return out


def marks(session: Session, listings: list[int], planned: Plan) -> dict[int, list[dict[str, Any]]]:
    """listing -> the HAS_AMENITY and SAME_PROPERTY_AS edges worth showing with it."""
    out: dict[int, list[dict[str, Any]]] = {}
    if not listings:
        return out
    if planned.amenities:
        labels = _names(session, planned.amenities)
        for listing, edge_id, _type, target, _props, passage in by_edge(
            session, ontology.HAS_AMENITY, planned.amenities
        ):
            if listing in listings:
                out.setdefault(listing, []).append(
                    {
                        "edge": ontology.HAS_AMENITY,
                        "edge_id": edge_id,
                        "target": labels.get(target, ""),
                        "evidence": passage or "",
                        "via": "",
                    }
                )
    return out


def partners(session: Session, listings: list[int]) -> list[tuple[int, int, int, str]]:
    """(listing, partner, edge id, reason) for SAME_PROPERTY_AS, both directions."""
    if not listings:
        return []
    rows = session.execute(
        text(
            """
            SELECT coalesce(s.merged_into, s.id), coalesce(t.merged_into, t.id), e.id,
                   e.properties->>'reason'
            FROM kg_edges e
            JOIN kg_nodes s ON s.id = e.source_id JOIN kg_nodes t ON t.id = e.target_id
            WHERE e.type = 'SAME_PROPERTY_AS'
              AND (coalesce(s.merged_into, s.id) = ANY(:ids)
                   OR coalesce(t.merged_into, t.id) = ANY(:ids))
            ORDER BY e.id
            """
        ),
        {"ids": listings},
    ).all()
    out = []
    for source, target, edge_id, reason in rows:
        if source in listings:
            out.append((source, target, edge_id, reason or ""))
        if target in listings:
            out.append((target, source, edge_id, reason or ""))
    return out


# --- A source ---------------------------------------------------------------------------


def price_part(properties: dict[str, Any], monthly_source: str = "") -> str:
    """The price as the site states it, and nothing the crawler made of it.

    - "price 18,000 USD per year": the site's amount and period only.
      Until D-123 the crawler's monthly figure followed in brackets; the
      model then wrote it as the price (M04, M05 of the second graph
      run) and still did not compare rents right, so the comparison is
      now a note of the job (`rent_notes`);
    - a price the price rules hold out of every comparison (no monthly
      rent: `docs/evidence/price-rules.md`) says so, with the reason;
    - a price with no period says that the site states none.
    """
    currency = properties.get("price_currency") or ""
    price = f"{properties['price_amount']:,.0f} {currency}".strip()
    period = properties.get("price_period")
    stated = period not in (None, "", "unknown")
    said = f"price {price} per {period}" if stated else f"price {price}, no period stated"
    monthly = properties.get("price_monthly")
    if monthly is None and monthly_source.startswith("none:"):
        reason = monthly_source.removeprefix("none:").strip()
        said += (
            " (as the site's price field states it; the crawler keeps it out of rent "
            f"comparisons: {reason})"
        )
    return said


# At most this many rent notes, so that the notes stay short.
RENT_NOTES = 6


def rent_notes(rows: list[dict[str, Any]], pairs: list[tuple[int, int]]) -> list[str]:
    """What the job states about the rents of two sources that may be one property. Pure.

    `rows`: one per source, with `n`, `site`, `place`, `area`,
    `monthly` (the crawler's monthly rent, or None) and `currency`.
    Two sources of different sites in the same place with the same
    area, or joined by `same_property` (`pairs`), are compared on their
    monthly rents: "monthly rent, computed by the job: source [1]
    5,000 USD and source [2] 5,000 USD: the same" (D-123). The figures
    are in the note only; the sources keep the price as the site
    states it.
    """
    joined = {tuple(sorted(pair)) for pair in pairs}
    out: list[str] = []
    for first in rows:
        for second in rows:
            if first["n"] >= second["n"]:
                continue
            key = (first["n"], second["n"])
            alike = (
                first["site"] != second["site"]
                and first["place"]
                and first["place"] == second["place"]
                and first["area"] is not None
                and first["area"] == second["area"]
            )
            if not (alike or key in joined):
                continue
            if first["monthly"] is None or second["monthly"] is None:
                continue
            if first["currency"] != second["currency"]:
                continue
            same = round(first["monthly"]) == round(second["monthly"])
            currency = first["currency"] or ""
            out.append(
                f"monthly rent, computed by the job from the prices the sites state: "
                f"source [{first['n']}] {first['monthly']:,.0f} {currency} and source "
                f"[{second['n']}] {second['monthly']:,.0f} {currency}: "
                + ("the same" if same else "not the same")
            )
            if len(out) == RENT_NOTES:
                return out
    return out


def fields_line(properties: dict[str, Any], place: str, monthly_source: str = "") -> str:
    """What the site states in the listing's fields, as one line."""
    parts = []
    if properties.get("property_type"):
        parts.append(f"type {properties['property_type']}")
    if place:
        parts.append(f"place {place}")
    if properties.get("price_amount") is not None:
        parts.append(price_part(properties, monthly_source))
    if properties.get("area_m2") is not None:
        parts.append(f"area {properties['area_m2']:g} m²")
    if properties.get("bedrooms") is not None:
        parts.append(f"{properties['bedrooms']} bedrooms")
    if properties.get("furnished") is not None:
        parts.append("furnished" if properties["furnished"] else "not furnished")
    return "; ".join(parts) if parts else "none"


def fact_line(fact: dict[str, Any]) -> str:
    edge = fact["edge"]
    said = f' The listing says: "{fact["evidence"]}".' if fact.get("evidence") else ""
    if edge == ontology.NEAR:
        distance = f" ({fact['distance']})" if fact.get("distance") else ""
        return f"NEAR {fact['target']}{distance}.{said}"
    if edge == ontology.IN_PROJECT:
        return f"IN_PROJECT {fact['target']}.{said}"
    if edge == ontology.HAS_AMENITY:
        return f"HAS_AMENITY {fact['target']}.{said}"
    if edge == ontology.SAME_PROPERTY_AS:
        # The resolver's rule reads fields, not the texts: of its first 16
        # pairs 7 were one property and 3 were two (hand reading, 2026-12-10).
        return (
            f"PROBABLY_SAME_PROPERTY as source [{fact['target']}] (a rule matched place, type, "
            f"area and rent; not confirmed): {fact.get('evidence', '')}"
        )
    if edge == ontology.CO_LISTED:
        return (
            f"CO_LISTED: shown on the site's list page next to a listing with {fact['target']}; "
            "this listing is not said to be near it or in it."
        )
    via = f" ({fact['via']})" if fact.get("via") else ""
    field_said = f' Its location field says: "{fact["evidence"]}".' if fact.get("evidence") else ""
    return f"LOCATED_IN {fact['target']}{via}.{field_said}"


def source_text(fields: str, facts: list[dict[str, Any]], chunk_text: str) -> str:
    graph = " ".join(fact_line(fact) for fact in facts) if facts else "none"
    return f"Fields: {fields}\nGraph: {graph}\nText: {chunk_text}"


def fits_type(properties: dict[str, Any], title: str, types: list[str]) -> bool:
    """Whether a listing is of one of the property types the question names.

    By its type field; or, when the field says only "commercial"
    (Confidence types its offices, shops and warehouses that way), by a
    word of the type in its title ("Office for rent ..."). A shop is
    never an office.
    """
    kind = properties.get("property_type")
    if kind in types:
        return True
    if kind != "commercial":
        return False
    words = set(graph_names.words_of(title))
    return any(
        set(graph_names.words_of(word)) <= words
        for wanted in types
        for word in ontology.PROPERTY_TYPE_WORDS.get(wanted, ())
    )


def said_first(arabic: bool, fallbacks: list[tuple[str, str, str]]) -> list[str]:
    """The sentences the job itself puts before the model's answer. Pure.

    `fallbacks`: (edge type, the thing's name, its place's name) for
    each thing no listing has an edge to.
    """
    out = []
    for edge, thing, place in fallbacks:
        near = edge == ontology.NEAR
        if arabic:
            how = "بالقرب من" if near else "ضمن"
            out.append(
                f"لا يوجد إعلان مسجَّل على أنه {how} {thing}؛ الإعلانات التالية تقع في {place}، "
                f"ولا يُعدّ أيٌّ منها {how} {thing} إلا إذا ذكر نصّه ذلك."
            )
        else:
            how = "near" if near else "in"
            out.append(
                f"No listing is recorded as {how} {thing}; the listings below are in {place}, "
                f"where it stands, and one is {how} {thing} only if its own text says so."
            )
    return out


# Words that keep "the same property" from being a statement of fact.
PROBABLY = re.compile(
    r"(?i)\bprobabl|\blikely\b|\bmay be\b|\bmight be\b|على الأرجح|ربما|محتمل|يُحتمل|يحتمل"
)


def unsaid_pairs(text_: str, pairs: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """The joined pairs an answer cites together without a word of doubt."""
    if PROBABLY.search(text_):
        return []
    return [(a, b) for a, b in pairs if f"[{a}]" in text_ and f"[{b}]" in text_]


def pair_problems(text_: str, pairs: list[tuple[int, int]]) -> list[str]:
    """What to tell the model when it states a rule's match as a fact."""
    return [
        f"Sources [{a}] and [{b}] were matched by a rule on their place, type, area and rent; "
        "nobody confirmed it. Say that they are probably the same property (same place, type, "
        "area and rent). Do not say as a fact that they are the same property or one listing."
        for a, b in unsaid_pairs(text_, pairs)
    ]


def said_last(arabic: bool, text_: str, pairs: list[tuple[int, int]]) -> list[str]:
    """The sentence the job adds when the answer still gives a match as a fact. Pure."""
    return [
        f"المصدران [{a}] و[{b}] هما على الأرجح العقار نفسه (المكان والنوع والمساحة والإيجار "
        "نفسها): طابقتهما قاعدة ولم يؤكد ذلك أحد."
        if arabic
        else f"Sources [{a}] and [{b}] are probably the same property (same place, type, area "
        "and rent): a rule matched them and nobody confirmed it."
        for a, b in unsaid_pairs(text_, pairs)
    ]


def none_of_the_type(arabic: bool, missing_types: list[str], kinds: list[str]) -> str:
    """The whole answer when no listing reached is of the type asked for. Pure.

    `kinds`: the type field of each listing shown as a source.
    """
    counts: dict[str, int] = {}
    for kind in kinds:
        counts[kind or "no type"] = counts.get(kind or "no type", 0) + 1
    found = ", ".join(f"{count} {kind}" for kind, count in sorted(counts.items()))
    asked = ", ".join(missing_types)
    if arabic:
        return (
            f"لا يوجد بين الإعلانات التي تم الوصول إليها إعلان من النوع المطلوب ({asked}). "
            f"الإعلانات التي وُجدت، بحسب نوعها في الموقع: {found}. وهي معروضة أدناه كمصادر."
        )
    return (
        f"None of the listings reached is of the type asked for ({asked}). What was reached, "
        f"by the type each site gives: {found}. They are shown below as sources."
    )


def fit(properties: dict[str, Any], planned: Plan) -> int:
    """How many of the question's preferences a listing misses (fewer is better)."""
    missed = 0
    if planned.property_types and properties.get("property_type") not in planned.property_types:
        missed += 1
    if planned.bedrooms is not None and properties.get("bedrooms") != planned.bedrooms:
        missed += 1
    if planned.furnished is not None and properties.get("furnished") is not planned.furnished:
        missed += 1
    return missed


# --- The job ----------------------------------------------------------------------------


def answer_question(
    settings: Settings, job_id: int, token: str, payload: dict[str, Any]
) -> dict[str, Any]:
    """Do the work of one locked `answer` job in graph mode. Returns the result to store."""
    timings: dict[str, float] = {}
    clock = time.monotonic()
    question = payload["question"]
    sites = payload["sites"]
    setting = payload.get("setting") or settings.rag_setting

    vector = answer.question_vector(settings, job_id, token, question)
    timings["embed"] = time.monotonic() - clock
    clock = time.monotonic()
    model_name = embedding_model(settings).name

    def search(session: Session, documents: list[int] | None) -> retrieve.Retrieval:
        return retrieve.hybrid(
            session,
            question,
            vector,
            model_name=model_name,
            setting=setting,
            sites=sites,
            candidates=settings.rag_candidates,
            k=settings.rrf_k,
            per_site=settings.rag_site_floor,
            max_distance=settings.rag_max_distance,
            place_names=settings.rag_place_names,
            documents=documents,
        )

    with session_scope() as session:
        names = graph_names.load(session)
        stands = dict(
            session.execute(
                text(
                    "SELECT id, coalesce(properties->>'place', '') FROM kg_nodes "
                    "WHERE type IN ('Landmark', 'Project')"
                )
            ).all()
        )
        planned = plan(question, names, stands)
        reached: dict[int, Reached] = {}
        steps: list[dict[str, Any]] = []
        if planned.anchored:
            reached, steps = walk(session, planned, link_edges=settings.graph_link_edges)
        listings = listing_documents(session, sorted(reached))
        # The type the question names is kept: only listings of that type
        # are sources. If none is, all stay and the answer says so first.
        missing_types: list[str] = []
        if planned.property_types and reached:
            fitting = {
                listing
                for listing, entry in listings.items()
                if fits_type(entry["properties"], entry["title"], planned.property_types)
            }
            steps.append(
                {
                    "edge": ontology.OF_TYPE,
                    "from": ", ".join(planned.property_types),
                    "to": "listings",
                    "listings": len(fitting),
                    "why": (
                        f"{len(fitting)} of the {len(reached)} listings reached are of the "
                        "type the question names; the others are left out"
                        if fitting
                        else f"none of the {len(reached)} listings reached is of the type the "
                        "question names: they are shown, and the answer says so"
                    ),
                }
            )
            if fitting:
                reached = {node: how for node, how in reached.items() if node in fitting}
                listings = {node: entry for node, entry in listings.items() if node in fitting}
            else:
                missing_types = [
                    entity.said
                    for entity in planned.entities
                    if entity.type == ontology.PROPERTY_TYPE
                ]
        by_document = {
            document: listing
            for listing, entry in listings.items()
            for document in entry["documents"]
        }
        graph_found = bool(by_document)
        found = search(session, sorted(by_document) if graph_found else None)
        usable = [hit for hit in found.hits if hit.chunk_id is not None]
        if graph_found:
            # The listings that fit the question's preferences first; inside
            # that, a listing with the edge itself before one reached through
            # its place; inside that, the order of the hybrid search.
            order = {hit.property: index for index, hit in enumerate(usable)}
            usable.sort(
                key=lambda hit: (
                    fit(listings[by_document[hit.document_id]]["properties"], planned),
                    reached[by_document[hit.document_id]].hops,
                    order[hit.property],
                )
            )
        # One listing is one source: its English and its Arabic page (folded
        # by `same_listing`) are not cited as two.
        node_for = (
            by_document
            if graph_found
            else listing_nodes(session, [hit.document_id for hit in usable])
        )
        seen_listings: set[int] = set()
        one_each = []
        for hit in usable:
            canonical = node_for.get(hit.document_id)
            if canonical is not None and canonical in seen_listings:
                continue
            if canonical is not None:
                seen_listings.add(canonical)
            one_each.append(hit)
        usable = one_each
        picked = pick_balanced(
            usable,
            lambda hit: hit.site_key,
            settings.rag_context_chunks,
            settings.rag_max_site_share,
        )
        ranking = list(usable[: answer.RANKING])
        # One more hop: the same property on another site.
        extra: list[tuple[int, int, int, str]] = []
        # Every pair the resolver joined, whether its second listing is added
        # here or was chosen already: both are worded as "probably".
        joined: list[tuple[int, int, int, str]] = []
        if graph_found or picked:
            chosen_documents = [hit.document_id for hit in picked]
            chosen_listings = listing_nodes(session, chosen_documents)
            for listing, partner, edge_id, reason in partners(
                session, sorted(set(chosen_listings.values()))
            ):
                if partner in set(chosen_listings.values()):
                    joined.append((listing, partner, edge_id, reason))
                elif len(extra) < PARTNERS:
                    extra.append((listing, partner, edge_id, reason))
                    joined.append((listing, partner, edge_id, reason))
            partner_docs = listing_documents(session, [item[1] for item in extra])
            partner_hits = []
            for _listing, partner, _edge, _reason in extra:
                documents = partner_docs.get(partner, {}).get("documents", [])
                hits = [h for h in search(session, documents).hits if h.chunk_id is not None]
                if hits:
                    partner_hits.append((partner, hits[0]))
                    listings.setdefault(partner, partner_docs[partner])
            picked_all = list(picked) + [hit for _partner, hit in partner_hits]
            node_of = {**chosen_listings, **{hit.document_id: p for p, hit in partner_hits}}
        else:
            picked_all, node_of = [], {}
        chunks = retrieve.chunk_details(session, [hit.chunk_id for hit in picked_all])
        amenity_marks = marks(session, sorted(set(node_of.values())), planned)
        fields_of = listing_fields(session, sorted(set(node_of.values())))

        sources: list[dict[str, Any]] = []
        texts: dict[int, str] = {}
        number_of: dict[int, int] = {}
        for number, hit in enumerate(picked_all, start=1):
            if hit.chunk_id not in chunks:
                continue
            listing = node_of.get(hit.document_id)
            number_of[listing] = number
        for number, hit in enumerate(picked_all, start=1):
            if hit.chunk_id not in chunks:
                continue
            listing = node_of.get(hit.document_id)
            facts = list(reached[listing].facts) if listing in reached else []
            facts += amenity_marks.get(listing, [])
            for one, partner, edge_id, reason in joined:
                pair = {one, partner}
                if listing in pair:
                    other = (pair - {listing}).pop()
                    fact = {
                        "edge": ontology.SAME_PROPERTY_AS,
                        "edge_id": edge_id,
                        "target": str(number_of.get(other, "")),
                        "evidence": reason,
                        "via": "",
                    }
                    if other in number_of and fact not in facts:
                        facts.append(fact)
            found_by = []
            if listing in reached or any(f["edge"] == ontology.SAME_PROPERTY_AS for f in facts):
                found_by.append("graph")
            if not graph_found:
                found_by.append("text")
            entry = fields_of.get(listing, {"properties": {}, "place": ""})
            source = answer.describe(number, hit, chunks[hit.chunk_id])
            source["found_by"] = found_by
            source["graph"] = facts
            source["type"] = entry["properties"].get("property_type") or ""
            source["fields"] = fields_line(
                entry["properties"], entry["place"], entry.get("monthly_source", "")
            )
            sources.append(source)
            texts[number] = source_text(source["fields"], facts, chunks[hit.chunk_id]["text"])
    timings["retrieve"] = time.monotonic() - clock

    how = "graph" if graph_found else "text"
    if planned.anchored and not reached:
        # The graph knows the thing and no listing hangs on it: the job
        # refuses, and shows no source it did not use.
        how, sources, texts = "none", [], {}
    notes = list(planned.notes)
    arabic = bool(graph_names.ARABIC.search(question))

    def called(node_id: int) -> str:
        node = names.nodes.get(node_id)
        if node is None:
            return ""
        return (node.name_ar or node.name) if arabic else node.name

    fallbacks = [
        (
            step["fallback"]["edge"],
            " / ".join(filter(None, (called(node) for node in step["fallback"]["things"]))),
            ", ".join(filter(None, (called(node) for node in step["fallback"]["places"]))),
        )
        for step in steps
        if step.get("fallback")
    ]
    first = said_first(arabic, fallbacks) if how == "graph" else []
    for edge, thing, place in fallbacks:
        notes.append(
            f"no listing has a {edge} edge to {thing}: the sources are listings in {place}; "
            f"describe them as in {place}"
        )
    if missing_types:
        notes.append(
            f"none of the listings reached is of the type asked for ({', '.join(missing_types)})"
        )
    if not planned.entities:
        notes.append("the question names nothing the graph knows: the text search gave the sources")
    elif not planned.anchored:
        notes.append(
            "the question names no landmark, project or place: the text search gave the "
            "sources; the graph only marks them"
        )
    base: dict[str, Any] = {
        "mode": "graph",
        "question": question,
        "setting": setting,
        "sites": sites,
        "prompt": PROMPT_VERSION,
        "graph": {
            "sources_from": how,
            "entities": [entity.__dict__ for entity in planned.entities],
            "preferences": {
                "property_types": planned.property_types,
                "bedrooms": planned.bedrooms,
                "furnished": planned.furnished,
            },
            "steps": steps,
            "listings_reached": len(reached),
            "notes": notes,
            "said_first": first,
        },
        "retrieval": {
            "keyword_hits": found.keyword_hits,
            "fused_hits": len(found.hits),
            "best_distance": (
                round(found.best_distance, 4) if found.best_distance is not None else None
            ),
            "max_distance": settings.rag_max_distance,
            "place_spellings": list(found.spellings),
            "sources_per_site": answer._per_site(sources),
            "ranking": [
                {"property": hit.property, "document_id": hit.document_id, "site_key": hit.site_key}
                for hit in ranking
            ],
        },
        "sources": sources,
    }

    if planned.anchored and not reached:
        # The graph knows the thing and no listing hangs on it.
        base["graph"]["notes"].append("the graph reaches what the question names, and no listing")
        return {**base, **answer.refused_before_model(GRAPH, timings)}
    if not graph_found and (
        not sources or refusal.refuse_before_model(found.best_distance, settings.rag_max_distance)
    ):
        return {**base, **answer.refused_before_model(refusal.RETRIEVAL, timings)}
    if not sources:
        return {**base, **answer.refused_before_model(GRAPH, timings)}
    if missing_types:
        # No listing reached is of the type asked for. The job says so itself
        # and does not ask the model, which introduced three shops as the
        # offices the question asked for (seen on 2026-12-10).
        timings["model"] = 0.0
        said = " ".join(
            [*first, none_of_the_type(arabic, missing_types, [s["type"] for s in sources])]
        )
        return {
            **base,
            "status": "answered",
            "refusal": None,
            "answer": said,
            "citations": [],
            "figure_warnings": [],
            "model": None,
            "model_calls": 0,
            "seconds": answer._rounded(timings),
        }
    pairs = sorted(
        {
            tuple(sorted((source["n"], int(fact["target"]))))
            for source in sources
            for fact in source["graph"]
            if fact["edge"] == ontology.SAME_PROPERTY_AS and fact["target"]
        }
    )
    listing_of = {number: listing for listing, number in number_of.items()}
    rows = []
    for source in sources:
        entry = fields_of.get(listing_of.get(source["n"]), {})
        properties = entry.get("properties", {})
        rows.append(
            {
                "n": source["n"],
                "site": source["site_key"],
                "place": entry.get("place", ""),
                "area": properties.get("area_m2"),
                "monthly": properties.get("price_monthly"),
                "currency": properties.get("price_currency"),
            }
        )
    rents = rent_notes(rows, pairs)
    notes.extend(rents)
    base["graph"]["rent_notes"] = rents
    walk_notes = "\n".join(f"- {note}" for note in notes) or "- none"
    result = answer.ask_model(
        settings,
        PROMPT_VERSION,
        question,
        sources,
        texts,
        timings,
        extra={"notes": walk_notes},
        more_problems=lambda text_: pair_problems(text_, pairs),
    )
    if result["status"] == "answered":
        last = said_last(arabic, result["answer"] or "", pairs)
        result["answer"] = " ".join([*first, result["answer"] or "", *last]).strip()
        base["graph"]["said_last"] = last
    return {**base, **result}


def listing_nodes(session: Session, document_ids: list[int]) -> dict[int, int]:
    """document id -> the canonical listing node."""
    if not document_ids:
        return {}
    return dict(
        session.execute(
            text(
                "SELECT n.key::bigint, coalesce(n.merged_into, n.id) FROM kg_nodes n "
                "WHERE n.type = 'Listing' AND n.key = ANY(:keys)"
            ),
            {"keys": [str(document_id) for document_id in document_ids]},
        ).all()
    )


def listing_fields(session: Session, listings: list[int]) -> dict[int, dict[str, Any]]:
    """canonical listing node -> its properties and its place as "Locality, District"."""
    if not listings:
        return {}
    rows = session.execute(
        text(
            """
            SELECT n.id, n.properties,
                   coalesce((SELECT concat_ws(', ', p.name_en, d.name_en)
                             FROM listings l JOIN places p ON p.id = l.place_id
                             LEFT JOIN places d ON d.id = p.parent_id
                             WHERE l.document_id::text = n.key), ''),
                   coalesce((SELECT l.field_sources->>'price_monthly' FROM listings l
                             WHERE l.document_id::text = n.key), '')
            FROM kg_nodes n WHERE n.id = ANY(:ids)
            """
        ),
        {"ids": listings},
    ).all()
    return {
        row[0]: {"properties": row[1] or {}, "place": row[2], "monthly_source": row[3]}
        for row in rows
    }
