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

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.settings import Settings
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


def sync_places(session: Session) -> dict[int, int]:
    """Every place as a node, with its aliases and `PART_OF`. Returns place id -> node id."""
    places = list(session.scalars(select(m.Place).order_by(m.Place.id)))
    nodes: dict[int, int] = {}
    for place in places:
        nodes[place.id] = store.upsert_node(
            session,
            ontology.PLACE,
            str(place.id),
            place.name_en,
            name_ar=place.name_ar,
            origin=ontology.SEED,
            properties={"level": place.level},
        )
    for place in places:
        if place.parent_id is not None:
            store.upsert_edge(
                session,
                ontology.PART_OF,
                (nodes[place.id], ontology.PLACE),
                (nodes[place.parent_id], ontology.PLACE),
                origin=ontology.SEED,
            )
    for alias in session.scalars(select(m.PlaceAlias)):
        if alias.place_id in nodes:
            lang = "ar" if any("؀" <= char <= "ۿ" for char in alias.alias) else "en"
            store.add_alias(session, nodes[alias.place_id], alias.alias, source="places", lang=lang)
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
    place_nodes = sync_places(session)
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


def sync_listing(session: Session, document_id: int) -> str:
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
        field_edge(
            ontology.OF_TYPE, kind, ontology.PROPERTY_TYPE, "property_type", listing.property_type
        )
    return "synced"
