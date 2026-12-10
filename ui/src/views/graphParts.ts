/*
 * Pure helpers of the Graph page, kept apart from React so that the UI
 * checks can run them with Node (scripts/ask.test.mjs).
 */

export const GRAPH_NODE_TYPES = [
  "Listing",
  "Place",
  "Landmark",
  "Project",
  "Amenity",
  "PropertyType",
  "Site",
] as const;

interface Named {
  name: string;
  name_ar: string | null;
}

/** The node's name in the language of the page, when it has one. */
export function nodeLabel(node: Named, language: string): string {
  return language === "ar" && node.name_ar ? node.name_ar : node.name;
}

interface WalkEdge {
  id: number;
  type: string;
  source: number;
  target: number;
  depth: number;
}

export interface EdgeGroup<E> {
  depth: number;
  type: string;
  edges: E[];
}

/**
 * The edges of a walk, grouped by step and by type: first the edges of
 * the start node, then those one step further. Inside a step, the
 * types with the fewest edges come first, so that a place with a
 * thousand listings does not hide its three landmarks.
 */
export function edgeGroups<E extends WalkEdge>(edges: E[], start: number): EdgeGroup<E>[] {
  const groups = new Map<string, EdgeGroup<E>>();
  for (const edge of edges) {
    const depth = edge.source === start || edge.target === start ? 1 : Math.max(edge.depth, 2);
    const key = `${depth}:${edge.type}`;
    const group = groups.get(key) ?? { depth, type: edge.type, edges: [] };
    group.edges.push(edge);
    groups.set(key, group);
  }
  return [...groups.values()].sort(
    (a, b) => a.depth - b.depth || a.edges.length - b.edges.length || a.type.localeCompare(b.type),
  );
}

/** How an answer's sources were found, as a text key. */
export function sourcesFromKey(from: string | undefined): string {
  return from === "graph" || from === "text" || from === "none"
    ? `ask.path.from.${from}`
    : "ask.path.from.text";
}
