import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError } from "./api";

export type Loaded<T> =
  | { state: "loading" }
  | { state: "error"; status: number }
  | { state: "ready"; data: T };

/**
 * Loads something from the API, again whenever `deps` change and, if
 * `refreshMs` is given, again at that interval. While refreshing, the
 * data already shown stays on the screen.
 */
export function useLoad<T>(
  load: () => Promise<T>,
  deps: readonly unknown[],
  refreshMs?: number,
): [Loaded<T>, () => void] {
  const [result, setResult] = useState<Loaded<T>>({ state: "loading" });
  const [tick, setTick] = useState(0);
  const latest = useRef(load);
  latest.current = load;

  useEffect(() => {
    setResult({ state: "loading" });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    let cancelled = false;
    const run = () => {
      latest.current().then(
        (data) => {
          if (!cancelled) {
            setResult({ state: "ready", data });
          }
        },
        (error: unknown) => {
          if (!cancelled) {
            setResult({ state: "error", status: error instanceof ApiError ? error.status : 0 });
          }
        },
      );
    };
    run();
    const timer = refreshMs === undefined ? undefined : window.setInterval(run, refreshMs);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick, refreshMs]);

  const reload = useCallback(() => setTick((value) => value + 1), []);
  return [result, reload];
}
