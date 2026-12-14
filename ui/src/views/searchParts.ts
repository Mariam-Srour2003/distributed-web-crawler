/*
 * The pure parts of the Search page and the listing page: what the
 * address holds, the filter chips, what to loosen, how a price is shown,
 * how a hit was found, the graph box and the version timeline. No
 * imports, so the UI tests can load this file as it is.
 */

/* --- the address ----------------------------------------------------------------- */

export type SearchMode = "words" | "meaning";
export type SortKey = "relevance" | "newest" | "price_asc" | "price_desc";
export type FilterKey = "site" | "place" | "type" | "minPrice" | "maxPrice" | "bedrooms";

export interface Criteria {
  q: string;
  mode: SearchMode;
  sort: SortKey;
  site: string;
  place: string;
  type: string;
  minPrice: string;
  maxPrice: string;
  bedrooms: string;
  page: number;
}

/** Each part of the criteria and its name in the address. */
const NAMES: [keyof Criteria, string][] = [
  ["q", "q"],
  ["mode", "mode"],
  ["sort", "sort"],
  ["site", "site"],
  ["place", "place"],
  ["type", "type"],
  ["minPrice", "min"],
  ["maxPrice", "max"],
  ["bedrooms", "beds"],
  ["page", "page"],
];

export const FILTER_KEYS: FilterKey[] = ["site", "place", "type", "minPrice", "maxPrice", "bedrooms"];

const SORTS: SortKey[] = ["relevance", "newest", "price_asc", "price_desc"];

function whole(value: string | null): string {
  const text = (value ?? "").trim();
  return /^\d{1,9}$/.test(text) ? String(Number(text)) : "";
}

/** The criteria an address holds; anything malformed is left out. */
export function readCriteria(get: (name: string) => string | null): Criteria {
  const mode = get("mode") === "meaning" ? "meaning" : "words";
  const asked = get("sort") as SortKey | null;
  const q = (get("q") ?? "").trim();
  return {
    q,
    mode,
    sort: asked !== null && SORTS.includes(asked) ? asked : q === "" ? "newest" : "relevance",
    site: (get("site") ?? "").trim(),
    place: whole(get("place")),
    type: (get("type") ?? "").trim(),
    minPrice: whole(get("min")),
    maxPrice: whole(get("max")),
    bedrooms: whole(get("beds")),
    page: Math.max(1, Number(whole(get("page"))) || 1),
  };
}

/**
 * The address of the criteria: only what differs from the default, so
 * a plain search stays a short address that can be shared.
 */
export function toAddress(criteria: Criteria): Record<string, string> {
  const out: Record<string, string> = {};
  const usual = criteria.q === "" ? "newest" : "relevance";
  for (const [field, name] of NAMES) {
    const value = String(criteria[field]).trim();
    if (
      value === "" ||
      (field === "mode" && value === "words") ||
      (field === "sort" && value === usual) ||
      (field === "page" && value === "1")
    ) {
      continue;
    }
    out[name] = value;
  }
  return out;
}

/** New criteria from a change: a change other than the page starts again at page 1. */
export function change(criteria: Criteria, patch: Partial<Criteria>): Criteria {
  const next = { ...criteria, ...patch };
  if (!("page" in patch)) {
    next.page = 1;
  }
  if ("q" in patch && !("sort" in patch)) {
    next.sort = next.q === "" ? "newest" : "relevance";
  }
  return next;
}

/* --- what each mode can do -------------------------------------------------------- */

/**
 * The orders the page can offer. `/search` ranks by relevance only;
 * `/documents` (no words) sorts by date or price; `/search/hybrid`
 * has its own fused order.
 */
export function sortsOffered(criteria: Criteria): SortKey[] {
  if (criteria.q === "") {
    return ["newest", "price_asc", "price_desc"];
  }
  return ["relevance"];
}

/** `/search/hybrid` takes a site and nothing else of the filters. */
export function filtersOffered(criteria: Criteria): FilterKey[] {
  return criteria.mode === "meaning" && criteria.q !== "" ? ["site"] : FILTER_KEYS;
}

/** The sort sent to `/documents`, if it is one it knows. */
export function documentsSort(criteria: Criteria): "newest" | "price_asc" | "price_desc" {
  return criteria.sort === "price_asc" || criteria.sort === "price_desc" ? criteria.sort : "newest";
}

/* --- the active filters, as chips ------------------------------------------------- */

export interface ActiveFilter {
  key: FilterKey;
  value: string;
}

/** The filters set, in the order of the side column. */
export function activeFilters(criteria: Criteria): ActiveFilter[] {
  return FILTER_KEYS.filter((key) => criteria[key] !== "").map((key) => ({ key, value: criteria[key] }));
}

export function withoutFilter(criteria: Criteria, key: FilterKey): Criteria {
  return change(criteria, { [key]: "" } as Partial<Criteria>);
}

export function withoutFilters(criteria: Criteria): Criteria {
  return change(criteria, { site: "", place: "", type: "", minPrice: "", maxPrice: "", bedrooms: "" });
}

/**
 * What an empty result suggests loosening, the narrowest first:
 * bedrooms and price before type, place and site. The words come last.
 */
export function toLoosen(criteria: Criteria): (FilterKey | "q" | "mode")[] {
  const order: FilterKey[] = ["bedrooms", "minPrice", "maxPrice", "type", "place", "site"];
  const out: (FilterKey | "q" | "mode")[] = order.filter((key) => criteria[key] !== "");
  if (criteria.q !== "" && criteria.mode === "words") {
    out.push("mode");
  }
  return out;
}

/** The Ask page's address for the words of a search. */
export function askAddress(criteria: Criteria): string {
  const question = criteria.q.trim();
  return question === "" ? "/ask" : `/ask?q=${encodeURIComponent(question)}`;
}

/** The pages a result count fills. */
export function pageCount(total: number, size: number): number {
  return Math.max(1, Math.ceil(total / size));
}

/* --- a listing's price ------------------------------------------------------------ */

export interface PriceIn {
  price_amount: number | null;
  price_currency: string | null;
  price_period: string | null;
  price_period_source: string | null;
  price_monthly: number | null;
}

export interface PriceShown {
  amount: number;
  currency: string;
  /** "month", "year", … or "" when the site gives none. */
  period: string;
  /** The period was read from the amount's size, not stated. */
  periodInferred: boolean;
  /** The monthly figure, when it had to be worked out (a yearly price). */
  monthlyComputed: number | null;
}

/** The price as the site gives it, and the monthly figure when it was computed. */
export function priceShown(item: PriceIn): PriceShown | null {
  if (item.price_amount === null) {
    return null;
  }
  const period = item.price_period === null || item.price_period === "unknown" ? "" : item.price_period;
  return {
    amount: item.price_amount,
    currency: item.price_currency ?? "",
    period,
    periodInferred: (item.price_period_source ?? "").startsWith("inferred"),
    monthlyComputed:
      period !== "" && period !== "month" && item.price_monthly !== null ? item.price_monthly : null,
  };
}

/* --- the colour and icon of a property type --------------------------------------- */

export type TypeGroup = "home" | "work" | "whole" | "other";

const GROUPS: Record<string, TypeGroup> = {
  apartment: "home",
  house: "home",
  villa: "home",
  chalet: "home",
  office: "work",
  shop: "work",
  commercial: "work",
  warehouse: "work",
  factory: "work",
  building: "whole",
  land: "whole",
};

/** Homes, places of work, whole buildings and land, the rest. */
export function typeGroup(type: string | null): TypeGroup {
  return (type !== null && GROUPS[type]) || "other";
}

/* --- how a hybrid hit was found --------------------------------------------------- */

export type FoundBy = "words" | "meaning" | "both";

export function foundBy(hit: {
  keywords: { position: number | null };
  vectors: { position: number | null };
}): FoundBy {
  const byWords = hit.keywords.position !== null;
  const byMeaning = hit.vectors.position !== null;
  return byWords && byMeaning ? "both" : byMeaning ? "meaning" : "words";
}

/* --- the remembered view ---------------------------------------------------------- */

export type ResultView = "cards" | "table";

export function readView(raw: string | null): ResultView {
  return raw === "table" ? "table" : "cards";
}

/* --- the listing in the graph ------------------------------------------------------ */

export interface WalkNodeIn {
  id: number;
  type: string;
  /** A listing's key is its document's id. */
  key: string;
  name: string;
  name_ar: string | null;
}

export interface WalkEdgeIn {
  id: number;
  type: string;
  source: number;
  target: number;
  properties: Record<string, unknown>;
  evidence: { passage: string; url: string; document_id: number }[];
  why: string;
}

export type GraphGroupKey = "NEAR" | "IN_PROJECT" | "HAS_AMENITY" | "SAME_PROPERTY_AS";

export const GRAPH_GROUPS: GraphGroupKey[] = ["NEAR", "IN_PROJECT", "HAS_AMENITY", "SAME_PROPERTY_AS"];

export interface GraphFact {
  edge: number;
  node: number;
  type: string;
  name: string;
  name_ar: string | null;
  distance: string | null;
  /** The words the edge rests on: a passage, or the rule's reason. */
  rests: string[];
  /** For "the same property": the other listing's document. */
  document: number | null;
}

/**
 * The edges of a listing that say something about it beyond its
 * fields, grouped: landmarks it is near, its project, its amenities,
 * and the same property on another site. Each keeps its evidence.
 */
export function graphFacts(
  start: number,
  nodes: WalkNodeIn[],
  edges: WalkEdgeIn[],
): Record<GraphGroupKey, GraphFact[]> {
  const byId = new Map(nodes.map((node) => [node.id, node]));
  const out: Record<GraphGroupKey, GraphFact[]> = { NEAR: [], IN_PROJECT: [], HAS_AMENITY: [], SAME_PROPERTY_AS: [] };
  const seen = new Set<string>();
  for (const edge of edges) {
    if (!(GRAPH_GROUPS as string[]).includes(edge.type)) {
      continue;
    }
    const other = edge.source === start ? edge.target : edge.target === start ? edge.source : null;
    const node = other === null ? undefined : byId.get(other);
    if (node === undefined) {
      continue;
    }
    const key = `${edge.type}:${node.id}`;
    if (seen.has(key)) {
      continue;
    }
    seen.add(key);
    const passages = edge.evidence.map((item) => item.passage.trim()).filter((text) => text !== "");
    const distance = edge.properties.distance;
    const document = Number(node.key);
    out[edge.type as GraphGroupKey].push({
      edge: edge.id,
      node: node.id,
      type: node.type,
      name: node.name,
      name_ar: node.name_ar,
      distance: typeof distance === "string" && distance !== "" ? distance : null,
      rests: passages.length > 0 ? [...new Set(passages)] : edge.why === "" ? [] : [edge.why],
      document: node.type === "Listing" && Number.isInteger(document) && document > 0 ? document : null,
    });
  }
  return out;
}

/* --- the version timeline ---------------------------------------------------------- */

export interface ChangeIn {
  field: string;
  before: unknown;
  after: unknown;
}

export interface VersionIn {
  version: number;
  crawl_time: string;
  first: boolean;
  title_changed: boolean;
  text_changed: boolean;
  changed_fields: ChangeIn[];
}

/** The fields a person reads first, in this order; the others follow. */
const FIRST_FIELDS = ["price_amount", "price_period", "price_monthly", "property_type", "bedrooms", "area_m2"];

/** A version's changes, the price first, fields that did not really change left out. */
export function plainChanges(version: VersionIn): ChangeIn[] {
  const real = version.changed_fields.filter(
    (item) => JSON.stringify(item.before ?? null) !== JSON.stringify(item.after ?? null),
  );
  const rank = (field: string) => {
    const at = FIRST_FIELDS.indexOf(field);
    return at === -1 ? FIRST_FIELDS.length : at;
  };
  return [...real].sort((a, b) => rank(a.field) - rank(b.field));
}

/** When the listing was first seen and last changed, from its versions. */
export function seenAndChanged(versions: VersionIn[]): { first: string | null; changed: string | null } {
  if (versions.length === 0) {
    return { first: null, changed: null };
  }
  const ordered = [...versions].sort((a, b) => a.version - b.version);
  const last = ordered[ordered.length - 1];
  return { first: ordered[0].crawl_time, changed: ordered.length > 1 ? last.crawl_time : null };
}

/* --- "Probably the same property": what the two listings agree on -------------------- */

export interface AgreeIn {
  property_type: string | null;
  place: { id: number } | null;
  area_m2: number | null;
  price_monthly: number | null;
  bedrooms: number | null;
}

export type AgreeKey = "type" | "place" | "area" | "price" | "bedrooms";

/**
 * The fields two listings both state and agree on, in the order the
 * resolver compares them (type, place, area, monthly rent, bedrooms).
 * A field one of them leaves out is not counted as agreeing.
 */
export function agreedFacts(a: AgreeIn, b: AgreeIn): AgreeKey[] {
  const same = <T>(x: T | null, y: T | null) => x !== null && y !== null && x === y;
  const out: AgreeKey[] = [];
  if (same(a.property_type, b.property_type)) out.push("type");
  if (same(a.place?.id ?? null, b.place?.id ?? null)) out.push("place");
  if (same(a.area_m2, b.area_m2)) out.push("area");
  if (same(a.price_monthly === null ? null : Math.round(a.price_monthly), b.price_monthly === null ? null : Math.round(b.price_monthly))) {
    out.push("price");
  }
  if (same(a.bedrooms, b.bedrooms)) out.push("bedrooms");
  return out;
}

/** The resolver's stored reason without its "resolver rule <name>:" prefix, and the rule's name. */
export function ruleReason(text: string): { rule: string | null; reason: string } {
  const found = /^resolver rule ([a-z_]+):\s*/i.exec(text.trim());
  return found ? { rule: found[1], reason: text.trim().slice(found[0].length) } : { rule: null, reason: text.trim() };
}
