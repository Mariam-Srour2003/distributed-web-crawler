"""Keeping the graph true when a page changes or goes away (P16 point 8).

`after_index` runs at the end of every `index` job, in the job's own
transaction. An `index` job exists for every new version of a document,
and one more is added when a page is marked removed or comes back
(`outbox.enqueue_reindex`), so this is the one place where the graph
follows the crawl. No model is called here.

**The page changed** (a new version is current):

1. The listing's node and its field edges are written again from the
   new fields, with the new version as evidence (`build.sync_listing`).
2. Every piece of evidence that an older version gave is removed, and
   so are the rejects of older versions.
3. The chunks of the new version that the prefilter keeps are read
   again. A chunk whose text the model has already read (the cache) is
   applied at once, with no model call and no job; for a new text an
   `extract` job is added.
4. **An edge that lost its only evidence disappears**: the listing's
   edges from fields or from the model that have no evidence left are
   deleted.
5. The resolver's rules are applied to this listing again: a changed
   price or area can end a `same_property` pair, or make one.

**The page was removed**: all of the document's evidence is removed,
so step 4 deletes every edge of the listing.

**A node with no edges left** (the stated rule):

- a `Listing` node is deleted, with the merges it was part of. It
  exists only while the site shows the listing; if the page comes back,
  the `index` job that follows makes it again, from the cache.
- a `PropertyType` node is deleted: it comes from the fields, and no
  listing has that type any more.
- `Place`, `Landmark`, `Project`, `Amenity` and `Site` nodes stay. They
  come from hand-checked files, not from listings, and are true with
  no listing attached: "there is no listing near NDU" is an answer the
  graph can only give if NDU is still in it.
"""

from typing import Any

from sqlalchemy import delete, select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.settings import Settings
from crawler.graph import build, extract, ontology, resolve, seed, store
from crawler.pipeline.outbox import EXTRACT


def is_shown(session: Session, document: m.Document) -> bool:
    """Whether the site still shows the page of this document."""
    state = session.scalar(select(m.Page.state).where(m.Page.id == document.page_id))
    return state is not None and state != "removed"


def sweep_listing(session: Session, node: int) -> int:
    """Delete the listing's field and model edges that have no evidence left."""
    return session.execute(
        text(
            "DELETE FROM kg_edges e WHERE e.source_id = :node AND e.origin IN ('fields', 'model') "
            "AND NOT EXISTS (SELECT 1 FROM kg_evidence v WHERE v.edge_id = e.id)"
        ),
        {"node": node},
    ).rowcount


def drop_bare_nodes(session: Session, listing_node: int | None) -> dict[str, int]:
    """Apply the rule for nodes with no edges left (see the module text)."""
    dropped = {"listing": 0, "property_types": 0}
    if listing_node is not None:
        dropped["listing"] = session.execute(
            text(
                "DELETE FROM kg_nodes n WHERE n.id = :node AND n.type = 'Listing' "
                "AND NOT EXISTS (SELECT 1 FROM kg_edges e "
                "                WHERE (e.source_id = n.id OR e.target_id = n.id) "
                "                  AND e.origin <> 'rule')"
            ),
            {"node": listing_node},
        ).rowcount
    dropped["property_types"] = session.execute(
        text(
            "DELETE FROM kg_nodes n WHERE n.type = 'PropertyType' "
            "AND NOT EXISTS (SELECT 1 FROM kg_edges e WHERE e.target_id = n.id)"
        )
    ).rowcount
    return dropped


def remove_listing(session: Session, document_id: int) -> dict[str, int]:
    """The site no longer shows the page: its evidence goes, and what hung on it."""
    node = store.node_id(session, ontology.LISTING, str(document_id))
    evidence = store.drop_evidence(session, document_id=document_id)
    session.execute(delete(m.KgReject).where(m.KgReject.document_id == document_id))
    edges = sweep_listing(session, node) if node is not None else 0
    # The pairs this listing was part of end with it.
    if node is not None:
        resolve.reconcile(session, [], among={node})
    dropped = drop_bare_nodes(session, node)
    return {"evidence_removed": evidence, "edges_removed": edges, **dropped}


def read_chunks(
    session: Session,
    document_id: int,
    version_id: int,
    settings: Settings,
    *,
    generation: int = 0,
) -> dict[str, int]:
    """Read the new version's prefiltered chunks: from the cache, or as jobs."""
    chunks = list(
        session.scalars(
            select(m.Chunk)
            .where(
                m.Chunk.document_id == document_id,
                m.Chunk.version_id == version_id,
                m.Chunk.setting == settings.graph_setting,
                m.Chunk.active.is_(True),
            )
            .order_by(m.Chunk.position)
        )
    )
    counts = {"chunks": len(chunks), "prefiltered": 0, "from_cache": 0, "jobs_added": 0}
    if not chunks:
        return counts
    matcher = seed.Matcher(build.seed_entries(session))
    model = extract.model_name(settings)
    for chunk, _named in extract.select_chunks(chunks, matcher):
        counts["prefiltered"] += 1
        cached = extract.cached(session, model, chunk.content_hash)
        if cached is not None:
            extract.apply(session, chunk, cached, matcher)
            counts["from_cache"] += 1
            continue
        counts["jobs_added"] += (
            session.execute(
                insert(m.PipelineJob)
                .values(
                    kind=EXTRACT,
                    document_id=document_id,
                    version_id=version_id,
                    setting=f"{chunk.setting}#{chunk.position}",
                    generation=generation,
                    payload={"chunk_id": chunk.id},
                )
                .on_conflict_do_nothing(constraint="uq_pipeline_jobs_once")
                .returning(m.PipelineJob.id)
            ).scalar_one_or_none()
            is not None
        )
    return counts


def after_index(session: Session, job: Any, settings: Settings) -> dict[str, Any]:
    """Make the graph agree with one document as it is now. Safe to repeat."""
    document = session.get(m.Document, job.document_id)
    if document is None:
        return {"graph": "no document"}
    if not is_shown(session, document):
        return {"graph": "removed", **remove_listing(session, document.id)}
    version = session.get(m.DocumentVersion, job.version_id)
    if version is None or version.version != document.current_version:
        return {"graph": "superseded"}
    if build.sync_listing(session, document.id, settings) != "synced":
        return {"graph": "no listing"}
    node = store.node_id(session, ontology.LISTING, str(document.id))
    old = store.drop_evidence(session, document_id=document.id, keep_version_id=version.id)
    session.execute(
        delete(m.KgReject).where(
            m.KgReject.document_id == document.id, m.KgReject.version_id != version.id
        )
    )
    read = read_chunks(session, document.id, version.id, settings, generation=job.generation)
    swept = sweep_listing(session, node) if node is not None else 0
    dropped = drop_bare_nodes(session, None)
    merges = resolve.resolve_listing(session, document.id)
    return {
        "graph": "updated",
        "old_evidence_removed": old,
        "edges_removed": swept,
        "property_types_removed": dropped["property_types"],
        **read,
        "merges": {name: count for name, count in merges.items() if count},
    }
