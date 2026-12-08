// UI checks of the Ask page (P14): the pure helpers it renders with, and
// a text in both languages for every state and refusal it can show.
//
// Usage: node --experimental-strip-types --test scripts/ask.test.mjs
// (Node 22: the helpers are TypeScript, run with their types stripped.)

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { ASK_STATES, answerParts, isFinished, knownState, refusalKey } from "../src/views/askParts.ts";

const locales = Object.fromEntries(
  ["en", "ar"].map((language) => [
    language,
    JSON.parse(readFileSync(new URL(`../src/i18n/locales/${language}.json`, import.meta.url), "utf8")),
  ]),
);

function text(language, key) {
  return key.split(".").reduce((node, part) => (node ?? {})[part], locales[language]);
}

test("ask: citation markers become links only for given sources", () => {
  assert.deepEqual(answerParts("Rent is $800 [1]. Also [3] and [9].", [1, 3]), [
    { kind: "text", text: "Rent is $800 " },
    { kind: "cite", n: 1 },
    { kind: "text", text: ". Also " },
    { kind: "cite", n: 3 },
    { kind: "text", text: " and [9]." },
  ]);
  assert.deepEqual(answerParts("[2][1]", [1, 2]), [
    { kind: "cite", n: 2 },
    { kind: "cite", n: 1 },
  ]);
  assert.deepEqual(answerParts("No citation.", [1]), [{ kind: "text", text: "No citation." }]);
});

test("ask: the page polls until the job is done or dead", () => {
  assert.deepEqual(
    ASK_STATES.filter((state) => isFinished(state)),
    ["done", "dead"],
  );
  assert.equal(knownState("in_progress"), "in_progress");
  assert.equal(knownState("something new"), "pending");
});

test("ask: every state and refusal has a text in both languages", () => {
  for (const language of ["en", "ar"]) {
    for (const state of ASK_STATES) {
      assert.ok(text(language, `ask.states.${state}`), `${language}: ask.states.${state}`);
      assert.ok(text(language, `ask.progress.${state}`), `${language}: ask.progress.${state}`);
    }
    for (const reason of ["retrieval", "model", "no_valid_citation", "unknown", null]) {
      assert.ok(text(language, refusalKey(reason)), `${language}: ${refusalKey(reason)}`);
    }
    assert.ok(text(language, "nav.ask"));
  }
  assert.equal(refusalKey("unknown"), "ask.refusal.other");
});

test("ask: the Arabic texts are Arabic", () => {
  for (const key of ["ask.heading", "ask.refused", "ask.refusal.model", "nav.ask"]) {
    assert.match(text("ar", key), /[؀-ۿ]/, key);
  }
});
