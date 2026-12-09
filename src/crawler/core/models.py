"""Database tables of the crawl engine (data model, sections 2 to 4).

Only the tables this phase needs: crawls, tasks, fetches, raw bodies,
pages and dead letters. Documents, versions, links, listings and places
arrive with the storage phase.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# Task states (architecture, section 4.1).
PENDING = "pending"
QUEUED = "queued"
IN_PROGRESS = "in_progress"
RETRY_WAIT = "retry_wait"
DONE = "done"
DEAD = "dead"
SKIPPED = "skipped"
CANCELLED = "cancelled"

ACTIVE_STATES = (PENDING, QUEUED, IN_PROGRESS, RETRY_WAIT)
FINAL_STATES = (DONE, DEAD, SKIPPED, CANCELLED)


class Base(DeclarativeBase):
    pass


class Crawl(Base):
    __tablename__ = "crawls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    site_key: Mapped[str] = mapped_column(String(64), index=True)
    mode: Mapped[str] = mapped_column(String(16), default="full")
    status: Mapped[str] = mapped_column(String(16), default="running", index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    max_pages: Mapped[int] = mapped_column(Integer)
    # Pages per second for this crawl only; empty means the site's own rate.
    rate_override: Mapped[float | None] = mapped_column(Float)
    published_count: Mapped[int] = mapped_column(Integer, default=0)
    capped: Mapped[bool] = mapped_column(Boolean, default=False)
    complete: Mapped[bool | None] = mapped_column(Boolean)
    failure_reason: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        # At most one crawl of a site may be running.
        Index(
            "uq_crawls_one_running_per_site",
            "site_key",
            unique=True,
            postgresql_where=text("status = 'running'"),
        ),
    )


class CrawlTask(Base):
    __tablename__ = "crawl_tasks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    crawl_id: Mapped[int] = mapped_column(ForeignKey("crawls.id", ondelete="CASCADE"))
    site_key: Mapped[str] = mapped_column(String(64))
    url: Mapped[str] = mapped_column(Text)
    url_hash: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(16))
    depth: Mapped[int] = mapped_column(Integer, default=0)
    discovered_from: Mapped[int | None] = mapped_column(BigInteger)
    carried: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)

    state: Mapped[str] = mapped_column(String(16), default=PENDING)
    outcome: Mapped[str | None] = mapped_column(String(32))
    detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    state_changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    lock_token: Mapped[str | None] = mapped_column(String(36))
    locked_by: Mapped[str | None] = mapped_column(String(128))

    attempts: Mapped[int] = mapped_column(Integer, default=0)
    unfinished_deliveries: Mapped[int] = mapped_column(Integer, default=0)
    fetch_seq: Mapped[int] = mapped_column(Integer, default=0)
    times_dead: Mapped[int] = mapped_column(Integer, default=0)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        # A URL found twice in one crawl is one task.
        UniqueConstraint("crawl_id", "url_hash", name="uq_crawl_tasks_crawl_url"),
        Index("ix_crawl_tasks_state", "state", "state_changed_at"),
        Index("ix_crawl_tasks_crawl_state", "crawl_id", "state"),
    )


class RawBody(Base):
    """Each distinct response body, stored once."""

    __tablename__ = "raw_bodies"

    hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    body: Mapped[bytes] = mapped_column(LargeBinary)  # zlib-compressed
    size: Mapped[int] = mapped_column(Integer)
    content_type: Mapped[str | None] = mapped_column(String(255))
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Page(Base):
    """One row per URL per site, across all crawls."""

    __tablename__ = "pages"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    site_key: Mapped[str] = mapped_column(String(64))
    url: Mapped[str] = mapped_column(Text)
    url_hash: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(16))
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    last_fetch_id: Mapped[int | None] = mapped_column(BigInteger)
    last_body_hash: Mapped[str | None] = mapped_column(String(64))
    etag: Mapped[str | None] = mapped_column(Text)
    last_modified: Mapped[str | None] = mapped_column(Text)
    state: Mapped[str] = mapped_column(String(16), default="active")
    missing_count: Mapped[int] = mapped_column(Integer, default=0)
    removed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Hash of the listing's card on the list page (incremental crawls).
    card_hash: Mapped[str | None] = mapped_column(String(64))

    __table_args__ = (UniqueConstraint("site_key", "url_hash", name="uq_pages_site_url"),)


class Fetch(Base):
    """Every request that was made, with its answer."""

    __tablename__ = "fetches"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("crawl_tasks.id", ondelete="CASCADE"))
    fetch_seq: Mapped[int] = mapped_column(Integer)
    crawl_id: Mapped[int] = mapped_column(Integer, index=True)
    page_id: Mapped[int | None] = mapped_column(BigInteger)
    purpose: Mapped[str] = mapped_column(String(16), default="page")  # page | robots
    url: Mapped[str] = mapped_column(Text)
    final_url: Mapped[str | None] = mapped_column(Text)
    fetcher: Mapped[str] = mapped_column(String(16))
    status_code: Mapped[int | None] = mapped_column(Integer)
    request_headers: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    response_headers: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int] = mapped_column(Integer)
    body_hash: Mapped[str | None] = mapped_column(ForeignKey("raw_bodies.hash"))
    carried: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    error: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        # A job that runs twice for the same fetch writes one row.
        UniqueConstraint("task_id", "fetch_seq", name="uq_fetches_task_seq"),
    )


class DeadLetter(Base):
    """One row each time a task reaches the state `dead`."""

    __tablename__ = "dead_letters"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    task_id: Mapped[int] = mapped_column(ForeignKey("crawl_tasks.id", ondelete="CASCADE"))
    death_no: Mapped[int] = mapped_column(Integer)
    crawl_id: Mapped[int] = mapped_column(Integer, index=True)
    url: Mapped[str] = mapped_column(Text)
    last_error: Mapped[str | None] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer)
    unfinished_deliveries: Mapped[int] = mapped_column(Integer)
    failed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    status: Mapped[str] = mapped_column(String(16), default="open")
    retried_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    retried_by: Mapped[str | None] = mapped_column(String(128))

    __table_args__ = (UniqueConstraint("task_id", "death_no", name="uq_dead_letters_task_death"),)


# --- documents (data model, sections 4 to 8) --------------------------------


class Document(Base):
    """One per listing page that produced valid content."""

    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    page_id: Mapped[int] = mapped_column(ForeignKey("pages.id", ondelete="CASCADE"), unique=True)
    site_key: Mapped[str] = mapped_column(String(64), index=True)
    url: Mapped[str] = mapped_column(Text)
    site_ref: Mapped[str | None] = mapped_column(String(128))
    # Shared by the language versions of one listing.
    variant_group: Mapped[str | None] = mapped_column(String(200), index=True)
    lang: Mapped[str | None] = mapped_column(String(8))
    current_version: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DocumentVersion(Base):
    """What a listing said at one time. Never changed, never deleted."""

    __tablename__ = "document_versions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    version: Mapped[int] = mapped_column(Integer)
    content_hash: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(Text)
    blocks: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    text: Mapped[str] = mapped_column(Text)
    fields: Mapped[dict[str, Any]] = mapped_column(JSONB)
    field_sources: Mapped[dict[str, Any]] = mapped_column(JSONB)
    lang: Mapped[str | None] = mapped_column(String(8))
    crawl_id: Mapped[int | None] = mapped_column(Integer)
    fetch_id: Mapped[int] = mapped_column(BigInteger)
    raw_body_hash: Mapped[str] = mapped_column(String(64))
    extractor_version: Mapped[str] = mapped_column(String(16))
    # "content": the site changed. "extractor": our reading of it changed.
    change_source: Mapped[str] = mapped_column(String(16), default="content")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint("document_id", "version", name="uq_versions_document_version"),
        # The same fetch read by the same extractor gives one version.
        UniqueConstraint(
            "document_id", "fetch_id", "extractor_version", name="uq_versions_document_fetch"
        ),
    )


class Listing(Base):
    """The current fields of a document, in typed columns. Rebuildable."""

    __tablename__ = "listings"

    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True
    )
    site_key: Mapped[str] = mapped_column(String(64), index=True)
    offer_type: Mapped[str] = mapped_column(String(16))
    also_for_sale: Mapped[bool] = mapped_column(Boolean, default=False)
    property_type: Mapped[str | None] = mapped_column(String(32), index=True)
    price_amount: Mapped[float | None] = mapped_column(Float)
    price_currency: Mapped[str | None] = mapped_column(String(3))
    price_period: Mapped[str | None] = mapped_column(String(16))
    price_monthly: Mapped[float | None] = mapped_column(Float)
    bedrooms: Mapped[int | None] = mapped_column(Integer)
    bathrooms: Mapped[int | None] = mapped_column(Integer)
    parking: Mapped[int | None] = mapped_column(Integer)
    area_m2: Mapped[float | None] = mapped_column(Float)
    floor: Mapped[str | None] = mapped_column(String(64))
    furnished: Mapped[bool | None] = mapped_column(Boolean)
    reference: Mapped[str | None] = mapped_column(String(128))
    date_posted: Mapped[str | None] = mapped_column(String(10))
    date_modified: Mapped[str | None] = mapped_column(String(10))
    location_text: Mapped[str | None] = mapped_column(Text)
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    place_id: Mapped[int | None] = mapped_column(ForeignKey("places.id"), index=True)
    place_match_method: Mapped[str | None] = mapped_column(String(32))
    place_matched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    field_sources: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)


class Link(Base):
    """A link a page contains: source, target and text."""

    __tablename__ = "links"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    source_page_id: Mapped[int] = mapped_column(ForeignKey("pages.id", ondelete="CASCADE"))
    target_url: Mapped[str] = mapped_column(Text)
    target_url_hash: Mapped[str] = mapped_column(String(64), index=True)
    link_text: Mapped[str] = mapped_column(Text, default="")
    kind: Mapped[str] = mapped_column(String(16))  # internal | external
    followed: Mapped[bool] = mapped_column(Boolean, default=False)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    last_seen_crawl_id: Mapped[int | None] = mapped_column(Integer)
    present: Mapped[bool] = mapped_column(Boolean, default=True)

    __table_args__ = (
        UniqueConstraint("source_page_id", "target_url_hash", name="uq_links_source_target"),
    )


class ExtractionReject(Base):
    """A page whose document failed validation, with the reason."""

    __tablename__ = "extraction_rejects"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    fetch_id: Mapped[int] = mapped_column(BigInteger)
    page_id: Mapped[int | None] = mapped_column(BigInteger)
    site_key: Mapped[str] = mapped_column(String(64))
    url: Mapped[str] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(Text)
    details: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list)
    extractor_version: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("fetch_id", "extractor_version", name="uq_rejects_fetch_extractor"),
    )


class PageEvent(Base):
    """A change in the fate of a page: missing, removed, reappeared."""

    __tablename__ = "page_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    page_id: Mapped[int] = mapped_column(ForeignKey("pages.id", ondelete="CASCADE"), index=True)
    crawl_id: Mapped[int] = mapped_column(Integer)
    event: Mapped[str] = mapped_column(String(16))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("page_id", "crawl_id", "event", name="uq_page_events_once"),)


class Place(Base):
    """A governorate, a district or a locality of Lebanon."""

    __tablename__ = "places"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("places.id"))
    level: Mapped[str] = mapped_column(String(16))  # governorate | district | locality
    name_en: Mapped[str] = mapped_column(String(128))
    name_ar: Mapped[str | None] = mapped_column(String(128))
    source: Mapped[str] = mapped_column(String(64), default="seed")


class PlaceAlias(Base):
    """A spelling under which a place is written."""

    __tablename__ = "place_aliases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    place_id: Mapped[int] = mapped_column(ForeignKey("places.id", ondelete="CASCADE"))
    alias: Mapped[str] = mapped_column(String(160))
    alias_normalized: Mapped[str] = mapped_column(String(160), index=True)
    source: Mapped[str] = mapped_column(String(64), default="seed")

    __table_args__ = (
        UniqueConstraint("place_id", "alias_normalized", name="uq_place_aliases_once"),
    )


# --- access (data model, section 11) -----------------------------------------


class PipelineJob(Base):
    """A model job of the Phase 2 pipeline, with the lifecycle columns.

    Written in the same transaction as the document version it is about,
    so it is also the outbox entry (decision D-089).
    """

    __tablename__ = "pipeline_jobs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    kind: Mapped[str] = mapped_column(
        String(16)
    )  # index | embed | query | answer | judge | extract
    # Empty for the jobs that are not about one document (query, answer).
    document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    version_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_versions.id", ondelete="CASCADE")
    )
    setting: Mapped[str] = mapped_column(String(48), default="")
    # Raised by a forced re-index, so that the same version can be done again.
    generation: Mapped[int] = mapped_column(Integer, default=0)

    state: Mapped[str] = mapped_column(String(16), default=PENDING)
    outcome: Mapped[str | None] = mapped_column(String(32))
    detail: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    state_changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    lock_token: Mapped[str | None] = mapped_column(String(36))
    locked_by: Mapped[str | None] = mapped_column(String(128))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    unfinished_deliveries: Mapped[int] = mapped_column(Integer, default=0)
    times_dead: Mapped[int] = mapped_column(Integer, default=0)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_error: Mapped[str | None] = mapped_column(Text)
    # How long the job took, written when it ends well (the dispatch cap, P14).
    seconds: Mapped[float | None] = mapped_column(Float)
    # What a query or answer job was asked, what came out, and who asked.
    payload: Mapped[dict | None] = mapped_column(JSONB)
    result: Mapped[dict | None] = mapped_column(JSONB)
    requested_by: Mapped[str | None] = mapped_column(String(64))

    __table_args__ = (
        UniqueConstraint(
            "kind", "version_id", "setting", "generation", name="uq_pipeline_jobs_once"
        ),
    )


class PipelineDeadLetter(Base):
    """One row each time a pipeline job reaches the state `dead`."""

    __tablename__ = "pipeline_dead_letters"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    job_id: Mapped[int] = mapped_column(ForeignKey("pipeline_jobs.id", ondelete="CASCADE"))
    death_no: Mapped[int] = mapped_column(Integer)
    kind: Mapped[str] = mapped_column(String(16))
    document_id: Mapped[int | None] = mapped_column(BigInteger)
    version_id: Mapped[int | None] = mapped_column(BigInteger)
    setting: Mapped[str] = mapped_column(String(48))
    last_error: Mapped[str | None] = mapped_column(Text)
    attempts: Mapped[int] = mapped_column(Integer)
    unfinished_deliveries: Mapped[int] = mapped_column(Integer)
    failed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    status: Mapped[str] = mapped_column(String(16), default="open")
    retried_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    retried_by: Mapped[str | None] = mapped_column(String(128))

    __table_args__ = (
        UniqueConstraint("job_id", "death_no", name="uq_pipeline_dead_letters_job_death"),
    )


class Chunk(Base):
    """A piece of a document version, for one chunking setting.

    Only the chunks of a document's current version are `active`; the
    others are kept and never retrieved. The vector is in `embeddings`,
    found by the content hash and the model.
    """

    __tablename__ = "chunks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    version_id: Mapped[int] = mapped_column(ForeignKey("document_versions.id", ondelete="CASCADE"))
    site_key: Mapped[str] = mapped_column(String(64))
    lang: Mapped[str | None] = mapped_column(String(8))
    setting: Mapped[str] = mapped_column(String(32))
    position: Mapped[int] = mapped_column(Integer)
    heading_path: Mapped[str] = mapped_column(Text, default="")
    first_block: Mapped[int] = mapped_column(Integer)
    last_block: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    content_hash: Mapped[str] = mapped_column(String(64))
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    retired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint(
            "version_id", "setting", "position", name="uq_chunks_version_setting_position"
        ),
    )


class ModelCall(Base):
    """One call to a model: tokens, time and cost (the brief's cost report)."""

    __tablename__ = "model_calls"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    role: Mapped[str] = mapped_column(String(16))
    model: Mapped[str] = mapped_column(String(128))
    job_id: Mapped[int | None] = mapped_column(ForeignKey("pipeline_jobs.id", ondelete="SET NULL"))
    items: Mapped[int] = mapped_column(Integer)
    input_tokens: Mapped[int] = mapped_column(Integer)
    output_tokens: Mapped[int] = mapped_column(Integer)
    seconds: Mapped[float] = mapped_column(Float)
    cost_usd: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    """An account of the API. The password is stored hashed only."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True)
    password_hash: Mapped[str] = mapped_column(String(128))
    role: Mapped[str] = mapped_column(String(16))  # admin | viewer
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# --- the knowledge graph (P16, migration 0009, graph/ontology.md) -------------


class KgNode(Base):
    """An entity of the graph. `(type, key)` is its identity."""

    __tablename__ = "kg_nodes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    type: Mapped[str] = mapped_column(String(16))
    key: Mapped[str] = mapped_column(String(200))
    name: Mapped[str] = mapped_column(Text)
    name_ar: Mapped[str | None] = mapped_column(Text)
    properties: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    origin: Mapped[str] = mapped_column(String(16))
    # Set by a resolver merge; cleared when the merge is undone.
    merged_into: Mapped[int | None] = mapped_column(ForeignKey("kg_nodes.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("type", "key", name="uq_kg_nodes_type_key"),)


class KgAlias(Base):
    """A name a node is found under."""

    __tablename__ = "kg_aliases"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    node_id: Mapped[int] = mapped_column(ForeignKey("kg_nodes.id", ondelete="CASCADE"))
    alias: Mapped[str] = mapped_column(Text)
    alias_normalized: Mapped[str] = mapped_column(String(200), index=True)
    lang: Mapped[str | None] = mapped_column(String(8))
    source: Mapped[str] = mapped_column(String(32))

    __table_args__ = (UniqueConstraint("node_id", "alias_normalized", name="uq_kg_aliases_once"),)


class KgEdge(Base):
    """A typed edge between two nodes; the ontology fixes what it may join."""

    __tablename__ = "kg_edges"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    type: Mapped[str] = mapped_column(String(24))
    source_id: Mapped[int] = mapped_column(
        ForeignKey("kg_nodes.id", ondelete="CASCADE"), index=True
    )
    target_id: Mapped[int] = mapped_column(
        ForeignKey("kg_nodes.id", ondelete="CASCADE"), index=True
    )
    properties: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    origin: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("type", "source_id", "target_id", name="uq_kg_edges_once"),)


class KgExtraction(Base):
    """The cached answer of the `extract` job for one chunk text."""

    __tablename__ = "kg_extractions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    cache_key: Mapped[str] = mapped_column(String(64), unique=True)
    content_hash: Mapped[str] = mapped_column(String(64))
    model: Mapped[str] = mapped_column(String(128))
    prompt_version: Mapped[str] = mapped_column(String(64))
    # False: the model gave no JSON of the asked shape, even when asked again.
    valid: Mapped[bool] = mapped_column(Boolean)
    calls: Mapped[int] = mapped_column(Integer, default=1)
    output: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    raw_text: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class KgEvidence(Base):
    """Why an edge exists: the version, the chunk and the passage."""

    __tablename__ = "kg_evidence"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    edge_id: Mapped[int] = mapped_column(ForeignKey("kg_edges.id", ondelete="CASCADE"))
    document_id: Mapped[int] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    version_id: Mapped[int] = mapped_column(ForeignKey("document_versions.id", ondelete="CASCADE"))
    # Empty for an edge that comes from a field, not from a chunk.
    chunk_id: Mapped[int | None] = mapped_column(
        ForeignKey("chunks.id", ondelete="CASCADE"), index=True
    )
    extraction_id: Mapped[int | None] = mapped_column(
        ForeignKey("kg_extractions.id", ondelete="SET NULL")
    )
    field: Mapped[str | None] = mapped_column(String(32))
    passage: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class KgReject(Base):
    """A model output, or one item of it, that validation refused."""

    __tablename__ = "kg_rejects"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    extraction_id: Mapped[int | None] = mapped_column(
        ForeignKey("kg_extractions.id", ondelete="CASCADE")
    )
    chunk_id: Mapped[int | None] = mapped_column(
        ForeignKey("chunks.id", ondelete="SET NULL"), index=True
    )
    document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id", ondelete="CASCADE"))
    version_id: Mapped[int | None] = mapped_column(
        ForeignKey("document_versions.id", ondelete="CASCADE")
    )
    level: Mapped[str] = mapped_column(String(8))  # output | item
    reason: Mapped[str] = mapped_column(String(48), index=True)
    detail: Mapped[str] = mapped_column(Text, default="")
    item: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class KgMerge(Base):
    """One merge of the resolver, with its rule and reason; reversible."""

    __tablename__ = "kg_merges"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    kept_id: Mapped[int] = mapped_column(ForeignKey("kg_nodes.id", ondelete="CASCADE"))
    merged_id: Mapped[int] = mapped_column(ForeignKey("kg_nodes.id", ondelete="CASCADE"))
    rule: Mapped[str] = mapped_column(String(48))
    reason: Mapped[str] = mapped_column(Text)
    # merge: `merged_id` is folded into `kept_id`; edge: a SAME_PROPERTY_AS edge.
    kind: Mapped[str] = mapped_column(String(8), default="merge")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    undone_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # hand: never made again; rule: made again when the rule holds again.
    undone_by: Mapped[str | None] = mapped_column(String(8))

    __table_args__ = (UniqueConstraint("kept_id", "merged_id", "rule", name="uq_kg_merges_once"),)
