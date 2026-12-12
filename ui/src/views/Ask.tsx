import { useState } from "react";
import type { FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { ApiError, api } from "../api";
import type { AskJob, AskSource, SiteInfo } from "../api";
import { Waiting } from "../components";
import { useLoad } from "../hooks";
import { useI18n } from "../i18n";
import { Button, PageHeader } from "../ui/parts";
import { answerParts, isFinished, knownState, refusalKey } from "./askParts";
import { sourcesFromKey } from "./graphParts";

const POLL_MS = 1000;

function Question({ onAsked }: { onAsked: (id: number) => void }) {
  const { t } = useI18n();
  const [question, setQuestion] = useState("");
  const [site, setSite] = useState("");
  const [mode, setMode] = useState<"rag" | "graph">("rag");
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState<number | null>(null);
  const [sites] = useLoad<SiteInfo[]>(() => api.sites(), []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSending(true);
    setFailed(null);
    try {
      const job = await api.ask(question.trim(), site, mode);
      onAsked(job.id);
    } catch (error) {
      setFailed(error instanceof ApiError ? error.status : 0);
    } finally {
      setSending(false);
    }
  }

  return (
    <form className="form" onSubmit={submit}>
      <label className="field">
        <span className="field__label">{t("ask.question")}</span>
        <textarea
          className="input"
          dir="auto"
          rows={3}
          maxLength={500}
          placeholder={t("ask.placeholder")}
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
        />
      </label>
      <p className="muted">{t("ask.help")}</p>
      <div className="form form--row">
        <label className="field">
          <span className="field__label">{t("search.site")}</span>
          <select className="input" value={site} onChange={(event) => setSite(event.target.value)}>
            <option value="">{t("app.all")}</option>
            {sites.state === "ready" &&
              sites.data
                .filter((item) => !item.test)
                .map((item) => (
                  <option key={item.key} value={item.key}>
                    {item.name}
                  </option>
                ))}
          </select>
        </label>
        <label className="field">
          <span className="field__label">{t("ask.mode")}</span>
          <select
            className="input"
            value={mode}
            onChange={(event) => setMode(event.target.value === "graph" ? "graph" : "rag")}
          >
            <option value="rag">{t("ask.modes.rag")}</option>
            <option value="graph">{t("ask.modes.graph")}</option>
          </select>
        </label>
        <button className="button" type="submit" disabled={sending || question.trim().length < 3}>
          {sending ? t("ask.sending") : t("ask.submit")}
        </button>
      </div>
      {failed !== null && (
        <p className="notice notice--bad" role="alert">
          {failed === 0 ? t("app.unreachable") : t("app.failed")}
        </p>
      )}
    </form>
  );
}

function Progress({ job }: { job: AskJob }) {
  const { t, number } = useI18n();
  return (
    <p className="notice" role="status" aria-live="polite">
      <span className="badge badge--running">{t(`ask.states.${knownState(job.state)}`)}</span>{" "}
      {t(`ask.progress.${knownState(job.state)}`, { n: number(job.attempts) })}
    </p>
  );
}

function Answer({ job, sources }: { job: AskJob; sources: AskSource[] }) {
  const { t } = useI18n();
  const result = job.result;
  if (result === null || result.answer === null) {
    return null;
  }
  const byNumber = new Map(sources.map((source) => [source.n, source]));
  const warnings = result.figure_warnings ?? [];
  return (
    <section>
      <h2 className="card__title">{t("ask.answer")}</h2>
      {warnings.length > 0 && (
        <p className="notice notice--bad" role="alert" dir="auto">
          {t("ask.figureWarning", { figures: warnings.map((item) => item.figure).join(", ") })}
        </p>
      )}
      <p className="content__text" dir="auto">
        {answerParts(result.answer, result.citations).map((part, index) =>
          part.kind === "text" ? (
            <span key={index}>{part.text}</span>
          ) : (
            <Link
              key={index}
              className="cite"
              to={`/documents/${byNumber.get(part.n)?.document_id ?? ""}`}
              title={byNumber.get(part.n)?.title}
            >
              [{part.n}]
            </Link>
          ),
        )}
      </p>
    </section>
  );
}

function Refusal({ job }: { job: AskJob }) {
  const { t } = useI18n();
  const result = job.result;
  if (result === null || result.status !== "refused") {
    return null;
  }
  return (
    <div className="notice" role="status">
      <p className="strong">{t("ask.refused")}</p>
      <p>{t(refusalKey(result.refusal))}</p>
    </div>
  );
}

/** Graph mode: what the question named, the edges followed, and which mode found the sources. */
function Path({ job }: { job: AskJob }) {
  const { t, number } = useI18n();
  const path = job.result?.graph;
  if (path === undefined) {
    return null;
  }
  return (
    <details className="details" open>
      <summary className="details__title">{t("ask.path.heading")}</summary>
      <p>{t(sourcesFromKey(path.sources_from) as "ask.path.from.graph")}</p>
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
  );
}

function Sources({ job, siteNames }: { job: AskJob; siteNames: Map<string, string> }) {
  const { t, number } = useI18n();
  const result = job.result;
  if (result === null || result.sources.length === 0) {
    return null;
  }
  const cited = new Set(result.citations);
  const shown = result.status === "answered"
    ? result.sources.filter((source) => cited.has(source.n))
    : [];
  const others = result.sources.filter((source) => !shown.includes(source));

  const item = (source: AskSource) => (
    <li key={source.n} className="result">
      <h3 className="result__title" dir="auto">
        <span className="muted">[{source.n}]</span>{" "}
        <Link to={`/documents/${source.document_id}`}>{source.title}</Link>
      </h3>
      <ul className="chips">
        <li className="chip">{siteNames.get(source.site_key) ?? source.site_key}</li>
        {source.heading_path && (
          <li className="chip" dir="auto">
            {source.heading_path}
          </li>
        )}
        <li className="chip">
          {t("ask.scores", {
            rrf: source.rrf_score.toFixed(4),
            keyword:
              source.keyword_position === null ? t("app.none") : `#${number(source.keyword_position)}`,
            vector:
              source.vector_position === null ? t("app.none") : `#${number(source.vector_position)}`,
          })}
        </li>
      </ul>
      {source.found_by !== undefined && (
        <ul className="chips">
          <li className="chip chip--strong">
            {t(source.found_by.includes("graph") ? "ask.path.byGraph" : "ask.path.byText")}
          </li>
          {(source.graph ?? []).map((fact, index) => (
            <li key={index} className="chip" dir="auto" title={fact.via}>
              <span dir="ltr">{fact.edge}</span> {fact.target}
              {fact.evidence !== "" && fact.edge !== "SAME_PROPERTY_AS" && `: “${fact.evidence}”`}
            </li>
          ))}
        </ul>
      )}
      <p className="result__snippet" dir="auto">
        {source.excerpt}
      </p>
      <a className="url" href={source.url} target="_blank" rel="noreferrer noopener" dir="ltr">
        {source.url}
      </a>
    </li>
  );

  return (
    <>
      {shown.length > 0 && (
        <section>
          <h2 className="card__title">{t("ask.citations")}</h2>
          <ul className="results">{shown.map(item)}</ul>
        </section>
      )}
      {others.length > 0 && (
        <details className="details">
          <summary className="details__title">
            {t(shown.length > 0 ? "ask.otherSources" : "ask.consulted", {
              n: number(others.length),
            })}
          </summary>
          <ul className="results">{others.map(item)}</ul>
        </details>
      )}
    </>
  );
}

function Job({ id, siteNames }: { id: number; siteNames: Map<string, string> }) {
  const { t, number } = useI18n();
  const [finished, setFinished] = useState(false);
  const [result] = useLoad<AskJob>(
    async () => {
      const job = await api.askJob(id);
      if (isFinished(job.state)) {
        setFinished(true);
      }
      return job;
    },
    [id],
    finished ? undefined : POLL_MS,
  );

  if (result.state !== "ready") {
    return <Waiting result={result} />;
  }
  const job = result.data;
  return (
    <section className="card stack">
      <p className="strong" dir="auto">
        {job.question}
      </p>
      {!isFinished(job.state) && <Progress job={job} />}
      {job.state === "dead" && (
        <p className="notice notice--bad" role="alert">
          {t("ask.dead", { n: number(job.attempts) })}
        </p>
      )}
      {job.state === "done" && (
        <>
          <Refusal job={job} />
          <Path job={job} />
          <Answer job={job} sources={job.result?.sources ?? []} />
          <Sources job={job} siteNames={siteNames} />
          {job.result !== null && (
            <p className="muted">
              {t("ask.meta", {
                seconds: number(Math.round((job.seconds ?? 0) * 10) / 10),
                model: job.result.model ?? t("app.none"),
                prompt: job.result.prompt,
                setting: job.result.setting,
              })}
            </p>
          )}
        </>
      )}
    </section>
  );
}

export function Ask() {
  const { t } = useI18n();
  const [params, setParams] = useSearchParams();
  const id = Number(params.get("id")) || null;
  const [sites] = useLoad<SiteInfo[]>(() => api.sites(), []);
  const siteNames = new Map(
    sites.state === "ready" ? sites.data.map((site) => [site.key, site.name]) : [],
  );

  return (
    <div className="stack">
      <PageHeader
        icon="ask"
        title={t("ask.heading")}
        intro={t("pages.ask")}
        action={
          id !== null && (
            <Button variant="warm" icon="spark" onClick={() => setParams({})}>
              {t("pages.newQuestion")}
            </Button>
          )
        }
      />
      <section className="card card--warm">
        <p className="muted">{t("ask.intro")}</p>
        <Question onAsked={(next) => setParams({ id: String(next) })} />
      </section>
      {id !== null && <Job key={id} id={id} siteNames={siteNames} />}
    </div>
  );
}
