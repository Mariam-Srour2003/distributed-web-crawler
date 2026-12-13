/*
 * The pure parts of the Results page (P19 step 4): no import, so the
 * UI tests can load this file as it is. Every figure comes from
 * src/data/results.json, written by scripts/results_data.py from the
 * committed runs in eval/ (D-133); nothing here is typed by hand.
 */

export type Verdict = "correct" | "partly_correct" | "wrong";
export type CategoryKey = "single_fact" | "multi_source" | "multi_hop" | "listing" | "unanswerable";
export type RoleKey = "rag" | "small" | "graph1" | "graph2" | "rerankOff" | "rerankOn";

export interface Seconds {
  mean: number | null;
  median: number | null;
}

export interface CategoryFigures {
  questions: number;
  recall5: number | null;
  hit5: number | null;
  score: number | null;
  judged: number;
  correct: number;
  refusedRight: number;
  shouldRefuse: number;
  refusedWrongly: number;
  shouldAnswer: number;
  seconds: Seconds;
}

export interface StoredSource {
  n: number;
  document: number;
  site: string;
  url: string;
}

export interface StoredAnswer {
  verdict: Verdict | null;
  judge: Verdict | null;
  refused: boolean | null;
  refusal: string | null;
  recall5: number | null;
  seconds: number | null;
  answer: string | null;
  sources: StoredSource[];
}

export interface HandCheck {
  checked: number;
  questions: string[];
  byHand: Record<Verdict, number>;
  handScore: number | null;
  judgeScore: number | null;
  agreeing: number;
  compared: number;
  citationsHeld: number;
  citationsChecked: number;
  periodRight: number;
  periodChecked: number;
  differ: { id: string; judge: Verdict; hand: Verdict }[];
  marks: Record<string, Verdict>;
}

export interface Run {
  role: RoleKey;
  folder: string;
  mode: string;
  setting: string;
  date: string;
  commit: string | null;
  answerPrompt: string;
  judgePrompt: string;
  model: string;
  reranker: string | null;
  categories: Record<CategoryKey | "all", CategoryFigures>;
  multiHop: { correct: number; questions: number; citedExpected: number; cited: number };
  jobSeconds: Seconds;
  stepSeconds: Seconds;
  rerankSeconds: { mean: number | null; max: number | null };
  hand: HandCheck | null;
  answers: Record<string, StoredAnswer>;
}

export interface LinkRun {
  folder: string;
  date: string;
  answerPrompt: string;
  verdicts: Record<string, Verdict | null>;
  seconds: Seconds;
}

export interface ResultsData {
  categories: CategoryKey[];
  questions: { id: string; category: CategoryKey; lang: string; question: string }[];
  runs: Run[];
  linkLayer: {
    recall5: { off: number | null; on: number | null };
    answerable: number;
    runs: { off: LinkRun; on: LinkRun };
  };
}

/** The run that plays a role; the data file always holds all six. */
export function runOf(data: ResultsData, role: RoleKey): Run {
  const run = data.runs.find((item) => item.role === role);
  if (run === undefined) {
    throw new Error(`results data has no ${role} run`);
  }
  return run;
}

/* --- the grouped bars ------------------------------------------------------------------ */

export interface GroupedRow {
  key: string;
  values: (number | null)[];
  /** Each value's length on a 0–100 scale; 0 for a missing value. */
  shares: number[];
}

/** One row per category plus "all", each with one value per run, on a fixed 0–100% scale. */
export function scoreRows(runs: Run[], keys: (CategoryKey | "all")[]): GroupedRow[] {
  return keys.map((key) => {
    const values = runs.map((run) => run.categories[key].score);
    return { key, values, shares: values.map((value) => Math.max(0, Math.min(100, value ?? 0)) / 100) };
  });
}

/* --- the questions table --------------------------------------------------------------- */

export type CategoryFilter = CategoryKey | "all";

export function questionsIn<T extends { category: CategoryKey }>(questions: T[], filter: CategoryFilter): T[] {
  return filter === "all" ? questions : questions.filter((question) => question.category === filter);
}

/** How many questions each category holds, in the data's order. */
export function categoryCounts(data: ResultsData): { key: CategoryKey; questions: number }[] {
  return data.categories.map((key) => ({
    key,
    questions: data.questions.filter((question) => question.category === key).length,
  }));
}

/**
 * What a verdict badge says, not only by its colour: a mark and a tone.
 * A refused answerable question is "wrong" by the evaluation's rule,
 * and the badge says it was refused.
 */
export function verdictBadge(answer: StoredAnswer | undefined): {
  tone: "ok" | "warm" | "bad" | "plain";
  mark: string;
  key: Verdict | "none";
  refused: boolean;
} {
  if (answer === undefined || answer.verdict === null) {
    return { tone: "plain", mark: "–", key: "none", refused: false };
  }
  const refused = answer.refused === true;
  if (answer.verdict === "correct") return { tone: "ok", mark: "✓", key: "correct", refused };
  if (answer.verdict === "partly_correct") return { tone: "warm", mark: "½", key: "partly_correct", refused };
  return { tone: "bad", mark: "✗", key: "wrong", refused };
}

/** The page's address: the category shown, and the question and run opened. */
export function readResultsAddress(get: (name: string) => string | null, categories: string[], roles: string[]) {
  const category = get("cat");
  const role = get("run");
  return {
    category: (category !== null && categories.includes(category) ? category : "all") as CategoryFilter,
    open: get("q"),
    role: (role !== null && roles.includes(role) ? role : "rag") as RoleKey,
  };
}

/* --- the bonuses and the noise --------------------------------------------------------- */

/** The questions whose verdict differs between the link layer off and on. */
export function changedVerdicts(off: Record<string, Verdict | null>, on: Record<string, Verdict | null>): string[] {
  return Object.keys(off).filter((id) => off[id] !== on[id]);
}

/** Questions whose verdict differs between two runs (the noise between two runs of one setting). */
export function verdictsMoved(a: Run, b: Run): string[] {
  return Object.keys(a.answers).filter((id) => a.answers[id].verdict !== b.answers[id]?.verdict);
}

/** The runs with no hand check, by folder. */
export function notHandChecked(data: ResultsData): string[] {
  return data.runs.filter((run) => run.hand === null).map((run) => run.folder);
}

/** The cited sources of an answer that hold its numbers [n], in the order of n. */
export function citedSources(answer: StoredAnswer): StoredSource[] {
  return [...answer.sources].sort((a, b) => a.n - b.n);
}
