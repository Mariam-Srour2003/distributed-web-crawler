import { useState } from "react";
import type { FormEvent } from "react";

import { ApiError, api } from "../api";
import type { CrawlSummary, DeadLetter, Health, SiteInfo } from "../api";
import { useAuth } from "../auth";
import { Waiting } from "../components";
import { useLoad } from "../hooks";
import { useI18n } from "../i18n";
import { ButtonLink, PageHeader } from "../ui/parts";

const REFRESH_MS = 5000;

function HealthCard() {
  const { t, number, date } = useI18n();
  const [result] = useLoad<Health>(() => api.health(), [], REFRESH_MS);

  return (
    <section className="card">
      <h2 className="card__title">{t("health.heading")}</h2>
      <Waiting result={result} />
      {result.state === "ready" && (
        <>
          <dl className="stats">
            <div className="stat">
              <dt className="stat__label">{t("health.status")}</dt>
              <dd className={result.data.status === "ok" ? "stat__value ok" : "stat__value bad"}>
                {result.data.status === "ok" ? t("health.statusOk") : t("health.statusDegraded")}
              </dd>
            </div>
            <div className="stat">
              <dt className="stat__label">{t("health.workers")}</dt>
              <dd className="stat__value">{number(result.data.active_workers)}</dd>
            </div>
            <div className="stat">
              <dt className="stat__label">{t("health.queueLength")}</dt>
              <dd className="stat__value">
                {result.data.queue_length === null
                  ? t("health.unknown")
                  : number(result.data.queue_length)}
              </dd>
            </div>
            {(["postgres", "redis", "rabbitmq"] as const).map((name) => (
              <div className="stat" key={name}>
                <dt className="stat__label">{t(`health.${name}`)}</dt>
                <dd className={result.data.checks[name]?.ok ? "stat__value ok" : "stat__value bad"}>
                  {result.data.checks[name]?.ok ? t("health.statusOk") : t("health.statusDegraded")}
                </dd>
              </div>
            ))}
          </dl>
          <p className="muted">
            {t("health.updated", { time: date(new Date().toISOString()) })}
          </p>
        </>
      )}
    </section>
  );
}

function StartCrawl({ sites, onStarted }: { sites: SiteInfo[]; onStarted: () => void }) {
  const { t } = useI18n();
  const crawlable = sites.filter((site) => site.can_crawl);
  const [site, setSite] = useState("");
  const [mode, setMode] = useState("full");
  const [maxPages, setMaxPages] = useState("");
  const [working, setWorking] = useState(false);
  const [message, setMessage] = useState<{ bad: boolean; text: string } | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setWorking(true);
    setMessage(null);
    try {
      const limit = maxPages.trim() === "" ? null : Number(maxPages);
      const started = await api.startCrawl(site, mode, limit);
      setMessage({ bad: false, text: t("crawls.startedOk", { id: started.crawl_id }) });
      onStarted();
    } catch (error) {
      const conflict = error instanceof ApiError && error.status === 409;
      setMessage({ bad: true, text: conflict ? t("crawls.alreadyRunning") : t("app.failed") });
    } finally {
      setWorking(false);
    }
  }

  return (
    <form className="form form--row" onSubmit={submit}>
      <label className="field">
        <span className="field__label">{t("crawls.site")}</span>
        <select
          className="input"
          required
          value={site}
          onChange={(event) => setSite(event.target.value)}
        >
          <option value="" />
          {crawlable.map((entry) => (
            <option key={entry.key} value={entry.key}>
              {entry.name}
            </option>
          ))}
        </select>
      </label>
      <label className="field">
        <span className="field__label">{t("crawls.mode")}</span>
        <select className="input" value={mode} onChange={(event) => setMode(event.target.value)}>
          <option value="full">{t("modes.full")}</option>
          <option value="incremental">{t("modes.incremental")}</option>
        </select>
      </label>
      <label className="field">
        <span className="field__label">{t("crawls.maxPages")}</span>
        <input
          className="input"
          type="number"
          min={1}
          value={maxPages}
          onChange={(event) => setMaxPages(event.target.value)}
        />
      </label>
      <button className="button" type="submit" disabled={working}>
        {working ? t("crawls.starting") : t("crawls.startButton")}
      </button>
      {message !== null && (
        <p className={message.bad ? "notice notice--bad" : "notice notice--ok"} role="status">
          {message.text}
        </p>
      )}
      <p className="muted form__help">{t("crawls.startHelp")}</p>
    </form>
  );
}

function CrawlDetails({ crawlId }: { crawlId: number }) {
  const { t, label, number, date } = useI18n();
  const [result] = useLoad(() => api.crawl(crawlId), [crawlId], REFRESH_MS);

  if (result.state !== "ready") {
    return <Waiting result={result} />;
  }
  const crawl = result.data;
  return (
    <div className="details">
      <h3 className="details__title">{t("crawls.byState")}</h3>
      <ul className="chips">
        {Object.entries(crawl.by_state).map(([state, count]) => (
          <li className="chip" key={state}>
            {label("states", state)}: {number(count)}
          </li>
        ))}
      </ul>
      {crawl.failure_reason !== null && (
        <p className="notice notice--bad" dir="auto">
          {crawl.failure_reason}
        </p>
      )}
      <h3 className="details__title">{t("crawls.errors")}</h3>
      {crawl.recent_errors.length === 0 ? (
        <p className="muted">{t("crawls.noErrors")}</p>
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>{t("dlq.url")}</th>
                <th>{t("crawls.errorWhat")}</th>
                <th>{t("crawls.errorWhen")}</th>
              </tr>
            </thead>
            <tbody>
              {crawl.recent_errors.map((error, index) => (
                <tr key={`${error.url}-${index}`}>
                  <td className="url" dir="ltr">
                    {error.url}
                  </td>
                  <td dir="auto">
                    {error.error ??
                      (error.status_code === null
                        ? t("app.none")
                        : t("crawls.httpStatus", { code: error.status_code }))}
                  </td>
                  <td>{date(error.at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function duration(seconds: number, t: ReturnType<typeof useI18n>["t"]): string {
  return seconds >= 120
    ? t("crawls.minutes", { n: Math.round(seconds / 60) })
    : t("crawls.seconds", { n: Math.round(seconds) });
}

function CrawlRow({ crawl, siteName }: { crawl: CrawlSummary; siteName: string }) {
  const { t, label, number, date } = useI18n();
  const [open, setOpen] = useState(false);
  const waiting = ["pending", "queued", "in_progress", "retry_wait"].reduce(
    (sum, state) => sum + (crawl.by_state[state] ?? 0),
    0,
  );
  const finished = crawl.tasks - waiting;
  const percent = crawl.tasks === 0 ? 0 : Math.round((finished / crawl.tasks) * 100);

  return (
    <>
      <tr>
        <td>{number(crawl.id)}</td>
        <td>{siteName}</td>
        <td>{label("modes", crawl.mode)}</td>
        <td>
          <span className={`badge badge--${crawl.status}`}>{label("statuses", crawl.status)}</span>
          {crawl.capped && <span className="muted"> {t("crawls.capped")}</span>}
        </td>
        <td>
          <progress className="progress" max={100} value={percent} />
          <span className="muted">
            {" "}
            {t("crawls.pages", { done: number(finished), total: number(crawl.tasks) })}
          </span>
        </td>
        <td>{number(crawl.by_outcome.stored ?? 0)}</td>
        <td className={crawl.open_dead_letters > 0 ? "bad" : undefined}>
          {number(crawl.open_dead_letters)}
        </td>
        <td>{date(crawl.started_at)}</td>
        <td>{duration(crawl.seconds, t)}</td>
        <td>
          <button
            className="button button--quiet"
            type="button"
            aria-expanded={open}
            onClick={() => setOpen(!open)}
          >
            {open ? t("crawls.hide") : t("crawls.details")}
          </button>
        </td>
      </tr>
      {open && (
        <tr>
          <td colSpan={10}>
            <CrawlDetails crawlId={crawl.id} />
          </td>
        </tr>
      )}
    </>
  );
}

function DeadLetters({ reloadCrawls }: { reloadCrawls: () => void }) {
  const { t, number, date } = useI18n();
  const [result, reload] = useLoad<DeadLetter[]>(() => api.deadLetters(), [], REFRESH_MS);
  const [busy, setBusy] = useState<number | null>(null);
  const [message, setMessage] = useState<{ bad: boolean; text: string } | null>(null);

  async function retry(letter: DeadLetter) {
    setBusy(letter.id);
    setMessage(null);
    try {
      await api.retryDeadLetter(letter.id);
      setMessage({ bad: false, text: t("dlq.retried") });
    } catch (error) {
      const conflict = error instanceof ApiError && error.status === 409;
      setMessage({ bad: true, text: conflict ? t("dlq.alreadyRetried") : t("app.failed") });
    } finally {
      setBusy(null);
      reload();
      reloadCrawls();
    }
  }

  return (
    <>
      <Waiting result={result} />
      {message !== null && (
        <p className={message.bad ? "notice notice--bad" : "notice notice--ok"} role="status">
          {message.text}
        </p>
      )}
      {result.state === "ready" && result.data.length === 0 && (
        <p className="muted">{t("dlq.empty")}</p>
      )}
      {result.state === "ready" && result.data.length > 0 && (
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>{t("dlq.site")}</th>
                <th>{t("dlq.url")}</th>
                <th>{t("dlq.reason")}</th>
                <th>{t("dlq.attempts")}</th>
                <th>{t("dlq.failedAt")}</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {result.data.map((letter) => (
                <tr key={letter.id}>
                  <td>{letter.site}</td>
                  <td className="url" dir="ltr">
                    {letter.url}
                  </td>
                  <td dir="auto">{letter.last_error ?? t("app.none")}</td>
                  <td>{number(letter.attempts)}</td>
                  <td>{date(letter.failed_at)}</td>
                  <td>
                    <button
                      className="button"
                      type="button"
                      disabled={busy !== null}
                      onClick={() => void retry(letter)}
                    >
                      {busy === letter.id ? t("dlq.retrying") : t("dlq.retry")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

export function Dashboard() {
  const { t } = useI18n();
  const { session } = useAuth();
  const isAdmin = session?.role === "admin";
  const [sites] = useLoad<SiteInfo[]>(() => api.sites(), [], REFRESH_MS);
  const [crawls, reloadCrawls] = useLoad<CrawlSummary[]>(() => api.crawls(), [], REFRESH_MS);

  const names = new Map(
    sites.state === "ready" ? sites.data.map((site) => [site.key, site.name]) : [],
  );
  const openLetters =
    crawls.state === "ready"
      ? crawls.data.reduce((sum, crawl) => sum + crawl.open_dead_letters, 0)
      : 0;

  return (
    <div className="stack">
      <PageHeader
        icon="dashboard"
        title={t("nav.dashboard")}
        intro={t("pages.dashboard")}
        action={
          <ButtonLink to="/search" variant="quiet" icon="search">
            {t("pages.browse")}
          </ButtonLink>
        }
      />
      <HealthCard />

      <section className="card">
        <h2 className="card__title">{t("crawls.heading")}</h2>
        {isAdmin && sites.state === "ready" && (
          <>
            <h3 className="details__title">{t("crawls.start")}</h3>
            <StartCrawl sites={sites.data} onStarted={reloadCrawls} />
          </>
        )}
        {!isAdmin && <p className="muted">{t("crawls.adminOnly")}</p>}
        <Waiting result={crawls} />
        {crawls.state === "ready" && crawls.data.length === 0 && (
          <p className="muted">{t("crawls.empty")}</p>
        )}
        {crawls.state === "ready" && crawls.data.length > 0 && (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>{t("crawls.id")}</th>
                  <th>{t("crawls.site")}</th>
                  <th>{t("crawls.mode")}</th>
                  <th>{t("crawls.status")}</th>
                  <th>{t("crawls.progress")}</th>
                  <th>{t("crawls.stored")}</th>
                  <th>{t("crawls.deadLetters")}</th>
                  <th>{t("crawls.started")}</th>
                  <th>{t("crawls.duration")}</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {crawls.data.map((crawl) => (
                  <CrawlRow
                    key={crawl.id}
                    crawl={crawl}
                    siteName={names.get(crawl.site) ?? crawl.site}
                  />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <section className="card">
        <h2 className="card__title">{t("dlq.heading")}</h2>
        <p className="muted">{t("dlq.intro")}</p>
        {isAdmin ? (
          <DeadLetters reloadCrawls={reloadCrawls} />
        ) : (
          <p className="notice">{t("dlq.adminOnly", { n: openLetters })}</p>
        )}
      </section>
    </div>
  );
}
