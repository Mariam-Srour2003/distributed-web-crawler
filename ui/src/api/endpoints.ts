/*
 * One function per endpoint. Phase 2 adds its calls in modules beside this one.
 */

import { request } from "./client";
import type { AskJob, GraphNeighbors, GraphNodePage, HybridPage, CrawlDetail, CrawlSummary, DeadLetter, DocumentDetail, DocumentSummary, Health, ListingFilters, Overview, Page, PlaceInfo, RawPage, RentRow, SearchResult, SiteInfo, VersionInfo } from "./types";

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
  documents: (filters: ListingFilters, limit: number, offset: number, sort: string = "newest") =>
    request<Page<DocumentSummary>>("GET", "/documents", {
      query: { ...filters, sort, limit, offset },
    }),
  hybrid: (q: string, site: string, limit: number) =>
    request<HybridPage>("GET", "/search/hybrid", { query: { q, site, limit } }),
  search: (q: string, filters: ListingFilters, limit: number, offset: number) =>
    request<Page<SearchResult>>("GET", "/search", { query: { q, ...filters, limit, offset } }),
  overview: () => request<Overview>("GET", "/stats/overview"),
  rents: (filters: ListingFilters, level: string, minListings: number) =>
    request<RentRow[]>("GET", "/stats/rents", {
      query: { ...filters, level, min_listings: minListings },
    }),
  document: (id: number, version: number | null) =>
    request<DocumentDetail>("GET", `/documents/${id}`, { query: { version } }),
  versions: (id: number) => request<VersionInfo[]>("GET", `/documents/${id}/versions`),
  rawPage: (pageId: number) => request<RawPage>("GET", `/pages/${pageId}/raw`),
  ask: (question: string, site: string, mode: "rag" | "graph" = "rag") =>
    request<AskJob>("POST", "/ask", {
      body: { question, mode, site: site === "" ? null : site },
    }),
  askJob: (id: number) => request<AskJob>("GET", `/ask/${id}`),
  graphNodes: (q: string, type: string) =>
    request<GraphNodePage>("GET", "/graph/nodes", { query: { q, type, limit: 30 } }),
  graphNeighbors: (id: number, depth: number) =>
    request<GraphNeighbors>("GET", `/graph/nodes/${id}/neighbors`, {
      query: { depth, limit: 300 },
    }),
};
