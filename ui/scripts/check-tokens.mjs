// Fails if a raw visual value appears outside the theme tokens file.
//
// Colours, font sizes, spacing, borders and shadows must be written once
// in src/theme/tokens.css and used everywhere else as var(--name).
//
// Usage: node scripts/check-tokens.mjs [directory]   (default: src)

import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

export const TOKENS_FILE = join("theme", "tokens.css");
const CHECKED = [".css", ".ts", ".tsx"];

const RULES = [
  { name: "hex colour", pattern: /#(?:[0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})\b/g },
  { name: "colour function", pattern: /\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(/g },
  { name: "length with a unit", pattern: /(?<![\w-])-?\d*\.?\d+(?:px|rem|em|pt|vh|vw|ch)\b/g },
];

// In stylesheets a property that takes a colour, a size, a border or a
// shadow must get its whole value from tokens (or a keyword).
const TOKEN_ONLY_PROPERTY =
  /^(?:color|background(?:-color)?|border(?:-(?:block|inline)(?:-(?:start|end))?)?(?:-(?:color|width|radius))?|outline(?:-color)?|box-shadow|text-shadow|font-size|gap|(?:row|column)-gap|(?:margin|padding)(?:-(?:block|inline)(?:-(?:start|end))?)?|inset(?:-(?:block|inline)(?:-(?:start|end))?)?|(?:max-|min-)?(?:inline|block)-size|(?:max-|min-)?(?:width|height))$/;
const NAMED_COLOUR =
  /\b(?:black|white|red|green|blue|yellow|orange|purple|pink|gray|grey|silver|maroon|navy|teal|olive|lime|aqua|fuchsia|brown|gold|beige|ivory|coral|crimson|indigo|violet|cyan|magenta)\b/gi;

function stripComments(text) {
  return text.replace(/\/\*[\s\S]*?\*\//g, (comment) => comment.replace(/[^\n]/g, " "));
}

/** Returns the violations found in one file's text. */
export function findViolations(text, isStylesheet) {
  const clean = stripComments(text);
  const lines = clean.split("\n");
  const violations = [];

  lines.forEach((line, index) => {
    for (const rule of RULES) {
      for (const match of line.matchAll(rule.pattern)) {
        violations.push({ line: index + 1, rule: rule.name, value: match[0] });
      }
    }
    if (isStylesheet) {
      const declaration = line.match(/^\s*([a-z-]+)\s*:\s*([^;{}]+);?\s*$/);
      if (declaration && TOKEN_ONLY_PROPERTY.test(declaration[1])) {
        const withoutTokens = declaration[2].replace(/var\(--[\w-]+\)/g, " ");
        for (const match of withoutTokens.matchAll(NAMED_COLOUR)) {
          violations.push({ line: index + 1, rule: "named colour", value: match[0] });
        }
      }
    }
  });

  return violations;
}

function walk(directory) {
  const files = [];
  for (const name of readdirSync(directory)) {
    const path = join(directory, name);
    if (statSync(path).isDirectory()) {
      files.push(...walk(path));
    } else if (CHECKED.some((extension) => name.endsWith(extension))) {
      files.push(path);
    }
  }
  return files;
}

/** Checks every source file under `root`. Returns a list of messages. */
export function checkDirectory(root) {
  const problems = [];
  for (const file of walk(root)) {
    const name = relative(root, file);
    if (name === TOKENS_FILE) {
      continue;
    }
    const found = findViolations(readFileSync(file, "utf8"), file.endsWith(".css"));
    for (const violation of found) {
      problems.push(
        `${name.split(sep).join("/")}:${violation.line}  ${violation.rule}: ${violation.value}`,
      );
    }
  }
  return problems;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const root = resolve(process.argv[2] ?? "src");
  const problems = checkDirectory(root);
  if (problems.length > 0) {
    console.error("Raw visual values found outside src/theme/tokens.css:\n");
    for (const problem of problems) {
      console.error(`  ${problem}`);
    }
    console.error(`\n${problems.length} problem(s). Define the value as a token and use var(--name).`);
    process.exit(1);
  }
  console.log("check-tokens: no raw visual values outside the tokens file.");
}
