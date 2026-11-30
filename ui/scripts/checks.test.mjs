// Tests of the two checks themselves: a check that cannot fail protects
// nothing. Run with: node --test scripts/checks.test.mjs

import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import { compare, flatten } from "./check-i18n.mjs";
import { checkDirectory, findViolations } from "./check-tokens.mjs";

const rules = (text, isStylesheet = true) =>
  findViolations(text, isStylesheet).map((violation) => violation.rule);

test("tokens: values taken from tokens pass", () => {
  const css = `
    .card {
      color: var(--color-text);
      padding: var(--space-2) var(--space-4);
      border: var(--border-width) solid var(--color-border);
      box-shadow: var(--shadow-sm);
      font-size: var(--font-size-md);
      margin: 0;
      margin-inline: auto;
      inline-size: 100%;
    }`;
  assert.deepEqual(rules(css), []);
});

test("tokens: a raw colour is caught", () => {
  assert.deepEqual(rules(".a { color: #ff0000; }"), ["hex colour"]);
  assert.deepEqual(rules(".a { color: #fff; }"), ["hex colour"]);
  assert.deepEqual(rules(".a { background: rgb(0, 0, 0); }"), ["colour function"]);
  assert.deepEqual(rules(".a {\n  color: red;\n}"), ["named colour"]);
});

test("tokens: a raw font size is caught", () => {
  assert.deepEqual(rules(".a { font-size: 14px; }"), ["length with a unit"]);
  assert.deepEqual(rules(".a { font-size: 1.25rem; }"), ["length with a unit"]);
});

test("tokens: raw spacing is caught", () => {
  assert.deepEqual(rules(".a { padding: 8px 16px; }"), [
    "length with a unit",
    "length with a unit",
  ]);
  assert.deepEqual(rules(".a { gap: .5rem; }"), ["length with a unit"]);
});

test("tokens: a raw border is caught", () => {
  assert.deepEqual(rules(".a {\n  border: 1px solid black;\n}"), [
    "length with a unit",
    "named colour",
  ]);
  assert.deepEqual(rules(".a { border-radius: 4px; }"), ["length with a unit"]);
});

test("tokens: a raw shadow is caught", () => {
  assert.deepEqual(rules(".a { box-shadow: 0 1px 2px rgba(0, 0, 0, 0.2); }"), [
    "colour function",
    "length with a unit",
    "length with a unit",
  ]);
});

test("tokens: inline styles in components are caught", () => {
  const tsx = `export const A = () => <p style={{ color: "#333", marginTop: "12px" }}>x</p>;`;
  assert.deepEqual(rules(tsx, false), ["hex colour", "length with a unit"]);
});

test("tokens: comments and token names are not mistaken for values", () => {
  assert.deepEqual(rules("/* was 12px and #fff */\n.a { padding: var(--space-2); }"), []);
  assert.deepEqual(rules(".a { color: var(--color-red-1); }"), []);
});

test("tokens: the tokens file itself may hold raw values, other files may not", () => {
  const root = mkdtempSync(join(tmpdir(), "tokens-"));
  try {
    mkdirSync(join(root, "theme"));
    mkdirSync(join(root, "styles"));
    writeFileSync(join(root, "theme", "tokens.css"), ":root { --space-2: 0.5rem; --c: #fff; }");
    writeFileSync(join(root, "styles", "ok.css"), ".a { padding: var(--space-2); }");
    assert.deepEqual(checkDirectory(root), []);

    writeFileSync(join(root, "styles", "bad.css"), ".a {\n  padding: 3px;\n}");
    assert.deepEqual(checkDirectory(root), ["styles/bad.css:2  length with a unit: 3px"]);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test("i18n: identical keys pass", () => {
  const en = flatten({ app: { title: "Title" }, ok: "OK" });
  const ar = flatten({ app: { title: "عنوان" }, ok: "موافق" });
  assert.deepEqual(compare({ en, ar }), []);
});

test("i18n: a key missing in Arabic is caught", () => {
  const en = flatten({ app: { title: "Title", subtitle: "Sub" } });
  const ar = flatten({ app: { title: "عنوان" } });
  assert.deepEqual(compare({ en, ar }), ['ar.json is missing the key "app.subtitle"']);
});

test("i18n: a key missing in English is caught", () => {
  const en = flatten({ app: { title: "Title" } });
  const ar = flatten({ app: { title: "عنوان", extra: "زائد" } });
  assert.deepEqual(compare({ en, ar }), ['en.json is missing the key "app.extra"']);
});

test("i18n: an empty text is caught", () => {
  const en = flatten({ a: "A" });
  const ar = flatten({ a: "  " });
  assert.deepEqual(compare({ en, ar }), ['ar.json: "a" is empty']);
});
