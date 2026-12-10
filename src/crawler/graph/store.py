"""Writing nodes, edges and evidence. Every edge passes the ontology here.

All functions work inside the caller's transaction and are safe to
repeat: a node is found by `(type, key)`, an edge by `(type, source,
target)`, a piece of evidence by `(edge, version, chunk)`.
"""

from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.places import normalize_alias
from crawler.graph import ontology


def upsert_node(
    session: Session,
    type_: str,
    key: str,
    name: str,
    *,
    origin: str,
    name_ar: str | None = None,
    properties: dict[str, Any] | None = None,
) -> int:
    """Create the node, or bring its name and properties up to date. Returns its id."""
    if type_ not in ontology.NODE_TYPES:
        raise ontology.OntologyError(f"unknown node type {type_!r}")
    values = {
        "type": type_,
        "key": key,
        "name": name,
        "name_ar": name_ar,
        "properties": properties or {},
        "origin": origin,
    }
    statement = insert(m.KgNode).values(**values)
    return session.execute(
        statement.on_conflict_do_update(
            constraint="uq_kg_nodes_type_key",
            set_={
                "name": statement.excluded.name,
                "name_ar": statement.excluded.name_ar,
                "properties": statement.excluded.properties,
            },
        ).returning(m.KgNode.id)
    ).scalar_one()


def add_alias(session: Session, node_id: int, alias: str, *, source: str, lang: str | None) -> None:
    normalized = normalize_alias(alias)
    if not normalized:
        return
    session.execute(
        insert(m.KgAlias)
        .values(node_id=node_id, alias=alias, alias_normalized=normalized, lang=lang, source=source)
        .on_conflict_do_nothing(constraint="uq_kg_aliases_once")
    )


def upsert_edge(
    session: Session,
    type_: str,
    source: tuple[int, str],
    target: tuple[int, str],
    *,
    origin: str,
    properties: dict[str, Any] | None = None,
) -> int:
    """Create the edge between two (node id, node type) ends. Returns its id.

    Raises `OntologyError` when the ontology does not allow this edge
    type between these node types: nothing is written.
    """
    ontology.check_edge(type_, source[1], target[1])
    statement = insert(m.KgEdge).values(
        type=type_,
        source_id=source[0],
        target_id=target[0],
        origin=origin,
        properties=properties or {},
    )
    return session.execute(
        statement.on_conflict_do_update(
            constraint="uq_kg_edges_once",
            set_={"properties": statement.excluded.properties},
        ).returning(m.KgEdge.id)
    ).scalar_one()


def add_evidence(
    session: Session,
    edge_id: int,
    *,
    document_id: int,
    version_id: int,
    passage: str,
    chunk_id: int | None = None,
    extraction_id: int | None = None,
    field: str | None = None,
) -> None:
    session.execute(
        insert(m.KgEvidence)
        .values(
            edge_id=edge_id,
            document_id=document_id,
            version_id=version_id,
            chunk_id=chunk_id,
            extraction_id=extraction_id,
            field=field,
            passage=passage,
        )
        .on_conflict_do_nothing(index_elements=["edge_id", "version_id", "chunk_id"])
    )


def drop_evidence(
    session: Session,
    *,
    document_id: int,
    chunk_id: int | None = None,
    fields_only: bool = False,
    keep_version_id: int | None = None,
) -> int:
    """Remove evidence of one document; returns how many rows went.

    - `chunk_id`: the evidence one chunk gave (before it is extracted again);
    - `fields_only`: the evidence that comes from fields, not from chunks;
    - `keep_version_id`: everything except this version's (a new version
      arrived).
    """
    query = delete(m.KgEvidence).where(m.KgEvidence.document_id == document_id)
    if chunk_id is not None:
        query = query.where(m.KgEvidence.chunk_id == chunk_id)
    if fields_only:
        query = query.where(m.KgEvidence.chunk_id.is_(None))
    if keep_version_id is not None:
        query = query.where(m.KgEvidence.version_id != keep_version_id)
    return session.execute(query).rowcount


# Edges that are true because a hand-checked file says so; they carry no
# evidence rows and are never swept.
SEED_EDGES = tuple(
    name for name, edge in ontology.EDGE_TYPES.items() if edge.origin == ontology.SEED
)


def sweep_edges(session: Session) -> int:
    """Delete every edge that needs evidence and has none left. Returns the count.

    An edge of a listing exists only while some stored version supports
    it (the brief, Part C item 5). Resolver edges (`rule`) are kept or
    removed by the resolver.
    """
    return session.execute(
        text(
            "DELETE FROM kg_edges e WHERE e.origin IN ('fields', 'model') "
            "AND NOT EXISTS (SELECT 1 FROM kg_evidence v WHERE v.edge_id = e.id)"
        )
    ).rowcount


def node_id(session: Session, type_: str, key: str) -> int | None:
    return session.scalar(select(m.KgNode.id).where(m.KgNode.type == type_, m.KgNode.key == key))
