/*
 * Pure helpers of the Ask page's second version (P19 step 2): the page
 * address, the comparison of a RAG and a GraphRAG answer, the data of
 * the citation panel, the steps of a waiting job and the questions
 * remembered in this browser. No imports, so that the UI checks can run
 * them with Node (scripts/ask.test.mjs).
 */

export type AskMode = "rag" | "graph";
export type AskChoice = AskMode | "both";

/* --- the page address ------------------------------------------------------- */

export type AskAddress =
  | { kind: "none" }
  | { kind: "one"; id: number }
  | { kind: "both"; rag: number; graph: number };

function jobNumber(value: string | null): number | null {
  if (value === null || !/^\d{1,12}$/.test(value)) {
    return null;
  }
  const n = Number(value);
  return n > 0 ? n : null;
}

/**
 * What the address asks for: `?id=12` one answer, `?rag=12&graph=13` a
 * comparison. A comparison with one job number missing shows the one
 * that is there.
 */
export function readAddress(params: { get(name: string): string | null }): AskAddress {
  const rag = jobNumber(params.get("rag"));
  const graph = jobNumber(params.get("graph"));
  if (rag !== null && graph !== null) {
    return { kind: "both", rag, graph };
  }
  const one = jobNumber(params.get("id")) ?? rag ?? graph;
  return one === null ? { kind: "none" } : { kind: "one", id: one };
}

/** The address of one answer or of a comparison. */
export function addressOf(address: AskAddress): string {
  switch (address.kind) {
    case "one":
      return `/ask?id=${address.id}`;
    case "both":
      return `/ask?rag=${address.rag}&graph=${address.graph}`;
    default:
      return "/ask";
  }
}

/* --- the comparison strip ---------------------------------------------------- */

interface SourceLike {
  n: number;
  document_id: number;
  title: string;
}

interface ResultLike {
  status: string;
  citations: number[];
  sources: SourceLike[];
}

interface JobLike {
  state: string;
  seconds: number | null;
  result: ResultLike | null;
}

export interface Cited {
  document_id: number;
  title: string;
}

export interface Side {
  /** answered, refused, waiting (not done yet) or failed (dead job). */
  outcome: "answered" | "refused" | "waiting" | "failed";
  seconds: number | null;
  sources: number;
  cited: number;
}

export interface Comparison {
  rag: Side;
  graph: Side;
  /** Listings cited by both answers, by RAG only, by GraphRAG only. */
  both: Cited[];
  onlyRag: Cited[];
  onlyGraph: Cited[];
  /** True once both jobs are finished: the strip is final. */
  final: boolean;
}

/** The listings an answer cites, once each, in the order first cited. */
export function citedListings(result: ResultLike | null): Cited[] {
  if (result === null || result.status !== "answered") {
    return [];
  }
  const byNumber = new Map(result.sources.map((source) => [source.n, source]));
  const seen = new Set<number>();
  const out: Cited[] = [];
  for (const n of result.citations) {
    const source = byNumber.get(n);
    if (source !== undefined && !seen.has(source.document_id)) {
      seen.add(source.document_id);
      out.push({ document_id: source.document_id, title: source.title });
    }
  }
  return out;
}

function side(job: JobLike | null): Side {
  if (job === null || (job.state !== "done" && job.state !== "dead")) {
    return { outcome: "waiting", seconds: null, sources: 0, cited: 0 };
  }
  if (job.state === "dead" || job.result === null) {
    return { outcome: "failed", seconds: job.seconds, sources: 0, cited: 0 };
  }
  return {
    outcome: job.result.status === "answered" ? "answered" : "refused",
    seconds: job.seconds,
    sources: job.result.sources.length,
    cited: citedListings(job.result).length,
  };
}

/**
 * The comparison of the two stored results, computed here and not by a
 * model: what each did, how long it took, how many sources it had, and
 * which listings both cite, or only one.
 */
export function compare(rag: JobLike | null, graph: JobLike | null): Comparison {
  const fromRag = citedListings(rag?.result ?? null);
  const fromGraph = citedListings(graph?.result ?? null);
  const inGraph = new Set(fromGraph.map((item) => item.document_id));
  const inRag = new Set(fromRag.map((item) => item.document_id));
  const left = side(rag);
  const right = side(graph);
  return {
    rag: left,
    graph: right,
    both: fromRag.filter((item) => inGraph.has(item.document_id)),
    onlyRag: fromRag.filter((item) => !inGraph.has(item.document_id)),
    onlyGraph: fromGraph.filter((item) => !inRag.has(item.document_id)),
    final: left.outcome !== "waiting" && right.outcome !== "waiting",
  };
}

/* --- the citation panel ------------------------------------------------------- */

/** The listing's facts as the job gave them to the model (`fields`). */
export interface Facts {
  type?: string;
  place?: string;
  price?: string;
  area?: string;
  bedrooms?: string;
}

/**
 * Reads the facts line of a source: "type apartment; place Ehden,
 * Zgharta; price 4,500 USD per month; area 160 m²; 2 bedrooms". Each
 * part is kept as written; a part the page does not know is dropped.
 */
export function readFacts(fields: string | undefined): Facts {
  const facts: Facts = {};
  for (const raw of (fields ?? "").split(";")) {
    const part = raw.trim();
    const bedrooms = /^(\d+)\s+bedrooms?$/i.exec(part);
    if (bedrooms) {
      facts.bedrooms = bedrooms[1];
      continue;
    }
    const match = /^(type|place|price|area)\s+(.+)$/i.exec(part);
    if (match) {
      facts[match[1].toLowerCase() as "type" | "place" | "price" | "area"] = match[2].trim();
    }
  }
  return facts;
}

/** The sentences of an answer that cite source n. */
export function citingSentences(answer: string, n: number): string[] {
  const marker = new RegExp(`\\[${n}\\]`);
  return answer
    .split(/(?<=[.!?؟。])\s+|\n+/)
    .filter((sentence) => marker.test(sentence));
}

/** Words too common to mark (English and Arabic). */
const COMMON = new Set([
  "the", "and", "for", "with", "this", "that", "from", "are", "near", "rent",
  "there", "which", "also", "its", "per", "one", "has", "have", "listed", "available",
  "apartment", "apartments", "priced", "price", "month", "monthly", "year", "yearly",
  "في", "من", "على", "إلى", "مع", "هي", "هو", "التي", "الذي", "بسعر", "للإيجار", "شقة",
]);

function normal(token: string): string {
  return token.toLowerCase().replace(/[,٬]/g, "");
}

/** The words and figures of the citing sentences that the page marks. */
export function markTerms(answer: string, n: number): Set<string> {
  const terms = new Set<string>();
  for (const sentence of citingSentences(answer, n)) {
    const clean = sentence.replace(/\[\d{1,3}\]/g, " ");
    for (const match of clean.matchAll(/[\p{L}\p{N}]+(?:[.,٬][\p{N}]+)*/gu)) {
      const token = normal(match[0]);
      const isFigure = /^\p{N}/u.test(token);
      if ((isFigure && token.length >= 2) || (!isFigure && token.length >= 4 && !COMMON.has(token))) {
        terms.add(token);
      }
    }
  }
  return terms;
}

/** What a graph source's edge rests on, as the answer stores it. */
export interface EdgeEvidence {
  target: string;
  evidence: string;
  distance?: string;
}

const WORD = /[\p{L}\p{N}]+(?:[.,٬][\p{N}]+)*/gu;

/**
 * The words of an edge's evidence that name what the edge points to or
 * how far it is: "NDU UNIVERSITY" in "… schools , NDU UNIVERSITY , …"
 * for an edge to "Notre Dame University - Louaize (NDU)". Short names
 * (NDU, LAU, AUB) count here, since they come from the target's name.
 */
export function evidenceTerms(facts: EdgeEvidence[]): Set<string> {
  const terms = new Set<string>();
  for (const fact of facts) {
    const named = new Set<string>();
    for (const match of `${fact.target} ${fact.distance ?? ""}`.matchAll(WORD)) {
      named.add(normal(match[0]));
    }
    for (const match of fact.evidence.matchAll(WORD)) {
      const token = normal(match[0]);
      const isFigure = /^\p{N}/u.test(token);
      if (named.has(token) && (isFigure || (token.length >= 3 && !COMMON.has(token)))) {
        terms.add(token);
      }
    }
  }
  return terms;
}

export interface Segment {
  text: string;
  marked: boolean;
}

/**
 * The passage cut into pieces, the words and figures of the answer's
 * citing sentence marked where the passage has them. Neighbouring
 * marked words are joined into one mark.
 */
export function markedPassage(
  passage: string,
  answer: string,
  n: number,
  facts: EdgeEvidence[] = [],
): Segment[] {
  const terms = markTerms(answer, n);
  for (const term of evidenceTerms(facts)) {
    terms.add(term);
  }
  const out: Segment[] = [];
  const push = (text: string, marked: boolean) => {
    if (text === "") {
      return;
    }
    const last = out[out.length - 1];
    if (last !== undefined && last.marked === marked) {
      last.text += text;
    } else {
      out.push({ text, marked });
    }
  };
  let rest = 0;
  for (const match of passage.matchAll(/[\p{L}\p{N}]+(?:[.,٬][\p{N}]+)*/gu)) {
    if (!terms.has(normal(match[0]))) {
      continue;
    }
    const at = match.index ?? 0;
    const between = passage.slice(rest, at);
    // A space or a sign between two marked words stays inside the mark.
    const last = out[out.length - 1];
    if (last?.marked && rest > 0 && /^[\s\-–,/]{0,3}$/.test(between)) {
      push(between, true);
    } else {
      push(between, false);
    }
    push(match[0], true);
    rest = at + match[0].length;
  }
  push(passage.slice(rest), false);
  return out;
}

/* --- the wait ------------------------------------------------------------------ */

export type StepKey = "pending" | "queued" | "in_progress" | "retry_wait" | "done";
export type StepState = "passed" | "current" | "coming";

export interface WaitStep {
  key: StepKey;
  state: StepState;
}

const ORDER: StepKey[] = ["pending", "queued", "in_progress", "done"];

/**
 * The steps a job goes through, from the states the API reports:
 * waiting for the scheduler, in the queue, running, done. "Retrying"
 * is shown only while the job is in it or after a failed attempt.
 */
export function waitSteps(state: string, attempts: number): WaitStep[] {
  const retried = state === "retry_wait" || attempts > 1;
  const keys: StepKey[] = retried
    ? ["pending", "queued", "in_progress", "retry_wait", "done"]
    : [...ORDER];
  const known = (keys as string[]).includes(state) ? (state as StepKey) : "pending";
  // A job that is running again after a retry has passed the retry step.
  const at = state === "in_progress" && retried ? keys.indexOf("in_progress") : keys.indexOf(known);
  return keys.map((key, index) => {
    if (state === "in_progress" && retried && key === "retry_wait") {
      return { key, state: "passed" };
    }
    return { key, state: index < at ? "passed" : index === at ? (key === "done" ? "passed" : "current") : "coming" };
  });
}

/** Whole seconds from the question's creation to now (never negative). */
export function secondsSince(createdAt: string, now: number): number {
  const start = Date.parse(createdAt);
  return Number.isNaN(start) ? 0 : Math.max(0, Math.floor((now - start) / 1000));
}

export type WaitReason = "scheduler" | "behindOther" | "queue" | "running" | "retry" | null;

/**
 * Why a job is waiting. On this machine one answer worker answers one
 * question at a time, so in a comparison the second waits for the
 * first: that is said, not left as a frozen page.
 */
export function waitReason(state: string, otherState: string | null): WaitReason {
  if (state === "retry_wait") {
    return "retry";
  }
  if (state === "in_progress") {
    return "running";
  }
  if (state === "pending" || state === "queued") {
    if (otherState === "in_progress" || otherState === "retry_wait") {
      return "behindOther";
    }
    return state === "pending" ? "scheduler" : "queue";
  }
  return null;
}

/* --- when a job fails ----------------------------------------------------------- */

export type FailureKind = "modelDown" | "timeLimit" | "other";

/** What a job's last error means, in words a person understands. */
export function failureKind(lastError: string | null): FailureKind {
  const error = lastError ?? "";
  if (/ConnectError|Connection refused|ConnectTimeout|OllamaError|out-of-memory|11434/i.test(error)) {
    return "modelDown";
  }
  if (/time limit/i.test(error)) {
    return "timeLimit";
  }
  return "other";
}

/* --- what to try after a refusal ------------------------------------------------ */

export type TryKey = "otherMode" | "allSites" | "rephrase";

/**
 * What the refusal card offers: the other mode (not inside a
 * comparison, which already shows it), all sites, other words.
 */
export function whatToTry(mode: string, siteFiltered: boolean, inComparison: boolean = false): TryKey[] {
  const out: TryKey[] = [];
  if ((mode === "rag" || mode === "graph") && !inComparison) {
    out.push("otherMode");
  }
  if (siteFiltered) {
    out.push("allSites");
  }
  out.push("rephrase");
  return out;
}

/** The rephrasing line: "Or …" only after another suggestion. */
export function rephraseKey(tries: TryKey[]): "rephrase" | "rephraseAlone" {
  return tries.length > 1 ? "rephrase" : "rephraseAlone";
}

/* --- the questions remembered in this browser ----------------------------------- */

export interface Remembered {
  question: string;
  choice: AskChoice;
  /** The address that opens the stored answer or comparison. */
  address: string;
  at: string;
}

export const REMEMBERED_MAX = 6;

/**
 * The list with one more question at its head; the same address is
 * kept once, and only the newest REMEMBERED_MAX stay.
 */
export function remember(list: Remembered[], item: Remembered, max: number = REMEMBERED_MAX): Remembered[] {
  return [item, ...list.filter((old) => old.address !== item.address)].slice(0, max);
}

/** A stored list read back; anything malformed is dropped. */
export function readRemembered(raw: string | null): Remembered[] {
  if (raw === null) {
    return [];
  }
  try {
    const data: unknown = JSON.parse(raw);
    if (!Array.isArray(data)) {
      return [];
    }
    return data
      .filter(
        (item): item is Remembered =>
          typeof item === "object" &&
          item !== null &&
          typeof item.question === "string" &&
          typeof item.address === "string" &&
          item.address.startsWith("/ask?") &&
          (item.choice === "rag" || item.choice === "graph" || item.choice === "both") &&
          typeof item.at === "string",
      )
      .slice(0, REMEMBERED_MAX);
  } catch {
    return [];
  }
}

/* --- the price as the site gives it ------------------------------------------- */

export interface GivenPrice {
  amount: number;
  currency: string;
  /** month, year, week, day… as the site gives it; "" when it gives none. */
  period: string;
}

/** The listing's price and period as the site wrote them, from its stored fields. */
export function priceAsGiven(fields: Record<string, unknown> | null | undefined): GivenPrice | null {
  const amount = fields?.price_amount;
  if (typeof amount !== "number" || !Number.isFinite(amount)) {
    return null;
  }
  const currency = typeof fields?.price_currency === "string" ? fields.price_currency : "";
  const given = typeof fields?.price_period === "string" ? fields.price_period : "";
  // "unknown" is what the parser stores when the site gives no period.
  const period = given === "unknown" ? "" : given;
  return { amount, currency, period };
}
