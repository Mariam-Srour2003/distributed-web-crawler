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

/* --- the drawn graph (Cytoscape.js) ----------------------------------- */

/** At most this many nodes are drawn; the list tab shows them all. */
export const DRAW_CAP = 80;

/** A listing's title is cut to this many characters in the drawing. */
const LABEL_LENGTH = 34;

interface WalkNodeIn extends Named {
  id: number;
  type: string;
  key: string;
  depth: number;
}

interface WalkEdgeIn {
  id: number;
  type: string;
  source: number;
  target: number;
}

export interface DrawnNode {
  data: {
    id: string;
    node: number;
    label: string;
    type: string;
    depth: number;
    start: boolean;
  };
}

export interface DrawnEdge {
  data: { id: string; edge: number; source: string; target: string; type: string };
}

export interface Drawing {
  nodes: DrawnNode[];
  edges: DrawnEdge[];
  /** Nodes the walk reached, the start included. */
  reached: number;
  /** True when some reached nodes were left out of the drawing. */
  capped: boolean;
}

function cut(text: string): string {
  return text.length > LABEL_LENGTH ? `${text.slice(0, LABEL_LENGTH - 1)}…` : text;
}

/**
 * The label of a drawn node: the name in the page's language, and the
 * other script on a second line when the node has both.
 */
export function drawnLabel(node: Named, language: string): string {
  const first = nodeLabel(node, language);
  const second = language === "ar" ? node.name : node.name_ar;
  return second && second !== first ? `${cut(first)}\n${cut(second)}` : cut(first);
}

/**
 * Turns the API's subgraph into Cytoscape elements.
 *
 * The start node is always drawn. Then nearer nodes before farther
 * ones, and inside one step the named things (places, landmarks,
 * projects…) before listings, so that a district with hundreds of
 * listings still shows its landmarks. Only edges between drawn nodes
 * are drawn.
 */
export function drawnElements<N extends WalkNodeIn, E extends WalkEdgeIn>(
  nodes: N[],
  edges: E[],
  start: number,
  language: string,
  cap: number = DRAW_CAP,
): Drawing {
  const rank = (node: N) => (node.id === start ? -1 : node.depth * 2 + (node.type === "Listing" ? 1 : 0));
  const ordered = [...nodes].sort((a, b) => rank(a) - rank(b) || a.id - b.id);
  const kept = ordered.slice(0, Math.max(cap, 1));
  const keptIds = new Set(kept.map((node) => node.id));
  return {
    nodes: kept.map((node) => ({
      data: {
        id: `n${node.id}`,
        node: node.id,
        label: drawnLabel(node, language),
        type: node.type,
        depth: node.id === start ? 0 : node.depth,
        start: node.id === start,
      },
    })),
    edges: edges
      .filter((edge) => keptIds.has(edge.source) && keptIds.has(edge.target))
      .map((edge) => ({
        data: {
          id: `e${edge.id}`,
          edge: edge.id,
          source: `n${edge.source}`,
          target: `n${edge.target}`,
          type: edge.type,
        },
      })),
    reached: nodes.length,
    capped: kept.length < nodes.length,
  };
}
