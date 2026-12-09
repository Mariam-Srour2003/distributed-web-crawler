"""The knowledge graph: finding a node and walking from it (P16 points 7 and 10).

No model is called here. The graph is read from the `kg_` tables; the
walk is one `WITH RECURSIVE` query (`crawler/graph/traverse.py`).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status

from crawler.api import schemas
from crawler.api.auth import current_user
from crawler.api.routers.deps import NOT_FOUND
from crawler.core.db import session_scope
from crawler.graph import ontology, traverse

router = APIRouter(tags=["knowledge graph"], dependencies=[Depends(current_user)])


def _known_types(types: list[str] | None) -> list[str] | None:
    for name in types or []:
        if name not in ontology.EDGE_TYPES:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                f"unknown edge type {name!r}; the ontology has: " + ", ".join(ontology.EDGE_TYPES),
            )
    return types or None


@router.get("/graph/nodes", response_model=schemas.GraphNodePage)
def find_nodes(
    q: Annotated[
        str,
        Query(
            min_length=1,
            max_length=100,
            description="Part of a name, English or Arabic; or the id of a listing's document.",
        ),
    ],
    type: Annotated[
        str | None, Query(description="Listing, Site, Place, PropertyType, Landmark, …")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> dict:
    """Find nodes by name: the entry point of the graph view.

    Names are compared without case, accents and Arabic letter variants.
    Landmarks, projects and places come first, then the others.
    """
    if type is not None and type not in ontology.NODE_TYPES:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"unknown node type {type!r}; the ontology has: " + ", ".join(ontology.NODE_TYPES),
        )
    with session_scope() as session:
        items = traverse.search_nodes(session, q, type_=type, limit=limit)
    return {"query": q, "type": type, "items": items}


@router.get("/graph/nodes/{node_id}", response_model=schemas.GraphNode, responses=NOT_FOUND)
def node(node_id: int) -> dict:
    """One node. A node the resolver folded into another answers with that other node."""
    with session_scope() as session:
        start = traverse.canonical(session, node_id)
        details = traverse.node_details(session, [start]) if start is not None else {}
    if start is None or start not in details:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"no node {node_id}")
    return details[start]


@router.get(
    "/graph/nodes/{node_id}/neighbors",
    response_model=schemas.GraphNeighbors,
    responses=NOT_FOUND,
)
def neighbors(
    node_id: int,
    depth: Annotated[
        int, Query(ge=1, le=traverse.MAX_DEPTH, description="Steps from the node, at most 3.")
    ] = 1,
    type: Annotated[
        list[str] | None,
        Query(description="Follow only these edge types (repeat the parameter)."),
    ] = None,
    hub: Annotated[
        int,
        Query(
            ge=1,
            le=100000,
            description="A node with more edges than this is reached but not walked through.",
        ),
    ] = traverse.DEFAULT_HUB,
    limit: Annotated[
        int, Query(ge=1, le=traverse.MAX_LIMIT, description="Edges returned, nearest first.")
    ] = traverse.DEFAULT_LIMIT,
) -> dict:
    """The nodes within `depth` steps of a node, with every edge and its evidence.

    Edges are followed in both directions, no node is entered twice on
    one path (the graph has cycles), and the walk does not go on through
    a hub. Every edge says why it exists: the passage and the document
    version for an edge read from a listing, the field for an edge from
    Phase 1's fields, the rule and its reason for a resolver edge, and
    "a hand-checked file" for a seed edge.
    """
    with session_scope() as session:
        found = traverse.neighbors(
            session, node_id, depth=depth, types=_known_types(type), hub=hub, limit=limit
        )
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"no node {node_id}")
    return found
