/*
 * Pure helpers of the Ask page, kept apart from React so that the UI
 * checks can run them with Node (scripts/ask.test.mjs).
 */

/** The states of an answer job, in the order a job goes through them. */
export const ASK_STATES = ["pending", "queued", "in_progress", "retry_wait", "done", "dead"] as const;
export type AskState = (typeof ASK_STATES)[number];

/** A state the page has texts for; an unknown one is shown as waiting. */
export function knownState(state: string): AskState {
  return (ASK_STATES as readonly string[]).includes(state) ? (state as AskState) : "pending";
}

/** Done or dead: the page stops asking for news. */
export function isFinished(state: string): boolean {
  return state === "done" || state === "dead";
}

export type AnswerPart = { kind: "text"; text: string } | { kind: "cite"; n: number };

/**
 * Splits an answer into text and citation markers. "[2]" becomes a
 * citation only if 2 is one of the sources; anything else stays text.
 */
export function answerParts(text: string, sources: number[]): AnswerPart[] {
  const known = new Set(sources);
  const parts: AnswerPart[] = [];
  let rest = 0;
  for (const match of text.matchAll(/\[(\d{1,3})\]/g)) {
    const n = Number(match[1]);
    if (!known.has(n)) {
      continue;
    }
    const at = match.index ?? 0;
    if (at > rest) {
      parts.push({ kind: "text", text: text.slice(rest, at) });
    }
    parts.push({ kind: "cite", n });
    rest = at + match[0].length;
  }
  if (rest < text.length) {
    parts.push({ kind: "text", text: text.slice(rest) });
  }
  return parts;
}

export type RefusalKey =
  | "ask.refusal.retrieval"
  | "ask.refusal.model"
  | "ask.refusal.no_valid_citation"
  | "ask.refusal.graph"
  | "ask.refusal.other";

/** The text key that explains a refusal. */
export function refusalKey(reason: string | null): RefusalKey {
  return reason === "retrieval" ||
    reason === "model" ||
    reason === "no_valid_citation" ||
    reason === "graph"
    ? `ask.refusal.${reason}`
    : "ask.refusal.other";
}
