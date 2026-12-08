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
}

export interface AskResult {
  status: "answered" | "refused";
  refusal: "retrieval" | "model" | "no_valid_citation" | null;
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
