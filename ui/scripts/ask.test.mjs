// UI checks of the Ask page (P14): the pure helpers it renders with, and
// a text in both languages for every state and refusal it can show.
//
// Usage: node --experimental-strip-types --test scripts/ask.test.mjs
// (Node 22: the helpers are TypeScript, run with their types stripped.)

import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import { test } from "node:test";

import { ASK_STATES, answerParts, isFinished, knownState, refusalKey } from "../src/views/askParts.ts";
import { bars, countUpValue, niceMax, percent, rentRows, ticks } from "../src/ui/homeParts.ts";
import { ICON_NAMES } from "../src/ui/iconNames.ts";
import { GRAPH_NODE_TYPES, drawnElements, edgeGroups, lines, nodeLabel, pathDrawing, pathTarget, sourcesFromKey } from "../src/views/graphParts.ts";
import { addressOf, citedListings, citingSentences, compare, evidenceTerms, failureKind, markedPassage, rephraseKey, priceAsGiven, readAddress, readFacts, readRemembered, remember, secondsSince, waitReason, waitSteps, whatToTry } from "../src/views/compareParts.ts";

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
    for (const state of ASK_STATES.filter((item) => item !== "dead")) {
      assert.ok(text(language, `ask.wait.steps.${state}`), `${language}: ask.wait.steps.${state}`);
    }
    for (const reason of ["scheduler", "behindOther", "queue", "running", "retry"]) {
      assert.ok(text(language, `ask.wait.reason.${reason}`), `${language}: ask.wait.reason.${reason}`);
    }
    for (const kind of ["modelDown", "timeLimit", "other"]) {
      assert.ok(text(language, `ask.failed.${kind}`), `${language}: ask.failed.${kind}`);
    }
    for (const outcome of ["answered", "refused", "waiting", "failed"]) {
      assert.ok(text(language, `ask.compare.${outcome}`), `${language}: ask.compare.${outcome}`);
    }
    for (const reason of ["retrieval", "model", "no_valid_citation", "unknown", null]) {
      assert.ok(text(language, refusalKey(reason)), `${language}: ${refusalKey(reason)}`);
    }
    assert.ok(text(language, "nav.ask"));
  }
  assert.equal(refusalKey("unknown"), "ask.refusal.other");
});

test("ask: the Arabic texts are Arabic", () => {
  for (const key of ["ask.heading", "ask.refusalCard.title", "ask.refusal.model", "ask.both.label", "nav.ask"]) {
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

test("home: a counter counts up with an ease-out and ends on its target", () => {
  assert.equal(countUpValue(3389, 0, 700), 0);
  assert.equal(countUpValue(3389, 700, 700), 3389);
  assert.equal(countUpValue(3389, 5000, 700), 3389);
  assert.equal(countUpValue(3389, 100, 0), 3389, "no duration: no motion");
  const half = countUpValue(1000, 350, 700);
  assert.ok(half > 500 && half < 1000, `ease-out is past halfway at half time: ${half}`);
  let last = -1;
  for (let ms = 0; ms <= 700; ms += 35) {
    const value = countUpValue(1210, ms, 700);
    assert.ok(value >= last, "never counts down");
    last = value;
  }
});

test("home: a chart's scale ends on a round number at or above the largest bar", () => {
  assert.equal(niceMax(1463), 1500);
  assert.equal(niceMax(1210), 1500);
  assert.equal(niceMax(2000), 2000);
  assert.equal(niceMax(2001), 2500);
  assert.equal(niceMax(41), 50);
  assert.equal(niceMax(0), 1);
  assert.deepEqual(ticks(1500), [0, 375, 750, 1125, 1500]);

  const chart = bars([
    { key: "a", label: "Confidence", value: 1463 },
    { key: "b", label: "iSOLD", value: 783 },
  ]);
  assert.equal(chart.scale, 1500);
  assert.deepEqual(
    chart.bars.map((bar) => bar.key),
    ["a", "b"],
    "the order given is kept",
  );
  assert.ok(chart.bars.every((bar) => bar.share > 0 && bar.share <= 1));
  assert.equal(bars([]).scale, 1);
});

test("home: the rent chart keeps the districts with most listings, dearest first", () => {
  const row = (id, en, ar, listings, median) => ({
    place: { id, name_en: en, name_ar: ar },
    listings,
    median_monthly: median,
  });
  const rows = [
    row(1, "Beirut", "بيروت", 577, 2000),
    row(2, "Metn", "المتن", 369, 1000),
    row(3, "Keserwan", "كسروان", 242, 850),
    row(4, "Baabda", null, 62, 1600),
    row(5, "Koura", "الكورة", 6, 425),
  ];
  const top = rentRows(rows, false, 4);
  assert.deepEqual(
    top.map((item) => item.name),
    ["Beirut", "Baabda", "Metn", "Keserwan"],
    "Koura has the fewest listings and is left out",
  );
  assert.deepEqual(
    rentRows(rows, true, 2).map((item) => item.name),
    ["بيروت", "المتن"],
  );
  assert.equal(rentRows(rows, true, 4)[1].name, "Baabda", "no Arabic name: the English one");
});

const RELEASE_NOTES = new URL("../../docs/report/release-v2.0.0.md", import.meta.url);
// Home's three figures, written from eval/ by scripts/results_data.py (D-133).
const HOME = JSON.parse(readFileSync(new URL("../src/data/results-home.json", import.meta.url), "utf8"));

// The UI image is built from ui/ alone: there the release notes are not
// present and only this comparison is skipped. CI and a checkout run it.
test("home: the evaluation figures are the committed runs' and add up", () => {
  assert.equal(percent(17, 21), 81);
  assert.equal(percent(9, 25), 36);
  assert.equal(percent(1, 0), 0);
  assert.equal(HOME.rag.folder, "large-b5ec7f7997");
  assert.equal(HOME.graph.folder, "graph-large-d937523658");
  for (const side of [HOME.rag, HOME.graph]) {
    assert.ok(side.multiHop.citedExpected <= side.multiHop.cited && side.score <= 100 && side.seconds > 0);
  }
});

test("home: the evaluation figures match the release notes", { skip: !existsSync(RELEASE_NOTES) }, () => {
  const report = readFileSync(RELEASE_NOTES, "utf8");
  const { rag, graph } = HOME;
  for (const figure of [
    `| Judge's score, all | ${rag.score}% | ${graph.score}%`,
    `| Seconds per answer, mean | ${rag.seconds} | ${graph.seconds}`,
    `${rag.multiHop.citedExpected} of ${rag.multiHop.cited} for RAG, against ${graph.multiHop.citedExpected} of ${graph.multiHop.cited}`,
  ]) {
    assert.ok(report.replace(/\s+/g, " ").includes(figure), `the release notes say: ${figure}`);
  }
});

test("home: every text of the Home page and the frame exists in both languages", () => {
  for (const language of ["en", "ar"]) {
    for (const key of [
      "home.title",
      "home.examples.single",
      "home.examples.landmark",
      "home.examples.otherLanguage",
      "home.examples.refused",
      "home.eval.runs",
      "nav.home",
      "app.skip",
      "pages.ask",
      "pages.document",
    ]) {
      assert.equal(typeof text(language, key), "string", `${language}: ${key}`);
    }
  }
  // The chip in the other language is written in the other script.
  assert.match(text("en", "home.examples.otherLanguage"), /[\u0600-\u06FF]/);
  assert.doesNotMatch(text("ar", "home.examples.otherLanguage"), /[\u0600-\u06FF]/);
});

test("icons: each name is drawn once, by hand, with no package", () => {
  assert.equal(new Set(ICON_NAMES).size, ICON_NAMES.length);
  const source = readFileSync(new URL("../src/ui/icons.tsx", import.meta.url), "utf8");
  for (const name of ICON_NAMES) {
    assert.match(source, new RegExp(`\\n  ${name}: `), `${name} has a drawing`);
  }
  const packageFile = JSON.parse(readFileSync(new URL("../package.json", import.meta.url), "utf8"));
  assert.deepEqual(Object.keys(packageFile.dependencies).sort(), ["cytoscape", "react", "react-dom", "react-router-dom"]);
});

// --- P19 step 2: the Ask page with both modes ------------------------------

const params = (query) => new URLSearchParams(query);

test("compare: the address holds one answer or both job numbers", () => {
  assert.deepEqual(readAddress(params("id=12")), { kind: "one", id: 12 });
  assert.deepEqual(readAddress(params("rag=12&graph=13")), { kind: "both", rag: 12, graph: 13 });
  assert.deepEqual(readAddress(params("rag=12")), { kind: "one", id: 12 });
  assert.deepEqual(readAddress(params("id=-4")), { kind: "none" });
  assert.deepEqual(readAddress(params("id=abc&graph=0")), { kind: "none" });
  assert.equal(addressOf({ kind: "both", rag: 12, graph: 13 }), "/ask?rag=12&graph=13");
  assert.equal(addressOf({ kind: "one", id: 7 }), "/ask?id=7");
  assert.equal(addressOf({ kind: "none" }), "/ask");
});

const source = (n, document_id, title = `listing ${document_id}`) => ({ n, document_id, title });
const job = (state, status, citations, sources, seconds = 10) => ({
  state,
  seconds,
  result: status === null ? null : { status, citations, sources },
});

test("compare: cited listings are counted once, in the order first cited", () => {
  const result = { status: "answered", citations: [2, 1, 3], sources: [source(1, 10), source(2, 20), source(3, 10)] };
  assert.deepEqual(citedListings(result).map((item) => item.document_id), [20, 10]);
  assert.deepEqual(citedListings({ ...result, status: "refused" }), []);
});

test("compare: listings cited by both, by RAG only and by GraphRAG only", () => {
  const rag = job("done", "answered", [1, 2], [source(1, 10), source(2, 20), source(3, 30)], 22.4);
  const graph = job("done", "answered", [1, 2], [source(1, 20), source(2, 40)], 40.3);
  const strip = compare(rag, graph);
  assert.deepEqual(strip.both.map((item) => item.document_id), [20]);
  assert.deepEqual(strip.onlyRag.map((item) => item.document_id), [10]);
  assert.deepEqual(strip.onlyGraph.map((item) => item.document_id), [40]);
  assert.deepEqual(strip.rag, { outcome: "answered", seconds: 22.4, sources: 3, cited: 2 });
  assert.equal(strip.final, true);
});

test("compare: a refusal, a waiting job and a dead job", () => {
  const strip = compare(job("done", "refused", [], [source(1, 10)]), job("queued", null, [], []));
  assert.equal(strip.rag.outcome, "refused");
  assert.equal(strip.rag.cited, 0);
  assert.equal(strip.graph.outcome, "waiting");
  assert.equal(strip.final, false);
  assert.deepEqual(strip.onlyRag, []);
  assert.equal(compare(job("dead", null, [], [], null), null).rag.outcome, "failed");
});

test("panel: the facts line is read part by part", () => {
  assert.deepEqual(
    readFacts("type apartment; place Ehden, Zgharta; price 4,500 USD per month; area 160 m²; 2 bedrooms"),
    { type: "apartment", place: "Ehden, Zgharta", price: "4,500 USD per month", area: "160 m²", bedrooms: "2" },
  );
  assert.deepEqual(readFacts(undefined), {});
  assert.deepEqual(readFacts("price 48,000 USD per year; furnished"), { price: "48,000 USD per year" });
});

test("panel: the words and figures of the citing sentence are marked in the passage", () => {
  const answer = "A 200 m² flat costs 1,900 USD in Achrafieh [2]. Another costs 900 USD [1].";
  assert.deepEqual(citingSentences(answer, 2), ["A 200 m² flat costs 1,900 USD in Achrafieh [2]."]);
  const marked = markedPassage("Achrafieh: 200 sqm, rent 1900 USD monthly. Also 900 elsewhere.", answer, 2);
  assert.deepEqual(
    marked.filter((part) => part.marked).map((part) => part.text),
    ["Achrafieh", "200", "1900"],
  );
  assert.equal(marked.map((part) => part.text).join(""), "Achrafieh: 200 sqm, rent 1900 USD monthly. Also 900 elsewhere.");
  assert.deepEqual(markedPassage("nothing here", "No marker.", 1), [{ text: "nothing here", marked: false }]);
});

test("panel: Arabic sentences are marked too", () => {
  const answer = "شقة في الأشرفية بسعر 1900 دولار [1]، وأخرى [2].";
  const marked = markedPassage("للإيجار في الأشرفية بسعر 1,900 دولار", answer, 1);
  assert.deepEqual(marked.filter((part) => part.marked).map((part) => part.text), ["الأشرفية", "1,900 دولار"]);
});

test("wait: the steps come from the API's states only", () => {
  assert.deepEqual(waitSteps("queued", 0).map((step) => `${step.key}:${step.state}`), [
    "pending:passed",
    "queued:current",
    "in_progress:coming",
    "done:coming",
  ]);
  assert.deepEqual(waitSteps("retry_wait", 1).map((step) => step.key), [
    "pending",
    "queued",
    "in_progress",
    "retry_wait",
    "done",
  ]);
  assert.equal(waitSteps("retry_wait", 1)[3].state, "current");
  const again = waitSteps("in_progress", 2);
  assert.equal(again.find((step) => step.key === "retry_wait").state, "passed");
  assert.equal(again.find((step) => step.key === "in_progress").state, "current");
  assert.ok(waitSteps("done", 1).every((step) => step.state === "passed"));
  assert.equal(secondsSince("2026-12-12T10:00:00Z", Date.parse("2026-12-12T10:00:42.9Z")), 42);
  assert.equal(secondsSince("not a date", 0), 0);
});

test("wait: the second answer of a comparison says it waits for the first", () => {
  assert.equal(waitReason("queued", "in_progress"), "behindOther");
  assert.equal(waitReason("pending", "retry_wait"), "behindOther");
  assert.equal(waitReason("queued", null), "queue");
  assert.equal(waitReason("pending", "done"), "scheduler");
  assert.equal(waitReason("in_progress", "queued"), "running");
  assert.equal(waitReason("retry_wait", null), "retry");
  assert.equal(waitReason("done", null), null);
});

test("failure: errors become words a person understands", () => {
  assert.equal(failureKind("ConnectError: [Errno 111] Connection refused (after 5 attempts)"), "modelDown");
  assert.equal(failureKind("OllamaError: /api/chat returned 500: out-of-memory"), "modelDown");
  assert.equal(failureKind("time limit reached"), "timeLimit");
  assert.equal(failureKind(null), "other");
  assert.deepEqual(whatToTry("rag", true), ["otherMode", "allSites", "rephrase"]);
  assert.deepEqual(whatToTry("graph", false), ["otherMode", "rephrase"]);
});

test("refusal: inside a comparison the rephrasing line does not start with Or", () => {
  // Both, no site filter: the other mode is already on screen, so rephrasing is all that is left.
  const alone = whatToTry("rag", false, true);
  assert.deepEqual(alone, ["rephrase"]);
  assert.equal(rephraseKey(alone), "rephraseAlone");
  assert.deepEqual(whatToTry("rag", true, true), ["allSites", "rephrase"]);
  assert.equal(rephraseKey(whatToTry("rag", true, true)), "rephrase");
  for (const language of ["en", "ar"]) {
    const texts = locales[language].ask.refusalCard;
    assert.ok(!texts.rephraseAlone.startsWith(language === "en" ? "Or" : "أو"));
  }
});

test("panel: a graph source marks the words its edge rests on", () => {
  const facts = [
    {
      target: "Notre Dame University - Louaize (NDU)",
      evidence: "easy access to the highway , schools , NDU UNIVERSITY , supermarkets",
      distance: "near",
    },
  ];
  assert.deepEqual([...evidenceTerms(facts)].sort(), ["ndu", "university"]);
  const answer = "An apartment in Zouk Mosbeh, Keserwan costs 750 USD a month [1].";
  const passage = "Zouk Mosbeh, Keserwan. Easy access to the highway, schools, NDU UNIVERSITY, supermarkets.";
  const marked = markedPassage(passage, answer, 1, facts).filter((part) => part.marked).map((part) => part.text);
  assert.deepEqual(marked, ["Zouk Mosbeh, Keserwan", "NDU UNIVERSITY"]);
  // Without the edge, only the answer's words are marked, as before.
  assert.deepEqual(
    markedPassage(passage, answer, 1).filter((part) => part.marked).map((part) => part.text),
    ["Zouk Mosbeh, Keserwan"],
  );
  // The distance counts ("5 min"); a common word of the evidence ("near") does not.
  assert.deepEqual([...evidenceTerms([{ target: "LAU Jbeil", evidence: "5 min from LAU near the sea", distance: "5 min" }])].sort(), ["5", "lau", "min"]);
});

test("remembered: newest first, one per address, at most six, malformed dropped", () => {
  const item = (n) => ({ question: `q${n}`, choice: "rag", address: `/ask?id=${n}`, at: "2026-12-12" });
  let list = [];
  for (let n = 1; n <= 8; n += 1) {
    list = remember(list, item(n));
  }
  assert.deepEqual(list.map((entry) => entry.question), ["q8", "q7", "q6", "q5", "q4", "q3"]);
  assert.deepEqual(remember(list, item(5)).map((entry) => entry.question).slice(0, 2), ["q5", "q8"]);
  assert.equal(remember(list, item(5)).length, 6);
  assert.deepEqual(readRemembered(JSON.stringify([item(1), { question: 1 }, { ...item(2), address: "https://x" }])), [item(1)]);
  assert.deepEqual(readRemembered("{bad"), []);
  assert.deepEqual(readRemembered(null), []);
});

test("path: a graph answer's path is drawn from the anchor to the cited listings", () => {
  const entities = [
    { node_id: 12, type: "Place", name: "Zgharta", said: "zgharta", role: "anchor" },
    { node_id: 1003, type: "PropertyType", name: "villa", said: "villa", role: "preference" },
  ];
  const sources = [
    { n: 1, document_id: 500, title: "Office in Zgharta", graph: [{ edge: "LOCATED_IN", edge_id: 9, target: "Zgharta Town" }] },
    { n: 2, document_id: 501, title: "Flat in Ehden", graph: [{ edge: "LOCATED_IN", edge_id: 8, target: "zgharta" }] },
  ];
  const drawing = pathDrawing(entities, sources, [1], "en");
  assert.deepEqual(drawing.nodes.map((node) => node.data.node), [12, 1003, -500, -1000000001]);
  assert.equal(drawing.nodes[0].data.start, true);
  assert.deepEqual(drawing.edges.map((edge) => [edge.data.source, edge.data.target, edge.data.type]), [
    ["n-500", "n-1000000001", "LOCATED_IN"],
  ]);
  // No citation: every source is drawn, and a target named like an entity joins it.
  const all = pathDrawing(entities, sources, [], "en");
  assert.ok(all.edges.some((edge) => edge.data.source === "n-501" && edge.data.target === "n12"));
  assert.deepEqual(pathTarget(12), { kind: "node", id: 12 });
  assert.deepEqual(pathTarget(-500), { kind: "listing", id: 500 });
  assert.equal(pathTarget(-1000000001), null);
});

test("path: a step that kept listings by type joins the type to every listing drawn", () => {
  // The stored NDU answer: NEAR facts per listing, then an OF_TYPE step from "apartment".
  const entities = [
    { node_id: 820, type: "PropertyType", name: "apartment", said: "apartments", role: "preference" },
    { node_id: 355, type: "Landmark", name: "Notre Dame University - Louaize (NDU)", said: "notre dame university", role: "anchor" },
  ];
  const near = (id) => [{ edge: "NEAR", edge_id: id, target: "Notre Dame University - Louaize (NDU)" }];
  const sources = [
    { n: 1, document_id: 2193, title: "A", graph: near(25507) },
    { n: 2, document_id: 13684, title: "B", graph: near(36950) },
  ];
  const steps = [
    { edge: "NEAR", from: "Notre Dame University - Louaize (NDU)", to: "listings" },
    { edge: "OF_TYPE", from: "apartment", to: "listings" },
  ];
  const before = pathDrawing(entities, sources, [1, 2], "en");
  assert.ok(!before.edges.some((edge) => edge.data.target === "n820"));
  const drawing = pathDrawing(entities, sources, [1, 2], "en", 30, steps);
  const edges = drawing.edges.map((edge) => [edge.data.source, edge.data.target, edge.data.type]);
  assert.deepEqual(edges.filter((edge) => edge[2] === "OF_TYPE"), [
    ["n-2193", "n820", "OF_TYPE"],
    ["n-13684", "n820", "OF_TYPE"],
  ]);
  // The NEAR step adds nothing: each listing already has its NEAR edge.
  assert.equal(edges.filter((edge) => edge[2] === "NEAR").length, 2);
});

test("panel: the price is shown as the site gives it, with its period", () => {
  assert.deepEqual(priceAsGiven({ price_amount: 48000, price_currency: "USD", price_period: "year", price_monthly: 4000 }), {
    amount: 48000,
    currency: "USD",
    period: "year",
  });
  assert.deepEqual(priceAsGiven({ price_amount: 900 }), { amount: 900, currency: "", period: "" });
  assert.equal(priceAsGiven({ price_amount: 900, price_period: "unknown" }).period, "");
  assert.equal(priceAsGiven({ price_monthly: 900 }), null);
  assert.equal(priceAsGiven(null), null);
});
