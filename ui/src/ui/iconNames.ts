/* The names of the hand-drawn icons (icons.tsx). */

export const ICON_NAMES = [
  "home",
  "ask",
  "search",
  "graph",
  "dashboard",
  "globe",
  "signOut",
  "menu",
  "close",
  "arrow",
  "building",
  "pin",
  "layers",
  "nodes",
  "link",
  "flag",
  "clock",
  "spark",
  "chart",
  "user",
  "alert",
  "inbox",
  "bed",
  "area",
  "compare",
  "external",
  "check",
  "history",
] as const;

export type IconName = (typeof ICON_NAMES)[number];
