// The pure parts of the Dashboard (P19 step 4).
import assert from "node:assert/strict";
import { test } from "node:test";

import {
  crawlProgress,
  deadLetterCount,
  durationOf,
  healthTiles,
  lastCrawlBySite,
  runningCrawls,
  stateSegments,
} from "../src/views/dashboardParts.ts";

const HEALTH = {
  status: "ok",
  checks: { redis: { ok: true, error: null }, postgres: { ok: true, error: null }, rabbitmq: { ok: false, error: "refused" } },
  queue_length: 3,
  active_workers: 6,
  autoscaler: {
    "worker-browser": { enabled: true, current: 1, desired: 1, action: "hold", capped_by_rate_limit: false, decision: "" },
    worker: { enabled: true, current: 1, desired: 3, action: "up", capped_by_rate_limit: false, decision: "" },
  },
};

test("dashboard: one health tile per thing the call reports, in a fixed order", () => {
  const tiles = healthTiles(HEALTH);
  assert.deepEqual(
    tiles.map((tile) => tile.key),
    ["check.postgres", "check.rabbitmq", "check.redis", "queue", "workers", "pool.worker", "pool.worker-browser"],
  );
  assert.deepEqual(
    tiles.map((tile) => tile.tone),
    ["ok", "bad", "ok", "warn", "ok", "warn", "ok"],
  );
  assert.equal(tiles[1].values.error, "refused");
  assert.equal(tiles[5].line, "poolMoving");
});

test("dashboard: no tile for what the call does not report", () => {
  const tiles = healthTiles({ status: "ok", checks: {}, queue_length: null, active_workers: 0 });
  assert.deepEqual(
    tiles.map((tile) => [tile.key, tile.tone, tile.line]),
    [
      ["queue", "warn", "queueUnknown"],
      ["workers", "bad", "workersNone"],
    ],
  );
});

test("dashboard: the stacked bar keeps the states' order and adds up to one", () => {
  const { total, segments } = stateSegments({ dead: 1, done: 6, queued: 3, odd: 0 });
  assert.equal(total, 10);
  assert.deepEqual(
    segments.map((segment) => [segment.state, segment.count]),
    [
      ["done", 6],
      ["queued", 3],
      ["dead", 1],
    ],
  );
  assert.equal(segments[1].start, 0.6);
  assert.ok(Math.abs(segments.reduce((sum, segment) => sum + segment.share, 0) - 1) < 1e-9);
  assert.deepEqual(stateSegments({}).segments, []);
});

const crawl = (id, site, status, byState, tasks) => ({
  id,
  site,
  status,
  started_at: "",
  tasks,
  by_state: byState,
  fetches: 0,
  open_dead_letters: id % 2,
});

test("dashboard: progress, running crawls, last crawl per site", () => {
  const crawls = [
    crawl(1, "pbm", "completed", { done: 4 }, 4),
    crawl(3, "pbm", "running", { done: 2, queued: 1, in_progress: 1 }, 4),
    crawl(2, "isold", "running", { done: 1 }, 1),
  ];
  assert.deepEqual(crawlProgress(crawls[1]), { finished: 2, percent: 50 });
  assert.deepEqual(crawlProgress(crawl(9, "x", "running", {}, 0)), { finished: 0, percent: 0 });
  assert.deepEqual(
    runningCrawls(crawls).map((item) => item.id),
    [3, 2],
  );
  assert.equal(lastCrawlBySite(crawls).get("pbm").id, 3);
  assert.equal(lastCrawlBySite(crawls).get("isold").id, 2);
  assert.deepEqual(deadLetterCount(null, 100, crawls), { n: 2, atLimit: false, fromCrawls: true });
  assert.deepEqual(deadLetterCount(Array(100).fill({ status: "open" }), 100, crawls), {
    n: 100,
    atLimit: true,
    fromCrawls: false,
  });
});

test("dashboard: a duration in seconds or minutes", () => {
  assert.deepEqual(durationOf(59.6), { unit: "seconds", n: 60 });
  assert.deepEqual(durationOf(150), { unit: "minutes", n: 3 });
});
