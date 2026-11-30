import { useEffect, useState } from "react";

import { useI18n } from "./i18n";

interface Health {
  status: string;
  active_workers: number;
  queue_length: number | null;
}

type HealthState = { kind: "loading" } | { kind: "error" } | { kind: "ready"; health: Health };

const REFRESH_MS = 5000;

export function App() {
  const { language, setLanguage, t } = useI18n();
  const [state, setState] = useState<HealthState>({ kind: "loading" });

  useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const response = await fetch("/api/health");
        if (!response.ok) {
          throw new Error(String(response.status));
        }
        const health = (await response.json()) as Health;
        if (!cancelled) {
          setState({ kind: "ready", health });
        }
      } catch {
        if (!cancelled) {
          setState({ kind: "error" });
        }
      }
    }

    void load();
    const timer = window.setInterval(() => void load(), REFRESH_MS);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  return (
    <main className="page">
      <header className="page__header">
        <h1 className="page__title">{t("app.title")}</h1>
        <button
          className="button"
          type="button"
          onClick={() => setLanguage(language === "en" ? "ar" : "en")}
        >
          {t("app.switchLanguage")}
        </button>
      </header>

      <section className="card">
        <h2 className="card__title">{t("placeholder.heading")}</h2>
        <p className="muted">{t("placeholder.body")}</p>

        <h2 className="card__title">{t("health.heading")}</h2>
        {state.kind === "loading" && <p className="muted">{t("health.loading")}</p>}
        {state.kind === "error" && <p className="status--bad">{t("health.unreachable")}</p>}
        {state.kind === "ready" && (
          <ul className="status-list">
            <li className="status-list__item">
              <span>{t("health.status")}</span>
              <span className={state.health.status === "ok" ? "status--ok" : "status--bad"}>
                {state.health.status === "ok" ? t("health.statusOk") : t("health.statusDegraded")}
              </span>
            </li>
            <li className="status-list__item">
              <span>{t("health.workers")}</span>
              <span>{state.health.active_workers}</span>
            </li>
            <li className="status-list__item">
              <span>{t("health.queueLength")}</span>
              <span>{state.health.queue_length ?? t("health.unknown")}</span>
            </li>
          </ul>
        )}
      </section>
    </main>
  );
}
