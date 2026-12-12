/*
 * Sending a question from the Home page or the Ask page (P19 step 2).
 *
 * "Both" is two ordinary `/ask` jobs, one in each mode, sent one after
 * the other: no new job type. The address of the result holds the job
 * numbers, so a comparison can be opened again without asking again.
 *
 * The last questions are remembered in this browser (localStorage, one
 * list per user name): the API keeps every job but has no list of a
 * user's questions, and this step adds no endpoint (D-131).
 */
import { useCallback, useEffect, useState } from "react";

import { api } from "../api";
import { useAuth } from "../auth";
import { addressOf, readRemembered, remember } from "./compareParts";
import type { AskChoice, Remembered } from "./compareParts";

/** Sends the question and returns the address that shows its answer or answers. */
export async function sendQuestion(question: string, choice: AskChoice, site: string): Promise<string> {
  const text = question.trim();
  if (choice === "both") {
    const rag = await api.ask(text, site, "rag");
    const graph = await api.ask(text, site, "graph");
    return addressOf({ kind: "both", rag: rag.id, graph: graph.id });
  }
  const job = await api.ask(text, site, choice);
  return addressOf({ kind: "one", id: job.id });
}

/** Every list on the page reads the stored list again when one adds to it. */
const CHANGED = "ask-remembered";

function storageKey(username: string): string {
  return `ask.recent.${username}`;
}

function readStored(key: string): Remembered[] {
  try {
    return readRemembered(window.localStorage.getItem(key));
  } catch {
    return [];
  }
}

/** The questions this user asked in this browser, newest first, and a way to add one. */
export function useRemembered(): [Remembered[], (question: string, choice: AskChoice, address: string) => void] {
  const { session } = useAuth();
  const key = storageKey(session?.username ?? "");
  const [list, setList] = useState<Remembered[]>(() => readStored(key));
  useEffect(() => {
    const reread = () => setList(readStored(key));
    reread();
    window.addEventListener(CHANGED, reread);
    return () => window.removeEventListener(CHANGED, reread);
  }, [key]);
  const add = useCallback(
    (question: string, choice: AskChoice, address: string) => {
      const next = remember(readStored(key), {
        question: question.trim(),
        choice,
        address,
        at: new Date().toISOString(),
      });
      try {
        window.localStorage.setItem(key, JSON.stringify(next));
      } catch {
        // A browser that keeps nothing still asks; the list stays empty.
      }
      setList(next);
      window.dispatchEvent(new Event(CHANGED));
    },
    [key],
  );
  return [list, add];
}
