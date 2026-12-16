/*
 * The Dashboard (P19 step 4): the system working at a glance. A health
 * strip from /health; the running crawl as a progress card; the last ten
 * crawls with their states and a chart of pages fetched; starting a crawl
 * (admin, the same rules as before); dead letters; a card per site. Only
 * the endpoints that existed before are read (/health, /sites, /crawls,
 * /crawls/{id}, /dlq, /stats/overview).
 */
import { useState } from "react";
import type { FormEvent } from "react";

import { ApiError, api } from "../api";
import type { CrawlSummary, DeadLetter, Health, Overview, SiteInfo } from "../api";
import { useAuth } from "../auth";
import { Waiting } from "../components";
import { useLoad } from "../hooks";
import type { Loaded } from "../hooks";
import { useI18n } from "../i18n";
import type { MessageKey } from "../i18n";
import { BarChart } from "../ui/BarChart";
import { Icon } from "../ui/icons";
import type { IconName } from "../ui/icons";
import { Badge, Button, ButtonLink, Card, EmptyState, Field, Input, PageHeader, Select, StatTile, Table } from "../ui/parts";
import {
  crawlProgress,
  deadLetterCount,
  durationOf,
  healthTiles,
  lastCrawlBySite,
  runningCrawls,
  stateSegments,
} from "./dashboardParts";
import type { HealthIn, HealthTile } from "./dashboardParts";

const REFRESH_MS = 5000;
const DLQ_LIMIT = 100;

function useDuration() {
  const { t, number } = useI18n();
  return (seconds: number) => {
    const { unit, n } = durationOf(seconds);
    return t(unit === "minutes" ? "crawls.minutes" : "crawls.seconds", { n: number(n) });
  };
}

/* --- health ---------------------------------------------------------------------------- */

const TILE_ICON: Record<string, IconName> = {
  "check.postgres": "layers",
  "check.rabbitmq": "inbox",
  "check.redis": "clock",
  queue: "list",
  workers: "user",
};

type I18n = ReturnType<typeof useI18n>;

function tileName(tile: HealthTile, t: I18n["t"], label: I18n["label"]) {
  if (tile.key.startsWith("check.")) return label("dash.health.names", tile.key.slice(6));
  if (tile.key.startsWith("pool.")) return t("dash.health.pool", { name: label("dash.health.pools", tile.key.slice(5)) });
  return label("dash.health.names", tile.key);
}

function HealthStrip() {
  const { t, label, number, date } = useI18n();
  const [result] = useLoad<Health>(() => api.health(), [], REFRESH_MS);
  return (
    <Card
      icon="check"
      tone="teal"
      title={t("health.heading")}
      action={
        result.state === "ready" ? (
          <Badge tone={result.data.status === "ok" ? "ok" : "bad"}>
            {result.data.status === "ok" ? t("health.statusOk") : t("health.statusDegraded")}
          </Badge>
        ) : undefined
      }
    >
      <Waiting result={result} />
      {result.state === "ready" && (
        <>
          <ul className="health-strip">
            {healthTiles(result.data as HealthIn).map((tile) => (
              <li key={tile.key} className={`health-tile health-tile--${tile.tone}`}>
                <span className="health-tile__icon">
                  <Icon name={TILE_ICON[tile.key] ?? "spark"} />
                </span>
                <span className="health-tile__name">{tileName(tile, t, label)}</span>
                <span className="health-tile__state">
                  <span className="health-tile__dot" aria-hidden="true" />
                  {t(`dash.health.tone.${tile.tone}`)}
                </span>
                <span className="health-tile__line" dir="auto">
                  {t(
                    `dash.health.lines.${tile.line}` as MessageKey,
                    Object.fromEntries(
                      Object.entries(tile.values).map(([key, value]) => [
                        key,
                        typeof value === "number" ? number(value) : value,
                      ]),
                    ),
                  )}
                </span>
              </li>
            ))}
          </ul>
          <p className="muted">
            {t("dash.health.notReported")} {t("health.updated", { time: date(new Date().toISOString()) })}
          </p>
        </>
      )}
    </Card>
  );
}

/* --- the state bar --------------------------------------------------------------------- */

function StateBar({ byState, compact }: { byState: Record<string, number>; compact?: boolean }) {
  const { label, number } = useI18n();
  const { total, segments } = stateSegments(byState);
  if (total === 0) {
    return <span className="muted">–</span>;
  }
  const summary = segments.map((segment) => `${label("states", segment.state)}: ${number(segment.count)}`).join(", ");
  return (
    <div className={compact ? "state-bar state-bar--compact" : "state-bar"}>
      <svg className="state-bar__svg" role="img" aria-label={summary} focusable="false">
        {segments.map((segment) => (
          <rect
            key={segment.state}
            className={`state-bar__part state--${segment.state}`}
            x={`${100 * segment.start}%`}
            width={`${100 * segment.share}%`}
            y="0"
            height="100%"
          >
            <title>{`${label("states", segment.state)}: ${number(segment.count)}`}</title>
          </rect>
        ))}
      </svg>
      {!compact && (
        <ul className="state-bar__legend">
          {segments.map((segment) => (
            <li key={segment.state}>
              <span className={`state-bar__swatch state--${segment.state}`} aria-hidden="true" />
              {label("states", segment.state)} <strong>{number(segment.count)}</strong>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/* --- crawls ---------------------------------------------------------------------------- */

function RunningCrawl({ crawl, siteName }: { crawl: CrawlSummary; siteName: string }) {
  const { t, label, number, date } = useI18n();
  const duration = useDuration();
  const progress = crawlProgress(crawl);
  return (
    <Card
      icon="spark"
      tone="warm"
      title={t("dash.running.title", { site: siteName, id: number(crawl.id) })}
      action={<Badge tone="warm">{label("statuses", crawl.status)}</Badge>}
    >
      <p className="running__figures">
        <strong className="running__percent">{t("results.pct", { n: number(progress.percent) })}</strong>{" "}
        {t("crawls.pages", { done: number(progress.finished), total: number(crawl.tasks) })}
        <span className="muted">
          {" · "}
          {label("modes", crawl.mode)} · {t("dash.running.since", { time: date(crawl.started_at) })} ·{" "}
          {duration(crawl.seconds)} · {t("dash.running.fetched", { n: number(crawl.fetches) })}
        </span>
      </p>
      <StateBar byState={crawl.by_state} />
      <p className="muted">{t("dash.running.refresh")}</p>
    </Card>
  );
}

function CrawlDetails({ crawlId }: { crawlId: number }) {
  const { t, number, date } = useI18n();
  const [result] = useLoad(() => api.crawl(crawlId), [crawlId], REFRESH_MS);

  if (result.state !== "ready") {
    return <Waiting result={result} />;
  }
  const crawl = result.data;
  return (
    <div className="crawl-details">
      <h3 className="crawl-details__title">{t("crawls.byState")}</h3>
      <StateBar byState={crawl.by_state} />
      <p className="muted">
        {t("dash.crawls.outcomes", {
          stored: number(crawl.by_outcome.stored ?? 0),
          fetches: number(crawl.fetches),
        })}
      </p>
      {crawl.failure_reason !== null && (
        <p className="notice notice--bad" dir="auto">
          {crawl.failure_reason}
        </p>
      )}
      <h3 className="crawl-details__title">{t("crawls.errors")}</h3>
      {crawl.recent_errors.length === 0 ? (
        <p className="muted">{t("crawls.noErrors")}</p>
      ) : (
        <Table>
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
                    (error.status_code === null ? t("app.none") : t("crawls.httpStatus", { code: error.status_code }))}
                </td>
                <td>{date(error.at)}</td>
              </tr>
            ))}
          </tbody>
        </Table>
      )}
    </div>
  );
}

function CrawlRow({ crawl, siteName }: { crawl: CrawlSummary; siteName: string }) {
  const { t, label, number, date } = useI18n();
  const duration = useDuration();
  const [open, setOpen] = useState(false);
  const progress = crawlProgress(crawl);
  return (
    <>
      <tr className={open ? "crawl-row crawl-row--open" : "crawl-row"}>
        <th scope="row">
          <button type="button" className="results__open" aria-expanded={open} onClick={() => setOpen(!open)}>
            <Icon name={open ? "chevronUp" : "chevronDown"} />
            <bdi>{number(crawl.id)}</bdi>
            <span className="visually-hidden">{open ? t("crawls.hide") : t("crawls.details")}</span>
          </button>
        </th>
        <td>
          {siteName}
          <br />
          <span className="muted">{label("modes", crawl.mode)}</span>
        </td>
        <td>
          <span className={`badge badge--${crawl.status}`}>{label("statuses", crawl.status)}</span>
          {crawl.capped && <span className="muted"> {t("crawls.capped")}</span>}
        </td>
        <td className="crawl-row__bar">
          <StateBar byState={crawl.by_state} compact />
          <span className="muted">
            {t("crawls.pages", { done: number(progress.finished), total: number(crawl.tasks) })}
          </span>
        </td>
        <td className="results__figure">{number(crawl.fetches)}</td>
        <td className="results__figure">{number(crawl.by_outcome.stored ?? 0)}</td>
        <td className={crawl.open_dead_letters > 0 ? "results__figure bad" : "results__figure"}>
          {number(crawl.open_dead_letters)}
        </td>
        <td>{date(crawl.started_at)}</td>
        <td className="results__figure">{duration(crawl.seconds)}</td>
      </tr>
      {open && (
        <tr className="results__detail">
          <td colSpan={9}>
            <CrawlDetails crawlId={crawl.id} />
          </td>
        </tr>
      )}
    </>
  );
}

function LastCrawls({ crawls, names }: { crawls: CrawlSummary[]; names: Map<string, string> }) {
  const { t, number } = useI18n();
  return (
    <Card icon="history" title={t("dash.crawls.title")}>
      {crawls.length === 0 ? (
        <EmptyState
          icon="history"
          title={t("crawls.empty")}
          text={t("dash.crawls.emptyNext")}
          action={
            <ButtonLink to="/search" variant="quiet" icon="search">
              {t("pages.browse")}
            </ButtonLink>
          }
        />
      ) : (
        <>
          <Table caption={t("dash.crawls.caption")}>
            <thead>
              <tr>
                <th scope="col">{t("crawls.id")}</th>
                <th scope="col">{t("crawls.site")}</th>
                <th scope="col">{t("crawls.status")}</th>
                <th scope="col">{t("dash.crawls.states")}</th>
                <th scope="col">{t("dash.crawls.fetched")}</th>
                <th scope="col">{t("crawls.stored")}</th>
                <th scope="col">{t("crawls.deadLetters")}</th>
                <th scope="col">{t("crawls.started")}</th>
                <th scope="col">{t("crawls.duration")}</th>
              </tr>
            </thead>
            <tbody>
              {crawls.map((crawl) => (
                <CrawlRow key={crawl.id} crawl={crawl} siteName={names.get(crawl.site) ?? crawl.site} />
              ))}
            </tbody>
          </Table>
          <h3 className="crawl-details__title">{t("dash.crawls.chart")}</h3>
          <BarChart
            title={t("dash.crawls.chart")}
            rows={[...crawls]
              .sort((a, b) => a.id - b.id)
              .map((crawl) => ({
                key: String(crawl.id),
                label: t("dash.crawls.chartLabel", { id: number(crawl.id), site: names.get(crawl.site) ?? crawl.site }),
                value: crawl.fetches,
              }))}
            format={(value) => number(value)}
            valueHeading={t("dash.crawls.fetched")}
          />
        </>
      )}
    </Card>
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
    <form className="start-crawl" onSubmit={submit}>
      <Field label={t("crawls.site")}>
        <Select required value={site} onChange={(event) => setSite(event.target.value)}>
          <option value="" disabled>
            {t("dash.start.choose")}
          </option>
          {crawlable.map((entry) => (
            <option key={entry.key} value={entry.key}>
              {entry.name}
            </option>
          ))}
        </Select>
      </Field>
      <Field label={t("crawls.mode")}>
        <Select value={mode} onChange={(event) => setMode(event.target.value)}>
          <option value="full">{t("modes.full")}</option>
          <option value="incremental">{t("modes.incremental")}</option>
        </Select>
      </Field>
      <Field label={t("crawls.maxPages")}>
        <Input type="number" min={1} value={maxPages} onChange={(event) => setMaxPages(event.target.value)} />
      </Field>
      <Button type="submit" variant="warm" icon="spark" disabled={working || site === ""}>
        {working ? t("crawls.starting") : t("crawls.startButton")}
      </Button>
      {message !== null && (
        <p className={message.bad ? "notice notice--bad" : "notice notice--ok"} role="status">
          {message.text}
        </p>
      )}
      <p className="muted start-crawl__help">{t("crawls.startHelp")}</p>
    </form>
  );
}

/* --- dead letters ---------------------------------------------------------------------- */

function DeadLetterTable({
  result,
  reload,
  reloadCrawls,
}: {
  result: Loaded<DeadLetter[] | null>;
  reload: () => void;
  reloadCrawls: () => void;
}) {
  const { t, number, date } = useI18n();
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

  if (result.state !== "ready") {
    return <Waiting result={result} />;
  }
  const letters = result.data ?? [];
  return (
    <>
      {message !== null && (
        <p className={message.bad ? "notice notice--bad" : "notice notice--ok"} role="status">
          {message.text}
        </p>
      )}
      {letters.length === 0 ? (
        <EmptyState
          icon="check"
          title={t("dlq.empty")}
          text={t("dash.dlq.emptyNext")}
          action={
            <ButtonLink to="/search" variant="quiet" icon="search">
              {t("pages.browse")}
            </ButtonLink>
          }
        />
      ) : (
        <Table>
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
            {letters.map((letter) => (
              <tr key={letter.id}>
                <td>{letter.site}</td>
                <td className="url" dir="ltr">
                  {letter.url}
                </td>
                <td dir="auto">{letter.last_error ?? t("app.none")}</td>
                <td>{number(letter.attempts)}</td>
                <td>{date(letter.failed_at)}</td>
                <td>
                  <Button variant="quiet" icon="history" disabled={busy !== null} onClick={() => void retry(letter)}>
                    {busy === letter.id ? t("dlq.retrying") : t("dlq.retry")}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </Table>
      )}
    </>
  );
}

/* --- sites ----------------------------------------------------------------------------- */

function SiteCards({
  sites,
  overview,
  crawls,
}: {
  sites: SiteInfo[];
  overview: Overview | null;
  crawls: CrawlSummary[];
}) {
  const { t, label, number, date } = useI18n();
  const last = lastCrawlBySite(crawls);
  const listings = new Map((overview?.sites ?? []).map((site) => [site.key, site.listings]));
  const ordered = [...sites].sort((a, b) => Number(a.test) - Number(b.test) || b.documents - a.documents);
  return (
    <Card icon="globe" title={t("dash.sites.title")}>
      <p className="muted">{t("dash.sites.intro")}</p>
      <ul className="site-cards">
        {ordered.map((site) => {
          const crawl = last.get(site.key);
          const count = listings.get(site.key);
          return (
            <li key={site.key} className={site.test ? "site-card site-card--test" : "site-card"}>
              <div className="site-card__head">
                <strong>{site.name}</strong>
                {site.test && <Badge tone="plain">{t("dash.sites.test")}</Badge>}
                {site.running_crawl_id !== null && (
                  <Badge tone="warm">{t("dash.sites.running", { id: number(site.running_crawl_id) })}</Badge>
                )}
              </div>
              <dl className="site-card__facts">
                <div>
                  <dt>{t("dash.sites.listings")}</dt>
                  <dd>{count === undefined ? "–" : number(count)}</dd>
                </div>
                <div>
                  <dt>{t("dash.sites.documents")}</dt>
                  <dd>{number(site.documents)}</dd>
                </div>
                <div>
                  <dt>{t("dash.sites.fetcher")}</dt>
                  <dd>{label("dash.sites.fetchers", site.fetcher)}</dd>
                </div>
                <div>
                  <dt>{t("dash.sites.last")}</dt>
                  <dd>
                    {crawl ? (
                      <>
                        {date(crawl.started_at)}{" "}
                        <span className={`badge badge--${crawl.status}`}>{label("statuses", crawl.status)}</span>
                      </>
                    ) : (
                      <span className="muted">{t("dash.sites.notRecent")}</span>
                    )}
                  </dd>
                </div>
              </dl>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}

/* --- the page -------------------------------------------------------------------------- */

export function Dashboard() {
  const { t, number } = useI18n();
  const { session } = useAuth();
  const isAdmin = session?.role === "admin";
  const [sites] = useLoad<SiteInfo[]>(() => api.sites(), [], REFRESH_MS);
  const [crawls, reloadCrawls] = useLoad<CrawlSummary[]>(() => api.crawls(), [], REFRESH_MS);
  const [overview] = useLoad<Overview>(() => api.overview(), []);
  const [letters, reloadLetters] = useLoad<DeadLetter[] | null>(
    () => (isAdmin ? api.deadLetters() : Promise.resolve(null)),
    [isAdmin],
    REFRESH_MS,
  );

  const names = new Map(sites.state === "ready" ? sites.data.map((site) => [site.key, site.name]) : []);
  const crawlList = crawls.state === "ready" ? crawls.data : [];
  const running = runningCrawls(crawlList);
  const dead = deadLetterCount(letters.state === "ready" ? letters.data : null, DLQ_LIMIT, crawlList);
  const deadKnown = isAdmin ? letters.state === "ready" : crawls.state === "ready";

  return (
    <div className="stack">
      <PageHeader
        icon="dashboard"
        title={t("nav.dashboard")}
        intro={t("pages.dashboard")}
        action={
          <ButtonLink to="/results" variant="quiet" icon="chart">
            {t("nav.results")}
          </ButtonLink>
        }
      />
      <HealthStrip />

      <section className="tiles" aria-label={t("dash.tiles.heading")}>
        <StatTile
          icon="history"
          label={t("dash.tiles.running")}
          value={crawls.state === "ready" ? running.length : null}
          tone="warm"
        />
        <StatTile
          icon="alert"
          label={t("dash.tiles.deadLetters")}
          value={deadKnown ? dead.n : null}
          hint={
            dead.fromCrawls
              ? t("dash.tiles.deadFromCrawls")
              : dead.atLimit
                ? t("dash.tiles.deadAtLimit", { n: number(DLQ_LIMIT) })
                : undefined
          }
          tone={dead.n > 0 ? "warm" : "teal"}
        />
        <StatTile
          icon="nodes"
          label={t("dash.tiles.listings")}
          value={overview.state === "ready" ? overview.data.listings : null}
          tone="blue"
        />
        <StatTile
          icon="globe"
          label={t("dash.tiles.sites")}
          value={sites.state === "ready" ? sites.data.filter((site) => !site.test).length : null}
          hint={
            sites.state === "ready"
              ? t("dash.tiles.testSites", { n: number(sites.data.filter((site) => site.test).length) })
              : undefined
          }
          tone="violet"
        />
      </section>

      {running.map((crawl) => (
        <RunningCrawl key={crawl.id} crawl={crawl} siteName={names.get(crawl.site) ?? crawl.site} />
      ))}
      {crawls.state === "ready" && running.length === 0 && <p className="notice">{t("dash.running.none")}</p>}

      <Card icon="spark" tone="warm" title={t("crawls.start")}>
          {isAdmin && sites.state === "ready" && <StartCrawl sites={sites.data} onStarted={reloadCrawls} />}
          {isAdmin && sites.state !== "ready" && <Waiting result={sites} />}
          {!isAdmin && <p className="muted">{t("crawls.adminOnly")}</p>}
      </Card>
      <Card icon="alert" title={t("dlq.heading")}>
          <p className="muted">{t("dlq.intro")}</p>
          {isAdmin ? (
            <DeadLetterTable result={letters} reload={reloadLetters} reloadCrawls={reloadCrawls} />
          ) : (
            <p className="notice">{t("dlq.adminOnly", { n: dead.n })}</p>
          )}
      </Card>

      {crawls.state === "ready" ? <LastCrawls crawls={crawlList} names={names} /> : <Waiting result={crawls} />}

      {sites.state === "ready" && (
        <SiteCards sites={sites.data} overview={overview.state === "ready" ? overview.data : null} crawls={crawlList} />
      )}
    </div>
  );
}
