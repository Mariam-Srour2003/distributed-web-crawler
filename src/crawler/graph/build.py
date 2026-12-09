"""The part of the graph that needs no model (`graph/ontology.md`, section 3).

- `sync_seed`: the hand-checked files become nodes and seed edges:
  places and `PART_OF` from the places table, sites from the
  configuration, amenities from the vocabulary, landmarks and projects
  (with `LANDMARK_IN`, `PROJECT_IN`) from `graph/landmarks.yaml`.
- `sync_listing`: one listing's node and its three field edges
  (`LISTED_BY`, `LOCATED_IN`, `OF_TYPE`), each with the field it came
  from as evidence.

Both are safe to repeat and call no model.
"""

from functools import lru_cache
from pathlib import Path

import yaml
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.places import normalize_alias
from crawler.core.settings import Settings, get_settings
from crawler.core.sites import SitesConfig
from crawler.graph import ontology, seed, store
from crawler.pipeline.outbox import is_indexed


class SeedPlaceUnknown(ValueError):
    """A seed entry names a place the places table does not have."""


def place_chain(session: Session, place_id: int | None) -> list[str]:
    """The place and the places above it, narrowest first, by English name."""
    names: list[str] = []
    while place_id is not None:
        place = session.get(m.Place, place_id)
        if place is None:
            break
        names.append(place.name_en)
        place_id = place.parent_id
    return names


def find_place(session: Session, parts: tuple[str, ...]) -> int | None:
    """("Blat", "Jbeil") -> the locality's id; ("Koura",) -> the district's id."""
    district = session.scalar(
        select(m.Place.id).where(m.Place.level == "district", m.Place.name_en == parts[-1])
    )
    if district is None or len(parts) == 1:
        return district
    return session.scalar(
        select(m.Place.id).where(
            m.Place.level == "locality", m.Place.parent_id == district, m.Place.name_en == parts[0]
        )
    )


@lru_cache
def arabic_place_names(path: str) -> dict[tuple[str, str], tuple[str, ...]]:
    """(district, locality) in normalized form -> its Arabic names, the first one first.

    From `config/place-names-ar.yaml`, a hand-written file: the sites
    write most localities in Latin letters only.
    """
    file = Path(path)
    if not file.exists():
        return {}
    data = yaml.safe_load(file.read_text(encoding="utf-8")) or {}
    names: dict[tuple[str, str], tuple[str, ...]] = {}
    for district, localities in (data.get("names") or {}).items():
        for locality, arabic in (localities or {}).items():
            spellings = arabic if isinstance(arabic, list) else [arabic]
            names[(normalize_alias(district), normalize_alias(locality))] = tuple(
                str(name) for name in spellings if name
            )
    return names


def _lang(name: str) -> str:
    return "ar" if any("؀" <= char <= "ۿ" for char in name) else "en"


def sync_place(session: Session, place: m.Place, parent: m.Place | None, settings: Settings) -> int:
    """One place as a node, with every name it is found under. Returns the node id.

    The names: the two names of the places table, its aliases (the
    spellings the sites use), and the Arabic names of the hand-written
    file. The same names serve retrieval (`rag.places`).
    """
    arabic: tuple[str, ...] = ()
    if parent is not None and place.level == "locality":
        arabic = arabic_place_names(settings.place_names_file).get(
            (normalize_alias(parent.name_en), normalize_alias(place.name_en)), ()
        )
    node = store.upsert_node(
        session,
        ontology.PLACE,
        str(place.id),
        place.name_en,
        name_ar=place.name_ar or (arabic[0] if arabic else None),
        origin=ontology.SEED,
        properties={"level": place.level},
    )
    for name in (place.name_en, place.name_ar):
        if name:
            store.add_alias(session, node, name, source="places", lang=_lang(name))
    for alias in session.scalars(
        select(m.PlaceAlias.alias).where(m.PlaceAlias.place_id == place.id)
    ):
        store.add_alias(session, node, alias, source="places", lang=_lang(alias))
    for name in arabic:
        store.add_alias(session, node, name, source="place-names-ar", lang="ar")
    return node


def ensure_place(session: Session, place_id: int, settings: Settings) -> int | None:
    """The node of one place and of the places above it, with `PART_OF`.

    A locality is learned while a site is crawled, after `graph seed`
    ran: its node is made when the first listing in it is synced.
    """
    place = session.get(m.Place, place_id)
    if place is None:
        return None
    parent = session.get(m.Place, place.parent_id) if place.parent_id is not None else None
    node = sync_place(session, place, parent, settings)
    if parent is not None:
        above = ensure_place(session, parent.id, settings)
        if above is not None:
            store.upsert_edge(
                session,
                ontology.PART_OF,
                (node, ontology.PLACE),
                (above, ontology.PLACE),
                origin=ontology.SEED,
            )
    return node


def sync_places(session: Session, settings: Settings) -> dict[int, int]:
    """Every place as a node, with its names and `PART_OF`. Returns place id -> node id."""
    places = list(session.scalars(select(m.Place).order_by(m.Place.id)))
    by_id = {place.id: place for place in places}
    nodes: dict[int, int] = {}
    for place in places:
        nodes[place.id] = sync_place(session, place, by_id.get(place.parent_id), settings)
    for place in places:
        if place.parent_id is not None:
            store.upsert_edge(
                session,
                ontology.PART_OF,
                (nodes[place.id], ontology.PLACE),
                (nodes[place.parent_id], ontology.PLACE),
                origin=ontology.SEED,
            )
    # An Arabic name that left the file leaves the node.
    wanted = {
        (nodes[place.id], normalize_alias(name))
        for place in places
        if place.parent_id in by_id and place.level == "locality"
        for name in arabic_place_names(settings.place_names_file).get(
            (normalize_alias(by_id[place.parent_id].name_en), normalize_alias(place.name_en)), ()
        )
    }
    for alias in session.scalars(select(m.KgAlias).where(m.KgAlias.source == "place-names-ar")):
        if (alias.node_id, alias.alias_normalized) not in wanted:
            session.delete(alias)
    # A place that left the table (two spellings joined) leaves the graph.
    session.execute(
        delete(m.KgNode).where(
            m.KgNode.type == ontology.PLACE,
            m.KgNode.key.not_in([str(place.id) for place in places]),
        )
    )
    return nodes


def sync_seed(session: Session, settings: Settings, sites: SitesConfig) -> dict[str, int]:
    """Bring every node and edge that comes from a hand-checked file up to date."""
    place_nodes = sync_places(session, settings)
    counts = {
        "places": len(place_nodes),
        "sites": 0,
        "amenities": 0,
        "landmarks": 0,
        "projects": 0,
        "placed_at_district": 0,
    }

    for key, site in sites.sites.items():
        if is_indexed(site, settings):
            store.upsert_node(session, ontology.SITE, key, site.name, origin=ontology.FIELDS)
            counts["sites"] += 1

    for name, synonyms in ontology.AMENITIES.items():
        node = store.upsert_node(session, ontology.AMENITY, name, name, origin=ontology.SEED)
        for alias in (name, *synonyms):
            lang = "ar" if any("؀" <= char <= "ۿ" for char in alias) else "en"
            store.add_alias(session, node, alias, source="vocabulary", lang=lang)
        counts["amenities"] += 1

    entries = seed.load(settings.landmarks_file)
    for entry in entries:
        place_id = find_place(session, entry.place)
        if place_id is None:
            # Localities are learned from the crawled sites: before a crawl
            # the table may not have this one yet. The district stands in;
            # running `graph seed` again later moves the edge.
            place_id = find_place(session, entry.place[-1:])
            counts["placed_at_district"] += 1
        if place_id is None:
            raise SeedPlaceUnknown(
                f"seed entry {entry.key!r}: the places table has no district {entry.place[-1]!r}"
            )
        node = store.upsert_node(
            session,
            entry.node_type,
            entry.key,
            entry.en,
            name_ar=entry.ar,
            origin=ontology.SEED,
            properties={
                "kind": entry.kind,
                "place": ", ".join(entry.place),
                "only_in": list(entry.only_in),
                "note": entry.note,
            },
        )
        for name in entry.names:
            lang = "ar" if any("؀" <= char <= "ۿ" for char in name) else "en"
            store.add_alias(session, node, name, source="landmark-seed", lang=lang)
        edge = ontology.PROJECT_IN if entry.kind == "project" else ontology.LANDMARK_IN
        # A landmark stands in one place: an edge to an earlier place goes.
        session.execute(
            delete(m.KgEdge).where(
                m.KgEdge.type == edge,
                m.KgEdge.source_id == node,
                m.KgEdge.target_id != place_nodes[place_id],
            )
        )
        store.upsert_edge(
            session,
            edge,
            (node, entry.node_type),
            (place_nodes[place_id], ontology.PLACE),
            origin=ontology.SEED,
        )
        counts["projects" if entry.kind == "project" else "landmarks"] += 1
    # An entry taken out of the seed leaves the graph, with its edges.
    session.execute(
        delete(m.KgNode).where(
            m.KgNode.type.in_([ontology.LANDMARK, ontology.PROJECT]),
            m.KgNode.key.not_in([entry.key for entry in entries]),
        )
    )
    return counts


def seed_entries(session: Session) -> list[seed.SeedEntry]:
    """The landmark seed as the graph holds it (after `sync_seed`).

    The jobs read the seed from here, not from the file: the graph is
    what the file was when it was last loaded and checked.
    """
    nodes = list(
        session.scalars(
            select(m.KgNode)
            .where(
                m.KgNode.type.in_([ontology.LANDMARK, ontology.PROJECT]),
                m.KgNode.merged_into.is_(None),
            )
            .order_by(m.KgNode.key)
        )
    )
    aliases: dict[int, list[str]] = {}
    for alias in session.scalars(
        select(m.KgAlias)
        .where(m.KgAlias.node_id.in_([node.id for node in nodes]))
        .order_by(m.KgAlias.id)
    ):
        aliases.setdefault(alias.node_id, []).append(alias.alias)
    return [
        seed.SeedEntry(
            key=node.key,
            kind=node.properties.get("kind", "project"),
            en=node.name,
            ar=node.name_ar or "",
            aliases=tuple(aliases.get(node.id, ())),
            place=tuple(part.strip() for part in node.properties.get("place", "").split(",")),
            only_in=tuple(node.properties.get("only_in") or ()),
            note=node.properties.get("note", ""),
        )
        for node in nodes
    ]


LISTING_PROPERTIES = (
    "offer_type",
    "property_type",
    "price_amount",
    "price_currency",
    "price_period",
    "price_monthly",
    "area_m2",
    "bedrooms",
    "bathrooms",
    "furnished",
    "reference",
)


def sync_listing(session: Session, document_id: int, settings: Settings | None = None) -> str:
    """The listing's node and field edges, from its current version. Returns what was done.

    The evidence of field edges is replaced (the fields may have
    changed); edges left without evidence are for the caller to sweep.
    """
    document = session.get(m.Document, document_id)
    listing = session.get(m.Listing, document_id)
    version = (
        session.scalar(
            select(m.DocumentVersion).where(
                m.DocumentVersion.document_id == document_id,
                m.DocumentVersion.version == document.current_version,
            )
        )
        if document is not None
        else None
    )
    if document is None or listing is None or version is None:
        return "no listing"
    properties = {
        name: getattr(listing, name)
        for name in LISTING_PROPERTIES
        if getattr(listing, name) is not None
    }
    properties.update({"site": document.site_key, "url": document.url, "lang": version.lang})
    node = store.upsert_node(
        session,
        ontology.LISTING,
        str(document_id),
        version.title,
        origin=ontology.FIELDS,
        properties=properties,
    )
    source = (node, ontology.LISTING)
    store.drop_evidence(session, document_id=document_id, fields_only=True)

    def field_edge(edge_type: str, target: int, target_type: str, field: str, passage: str) -> None:
        edge = store.upsert_edge(
            session, edge_type, source, (target, target_type), origin=ontology.FIELDS
        )
        store.add_evidence(
            session,
            edge,
            document_id=document_id,
            version_id=version.id,
            field=field,
            passage=passage,
        )

    site = store.node_id(session, ontology.SITE, document.site_key)
    if site is not None:
        field_edge(ontology.LISTED_BY, site, ontology.SITE, "site", document.url)
    if listing.place_id is not None:
        place = store.node_id(session, ontology.PLACE, str(listing.place_id))
        if place is None:
            place = ensure_place(session, listing.place_id, settings or get_settings())
        if place is not None:
            field_edge(
                ontology.LOCATED_IN,
                place,
                ontology.PLACE,
                "location_text",
                listing.location_text or "",
            )
    if listing.property_type:
        kind = store.upsert_node(
            session,
            ontology.PROPERTY_TYPE,
            listing.property_type,
            listing.property_type,
            origin=ontology.FIELDS,
        )
        for word in ontology.PROPERTY_TYPE_WORDS.get(listing.property_type, ()):
            store.add_alias(session, kind, word, source="vocabulary", lang=_lang(word))
        field_edge(
            ontology.OF_TYPE, kind, ontology.PROPERTY_TYPE, "property_type", listing.property_type
        )
    return "synced"
