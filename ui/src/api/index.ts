/*
 * The one place that talks to the API, split by role: the client (token,
 * errors, requests), the shapes of the answers, and the endpoints. Views
 * import from here as before.
 */

export { ApiError, readSession, setOnExpired, signIn, writeSession } from "./client";
export type { Role, Session } from "./client";
export { api } from "./endpoints";
export type * from "./types";
