/*
 * Pure helpers of the Home page and the shared parts: the counter that
 * counts up, the scale and bars of the hand-drawn charts, and the rows of
 * the rent chart. No React and no imports, so the UI tests run them with
 * Node directly (scripts/ask.test.mjs).
 */

/** The value a counter shows `elapsed` ms into a count of `duration` ms (ease-out). */
export function countUpValue(target: number, elapsed: number, duration: number): number {
  if (duration <= 0 || elapsed >= duration) {
    return target;
  }
  const progress = Math.max(0, elapsed) / duration;
  const eased = 1 - (1 - progress) ** 3;
  return Math.round(target * eased);
}

/** The top of a chart's scale: the next round number at or above `value`. */
export function niceMax(value: number): number {
  if (value <= 0) {
    return 1;
  }
  const power = 10 ** Math.floor(Math.log10(value));
  for (const step of [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) {
    if (step * power >= value) {
      return step * power;
    }
  }
  return 10 * power;
}

export interface BarInput {
  key: string;
  label: string;
  value: number;
  /** More about the bar, for its tooltip and the table view. */
  detail?: string;
}

export interface Bar extends BarInput {
  /** Length of the bar as a share of the scale, 0 to 1. */
  share: number;
}

/** The bars of a horizontal bar chart, in the order given, on a round scale. */
export function bars(rows: BarInput[]): { scale: number; bars: Bar[] } {
  const scale = niceMax(Math.max(0, ...rows.map((row) => row.value)));
  return { scale, bars: rows.map((row) => ({ ...row, share: Math.max(0, row.value) / scale })) };
}

/** The grid lines of a scale: 0, a quarter, a half, three quarters, the top. */
export function ticks(scale: number): number[] {
  return [0, 0.25, 0.5, 0.75, 1].map((part) => Math.round(scale * part));
}

export interface RentInput {
  place: { id: number; name_en: string; name_ar: string | null };
  listings: number;
  median_monthly: number;
}

/**
 * The rent chart: the `top` districts with most listings, then the
 * dearest first. Arabic names only when the place has one.
 */
export function rentRows(rows: RentInput[], arabic: boolean, top: number): (RentInput & { name: string })[] {
  return [...rows]
    .sort((a, b) => b.listings - a.listings || a.place.name_en.localeCompare(b.place.name_en))
    .slice(0, top)
    .sort((a, b) => b.median_monthly - a.median_monthly || b.listings - a.listings)
    .map((row) => ({ ...row, name: arabic && row.place.name_ar ? row.place.name_ar : row.place.name_en }));
}

/** A share as a whole percentage: 17 of 21 → 81. */
export function percent(part: number, whole: number): number {
  return whole <= 0 ? 0 : Math.round((100 * part) / whole);
}

/**
 * RAG against GraphRAG, from the committed evaluation runs (30 questions,
 * docs/evidence/evaluation.md). Graph run 1 is the hand-checked one.
 */
export const EVALUATION = {
  rag: { run: "large-b5ec7f7997", date: "2026-12-08", judge: 58, multiHopCited: [9, 25], seconds: 22.4 },
  graph: { run: "graph-large-d937523658", date: "2026-12-09", judge: 65, multiHopCited: [17, 21], seconds: 40.3 },
} as const;
