/*
 * The one place that talks to the API. Every view calls these functions;
 * none of them builds a URL or reads the token itself.
 *
 * The token is kept in sessionStorage: it lasts as long as the browser
 * tab and is never written to disk for other tabs or later sessions.
 */

const SESSION_KEY = "session";

export type Role = "admin" | "viewer";

export interface Session {
  token: string;
  username: string;
  role: Role;
  expiresAt: string;
}

export class ApiError extends Error {
  constructor(
    public status: number,
    public detail: string,
  ) {
    super(detail);
  }
}

export function readSession(): Session | null {
  try {
    const stored = window.sessionStorage.getItem(SESSION_KEY);
    if (stored === null) {
      return null;
    }
    const session = JSON.parse(stored) as Session;
    return new Date(session.expiresAt).getTime() > Date.now() ? session : null;
  } catch {
    return null;
  }
}

export function writeSession(session: Session | null): void {
  if (session === null) {
    window.sessionStorage.removeItem(SESSION_KEY);
  } else {
    window.sessionStorage.setItem(SESSION_KEY, JSON.stringify(session));
  }
}

/** Called when the API answers 401 to a signed-in request. */
let onExpired: () => void = () => {};
export function setOnExpired(handler: () => void): void {
  onExpired = handler;
}

type Query = Record<string, string | number | boolean | null | undefined>;

async function request<T>(
  method: "GET" | "POST",
  path: string,
  options: { query?: Query; body?: unknown; anonymous?: boolean } = {},
): Promise<T> {
  const url = new URL(`/api${path}`, window.location.origin);
  for (const [name, value] of Object.entries(options.query ?? {})) {
    if (value !== null && value !== undefined && value !== "") {
      url.searchParams.set(name, String(value));
    }
  }
  const headers: Record<string, string> = {};
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  const session = options.anonymous ? null : readSession();
  if (session !== null) {
    headers.Authorization = `Bearer ${session.token}`;
  }

  const response = await fetch(url, {
    method,
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });
  if (!response.ok) {
    let detail = String(response.status);
    try {
      const answer = (await response.json()) as { detail?: unknown };
      if (typeof answer.detail === "string") {
        detail = answer.detail;
      }
    } catch {
      // The answer was not JSON; the status says enough.
    }
    if (response.status === 401 && !options.anonymous) {
      onExpired();
    }
    throw new ApiError(response.status, detail);
  }
  return (await response.json()) as T;
}

// --- shapes of the answers (see /docs of the API) -------------------------------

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

// --- calls --------------------------------------------------------------------

export async function signIn(username: string, password: string): Promise<Session> {
  const answer = await request<{
    access_token: string;
    expires_at: string;
    username: string;
    role: Role;
  }>("POST", "/auth/login", { body: { username, password }, anonymous: true });
  return {
    token: answer.access_token,
    username: answer.username,
    role: answer.role,
    expiresAt: answer.expires_at,
  };
}

export const api = {
  health: () => request<Health>("GET", "/health", { anonymous: true }),
  sites: () => request<SiteInfo[]>("GET", "/sites"),
  places: () => request<PlaceInfo[]>("GET", "/places"),
  crawls: () => request<CrawlSummary[]>("GET", "/crawls", { query: { limit: 10 } }),
  crawl: (id: number) => request<CrawlDetail>("GET", `/crawls/${id}`),
  startCrawl: (site: string, mode: string, maxPages: number | null) =>
    request<{ crawl_id: number }>("POST", "/crawls", {
      body: { site, mode, max_pages: maxPages },
    }),
  deadLetters: () => request<DeadLetter[]>("GET", "/dlq", { query: { limit: 100 } }),
  retryDeadLetter: (id: number) => request<{ task_id: number }>("POST", `/dlq/${id}/retry`),
  documents: (filters: ListingFilters, limit: number, offset: number) =>
    request<Page<DocumentSummary>>("GET", "/documents", {
      query: { ...filters, limit, offset },
    }),
  search: (q: string, filters: ListingFilters, limit: number, offset: number) =>
    request<Page<SearchResult>>("GET", "/search", { query: { q, ...filters, limit, offset } }),
  rents: (filters: ListingFilters, level: string, minListings: number) =>
    request<RentRow[]>("GET", "/stats/rents", {
      query: { ...filters, level, min_listings: minListings },
    }),
  document: (id: number, version: number | null) =>
    request<DocumentDetail>("GET", `/documents/${id}`, { query: { version } }),
  versions: (id: number) => request<VersionInfo[]>("GET", `/documents/${id}/versions`),
  rawPage: (pageId: number) => request<RawPage>("GET", `/pages/${pageId}/raw`),
};
