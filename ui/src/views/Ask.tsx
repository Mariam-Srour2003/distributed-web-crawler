/*
 * The Ask page (P14, redesigned in P19 step 2).
 *
 * One answer (`?id=`) or RAG and GraphRAG side by side (`?rag=&graph=`):
 * two ordinary `/ask` jobs, each filling in as it arrives. Above a
 * comparison, a strip computed from the two stored results (no model).
 * A citation chip opens a side panel with the cited passage, the cited
 * words marked, and the listing's facts. In graph mode the answer's path
 * is drawn small. While a job waits, the page shows the steps the API
 * reports; a refusal is a calm card that says why and what to try.
 */
import { Suspense, lazy, useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import { api } from "../api";
import type { AskJob, AskResult, AskSource, DocumentDetail, SiteInfo } from "../api";
import { useLoad } from "../hooks";
import type { Loaded } from "../hooks";
import { useI18n } from "../i18n";
import { Icon } from "../ui/icons";
import { Badge, Button, ButtonLink, EmptyState, ErrorMessage, PageHeader, Skeleton } from "../ui/parts";
import { QuestionBox } from "../ui/QuestionBox";
import { answerParts, isFinished, refusalKey } from "./askParts";
import { sendQuestion, useRemembered } from "./askSend";
import {
  compare,
  failureKind,
  markedPassage,
  priceAsGiven,
  readAddress,
  readFacts,
  secondsSince,
  waitReason,
  waitSteps,
  rephraseKey,
  whatToTry,
} from "./compareParts";
import type { AskChoice, AskMode, Cited, Comparison } from "./compareParts";
import { pathDrawing, pathTarget, sourcesFromKey } from "./graphParts";

const GraphCanvas = lazy(() => import("./GraphCanvas"));

const POLL_MS = 1000;

/** A question's job, asked for again every second until it is done or dead. */
function useAskJob(id: number | null): Loaded<AskJob> | null {
  const [finished, setFinished] = useState(false);
  useEffect(() => setFinished(false), [id]);
  const [result] = useLoad<AskJob | null>(
    async () => {
      if (id === null) {
        return null;
      }
      const job = await api.askJob(id);
      if (isFinished(job.state)) {
        setFinished(true);
      }
      return job;
    },
    [id],
    finished || id === null ? undefined : POLL_MS,
  );
  if (id === null) {
    return null;
  }
  if (result.state === "ready") {
    return result.data === null ? { state: "loading" } : { state: "ready", data: result.data };
  }
  return result;
}

/** The time now, every second while `running`. */
function useNow(running: boolean): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!running) {
      return undefined;
    }
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, [running]);
  return now;
}

/** Sends a question again (another mode, all sites…) and opens its answer. */
function useAskAgain(): [(question: string, choice: AskChoice, site: string) => void, boolean] {
  const navigate = useNavigate();
  const [, rememberQuestion] = useRemembered();
  const [sending, setSending] = useState(false);
  const send = (question: string, choice: AskChoice, site: string) => {
    setSending(true);
    sendQuestion(question, choice, site).then(
      (address) => {
        rememberQuestion(question, choice, address);
        setSending(false);
        navigate(address);
      },
      () => setSending(false),
    );
  };
  return [send, sending];
}

function modeOf(job: AskJob): AskMode {
  return job.mode === "graph" ? "graph" : "rag";
}

function seconds(value: number | null | undefined): number {
  return Math.round((value ?? 0) * 10) / 10;
}

/* --- waiting ----------------------------------------------------------------- */

function Wait({ job, otherState }: { job: AskJob; otherState: string | null }) {
  const { t, number } = useI18n();
  const now = useNow(true);
  const reason = waitReason(job.state, otherState);
  return (
    <div className="wait" role="status" aria-live="polite">
      <ol className="wait__steps">
        {waitSteps(job.state, job.attempts).map((step) => (
          <li key={step.key} className={`wait__step wait__step--${step.state}`}>
            <span className="wait__dot" aria-hidden="true">
              {step.state === "passed" && <Icon name="check" />}
            </span>
            <span>{t(`ask.wait.steps.${step.key}`)}</span>
          </li>
        ))}
      </ol>
      <p className="wait__line">
        <Icon name="clock" />
        <span>{t("ask.wait.seconds", { n: number(secondsSince(job.created_at, now)) })}</span>
        {reason !== null && <span className="muted">{t(`ask.wait.reason.${reason}`, { n: number(job.attempts) })}</span>}
      </p>
      <Skeleton lines={4} />
    </div>
  );
}

/* --- a dead job ----------------------------------------------------------------- */

function Failed({ job, onAgain, sending }: { job: AskJob; onAgain: () => void; sending: boolean }) {
  const { t, number } = useI18n();
  const kind = failureKind(job.last_error);
  return (
    <div className="answer-state answer-state--bad" role="alert">
      <Icon name="alert" large />
      <div>
        <p className="answer-state__title">{t("ask.failed.title")}</p>
        <p>{t(`ask.failed.${kind}`, { n: number(job.attempts) })}</p>
        <Button variant="warm" icon="spark" onClick={onAgain} disabled={sending}>
          {t("ask.failed.again")}
        </Button>
      </div>
    </div>
  );
}

/* --- a refusal ------------------------------------------------------------------- */

function Refusal({
  job,
  inComparison,
  onAsk,
  sending,
}: {
  job: AskJob;
  inComparison: boolean;
  onAsk: (choice: AskChoice, site: string) => void;
  sending: boolean;
}) {
  const { t } = useI18n();
  const result = job.result as AskResult;
  const mode = modeOf(job);
  const filtered = job.sites.length === 1;
  const tries = whatToTry(mode, filtered, inComparison);
  const site = filtered ? job.sites[0] : "";
  return (
    <div className="answer-state" role="status">
      <Icon name="inbox" large />
      <div>
        <p className="answer-state__title">{t("ask.refusalCard.title")}</p>
        <p>{t(refusalKey(result.refusal))}</p>
        <p className="answer-state__try">{t("ask.refusalCard.try")}</p>
        <div className="answer-state__actions">
          {tries.includes("otherMode") && (
            <Button variant="quiet" icon="arrow" disabled={sending} onClick={() => onAsk(mode === "rag" ? "graph" : "rag", site)}>
              {t(mode === "rag" ? "ask.refusalCard.inGraph" : "ask.refusalCard.inRag")}
            </Button>
          )}
          {tries.includes("allSites") && (
            <Button variant="quiet" icon="globe" disabled={sending} onClick={() => onAsk(mode, "")}>
              {t("ask.refusalCard.allSites")}
            </Button>
          )}
        </div>
        <p className="muted">{t(`ask.refusalCard.${rephraseKey(tries)}`)}</p>
      </div>
    </div>
  );
}

/* --- the answer ---------------------------------------------------------------- */

function AnswerText({
  result,
  onOpen,
  onHover,
}: {
  result: AskResult;
  onOpen: (n: number) => void;
  onHover: (n: number | null) => void;
}) {
  const { t } = useI18n();
  const byNumber = new Map(result.sources.map((source) => [source.n, source]));
  const warnings = result.figure_warnings ?? [];
  return (
    <>
      {warnings.length > 0 && (
        <p className="notice notice--bad" role="alert" dir="auto">
          {t("ask.figureWarning", { figures: warnings.map((item) => item.figure).join(", ") })}
        </p>
      )}
      <p className="answer__text" dir="auto">
        {answerParts(result.answer ?? "", result.citations).map((part, index) =>
          part.kind === "text" ? (
            <span key={index}>{part.text}</span>
          ) : (
            <button
              key={index}
              type="button"
              className="cite-chip"
              aria-label={t("ask.cite", { n: part.n, title: byNumber.get(part.n)?.title ?? "" })}
              onClick={() => onOpen(part.n)}
              onMouseEnter={() => onHover(part.n)}
              onMouseLeave={() => onHover(null)}
              onFocus={() => onHover(part.n)}
              onBlur={() => onHover(null)}
            >
              {part.n}
            </button>
          ),
        )}
      </p>
    </>
  );
}

function SourceCard({
  source,
  siteName,
  lit,
  cited,
  onOpen,
}: {
  source: AskSource;
  siteName: string;
  lit: boolean;
  cited: boolean;
  onOpen?: () => void;
}) {
  const { t } = useI18n();
  return (
    <li className={["source-card", lit && "source-card--lit"].filter(Boolean).join(" ")} id={`source-${source.chunk_id}`}>
      <div className="source-card__top">
        <span className="source-card__n">{source.n}</span>
        <Badge tone="blue">{siteName}</Badge>
        {source.found_by !== undefined && (
          <Badge tone={source.found_by.includes("graph") ? "violet" : "plain"}>
            {t(source.found_by.includes("graph") ? "ask.path.byGraph" : "ask.path.byText")}
          </Badge>
        )}
      </div>
      <h4 className="source-card__title" dir="auto">
        <Link to={`/documents/${source.document_id}`}>{source.title}</Link>
      </h4>
      <p className="source-card__excerpt" dir="auto">
        {source.excerpt}
      </p>
      <div className="source-card__actions">
        {cited && onOpen && (
          <Button variant="quiet" icon="layers" onClick={onOpen}>
            {t("ask.panel.open")}
          </Button>
        )}
        <a className="source-card__url" href={source.url} target="_blank" rel="noreferrer noopener">
          <Icon name="external" />
          {t("ask.panel.onSite")}
        </a>
      </div>
    </li>
  );
}

function Sources({
  result,
  siteNames,
  lit,
  onOpen,
}: {
  result: AskResult;
  siteNames: Map<string, string>;
  lit: number | null;
  onOpen: (n: number) => void;
}) {
  const { t, number } = useI18n();
  const answered = result.status === "answered";
  const order = answered ? [...new Set(result.citations)] : [];
  const byNumber = new Map(result.sources.map((source) => [source.n, source]));
  const cited = order.map((n) => byNumber.get(n)).filter((source): source is AskSource => source !== undefined);
  const others = result.sources.filter((source) => !order.includes(source.n));
  const name = (source: AskSource) => siteNames.get(source.site_key) ?? source.site_key;
  return (
    <>
      {cited.length > 0 && (
        <section className="answer__sources">
          <h3 className="answer__subhead">{t("ask.citations")}</h3>
          <ul className="source-list">
            {cited.map((source) => (
              <SourceCard
                key={source.n}
                source={source}
                siteName={name(source)}
                lit={lit === source.n}
                cited
                onOpen={() => onOpen(source.n)}
              />
            ))}
          </ul>
        </section>
      )}
      {others.length > 0 && (
        <details className="details">
          <summary className="details__title">
            {t(cited.length > 0 ? "ask.otherSources" : "ask.consulted", { n: number(others.length) })}
          </summary>
          <ul className="source-list">
            {others.map((source) => (
              <SourceCard key={source.n} source={source} siteName={name(source)} lit={false} cited={false} />
            ))}
          </ul>
        </details>
      )}
    </>
  );
}

/** Graph mode: the path drawn small, then the same path in words. */
function Path({ result }: { result: AskResult }) {
  const { t, number, language } = useI18n();
  const navigate = useNavigate();
  const path = result.graph;
  const drawing = useMemo(
    () => (path ? pathDrawing(path.entities, result.sources, result.citations, language, 30, path.steps) : null),
    [path, result.sources, result.citations, language],
  );
  if (path === undefined || drawing === null) {
    return null;
  }
  const anchor = path.entities.find((entity) => entity.role === "anchor") ?? path.entities[0];
  return (
    <section className="answer__path">
      <div className="answer__path-head">
        <h3 className="answer__subhead">{t("ask.path.heading")}</h3>
        {anchor && (
          <ButtonLink to={`/graph?node=${anchor.node_id}`} variant="quiet" icon="graph">
            {t("ask.path.open")}
          </ButtonLink>
        )}
      </div>
      <p className="muted">{t(sourcesFromKey(path.sources_from) as "ask.path.from.graph")}</p>
      {drawing.nodes.length > 1 && (
        <Suspense fallback={<Skeleton lines={4} />}>
          <GraphCanvas
            compact
            drawing={drawing}
            label={t("ask.path.drawn", { n: number(drawing.nodes.length) })}
            onNode={(id) => {
              const target = pathTarget(id);
              if (target?.kind === "node") {
                navigate(`/graph?node=${target.id}`);
              } else if (target?.kind === "listing") {
                navigate(`/documents/${target.id}`);
              }
            }}
            onEdge={() => undefined}
          />
        </Suspense>
      )}
      {drawing.capped && <p className="muted">{t("ask.path.capped", { n: number(drawing.nodes.length) })}</p>}
      <details className="details">
        <summary className="details__title">{t("ask.path.inWords")}</summary>
        {path.entities.length > 0 && (
          <ul className="chips">
            {path.entities.map((entity) => (
              <li key={entity.node_id} className="chip">
                <Link to={`/graph?node=${entity.node_id}`}>
                  <span dir="auto">{entity.name}</span>
                </Link>{" "}
                <span className="muted">
                  {entity.type} · {entity.role}
                </span>
              </li>
            ))}
          </ul>
        )}
        {path.steps.length > 0 && (
          <ol>
            {path.steps.map((step, index) => (
              <li key={index} dir="auto">
                <span dir="ltr" className="strong">
                  {step.edge}
                </span>
                {step.from !== undefined && ` · ${step.from} → ${step.to ?? ""}`}
                {step.listings !== undefined && ` · ${t("ask.path.listings", { n: number(step.listings) })}`}
                {step.why !== undefined && <span className="muted"> ({step.why})</span>}
              </li>
            ))}
          </ol>
        )}
        {path.notes.map((note, index) => (
          <p key={index} className="muted">
            {note}
          </p>
        ))}
      </details>
    </section>
  );
}

/** The details that were on the page before, folded. */
function HowMade({ job, siteNames }: { job: AskJob; siteNames: Map<string, string> }) {
  const { t, number } = useI18n();
  const result = job.result as AskResult;
  return (
    <details className="details">
      <summary className="details__title">{t("ask.how.heading")}</summary>
      <dl className="how">
        <dt>{t("ask.how.total")}</dt>
        <dd>{t("ask.how.seconds", { n: number(seconds(job.seconds)) })}</dd>
        {Object.entries(result.seconds ?? {}).map(([step, value]) => (
          <div key={step} className="how__row">
            <dt>{t("ask.how.step", { step })}</dt>
            <dd>{t("ask.how.seconds", { n: number(seconds(value)) })}</dd>
          </div>
        ))}
        <dt>{t("ask.how.model")}</dt>
        <dd>{result.model ?? t("ask.how.noModel")}</dd>
        <dt>{t("ask.how.prompt")}</dt>
        <dd dir="ltr">{result.prompt}</dd>
        <dt>{t("ask.how.setting")}</dt>
        <dd>{result.setting}</dd>
        <dt>{t("ask.how.sites")}</dt>
        <dd>{job.sites.map((key) => siteNames.get(key) ?? key).join(" · ")}</dd>
      </dl>
      {result.sources.length > 0 && (
        <ul className="how__sources">
          {result.sources.map((source) => (
            <li key={source.n} dir="auto">
              <span className="strong">[{source.n}]</span> {source.title}
              <span className="muted">
                {" · "}
                {source.found_by === undefined
                  ? t("ask.path.byText")
                  : t(source.found_by.includes("graph") ? "ask.path.byGraph" : "ask.path.byText")}
                {" · "}
                {t("ask.scores", {
                  rrf: source.rrf_score.toFixed(4),
                  keyword: source.keyword_position === null ? t("app.none") : `#${number(source.keyword_position)}`,
                  vector: source.vector_position === null ? t("app.none") : `#${number(source.vector_position)}`,
                })}
              </span>
            </li>
          ))}
        </ul>
      )}
    </details>
  );
}

/* --- the citation panel --------------------------------------------------------- */

function CitationPanel({
  source,
  answer,
  siteName,
  onClose,
}: {
  source: AskSource;
  answer: string;
  siteName: string;
  onClose: () => void;
}) {
  const { t, number, label } = useI18n();
  const panel = useRef<HTMLElement>(null);
  const [document] = useLoad<DocumentDetail>(() => api.document(source.document_id, null), [source.document_id]);
  const facts = readFacts(source.fields);
  const passage = markedPassage(source.excerpt, answer, source.n, source.graph ?? []);

  const closing = useRef(onClose);
  closing.current = onClose;
  // Focus moves into the panel when it opens, Escape closes it, and focus
  // goes back to the citation chip that opened it.
  useEffect(() => {
    const opener = window.document.activeElement as HTMLElement | null;
    panel.current?.focus();
    const close = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        closing.current();
      }
    };
    window.addEventListener("keydown", close);
    return () => {
      window.removeEventListener("keydown", close);
      opener?.focus();
    };
  }, [source.n]);

  const detail = document.state === "ready" ? document.data : null;
  const price = priceAsGiven(detail?.fields);
  const type = detail?.property_type ?? facts.type ?? null;
  const place = detail?.location_text ?? facts.place ?? null;
  // Drawn at the end of the page (a portal): inside an answer column, the
  // column's entrance animation would hold it inside the column.
  return createPortal(
    <aside ref={panel} className="cite-panel" tabIndex={-1} aria-labelledby="cite-panel-title">
      <div className="cite-panel__head">
        <span className="source-card__n">{source.n}</span>
        <h2 id="cite-panel-title" className="cite-panel__title" dir="auto">
          {source.title}
        </h2>
        <Button variant="quiet" icon="close" aria-label={t("ask.panel.close")} onClick={onClose} />
      </div>
      <div className="cite-panel__badges">
        <Badge tone="blue">{siteName}</Badge>
        {type && <Badge tone="teal">{label("types", type)}</Badge>}
      </div>
      <dl className="cite-panel__facts">
        <dt>{t("ask.panel.price")}</dt>
        <dd>
          {price === null
            ? facts.price ?? (document.state === "loading" ? "…" : t("search.noPrice"))
            : t("ask.panel.priceValue", {
                amount: number(price.amount),
                currency: price.currency,
                period: price.period === "" ? t("ask.panel.noPeriod") : label("periods", price.period),
              })}
        </dd>
        {place && (
          <>
            <dt>{t("ask.panel.place")}</dt>
            <dd dir="auto">{place}</dd>
          </>
        )}
        {detail?.area_m2 != null && (
          <>
            <dt>{t("ask.panel.area")}</dt>
            <dd>{t("search.area", { n: number(detail.area_m2) })}</dd>
          </>
        )}
        {detail?.bedrooms != null && (
          <>
            <dt>{t("ask.panel.bedrooms")}</dt>
            <dd>{number(detail.bedrooms)}</dd>
          </>
        )}
      </dl>
      <h3 className="answer__subhead">{t("ask.panel.passage")}</h3>
      <p className="cite-panel__passage" dir="auto">
        {passage.map((part, index) => (part.marked ? <mark key={index}>{part.text}</mark> : <span key={index}>{part.text}</span>))}
      </p>
      <p className="muted">{t("ask.panel.marked")}</p>
      <div className="cite-panel__links">
        <ButtonLink to={`/documents/${source.document_id}`} icon="building">
          {t("ask.panel.listing")}
        </ButtonLink>
        <a className="button button--quiet" href={source.url} target="_blank" rel="noreferrer noopener">
          <Icon name="external" />
          {t("ask.panel.onSite")}
        </a>
      </div>
    </aside>,
    window.document.body,
  );
}

/* --- one answer column ---------------------------------------------------------- */

function AnswerColumn({
  loaded,
  mode,
  otherState,
  inComparison,
  siteNames,
}: {
  loaded: Loaded<AskJob>;
  mode: AskMode;
  otherState: string | null;
  inComparison: boolean;
  siteNames: Map<string, string>;
}) {
  const { t } = useI18n();
  const [open, setOpen] = useState<number | null>(null);
  const [lit, setLit] = useState<number | null>(null);
  const [askAgain, sending] = useAskAgain();

  const head = (job: AskJob | null) => (
    <header className="answer__head">
      <Badge tone={mode === "graph" ? "violet" : "teal"}>{t(mode === "graph" ? "home.modeGraph" : "home.modeRag")}</Badge>
      <span className="muted">{t(mode === "graph" ? "ask.modes.graph" : "ask.modes.rag")}</span>
      {job && job.state === "done" && job.result && (
        <Badge tone={job.result.status === "answered" ? "ok" : "warm"}>
          {t(job.result.status === "answered" ? "ask.compare.answered" : "ask.compare.refused")}
        </Badge>
      )}
    </header>
  );

  if (loaded.state === "loading") {
    return (
      <article className="answer">
        {head(null)}
        <Skeleton lines={5} />
      </article>
    );
  }
  if (loaded.state === "error") {
    return (
      <article className="answer">
        {head(null)}
        {loaded.status === 404 ? (
          <EmptyState
            title={t("ask.missing.title")}
            text={t("ask.missing.text")}
            action={
              <ButtonLink to="/ask" icon="spark">
                {t("pages.newQuestion")}
              </ButtonLink>
            }
          />
        ) : (
          <ErrorMessage status={loaded.status} />
        )}
      </article>
    );
  }

  const job = loaded.data;
  const result = job.result;
  const site = job.sites.length === 1 ? job.sites[0] : "";
  const openSource = open === null ? undefined : result?.sources.find((source) => source.n === open);
  return (
    <article className="answer">
      {head(job)}
      {!inComparison && (
        <p className="answer__question" dir="auto">
          {job.question}
        </p>
      )}
      {!isFinished(job.state) && <Wait job={job} otherState={otherState} />}
      {job.state === "dead" && <Failed job={job} sending={sending} onAgain={() => askAgain(job.question, mode, site)} />}
      {job.state === "done" && result !== null && (
        <>
          {result.status === "refused" ? (
            <Refusal
              job={job}
              inComparison={inComparison}
              sending={sending}
              onAsk={(choice, nextSite) => askAgain(job.question, choice, nextSite)}
            />
          ) : (
            <AnswerText result={result} onOpen={setOpen} onHover={setLit} />
          )}
          <Path result={result} />
          <Sources result={result} siteNames={siteNames} lit={lit ?? open} onOpen={setOpen} />
          <HowMade job={job} siteNames={siteNames} />
        </>
      )}
      {openSource !== undefined && result !== null && (
        <CitationPanel
          source={openSource}
          answer={result.answer ?? ""}
          siteName={siteNames.get(openSource.site_key) ?? openSource.site_key}
          onClose={() => setOpen(null)}
        />
      )}
    </article>
  );
}

/* --- the comparison strip ------------------------------------------------------- */

function CitedList({ items, tone }: { items: Cited[]; tone: "teal" | "violet" | "warm" }) {
  const { t } = useI18n();
  if (items.length === 0) {
    return <p className="muted">{t("app.none")}</p>;
  }
  return (
    <ul className="strip__listings">
      {items.map((item) => (
        <li key={item.document_id} className={`strip__listing strip__listing--${tone}`} dir="auto">
          <Link to={`/documents/${item.document_id}`}>{item.title}</Link>
        </li>
      ))}
    </ul>
  );
}

function Strip({ comparison }: { comparison: Comparison }) {
  const { t, number } = useI18n();
  const cell = (side: Comparison["rag"]) => (
    <>
      <dd>
        <Badge tone={side.outcome === "answered" ? "ok" : side.outcome === "waiting" ? "plain" : side.outcome === "failed" ? "bad" : "warm"}>
          {t(`ask.compare.${side.outcome}`)}
        </Badge>
      </dd>
      <dd>{side.seconds === null ? "…" : t("ask.how.seconds", { n: number(seconds(side.seconds)) })}</dd>
      <dd>{side.outcome === "waiting" ? "…" : number(side.sources)}</dd>
      <dd>{side.outcome === "waiting" ? "…" : number(side.cited)}</dd>
    </>
  );
  return (
    <section className="strip" aria-label={t("ask.compare.heading")}>
      <div className="strip__head">
        <Icon name="compare" />
        <h2 className="strip__title">{t("ask.compare.heading")}</h2>
        <span className="muted">{t(comparison.final ? "ask.compare.final" : "ask.compare.filling")}</span>
      </div>
      <div className="strip__table">
        <dl className="strip__col strip__col--labels">
          <dt>&nbsp;</dt>
          <dd>{t("ask.compare.outcome")}</dd>
          <dd>{t("ask.compare.seconds")}</dd>
          <dd>{t("ask.compare.sources")}</dd>
          <dd>{t("ask.compare.cited")}</dd>
        </dl>
        <dl className="strip__col">
          <dt>{t("home.modeRag")}</dt>
          {cell(comparison.rag)}
        </dl>
        <dl className="strip__col">
          <dt>{t("home.modeGraph")}</dt>
          {cell(comparison.graph)}
        </dl>
      </div>
      <div className="strip__sets">
        <div>
          <h3 className="strip__set-title">{t("ask.compare.both", { n: number(comparison.both.length) })}</h3>
          <CitedList items={comparison.both} tone="teal" />
        </div>
        <div>
          <h3 className="strip__set-title">{t("ask.compare.onlyRag", { n: number(comparison.onlyRag.length) })}</h3>
          <CitedList items={comparison.onlyRag} tone="warm" />
        </div>
        <div>
          <h3 className="strip__set-title">{t("ask.compare.onlyGraph", { n: number(comparison.onlyGraph.length) })}</h3>
          <CitedList items={comparison.onlyGraph} tone="violet" />
        </div>
      </div>
      <p className="muted">{t("ask.compare.computed")}</p>
    </section>
  );
}

/* --- the questions asked before --------------------------------------------------- */

function Recent() {
  const { t, date } = useI18n();
  const [list] = useRemembered();
  if (list.length === 0) {
    return null;
  }
  return (
    <div className="recent">
      <h2 className="recent__title">
        <Icon name="history" />
        {t("ask.recent.heading")}
      </h2>
      <ul className="recent__list">
        {list.map((item) => (
          <li key={item.address}>
            <Link className="recent__item" to={item.address}>
              <Badge tone={item.choice === "graph" ? "violet" : item.choice === "both" ? "warm" : "teal"}>
                {t(item.choice === "both" ? "ask.both.label" : item.choice === "graph" ? "home.modeGraph" : "home.modeRag")}
              </Badge>
              <span className="recent__question" dir="auto">
                {item.question}
              </span>
              <span className="muted">{date(item.at)}</span>
            </Link>
          </li>
        ))}
      </ul>
      <p className="muted">{t("ask.recent.note")}</p>
    </div>
  );
}

/* --- the page ------------------------------------------------------------------- */

export function Ask() {
  const { t } = useI18n();
  const [params] = useSearchParams();
  const address = readAddress(params);
  const [sites] = useLoad<SiteInfo[]>(() => api.sites(), []);
  const siteNames = new Map(sites.state === "ready" ? sites.data.map((site) => [site.key, site.name]) : []);

  const firstId = address.kind === "both" ? address.rag : address.kind === "one" ? address.id : null;
  const first = useAskJob(firstId);
  const second = useAskJob(address.kind === "both" ? address.graph : null);
  const firstJob = first?.state === "ready" ? first.data : null;
  const secondJob = second?.state === "ready" ? second.data : null;
  const key = address.kind === "both" ? `${address.rag}-${address.graph}` : String(firstId ?? "");

  return (
    <div className="stack">
      <PageHeader
        icon="ask"
        title={t("ask.heading")}
        intro={t("pages.ask")}
        action={
          address.kind !== "none" && (
            <ButtonLink to="/ask" variant="warm" icon="spark">
              {t("pages.newQuestion")}
            </ButtonLink>
          )
        }
      />
      <section className="card card--warm ask-top">
        <QuestionBox
          // A search's words ("Ask this as a question") fill the box; nothing is sent until asked.
          key={params.get("q") ?? ""}
          withSite
          initialQuestion={(params.get("q") ?? "").slice(0, 500)}
          initialChoice={address.kind === "both" ? "both" : "rag"}
        />
        <Recent />
      </section>

      {address.kind === "one" && first !== null && (
        <AnswerColumn
          key={key}
          loaded={first}
          mode={firstJob ? modeOf(firstJob) : "rag"}
          otherState={null}
          inComparison={false}
          siteNames={siteNames}
        />
      )}

      {address.kind === "both" && first !== null && second !== null && (
        <>
          <p className="ask-compare__question" dir="auto">
            {firstJob?.question ?? secondJob?.question ?? ""}
          </p>
          <Strip comparison={compare(firstJob, secondJob)} />
          <div className="ask-compare">
            <AnswerColumn
              key={`r${key}`}
              loaded={first}
              mode="rag"
              otherState={secondJob?.state ?? null}
              inComparison
              siteNames={siteNames}
            />
            <AnswerColumn
              key={`g${key}`}
              loaded={second}
              mode="graph"
              otherState={firstJob?.state ?? null}
              inComparison
              siteNames={siteNames}
            />
          </div>
        </>
      )}

      {address.kind === "none" && (
        <EmptyState
          icon="compare"
          title={t("ask.empty.title")}
          text={t("ask.empty.text")}
          action={
            <ButtonLink to="/graph" variant="quiet" icon="graph">
              {t("ask.empty.graph")}
            </ButtonLink>
          }
        />
      )}
    </div>
  );
}
