import { useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";

import { ApiError } from "../api";
import { useAuth } from "../auth";
import { useI18n } from "../i18n";
import { Icon } from "../ui/icons";

type Problem = "wrong" | "unreachable" | null;

export function Login({ languageButton }: { languageButton: ReactNode }) {
  const { session, expired, signIn } = useAuth();
  const { t } = useI18n();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [working, setWorking] = useState(false);
  const [problem, setProblem] = useState<Problem>(null);

  if (session !== null) {
    const from = (location.state as { from?: string } | null)?.from;
    return <Navigate to={from ?? "/"} replace />;
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    setWorking(true);
    setProblem(null);
    try {
      await signIn(username, password);
    } catch (error) {
      setProblem(error instanceof ApiError && error.status === 401 ? "wrong" : "unreachable");
    } finally {
      setWorking(false);
    }
  }

  return (
    <div className="login">
      <div className="page page--narrow">
        <header className="topbar">
          <span className="topbar__title">
            <span className="brand__mark">
              <Icon name="building" />
            </span>
            {t("app.title")}
          </span>
          {languageButton}
        </header>
        <main className="card card--warm">
          <h1 className="card__title">{t("login.heading")}</h1>
          <p className="muted">{t("login.intro")}</p>
          {expired && problem === null && <p className="notice">{t("login.expired")}</p>}
          <form className="form" onSubmit={submit}>
            <label className="field">
              <span className="field__label">{t("login.username")}</span>
              <input
                className="input"
                name="username"
                autoComplete="username"
                required
                value={username}
                onChange={(event) => setUsername(event.target.value)}
              />
            </label>
            <label className="field">
              <span className="field__label">{t("login.password")}</span>
              <input
                className="input"
                name="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
            </label>
            {problem === "wrong" && (
              <p className="notice notice--bad" role="alert">
                {t("login.wrong")}
              </p>
            )}
            {problem === "unreachable" && (
              <p className="notice notice--bad" role="alert">
                {t("app.unreachable")}
              </p>
            )}
            <button className="button" type="submit" disabled={working}>
              {working ? t("login.working") : t("login.submit")}
            </button>
          </form>
        </main>
      </div>
    </div>
  );
}
