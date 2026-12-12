/*
 * The drawn neighbourhood of a node, with Cytoscape.js.
 *
 * Colours and the font come from the theme tokens (read from the page's
 * CSS variables), so this file holds no raw visual value.
 */
import { useEffect, useRef } from "react";
import cytoscape from "cytoscape";
import type { Core, ElementDefinition } from "cytoscape";

import type { Drawing } from "./graphParts";
import { GRAPH_NODE_TYPES } from "./graphParts";
import { typeColorVar } from "./graphColors";

function token(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}

const FONT_SIZE = 11;
const NODE_SIZE = 22;
const START_SIZE = 34;
const START_BORDER = 4;
const EDGE_WIDTH = 1.5;
const SELECTED_WIDTH = 4;

function style(): cytoscape.StylesheetJson {
  const nodeColours = [...GRAPH_NODE_TYPES, "other"].map((type) => ({
    selector: `node[type = "${type}"]`,
    style: { "background-color": token(typeColorVar(type)) },
  }));
  return [
    {
      selector: "node",
      style: {
        label: "data(label)",
        "background-color": token("--graph-node-other"),
        width: NODE_SIZE,
        height: NODE_SIZE,
        color: token("--color-text"),
        "font-family": token("--font-family"),
        "font-size": FONT_SIZE,
        "text-wrap": "wrap",
        "text-max-width": token("--graph-label-width"),
        "text-valign": "bottom",
        "text-margin-y": 3,
        "text-background-color": token("--color-surface"),
        "text-background-opacity": 0.8,
        "text-background-padding": "1",
      },
    },
    ...nodeColours,
    {
      selector: "node[?start]",
      style: {
        width: START_SIZE,
        height: START_SIZE,
        "border-width": START_BORDER,
        "border-color": token("--graph-start"),
        "font-weight": "bold",
      },
    },
    {
      selector: "edge",
      style: {
        width: EDGE_WIDTH,
        "line-color": token("--graph-edge"),
        "target-arrow-color": token("--graph-edge"),
        "target-arrow-shape": "triangle",
        "curve-style": "bezier",
      },
    },
    {
      selector: "edge:selected",
      style: {
        width: SELECTED_WIDTH,
        "line-color": token("--color-accent"),
        "target-arrow-color": token("--color-accent"),
        label: "data(type)",
        "font-size": FONT_SIZE,
        color: token("--color-text"),
        "text-background-color": token("--color-surface"),
        "text-background-opacity": 1,
      },
    },
    {
      selector: "node:selected",
      style: { "border-width": START_BORDER, "border-color": token("--color-accent") },
    },
  ];
}

export default function GraphCanvas({
  drawing,
  label,
  onNode,
  onEdge,
  compact,
}: {
  drawing: Drawing;
  label: string;
  onNode: (id: number, type: string) => void;
  onEdge: (id: number) => void;
  /** A smaller drawing that does not take the mouse wheel (the Home page). */
  compact?: boolean;
}) {
  const box = useRef<HTMLDivElement>(null);
  const handlers = useRef({ onNode, onEdge });
  handlers.current = { onNode, onEdge };

  useEffect(() => {
    if (box.current === null) {
      return undefined;
    }
    const elements: ElementDefinition[] = [...drawing.nodes, ...drawing.edges];
    const graph: Core = cytoscape({
      container: box.current,
      elements,
      style: style(),
      layout: {
        name: "concentric",
        concentric: (node) => 10 - Number(node.data("depth")),
        levelWidth: () => 1,
        minNodeSpacing: 70,
        spacingFactor: 1.2,
        padding: 30,
        animate: false,
      },
      minZoom: 0.2,
      maxZoom: 3,
      wheelSensitivity: 0.3,
      userZoomingEnabled: !compact,
    });
    graph.on("tap", "node", (event) => {
      handlers.current.onNode(Number(event.target.data("node")), String(event.target.data("type")));
    });
    graph.on("tap", "edge", (event) => {
      handlers.current.onEdge(Number(event.target.data("edge")));
    });
    return () => graph.destroy();
  }, [drawing, compact]);

  // The drawing is a picture; the list tab carries the same content as text.
  return <div ref={box} className={compact ? "graph-canvas graph-canvas--compact" : "graph-canvas"} dir="ltr" role="img" aria-label={label} />;
}
