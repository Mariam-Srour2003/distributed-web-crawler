"""Entity resolution: which nodes are one thing (P16 point 5, decision D-111).

Rules only; no model is called. Names are resolved before a node is
ever made: a landmark or a project by the seed's names and the
listing's place (`seed.resolve`), a place by the places table and its
aliases (Phase 1), an amenity by the vocabulary. What is left to
resolve afterwards are nodes that exist twice. Three rules, in this
order:

1. `same_name`: two seed nodes of one type with the same normalized
   name in the same place (a place entered twice under two spellings
   of one name; a landmark entered twice). The second is folded into
   the first. A name shared by two *different* places is not a
   duplicate: "LAU" is two campuses, and they stay two.
2. `same_listing`: two pages of one site that Phase 1 gave one
   variant group: the English and the Arabic page of one listing, or
   one reference published under two addresses. The others are folded
   into the English page with the lowest id.
3. `same_property`: listings of *different* sites in the same locality
   of the places table, with the same property type, the same area and
   the same monthly price, and no stated field that disagrees: the
   number of bedrooms, the number of bathrooms, furnished or not, and
   the floor are compared when both pages give them (`disagreement`).
   They stay two nodes, as the ontology says (a listing is what one
   site publishes), joined by a `SAME_PROPERTY_AS` edge. If a site has
   two listings with the same values (two flats of one building),
   nothing tells them apart: the group is left alone and counted as
   ambiguous.

   The edge says "probably": the rule reads fields, not the texts. All
   16 pairs of the first version (bedrooms only) were read by hand on
   2026-12-10: 7 one property, 3 two properties, 6 not decidable from
   the texts. Bathrooms, furnished and floor were added after that
   reading (D-118), so the pairs it keeps are not a fair measure of
   it. An answer words such a pair as "probably the same property".

Every merge is a row of `kg_merges` with its rule and its reason, and
is reversible: folding sets `merged_into` and moves nothing (traversal
reads a folded node as the node it was folded into), so undoing a merge
clears that column or deletes that one edge. A merge undone by hand is
never made again; one undone because its rule stopped holding comes
back when the rule holds again.

The candidate functions are pure: no database.
"""

import hashlib
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.places import normalize_alias
from crawler.graph import ontology, store

SAME_NAME = "same_name"
SAME_LISTING = "same_listing"
SAME_PROPERTY = "same_property"
RULES = (SAME_NAME, SAME_LISTING, SAME_PROPERTY)

MERGE = "merge"
EDGE = "edge"
HAND = "hand"
RULE = "rule"


@dataclass(frozen=True)
class Candidate:
    kept: int  # node id
    merged: int  # node id
    rule: str
    kind: str
    reason: str


@dataclass(frozen=True)
class NamedNode:
    """A seed node, for `same_name`."""

    node: int
    type: str
    name: str
    name_ar: str | None
    # What "the same place" means for this node: the parent of a place,
    # the place of a landmark or a project, nothing for the others.
    where: str


@dataclass(frozen=True)
class ListingRow:
    """What the rules read of one listing."""

    node: int
    document_id: int
    site_key: str
    lang: str | None
    variant_group: str | None
    place_id: int | None
    place_level: str | None
    place_name: str | None
    property_type: str | None
    area_m2: float | None
    price_monthly: float | None
    bedrooms: int | None
    bathrooms: int | None = None
    furnished: bool | None = None
    floor: str | None = None


# --- Rule 1: the same name in the same place -------------------------------------------


def same_name(nodes: list[NamedNode]) -> list[Candidate]:
    groups: dict[tuple[str, str, str], list[NamedNode]] = defaultdict(list)
    for node in nodes:
        for name in {normalize_alias(node.name), normalize_alias(node.name_ar or "")} - {""}:
            groups[(node.type, node.where, name)].append(node)
    found: dict[tuple[int, int], Candidate] = {}
    for (type_, _where, name), group in sorted(groups.items()):
        ordered = sorted({node.node: node for node in group}.values(), key=lambda n: n.node)
        kept = ordered[0]
        for other in ordered[1:]:
            found.setdefault(
                (kept.node, other.node),
                Candidate(
                    kept.node,
                    other.node,
                    SAME_NAME,
                    MERGE,
                    f"two {type_} nodes with the name {name!r} in the same place: "
                    f"{kept.name!r} and {other.name!r}",
                ),
            )
    return list(found.values())


# --- Rule 2: one listing in two languages ---------------------------------------------


def same_listing(rows: list[ListingRow]) -> list[Candidate]:
    groups: dict[tuple[str, str], list[ListingRow]] = defaultdict(list)
    for row in rows:
        if row.variant_group:
            groups[(row.site_key, row.variant_group)].append(row)
    found = []
    for (site, group_key), group in sorted(groups.items()):
        if len(group) < 2:
            continue
        ordered = sorted(group, key=lambda row: (row.lang != "en", row.document_id))
        kept = ordered[0]
        for other in ordered[1:]:
            found.append(
                Candidate(
                    kept.node,
                    other.node,
                    SAME_LISTING,
                    MERGE,
                    f"one listing of {site} on two pages: documents {kept.document_id} "
                    f"({kept.lang}) and {other.document_id} ({other.lang}) share the "
                    f"variant group {group_key!r}",
                )
            )
    return found


# --- Rule 3: one property on two sites ------------------------------------------------


def property_key(row: ListingRow) -> tuple[int, str, int, int] | None:
    """What two listings of one property share; None if a value is missing."""
    if (
        row.place_id is None
        or row.place_level != "locality"
        or not row.property_type
        or not row.area_m2
        or not row.price_monthly
    ):
        return None
    return (row.place_id, row.property_type, round(row.area_m2), round(row.price_monthly))


# The fields two pages of one property may not disagree on, when both give them.
STATED = ("bedrooms", "bathrooms", "furnished", "floor")


def disagreement(first: ListingRow, second: ListingRow) -> str | None:
    """The first stated field on which the two listings disagree, or None."""
    for name in STATED:
        one, other = getattr(first, name), getattr(second, name)
        if isinstance(one, str) and isinstance(other, str):
            one, other = normalize_alias(one), normalize_alias(other)
            if not one or not other:
                continue
        if one is not None and other is not None and one != other:
            return name
    return None


def same_property(
    rows: list[ListingRow], folded: dict[int, int] | None = None
) -> tuple[list[Candidate], int]:
    """(candidates, ambiguous groups). `folded` maps a node to the node it is folded into."""
    folded = folded or {}
    groups: dict[tuple[int, str, int, int], list[ListingRow]] = defaultdict(list)
    for row in rows:
        key = property_key(row)
        if key is not None and row.node not in folded:
            groups[key].append(row)
    found: list[Candidate] = []
    ambiguous = 0
    for _key, group in sorted(groups.items()):
        sites = {row.site_key for row in group}
        if len(sites) < 2:
            continue
        if len(group) > len(sites):
            ambiguous += 1  # a site has two listings with these values
            continue
        ordered = sorted(group, key=lambda row: row.document_id)
        for index, first in enumerate(ordered):
            for second in ordered[index + 1 :]:
                if disagreement(first, second) is not None:
                    continue
                rooms = (
                    f", {first.bedrooms} bedrooms"
                    if first.bedrooms is not None and second.bedrooms is not None
                    else ""
                )
                found.append(
                    Candidate(
                        first.node,
                        second.node,
                        SAME_PROPERTY,
                        EDGE,
                        f"{first.site_key} {first.document_id} and {second.site_key} "
                        f"{second.document_id}: both of type {first.property_type} in "
                        f"{first.place_name}, {round(first.area_m2 or 0)} m², "
                        f"{round(first.price_monthly or 0)} a month{rooms}; no stated "
                        "field disagrees",
                    )
                )
    return found, ambiguous


def candidates(
    named: list[NamedNode], listings: list[ListingRow]
) -> tuple[list[Candidate], dict[str, int]]:
    """Every merge the three rules give, in the order of the rules."""
    first = same_name(named)
    second = same_listing(listings)
    folded = {candidate.merged: candidate.kept for candidate in second}
    third, ambiguous = same_property(listings, folded)
    counts = {
        SAME_NAME: len(first),
        SAME_LISTING: len(second),
        SAME_PROPERTY: len(third),
        "same_property_ambiguous_groups": ambiguous,
    }
    return first + second + third, counts


# --- Reading the graph --------------------------------------------------------------------


def named_nodes(session: Session) -> list[NamedNode]:
    rows = session.execute(
        text(
            """
            SELECT n.id, n.type, n.name, n.name_ar,
                   CASE WHEN n.type = 'Place'
                        THEN coalesce((SELECT p.parent_id::text FROM places p
                                       WHERE p.id::text = n.key), '')
                        ELSE coalesce(n.properties->>'place', '') END
            FROM kg_nodes n
            WHERE n.type IN ('Place', 'Landmark', 'Project', 'Amenity', 'PropertyType')
            ORDER BY n.id
            """
        )
    ).all()
    return [NamedNode(*row) for row in rows]


def listing_rows(session: Session, document_id: int | None = None) -> list[ListingRow]:
    """Every listing node, or only those the rules could pair with one document."""
    rows = session.execute(
        text(
            """
            SELECT n.id, d.id, d.site_key, d.lang, d.variant_group, l.place_id, p.level,
                   p.name_en, l.property_type, l.area_m2, l.price_monthly, l.bedrooms,
                   l.bathrooms, l.furnished, l.floor
            FROM kg_nodes n
            JOIN documents d ON d.id::text = n.key
            JOIN listings l ON l.document_id = d.id
            LEFT JOIN places p ON p.id = l.place_id
            WHERE n.type = 'Listing'
              AND (CAST(:document AS bigint) IS NULL
                   OR d.id = :document
                   OR d.variant_group = (SELECT variant_group FROM documents WHERE id = :document)
                   OR l.place_id = (SELECT place_id FROM listings WHERE document_id = :document))
            ORDER BY d.id
            """
        ),
        {"document": document_id},
    ).all()
    return [ListingRow(*row) for row in rows]


# --- Applying and undoing ---------------------------------------------------------------


def _apply(session: Session, merge: m.KgMerge) -> None:
    if merge.kind == MERGE:
        node = session.get(m.KgNode, merge.merged_id)
        if node is not None:
            node.merged_into = merge.kept_id
    else:
        store.upsert_edge(
            session,
            ontology.SAME_PROPERTY_AS,
            (merge.kept_id, ontology.LISTING),
            (merge.merged_id, ontology.LISTING),
            origin=ontology.RULE,
            properties={"rule": merge.rule, "reason": merge.reason},
        )
    merge.active = True
    merge.undone_at = None
    merge.undone_by = None


def _undo(session: Session, merge: m.KgMerge, by: str) -> None:
    if merge.kind == MERGE:
        node = session.get(m.KgNode, merge.merged_id)
        if node is not None and node.merged_into == merge.kept_id:
            node.merged_into = None
    else:
        session.execute(
            delete(m.KgEdge).where(
                m.KgEdge.type == ontology.SAME_PROPERTY_AS,
                m.KgEdge.source_id == merge.kept_id,
                m.KgEdge.target_id == merge.merged_id,
            )
        )
    merge.active = False
    merge.undone_at = datetime.now(UTC)
    merge.undone_by = by


def reconcile(
    session: Session, wanted: list[Candidate], *, among: set[int] | None = None
) -> dict[str, int]:
    """Make the stored merges equal to what the rules give now.

    `among`: only merges that touch one of these nodes are considered
    (the update of one listing); None means the whole graph.
    """
    counts = {"made": 0, "kept": 0, "undone": 0, "left_undone_by_hand": 0, "made_again": 0}
    query = select(m.KgMerge)
    if among is not None:
        query = query.where(m.KgMerge.kept_id.in_(among) | m.KgMerge.merged_id.in_(among))
    stored = {(row.kept_id, row.merged_id, row.rule): row for row in session.scalars(query)}
    seen = set()
    for candidate in wanted:
        if among is not None and not {candidate.kept, candidate.merged} & among:
            continue
        key = (candidate.kept, candidate.merged, candidate.rule)
        seen.add(key)
        row = stored.get(key)
        if row is None:
            row = m.KgMerge(
                kept_id=candidate.kept,
                merged_id=candidate.merged,
                rule=candidate.rule,
                kind=candidate.kind,
                reason=candidate.reason,
            )
            session.add(row)
            _apply(session, row)
            counts["made"] += 1
        elif row.active:
            row.reason = candidate.reason
            _apply(session, row)  # safe to repeat; mends a lost edge or column
            counts["kept"] += 1
        elif row.undone_by == HAND:
            counts["left_undone_by_hand"] += 1
        else:
            row.reason = candidate.reason
            _apply(session, row)
            counts["made_again"] += 1
    for key, row in stored.items():
        if key not in seen and row.active:
            _undo(session, row, RULE)
            counts["undone"] += 1
    session.flush()
    return counts


def resolve_all(session: Session) -> dict[str, Any]:
    wanted, found = candidates(named_nodes(session), listing_rows(session))
    return {"candidates": found, **reconcile(session, wanted)}


def resolve_listing(session: Session, document_id: int) -> dict[str, int]:
    """The merges of one listing, after its fields changed (no model)."""
    node = store.node_id(session, ontology.LISTING, str(document_id))
    if node is None:
        return {}
    wanted, _ = candidates([], listing_rows(session, document_id))
    return reconcile(session, wanted, among={node})


def undo(session: Session, merge_id: int) -> m.KgMerge | None:
    """Undo one merge by hand; the resolver will not make it again."""
    merge = session.get(m.KgMerge, merge_id)
    if merge is not None and merge.active:
        _undo(session, merge, HAND)
    return merge


def redo(session: Session, merge_id: int) -> m.KgMerge | None:
    merge = session.get(m.KgMerge, merge_id)
    if merge is not None and not merge.active:
        _apply(session, merge)
    return merge


# --- The file for the hand check --------------------------------------------------------


def check_order(rule: str, kept_key: str, merged_key: str) -> str:
    """The place of a merge in the check file: a hash of what it joins.

    Fixed before any merge was looked at (D-111): the first 20 in this
    order are checked, whatever they turn out to be.
    """
    return hashlib.sha256(f"{rule}|{kept_key}|{merged_key}".encode()).hexdigest()
