// UI checks of the Ask page (P14): the pure helpers it renders with, and
// a text in both languages for every state and refusal it can show.
//
// Usage: node --experimental-strip-types --test scripts/ask.test.mjs
// (Node 22: the helpers are TypeScript, run with their types stripped.)

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { ASK_STATES, answerParts, isFinished, knownState, refusalKey } from "../src/views/askParts.ts";
import { GRAPH_NODE_TYPES, drawnElements, edgeGroups, lines, nodeLabel, sourcesFromKey } from "../src/views/graphParts.ts";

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

test("graph: edges are grouped by step and type, small groups first", () => {
  const edges = [
    { id: 1, type: "LOCATED_IN", source: 10, target: 1, depth: 1 },
    { id: 2, type: "LOCATED_IN", source: 11, target: 1, depth: 1 },
    { id: 3, type: "LANDMARK_IN", source: 20, target: 1, depth: 1 },
    { id: 4, type: "NEAR", source: 10, target: 20, depth: 2 },
  ];
  const groups = edgeGroups(edges, 1);
  assert.deepEqual(
    groups.map((group) => [group.depth, group.type, group.edges.length]),
    [
      [1, "LANDMARK_IN", 1],
      [1, "LOCATED_IN", 2],
      [2, "NEAR", 1],
    ],
  );
  assert.deepEqual(edgeGroups([], 1), []);
});

test("graph: a node is named in the language of the page when it can be", () => {
  assert.equal(nodeLabel({ name: "Kaslik", name_ar: "الكسليك" }, "ar"), "الكسليك");
  assert.equal(nodeLabel({ name: "Kaslik", name_ar: "الكسليك" }, "en"), "Kaslik");
  assert.equal(nodeLabel({ name: "DIYA", name_ar: null }, "ar"), "DIYA");
});

test("graph: every node type, origin and path text exists in both languages", () => {
  for (const language of ["en", "ar"]) {
    for (const type of [...GRAPH_NODE_TYPES, "other"]) {
      assert.ok(text(language, `graph.types.${type}`), `${language}: graph.types.${type}`);
    }
    for (const origin of ["fields", "seed", "model", "rule", "other"]) {
      assert.ok(text(language, `graph.origins.${origin}`), `${language}: graph.origins.${origin}`);
    }
    for (const from of ["graph", "text", "none", undefined, "new"]) {
      assert.ok(text(language, sourcesFromKey(from)), `${language}: ${sourcesFromKey(from)}`);
    }
    assert.ok(text(language, refusalKey("graph")));
    assert.ok(text(language, "nav.graph"));
  }
  assert.equal(refusalKey("graph"), "ask.refusal.graph");
});

test("graph: the subgraph becomes drawn elements, start first, capped", () => {
  const nodes = [
    { id: 1, type: "Place", key: "p1", name: "Kaslik", name_ar: "الكسليك", depth: 0 },
    { id: 2, type: "Listing", key: "101", name: "Apartment for rent in Kaslik with a sea view", name_ar: null, depth: 1 },
    { id: 3, type: "Landmark", key: "usek", name: "USEK", name_ar: null, depth: 1 },
    { id: 4, type: "Listing", key: "102", name: "Chalet", name_ar: null, depth: 1 },
    { id: 5, type: "Amenity", key: "pool", name: "Pool", name_ar: "مسبح", depth: 2 },
  ];
  const edges = [
    { id: 10, type: "IN_PLACE", source: 2, target: 1 },
    { id: 11, type: "IN_PLACE", source: 3, target: 1 },
    { id: 12, type: "IN_PLACE", source: 4, target: 1 },
    { id: 13, type: "HAS_AMENITY", source: 4, target: 5 },
  ];

  const all = drawnElements(nodes, edges, 1, "en");
  assert.equal(all.nodes.length, 5);
  assert.equal(all.edges.length, 4);
  assert.equal(all.capped, false);
  assert.deepEqual(all.nodes[0].data, { id: "n1", node: 1, label: "\u2068Kaslik\u2069\n\u2068الكسليك\u2069", type: "Place", depth: 0, start: true });
  assert.equal(all.nodes[1].data.type, "Landmark", "named things before listings at the same step");
  assert.deepEqual(all.edges[3].data, { id: "e13", edge: 13, source: "n4", target: "n5", type: "HAS_AMENITY" });
  assert.equal(
    all.nodes.find((node) => node.data.node === 2).data.label,
    "\u2068Apartment for rent in\u2069\n\u2068Kaslik with a sea view\u2069",
    "long names are broken into lines, each isolated",
  );
  assert.deepEqual(lines("Notre Dame University - Louaize (NDU)"), ["Notre Dame University -", "Louaize (NDU)"]);
  assert.deepEqual(lines("one two three four five six seven eight nine ten eleven"), [
    "one two three four five",
    "six seven eight nine te…",
  ]);

  const arabic = drawnElements(nodes, edges, 1, "ar");
  assert.equal(arabic.nodes[0].data.label, "\u2068الكسليك\u2069\n\u2068Kaslik\u2069");

  const capped = drawnElements(nodes, edges, 1, "en", 3);
  assert.equal(capped.capped, true);
  assert.equal(capped.reached, 5);
  assert.deepEqual(capped.nodes.map((node) => node.data.node), [1, 3, 2]);
  assert.deepEqual(capped.edges.map((edge) => edge.data.edge), [10, 11], "no edge to a node left out");
  assert.equal(drawnElements(nodes, edges, 1, "en", 0).nodes.length, 1, "the start is always drawn");
});
