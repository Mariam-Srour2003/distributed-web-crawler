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

/** A name is drawn on lines of at most this many characters… */
const LINE_LENGTH = 24;
/** …and on at most this many lines per script. */
const MAX_LINES = 2;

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

/**
 * A name broken into short lines at spaces, at most MAX_LINES, the last
 * one cut with "…". The drawing must not wrap lines itself: a wrapped
 * piece would lose its direction marks.
 */
export function lines(text: string): string[] {
  const out: string[] = [];
  let line = "";
  for (const word of text.split(/\s+/).filter(Boolean)) {
    if (line === "" || line.length + 1 + word.length <= LINE_LENGTH) {
      line = line === "" ? word : `${line} ${word}`;
    } else {
      out.push(line);
      line = word;
    }
  }
  if (line !== "") {
    out.push(line);
  }
  const kept = out.slice(0, MAX_LINES).map((item) =>
    item.length > LINE_LENGTH ? `${item.slice(0, LINE_LENGTH - 1)}…` : item,
  );
  if (out.length > MAX_LINES) {
    const last = kept[MAX_LINES - 1];
    kept[MAX_LINES - 1] = `${last.slice(0, LINE_LENGTH - 1)}…`;
  }
  return kept;
}

/**
 * Each line in its own direction (first strong isolate), so that an
 * English name on a right-to-left page keeps its brackets in place.
 */
export function isolate(line: string): string {
  return `\u2068${line}\u2069`;
}

/**
 * The label of a drawn node: the name in the page's language, and the
 * other script below it when the node has both. Every line is isolated
 * in its own direction.
 */
export function drawnLabel(node: Named, language: string): string {
  const first = nodeLabel(node, language);
  const second = language === "ar" ? node.name : node.name_ar;
  const all = second && second !== first ? [...lines(first), ...lines(second)] : lines(first);
  return all.map(isolate).join("\n");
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

/* --- the path of a graph answer, drawn small (P19 step 2) ---------------- */

interface PathEntity {
  node_id: number;
  type: string;
  name: string;
  said: string;
  role: string;
}

interface PathStep {
  edge: string;
  from?: string;
  to?: string;
}

interface PathSource {
  n: number;
  document_id: number;
  title: string;
  graph?: { edge: string; edge_id: number; target: string }[];
}

/** Listings are drawn with this id: minus their document number. */
export function listingNodeId(documentId: number): number {
  return -documentId;
}

/** Ids at or below this are things named by an edge, with no node id in the answer. */
export const UNNAMED_BASE = -1_000_000_000;

/** What a click on a drawn node of the path opens. */
export function pathTarget(id: number): { kind: "node"; id: number } | { kind: "listing"; id: number } | null {
  if (id > 0) {
    return { kind: "node", id };
  }
  if (id > UNNAMED_BASE) {
    return { kind: "listing", id: -id };
  }
  return null;
}

/** The type of the node an edge type points at. */
const TARGET_TYPE: Record<string, string> = {
  LOCATED_IN: "Place",
  NEAR: "Landmark",
  IN_PROJECT: "Project",
  OF_TYPE: "PropertyType",
  HAS_AMENITY: "Amenity",
  LISTED_ON: "Site",
  SAME_PROPERTY_AS: "Listing",
};

/**
 * The path a graph answer took, as drawing elements: what the question
 * named (the anchor in the middle), the listings kept, and the edges
 * the answer stores for each of them. Only the cited listings are drawn
 * when the answer cites any, else every source. A stored step that
 * kept listings through a named thing (an `OF_TYPE` step from
 * "apartment") joins that thing to every listing drawn, as the step
 * says; those edges carry no edge id of their own (negative ids).
 */
export function pathDrawing(
  entities: PathEntity[],
  sources: PathSource[],
  citations: number[],
  language: string,
  cap: number = 30,
  steps: PathStep[] = [],
): Drawing {
  const cited = new Set(citations);
  const kept = cited.size > 0 ? sources.filter((source) => cited.has(source.n)) : sources;
  const anchor = entities.find((entity) => entity.role === "anchor") ?? entities[0];
  const nodes: (WalkNodeIn & { type: string })[] = [];
  const edges: WalkEdgeIn[] = [];
  const byName = new Map<string, number>();
  for (const entity of entities) {
    nodes.push({
      id: entity.node_id,
      type: entity.type,
      key: String(entity.node_id),
      name: entity.name,
      name_ar: null,
      depth: entity === anchor ? 0 : 1,
    });
    byName.set(entity.name.toLowerCase(), entity.node_id);
    if (entity.said) {
      byName.set(entity.said.toLowerCase(), entity.node_id);
    }
  }
  let unnamed = UNNAMED_BASE;
  const seenEdges = new Set<number>();
  const seenListings = new Set<number>();
  for (const source of kept) {
    const id = listingNodeId(source.document_id);
    if (!seenListings.has(id)) {
      seenListings.add(id);
      nodes.push({ id, type: "Listing", key: String(source.document_id), name: source.title, name_ar: null, depth: 1 });
    }
    for (const fact of source.graph ?? []) {
      if (seenEdges.has(fact.edge_id)) {
        continue;
      }
      seenEdges.add(fact.edge_id);
      const name = fact.target.toLowerCase();
      let target = byName.get(name);
      if (target === undefined) {
        unnamed -= 1;
        target = unnamed;
        byName.set(name, target);
        nodes.push({
          id: target,
          type: TARGET_TYPE[fact.edge] ?? "other",
          key: fact.target,
          name: fact.target,
          name_ar: null,
          depth: 2,
        });
      }
      edges.push({ id: fact.edge_id, type: fact.edge, source: id, target });
    }
  }
  let stepEdge = 0;
  for (const step of steps) {
    const from = step.from === undefined ? undefined : byName.get(step.from.toLowerCase());
    if (step.to !== "listings" || from === undefined) {
      continue;
    }
    for (const listing of seenListings) {
      const joined = edges.some(
        (edge) => edge.source === listing && edge.target === from && edge.type === step.edge,
      );
      if (!joined) {
        stepEdge -= 1;
        edges.push({ id: stepEdge, type: step.edge, source: listing, target: from });
      }
    }
  }
  return drawnElements(nodes, edges, anchor?.node_id ?? 0, language, cap);
}
