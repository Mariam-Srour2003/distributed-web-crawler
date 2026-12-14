// The pure parts of the Results page (P19 step 4), on the committed data file.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  categoryCounts,
  changedVerdicts,
  citedSources,
  notHandChecked,
  questionsIn,
  readResultsAddress,
  runOf,
  scoreRows,
  verdictBadge,
  verdictsMoved,
} from "../src/views/resultsParts.ts";

const DATA = JSON.parse(readFileSync(new URL("../src/data/results.json", import.meta.url), "utf8"));
const HOME = JSON.parse(readFileSync(new URL("../src/data/results-home.json", import.meta.url), "utf8"));

test("results: the data file holds the six runs and the 30 questions", () => {
  assert.deepEqual(
    DATA.runs.map((run) => run.role),
    ["rag", "small", "graph1", "graph2", "rerankOff", "rerankOn"],
  );
  assert.equal(DATA.questions.length, 30);
  assert.deepEqual(
    categoryCounts(DATA).map((item) => item.questions),
    [10, 6, 8, 2, 4],
  );
  for (const run of DATA.runs) {
    assert.equal(Object.keys(run.answers).length, 30, run.folder);
  }
  assert.throws(() => runOf(DATA, "nothing"));
});

test("results: Home's figures are the same runs' figures", () => {
  const rag = runOf(DATA, "rag");
  const graph = runOf(DATA, "graph1");
  assert.equal(HOME.rag.score, rag.categories.all.score);
  assert.equal(HOME.graph.score, graph.categories.all.score);
  assert.deepEqual(HOME.graph.multiHop, graph.multiHop);
  assert.equal(HOME.rag.seconds, rag.categories.all.seconds.mean);
});

test("results: grouped bars keep each run's value and clamp the length", () => {
  const runs = [runOf(DATA, "rag"), runOf(DATA, "graph1")];
  const rows = scoreRows(runs, ["all", "multi_hop"]);
  assert.deepEqual(rows[0].values, [runs[0].categories.all.score, runs[1].categories.all.score]);
  assert.ok(rows.every((row) => row.shares.every((share) => share >= 0 && share <= 1)));
  const fake = { categories: { all: { score: null } } };
  assert.deepEqual(scoreRows([fake], ["all"])[0].shares, [0]);
});

test("results: a verdict badge says it by a mark, not only by colour", () => {
  assert.deepEqual(verdictBadge({ verdict: "correct", refused: false }), { tone: "ok", mark: "✓", key: "correct", refused: false });
  assert.equal(verdictBadge({ verdict: "partly_correct", refused: false }).mark, "½");
  assert.deepEqual(verdictBadge({ verdict: "wrong", refused: true }), { tone: "bad", mark: "✗", key: "wrong", refused: true });
  assert.equal(verdictBadge(undefined).key, "none");
  assert.equal(verdictBadge({ verdict: null }).mark, "–");
});

test("results: the filter, the address and the cited sources", () => {
  assert.equal(questionsIn(DATA.questions, "multi_hop").length, 8);
  assert.equal(questionsIn(DATA.questions, "all").length, 30);
  const read = (query) => {
    const params = new URLSearchParams(query);
    return readResultsAddress((name) => params.get(name), ["all", ...DATA.categories], ["rag", "graph1"]);
  };
  assert.deepEqual(read("cat=listing&q=L01&run=graph1"), { category: "listing", open: "L01", role: "graph1" });
  assert.deepEqual(read("cat=nonsense&run=nonsense"), { category: "all", open: null, role: "rag" });
  assert.deepEqual(
    citedSources({ sources: [{ n: 3 }, { n: 1 }] }).map((source) => source.n),
    [1, 3],
  );
});

test("results: what moved between runs is counted, not assumed", () => {
  assert.deepEqual(changedVerdicts({ H01: "correct", H02: "wrong" }, { H01: "correct", H02: "partly_correct" }), ["H02"]);
  const { off, on } = DATA.linkLayer.runs;
  assert.deepEqual(changedVerdicts(off.verdicts, on.verdicts), []);
  // Two RAG runs of the same setting: the report says one verdict moved (S09).
  assert.deepEqual(verdictsMoved(runOf(DATA, "rag"), runOf(DATA, "rerankOff")), ["S09"]);
  assert.deepEqual(notHandChecked(DATA), ["small-b2cd4286a7", "graph-large-3e8f4b8104", "large-2bf7804ddc", "large-5cfd96b887"]);
});

test("results: no stored answer holds an e-mail address or a phone number", () => {
  const email = /[\w.+-]+@[\w-]+\.[\w.]+/;
  const phone = /(\+?961|\b0?[1-9])[\s\-./]?\d{1,2}[\s\-./]?\d{3}[\s\-./]?\d{3}\b/;
  for (const run of DATA.runs) {
    for (const [id, answer] of Object.entries(run.answers)) {
      const text = answer.answer ?? "";
      assert.ok(!email.test(text), `${run.folder} ${id}: e-mail`);
      assert.ok(!phone.test(text), `${run.folder} ${id}: phone`);
    }
  }
});
