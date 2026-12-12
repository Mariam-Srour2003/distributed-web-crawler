"""The shapes of the API's requests and answers (shown at /docs)."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

# --- sign-in ------------------------------------------------------------------


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=200)


class LoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"  # noqa: S105
    expires_at: datetime
    username: str
    role: Literal["admin", "viewer"]


class Me(BaseModel):
    username: str
    role: Literal["admin", "viewer"]


# --- sites and places -----------------------------------------------------------


class SiteInfo(BaseModel):
    key: str
    name: str
    fetcher: Literal["http", "browser"]
    test: bool = Field(description="A catalogue of the local test site.")
    can_crawl: bool
    running_crawl_id: int | None
    documents: int


class PlaceInfo(BaseModel):
    id: int
    level: Literal["governorate", "district", "locality"]
    name_en: str
    name_ar: str | None
    parent_id: int | None
    listings: int = Field(description="Current listings matched to exactly this place.")


# --- crawls and dead letters ------------------------------------------------------


class CrawlStart(BaseModel):
    site: str = Field(description="Key of the site, as listed by GET /sites.")
    mode: Literal["full", "incremental"] = "full"
    max_pages: int | None = Field(
        default=None, ge=1, description="Stop after this many pages. Empty: the site's own limit."
    )


class CrawlStarted(BaseModel):
    crawl_id: int


class CrawlSummary(BaseModel):
    id: int
    site: str
    mode: str
    status: str
    started_at: datetime
    finished_at: datetime | None
    seconds: float
    capped: bool
    complete: bool | None
    failure_reason: str | None
    tasks: int
    by_state: dict[str, int]
    by_outcome: dict[str, int]
    by_kind: dict[str, int]
    fetches: int
    open_dead_letters: int


class FetchError(BaseModel):
    url: str
    status_code: int | None
    error: str | None
    at: datetime
    purpose: str


class CrawlDetail(CrawlSummary):
    recent_errors: list[FetchError]


class DeadLetterInfo(BaseModel):
    id: int
    task_id: int
    crawl_id: int
    site: str
    url: str
    last_error: str | None = Field(description="Why the last attempt failed.")
    attempts: int
    unfinished_deliveries: int
    death_no: int
    status: Literal["open", "retried"]
    failed_at: datetime
    retried_at: datetime | None
    retried_by: str | None


class Retried(BaseModel):
    task_id: int


# --- documents ----------------------------------------------------------------


class PlaceRef(BaseModel):
    id: int
    level: str
    name_en: str
    name_ar: str | None
    district: str | None
    district_ar: str | None
    governorate: str | None
    governorate_ar: str | None


class Variant(BaseModel):
    """The same property on the same site in another language."""

    id: int
    lang: str | None
    url: str


class DocumentSummary(BaseModel):
    id: int
    site: str
    url: str
    lang: str | None
    reference: str | None
    title: str
    version: int = Field(description="Number of the current version.")
    updated_at: datetime
    removed: bool
    page_id: int
    property_type: str | None
    price_amount: float | None
    price_currency: str | None
    price_period: str | None
    price_period_source: str | None = Field(
        description="stated:…, inferred:… or none:… — where the period comes from."
    )
    price_monthly: float | None
    bedrooms: int | None
    bathrooms: int | None
    area_m2: float | None
    furnished: bool | None
    location_text: str | None
    place: PlaceRef | None


class DocumentPage(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[DocumentSummary]


class DocumentDetail(DocumentSummary):
    shown_version: int
    is_current: bool
    blocks: list[dict[str, Any]] = Field(
        description="Cleaned content in reading order: heading, paragraph, list, table."
    )
    fields: dict[str, Any]
    field_sources: dict[str, str] = Field(
        description="For each field: stated on the site, derived from a stated value, or inferred."
    )
    content_hash: str
    crawl_time: datetime
    crawl_id: int | None
    extractor_version: str
    change_source: str
    variants: list[Variant]


class FieldChange(BaseModel):
    field: str
    before: Any
    after: Any


class VersionInfo(BaseModel):
    version: int
    crawl_time: datetime
    crawl_id: int | None
    change_source: str = Field(
        description="content: the website changed. extractor: the reading of it changed."
    )
    extractor_version: str
    content_hash: str
    title: str
    first: bool
    title_changed: bool
    text_changed: bool
    changed_fields: list[FieldChange]


class SearchResult(DocumentSummary):
    rank: float
    title_html: str = Field(description="The title, escaped, found words inside <mark>.")
    snippet_html: str = Field(description="Parts of the text, escaped, found words inside <mark>.")
    variants: list[Variant]


class SearchPage(BaseModel):
    query: str
    total: int
    limit: int
    offset: int
    items: list[SearchResult]


class RentPlace(BaseModel):
    id: int
    level: str
    name_en: str
    name_ar: str | None
    parent_en: str | None
    parent_ar: str | None


class RentRow(BaseModel):
    place: RentPlace
    property_type: str
    listings: int = Field(description="Properties counted; a property in two languages is one.")
    sites: int
    median_monthly: int
    quarter_low: int = Field(description="A quarter of the listings ask less than this.")
    quarter_high: int = Field(description="A quarter of the listings ask more than this.")
    currency: str


class FetchInfo(BaseModel):
    id: int
    fetched_at: datetime
    status_code: int | None
    fetcher: str
    duration_ms: int
    final_url: str | None
    response_headers: dict[str, Any]


class RawPage(BaseModel):
    page_id: int
    site: str
    url: str
    kind: str
    state: str
    fetch: FetchInfo | None
    content_type: str | None
    size: int | None = Field(description="Bytes of the body as it was received.")
    contacts_masked: int = Field(
        description="Phone numbers, e-mail addresses and contact links replaced in `html`."
    )
    html: str | None = Field(
        description="The page as the website served it, with contact details masked."
    )


# --- hybrid search and answers (P14) ------------------------------------------


class SideScore(BaseModel):
    position: int | None = Field(
        description="Place in this side's ranking, from 1; null if not in its top N."
    )
    score: float | None = Field(
        description="keywords: ts_rank (higher is better); vectors: cosine distance "
        "of the closest chunk (lower is better)."
    )


class HybridHit(BaseModel):
    position: int = Field(description="Place in the fused ranking, from 1.")
    document_id: int
    site_key: str
    url: str
    title: str
    lang: str | None
    chunk_id: int | None = Field(description="The property's closest chunk.")
    heading_path: str | None
    excerpt: str | None
    rrf_score: float = Field(description="Sum over the sides of 1 / (k + position).")
    keywords: SideScore
    vectors: SideScore


class QueryVectorInfo(BaseModel):
    used: bool = Field(description="False: the search ran on keywords only.")
    source: Literal["cache", "job", "timeout", "failed"]
    job_id: int | None
    waited_seconds: float


class HybridPage(BaseModel):
    query: str
    sites: list[str]
    setting: str
    k: int
    candidates: int = Field(description="Hits taken from each side before fusion.")
    vector: QueryVectorInfo
    keyword_hits: int
    best_distance: float | None
    total: int
    items: list[HybridHit]


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    mode: Literal["rag", "graph"] = Field(
        default="rag",
        description=(
            "rag: the sources come from hybrid retrieval. graph: they come from the "
            "knowledge graph, walked from the landmark, project or place the question "
            "names; the result shows the path."
        ),
    )
    site: str | None = Field(default=None, description="Key of one site; all real sites if empty.")
    setting: Literal["large", "small"] | None = Field(
        default=None, description="Chunking setting; the configured one if empty."
    )


class AskJob(BaseModel):
    id: int
    state: str = Field(description="pending, queued, in_progress, retry_wait, done or dead.")
    question: str
    mode: str
    sites: list[str]
    requested_by: str | None
    created_at: datetime
    state_changed_at: datetime
    attempts: int
    last_error: str | None
    seconds: float | None = Field(description="How long the job ran, when it is done.")
    result: dict[str, Any] | None = Field(
        description="status answered or refused; the answer, its citations and sources."
    )


# --- The knowledge graph (P16) --------------------------------------------------------------


class GraphNode(BaseModel):
    id: int
    type: str = Field(description="Listing, Site, Place, PropertyType, Landmark, Project, Amenity.")
    key: str
    name: str
    name_ar: str | None
    properties: dict[str, Any]
    origin: str = Field(description="fields, seed, model or rule.")
    folded: list[int] = Field(description="Nodes the resolver folded into this one.")


class GraphNodePage(BaseModel):
    query: str
    type: str | None
    items: list[GraphNode]


class GraphWalkNode(GraphNode):
    depth: int = Field(description="Steps from the start node.")
    degree: int = Field(description="How many edges the node has.")
    hub: bool = Field(description="True: reached, but the walk did not go on through it.")


class GraphEvidence(BaseModel):
    document_id: int
    version_id: int
    chunk_id: int | None = Field(description="Empty for an edge that comes from a field.")
    field: str | None
    passage: str
    url: str
    site_key: str


class GraphEdge(BaseModel):
    id: int
    type: str
    source: int
    target: int
    depth: int = Field(description="The step of the walk on which the edge is followed.")
    origin: str
    properties: dict[str, Any]
    evidence_count: int
    evidence: list[GraphEvidence] = Field(description="The first pieces of evidence.")
    why: str = Field(description="For an edge with no stored evidence: why it exists.")


class GraphNeighbors(BaseModel):
    start: int
    asked: int
    depth: int
    hub_degree: int
    types: list[str]
    reached: int = Field(description="Nodes within the depth, the start included.")
    truncated: bool = Field(description="True: there were more edges than the limit.")
    nodes: list[GraphWalkNode]
    edges: list[GraphEdge]


class SiteCount(BaseModel):
    key: str
    name: str
    listings: int


class DistrictCount(BaseModel):
    id: int
    name_en: str
    name_ar: str | None
    listings: int = Field(description="Listings in the district or in a locality inside it.")


class NamedNode(BaseModel):
    id: int
    name: str


class Overview(BaseModel):
    listings: int = Field(description="Current listings of the real sites (removed ones left out).")
    sites: list[SiteCount]
    districts: list[DistrictCount] = Field(description="The ten districts with most listings.")
    passages: int = Field(description="Active passages (chunks) of the retrieval index.")
    passage_setting: str
    graph_nodes: int = Field(description="Nodes of the knowledge graph, duplicates folded.")
    graph_edges: int = Field(description="Edges of the ten edge types of the ontology.")
    graph_link_edges: int = Field(description="Edges of the optional link layer (CO_LISTED).")
    landmarks: int
    projects: int
    featured_landmark: NamedNode | None = Field(
        description="The landmark with most edges, for a small drawn example."
    )
    last_crawl_at: datetime | None = Field(description="End of the last completed crawl.")
