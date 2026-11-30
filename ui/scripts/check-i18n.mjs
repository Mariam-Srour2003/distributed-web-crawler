// Fails if the English and Arabic language files do not have the same
// keys, or if a text is empty.
//
// Usage: node scripts/check-i18n.mjs [directory]   (default: src/i18n/locales)

import { readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export const LANGUAGES = ["en", "ar"];

/** Flattens {"a": {"b": "x"}} into {"a.b": "x"}. */
export function flatten(node, prefix = "") {
  const result = {};
  for (const [key, value] of Object.entries(node)) {
    const path = prefix ? `${prefix}.${key}` : key;
    if (value !== null && typeof value === "object" && !Array.isArray(value)) {
      Object.assign(result, flatten(value, path));
    } else {
      result[path] = value;
    }
  }
  return result;
}

/** Compares the flattened files. Returns a list of messages. */
export function compare(files) {
  const problems = [];
  const names = Object.keys(files);
  const allKeys = new Set(names.flatMap((name) => Object.keys(files[name])));

  for (const key of [...allKeys].sort()) {
    for (const name of names) {
      const value = files[name][key];
      if (value === undefined) {
        problems.push(`${name}.json is missing the key "${key}"`);
      } else if (typeof value !== "string") {
        problems.push(`${name}.json: "${key}" must be a text`);
      } else if (value.trim() === "") {
        problems.push(`${name}.json: "${key}" is empty`);
      }
    }
  }
  return problems;
}

export function checkDirectory(directory) {
  const files = {};
  for (const language of LANGUAGES) {
    const text = readFileSync(join(directory, `${language}.json`), "utf8");
    files[language] = flatten(JSON.parse(text));
  }
  return { problems: compare(files), keys: Object.keys(files[LANGUAGES[0]]).length };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const directory = resolve(process.argv[2] ?? join("src", "i18n", "locales"));
  const { problems, keys } = checkDirectory(directory);
  if (problems.length > 0) {
    console.error("The language files do not match:\n");
    for (const problem of problems) {
      console.error(`  ${problem}`);
    }
    console.error(`\n${problems.length} problem(s).`);
    process.exit(1);
  }
  console.log(`check-i18n: ${LANGUAGES.join(" and ")} have the same ${keys} keys.`);
}
