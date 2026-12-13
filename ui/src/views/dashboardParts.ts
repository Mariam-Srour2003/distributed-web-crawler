/*
 * The pure parts of the Dashboard (P19 step 4): no import, so the UI
 * tests can load this file as it is. Everything here reads what /health,
 * /sites, /crawls and /dlq already return.
 */

export type Tone = "ok" | "warn" | "bad";

export interface HealthIn {
  status: string;
  checks: Record<string, { ok: boolean; error: string | null }>;
  queue_length: number | null;
  active_workers: number;
  autoscaler?: Record<
    string,
    { enabled: boolean; current: number; desired: number; action: string; capped_by_rate_limit: boolean; decision: string }
  >;
}

/** One tile of the health strip: what it is, its colour, and the words for its line. */
export interface HealthTile {
  key: string;
  tone: Tone;
  /** The message key of the line under the tile's name, and its values. */
  line: string;
  values: Record<string, string | number>;
}

const CHECK_ORDER = ["postgres", "rabbitmq", "redis"];

/**
 * One tile per thing the health call reports, in a fixed order: each
 * service check, the jobs waiting, the workers, and each autoscaled pool.
 * Nothing is shown that the call does not report.
 */
export function healthTiles(health: HealthIn): HealthTile[] {
  const tiles: HealthTile[] = [];
  const checks = [
    ...CHECK_ORDER.filter((name) => name in health.checks),
    ...Object.keys(health.checks).filter((name) => !CHECK_ORDER.includes(name)).sort(),
  ];
  for (const name of checks) {
    const check = health.checks[name];
    tiles.push({
      key: `check.${name}`,
      tone: check.ok ? "ok" : "bad",
      line: check.ok ? "answering" : "notAnswering",
      values: { error: check.error ?? "" },
    });
  }
  tiles.push(
    health.queue_length === null
      ? { key: "queue", tone: "warn", line: "queueUnknown", values: {} }
      : {
          key: "queue",
          tone: health.queue_length === 0 ? "ok" : "warn",
          line: health.queue_length === 0 ? "queueEmpty" : "queueWaiting",
          values: { n: health.queue_length },
        },
  );
  tiles.push({
    key: "workers",
    tone: health.active_workers > 0 ? "ok" : "bad",
    line: health.active_workers > 0 ? "workersRunning" : "workersNone",
    values: { n: health.active_workers },
  });
  for (const [pool, state] of Object.entries(health.autoscaler ?? {}).sort(([a], [b]) => a.localeCompare(b))) {
    const steady = state.current === state.desired;
    tiles.push({
      key: `pool.${pool}`,
      tone: !state.enabled ? "warn" : state.capped_by_rate_limit || !steady ? "warn" : "ok",
      line: !state.enabled ? "poolOff" : steady ? "poolSteady" : "poolMoving",
      values: { current: state.current, desired: state.desired },
    });
  }
  return tiles;
}

/* --- crawls ---------------------------------------------------------------------------- */

/** Task states in the order a crawl moves through them, as drawn in the stacked bar. */
export const STATE_ORDER = ["done", "in_progress", "queued", "pending", "retry_wait", "skipped", "dead", "cancelled"];
export const WAITING_STATES = ["pending", "queued", "in_progress", "retry_wait"];

export interface Segment {
  state: string;
  count: number;
  /** Start and width on a 0–1 scale. */
  start: number;
  share: number;
}

/** The stacked bar of a crawl's tasks by state; states it does not have are left out. */
export function stateSegments(byState: Record<string, number>): { total: number; segments: Segment[] } {
  const states = [...STATE_ORDER, ...Object.keys(byState).filter((state) => !STATE_ORDER.includes(state)).sort()];
  const total = states.reduce((sum, state) => sum + (byState[state] ?? 0), 0);
  const segments: Segment[] = [];
  let start = 0;
  for (const state of states) {
    const count = byState[state] ?? 0;
    if (count <= 0 || total === 0) continue;
    segments.push({ state, count, start, share: count / total });
    start += count / total;
  }
  return { total, segments };
}

export interface CrawlIn {
  id: number;
  site: string;
  status: string;
  started_at: string;
  tasks: number;
  by_state: Record<string, number>;
  fetches: number;
  open_dead_letters: number;
}

/** The pages a crawl has finished (every task not waiting), and their share in whole percent. */
export function crawlProgress(crawl: CrawlIn): { finished: number; percent: number } {
  const waiting = WAITING_STATES.reduce((sum, state) => sum + (crawl.by_state[state] ?? 0), 0);
  const finished = Math.max(0, crawl.tasks - waiting);
  return { finished, percent: crawl.tasks === 0 ? 0 : Math.round((finished / crawl.tasks) * 100) };
}

/** The crawls running now, newest first. */
export function runningCrawls<T extends CrawlIn>(crawls: T[]): T[] {
  return crawls.filter((crawl) => crawl.status === "running").sort((a, b) => b.id - a.id);
}

/** The newest crawl of each site among those listed (the API lists the last ten). */
export function lastCrawlBySite<T extends CrawlIn>(crawls: T[]): Map<string, T> {
  const out = new Map<string, T>();
  for (const crawl of [...crawls].sort((a, b) => b.id - a.id)) {
    if (!out.has(crawl.site)) out.set(crawl.site, crawl);
  }
  return out;
}

/** Seconds as minutes from two minutes up, as before. */
export function durationOf(seconds: number): { unit: "minutes" | "seconds"; n: number } {
  return seconds >= 120 ? { unit: "minutes", n: Math.round(seconds / 60) } : { unit: "seconds", n: Math.round(seconds) };
}

/** Open dead letters: the list itself when it can be read (capped at its limit), else the crawls' own counts. */
export function deadLetterCount(
  letters: { status: string }[] | null,
  limit: number,
  crawls: CrawlIn[],
): { n: number; atLimit: boolean; fromCrawls: boolean } {
  if (letters !== null) {
    return { n: letters.length, atLimit: letters.length >= limit, fromCrawls: false };
  }
  return { n: crawls.reduce((sum, crawl) => sum + crawl.open_dead_letters, 0), atLimit: false, fromCrawls: true };
}
