import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

import { readSession, setOnExpired, signIn, writeSession } from "./api";
import type { Session } from "./api";

interface Auth {
  session: Session | null;
  /** True after the API refused a token that this tab still held. */
  expired: boolean;
  signIn: (username: string, password: string) => Promise<void>;
  signOut: () => void;
}

const AuthContext = createContext<Auth | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(() => readSession());
  const [expired, setExpired] = useState(false);

  useEffect(() => {
    setOnExpired(() => {
      writeSession(null);
      setSession(null);
      setExpired(true);
    });
  }, []);

  const enter = useCallback(async (username: string, password: string) => {
    const next = await signIn(username, password);
    writeSession(next);
    setExpired(false);
    setSession(next);
  }, []);

  const leave = useCallback(() => {
    writeSession(null);
    setExpired(false);
    setSession(null);
  }, []);

  const value = useMemo(
    () => ({ session, expired, signIn: enter, signOut: leave }),
    [session, expired, enter, leave],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): Auth {
  const value = useContext(AuthContext);
  if (value === null) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return value;
}
