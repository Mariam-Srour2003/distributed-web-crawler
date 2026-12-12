import { GRAPH_NODE_TYPES } from "./graphParts";

/** The CSS variable that holds a node type's colour (theme tokens). */
export function typeColorVar(type: string): string {
  return (GRAPH_NODE_TYPES as readonly string[]).includes(type)
    ? `--graph-node-${type}`
    : "--graph-node-other";
}
