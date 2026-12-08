/*
 * The one place that talks to the API. Every view calls these functions;
 * none of them builds a URL or reads the token itself.
 *
 * The token is kept in sessionStorage: it lasts as long as the browser
 * tab and is never written to disk for other tabs or later sessions.
 */

const SESSION_KEY = "session";

export type Role = "admin" | "viewer";

export interface Session {
  token: string;
  username: string;
  role: Role;
  expiresAt: string;
}

export class ApiError extends Error {
  constructor(
    public status: number,
    public detail: string,
  ) {
    super(detail);
  }
}

export function readSession(): Session | null {
  try {
    const stored = window.sessionStorage.getItem(SESSION_KEY);
    if (stored === null) {
      return null;
    }
    const session = JSON.parse(stored) as Session;
    return new Date(session.expiresAt).getTime() > Date.now() ? session : null;
  } catch {
    return null;
  }
}

export function writeSession(session: Session | null): void {
  if (session === null) {
    window.sessionStorage.removeItem(SESSION_KEY);
  } else {
    window.sessionStorage.setItem(SESSION_KEY, JSON.stringify(session));
  }
}

/** Called when the API answers 401 to a signed-in request. */
let onExpired: () => void = () => {};
export function setOnExpired(handler: () => void): void {
  onExpired = handler;
}

type Query = Record<string, string | number | boolean | null | undefined>;

export async function request<T>(
  method: "GET" | "POST",
  path: string,
  options: { query?: Query; body?: unknown; anonymous?: boolean } = {},
): Promise<T> {
  const url = new URL(`/api${path}`, window.location.origin);
  for (const [name, value] of Object.entries(options.query ?? {})) {
    if (value !== null && value !== undefined && value !== "") {
      url.searchParams.set(name, String(value));
    }
  }
  const headers: Record<string, string> = {};
  if (options.body !== undefined) {
    headers["Content-Type"] = "application/json";
  }
  const session = options.anonymous ? null : readSession();
  if (session !== null) {
    headers.Authorization = `Bearer ${session.token}`;
  }

  const response = await fetch(url, {
    method,
    headers,
    body: options.body === undefined ? undefined : JSON.stringify(options.body),
  });
  if (!response.ok) {
    let detail = String(response.status);
    try {
      const answer = (await response.json()) as { detail?: unknown };
      if (typeof answer.detail === "string") {
        detail = answer.detail;
      }
    } catch {
      // The answer was not JSON; the status says enough.
    }
    if (response.status === 401 && !options.anonymous) {
      onExpired();
    }
    throw new ApiError(response.status, detail);
  }
  return (await response.json()) as T;
}

export async function signIn(username: string, password: string): Promise<Session> {
  const answer = await request<{
    access_token: string;
    expires_at: string;
    username: string;
    role: Role;
  }>("POST", "/auth/login", { body: { username, password }, anonymous: true });
  return {
    token: answer.access_token,
    username: answer.username,
    role: answer.role,
    expiresAt: answer.expires_at,
  };
}
