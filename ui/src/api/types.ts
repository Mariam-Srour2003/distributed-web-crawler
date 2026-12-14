/*
 * Shapes of the answers of the API (see /docs of the API).
 */

export interface Health {
  status: string;
  checks: Record<string, { ok: boolean; error: string | null }>;
  queue_length: number | null;
  queues: Record<string, number>;
  active_workers: number;
  workers: string[];
  /** The autoscaled worker pools, when the autoscaler runs (P10). */
  autoscaler?: Record<
    string,
    {
      enabled: boolean;
      current: number;
      desired: number;
      action: string;
      decision: string;
      capped_by_rate_limit: boolean;
    }
  >;
}

export interface SiteInfo {
  key: string;
  name: string;
  fetcher: string;
  test: boolean;
  can_crawl: boolean;
  running_crawl_id: number | null;
  documents: number;
}

export interface PlaceInfo {
  id: number;
  level: "governorate" | "district" | "locality";
  name_en: string;
  name_ar: string | null;
  parent_id: number | null;
  listings: number;
}

export interface CrawlSummary {
  id: number;
  site: string;
  mode: string;
  status: string;
  started_at: string;
  finished_at: string | null;
  seconds: number;
  capped: boolean;
  tasks: number;
  by_state: Record<string, number>;
  by_outcome: Record<string, number>;
  fetches: number;
  open_dead_letters: number;
  failure_reason: string | null;
}

export interface FetchError {
  url: string;
  status_code: number | null;
  error: string | null;
  at: string;
}

export interface CrawlDetail extends CrawlSummary {
  recent_errors: FetchError[];
}

export interface DeadLetter {
  id: number;
  crawl_id: number;
  site: string;
  url: string;
  last_error: string | null;
  attempts: number;
  status: string;
  failed_at: string;
}

export interface PlaceRef {
  id: number;
  level: string;
  name_en: string;
  name_ar: string | null;
  district: string | null;
  district_ar: string | null;
  governorate: string | null;
  governorate_ar: string | null;
}

export interface Variant {
  id: number;
  lang: string | null;
  url: string;
}

export interface DocumentSummary {
  id: number;
  site: string;
  url: string;
  lang: string | null;
  reference: string | null;
  title: string;
  version: number;
  updated_at: string;
  removed: boolean;
  page_id: number;
  property_type: string | null;
  price_amount: number | null;
  price_currency: string | null;
  price_period: string | null;
  price_monthly: number | null;
  price_period_source: string | null;
  bedrooms: number | null;
  area_m2: number | null;
  location_text: string | null;
  place: PlaceRef | null;
}

export interface SearchResult extends DocumentSummary {
  title_html: string;
  snippet_html: string;
  variants: Variant[];
}

export interface Page<T> {
  total: number;
  limit: number;
  offset: number;
  items: T[];
}

export type Block =
  | { type: "heading"; text: string; level?: number }
  | { type: "paragraph"; text: string }
  | { type: "list"; items: string[] }
  | { type: "table"; rows: string[][]; caption?: string | null; header_rows?: number };

export type FieldValue = string | number | boolean | null;

export interface DocumentDetail extends DocumentSummary {
  shown_version: number;
  is_current: boolean;
  blocks: Block[];
  fields: Record<string, FieldValue>;
  field_sources: Record<string, string>;
  crawl_time: string;
  variants: Variant[];
}

export interface VersionInfo {
  version: number;
  crawl_time: string;
  change_source: string;
  first: boolean;
  title_changed: boolean;
  text_changed: boolean;
  changed_fields: { field: string; before: FieldValue; after: FieldValue }[];
}

export interface RentRow {
  place: {
    id: number;
    level: string;
    name_en: string;
    name_ar: string | null;
    parent_en: string | null;
    parent_ar: string | null;
  };
  property_type: string;
  listings: number;
  sites: number;
  median_monthly: number;
  quarter_low: number;
  quarter_high: number;
}

export interface RawPage {
  fetch: { fetched_at: string; status_code: number | null } | null;
  size: number | null;
  contacts_masked: number;
  html: string | null;
}

export interface ListingFilters {
  site?: string;
  place?: number | null;
  property_type?: string;
  min_price?: number | null;
  max_price?: number | null;
  bedrooms?: number | null;
}

/* --- answers (P14) ------------------------------------------------------- */

export interface AskSource {
  n: number;
  chunk_id: number;
  document_id: number;
  site_key: string;
  url: string;
  title: string;
  lang: string | null;
  heading_path: string;
  excerpt: string;
  rrf_score: number;
  keyword_position: number | null;
  vector_position: number | null;
  vector_distance: number | null;
  // Graph mode (P16): how the source was found, and the edges that led to it.
  found_by?: string[];
  fields?: string;
  graph?: AskGraphFact[];
}

export interface AskGraphFact {
  edge: string;
  edge_id: number;
  target: string;
  evidence: string;
  via: string;
  distance?: string;
}

export interface AskGraphStep {
  edge: string;
  from?: string;
  to?: string;
  listings?: number;
  places_inside?: number;
  why?: string;
}

export interface AskGraphPath {
  sources_from: string;
  entities: { node_id: number; type: string; name: string; said: string; role: string }[];
  steps: AskGraphStep[];
  listings_reached: number;
  notes: string[];
}

export interface AskResult {
  mode?: string;
  graph?: AskGraphPath;
  status: "answered" | "refused";
  refusal: "retrieval" | "model" | "no_valid_citation" | "graph" | null;
  answer: string | null;
  // Figures not found in the sources cited next to them (shown as a warning).
  figure_warnings?: { figure: string; sentence: string; cited: number[] }[];
  citations: number[];
  sources: AskSource[];
  model: string | null;
  prompt: string;
  setting: string;
  retrieval: {
    keyword_hits: number;
    fused_hits: number;
    best_distance: number | null;
    max_distance: number;
    sources_per_site: Record<string, number>;
  };
  seconds: Record<string, number>;
}

/* --- the knowledge graph (P16) ------------------------------------------- */

export interface GraphNode {
  id: number;
  type: string;
  key: string;
  name: string;
  name_ar: string | null;
  properties: Record<string, unknown>;
  origin: string;
  folded: number[];
}

export interface GraphNodePage {
  query: string;
  type: string | null;
  items: GraphNode[];
}

export interface GraphWalkNode extends GraphNode {
  depth: number;
  degree: number;
  hub: boolean;
}

export interface GraphEvidence {
  document_id: number;
  version_id: number;
  chunk_id: number | null;
  field: string | null;
  passage: string;
  url: string;
  site_key: string;
}

export interface GraphEdge {
  id: number;
  type: string;
  source: number;
  target: number;
  depth: number;
  origin: string;
  properties: Record<string, unknown>;
  evidence_count: number;
  evidence: GraphEvidence[];
  why: string;
}

export interface GraphNeighbors {
  start: number;
  asked: number;
  depth: number;
  hub_degree: number;
  types: string[];
  reached: number;
  truncated: boolean;
  nodes: GraphWalkNode[];
  edges: GraphEdge[];
}

export interface AskJob {
  id: number;
  state: string;
  question: string;
  mode: string;
  sites: string[];
  requested_by: string | null;
  created_at: string;
  state_changed_at: string;
  attempts: number;
  last_error: string | null;
  seconds: number | null;
  result: AskResult | null;
}

/* --- what is stored (P18) ------------------------------------------------- */

export interface Overview {
  listings: number;
  sites: { key: string; name: string; listings: number }[];
  districts: { id: number; name_en: string; name_ar: string | null; listings: number }[];
  passages: number;
  passage_setting: string;
  graph_nodes: number;
  graph_edges: number;
  graph_link_edges: number;
  landmarks: number;
  projects: number;
  featured_landmark: { id: number; name: string } | null;
  last_crawl_at: string | null;
}

/* --- hybrid search (P14), used by the Search page's "Words and meaning" ---------- */

export interface HybridSide {
  position: number | null;
  score: number | null;
}

export interface HybridHit {
  position: number;
  document_id: number;
  site_key: string;
  url: string;
  title: string;
  lang: string | null;
  chunk_id: number | null;
  heading_path: string | null;
  excerpt: string | null;
  rrf_score: number;
  keywords: HybridSide;
  vectors: HybridSide;
}

export interface HybridPage {
  query: string;
  sites: string[];
  setting: string;
  k: number;
  candidates: number;
  vector: { used: boolean; source: "cache" | "job" | "timeout" | "failed"; job_id: number | null; waited_seconds: number };
  keyword_hits: number;
  best_distance: number | null;
  total: number;
  items: HybridHit[];
}
