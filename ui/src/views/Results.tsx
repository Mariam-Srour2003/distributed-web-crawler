/*
 * The Results page (P19 step 4): how RAG and GraphRAG answered the 30
 * evaluation questions, from src/data/results.json (written from the
 * committed runs by scripts/results_data.py, D-133). Every figure names
 * its run; where runs differ, each is shown.
 */
import { Fragment } from "react";
import type { ReactNode } from "react";
import { Link, useSearchParams } from "react-router-dom";

import raw from "../data/results.json";
import { useI18n } from "../i18n";
import type { MessageKey } from "../i18n";
import { GroupedBars } from "../ui/GroupedBars";
import { Icon } from "../ui/icons";
import { Badge, ButtonLink, Card, PageHeader, Segmented, Table, Tabs } from "../ui/parts";
import {
  categoryCounts,
  changedVerdicts,
  citedSources,
  notHandChecked,
  questionsIn,
  readResultsAddress,
  runOf,
  scoreRows,
  verdictBadge,
  verdictsMoved,
} from "./resultsParts";
import type { CategoryFilter, CategoryKey, ResultsData, RoleKey, Run, Seconds, Verdict } from "./resultsParts";

const DATA = raw as unknown as ResultsData;
const ROLES: RoleKey[] = ["rag", "small", "graph1", "graph2", "rerankOff", "rerankOn"];
const COMPARED: RoleKey[] = ["rag", "graph1", "graph2"];

/** A run's folder, always left to right. */
function Folder({ run }: { run: { folder: string } }) {
  return (
    <code className="results__folder" dir="ltr">
      {run.folder}
    </code>
  );
}

function useFormat() {
  const { t, number } = useI18n();
  const pct = (value: number | null) => (value === null ? "–" : t("results.pct", { n: number(value) }));
  const secs = (value: Seconds) =>
    value.mean === null || value.median === null
      ? "–"
      : t("results.meanMedian", { mean: number(value.mean), median: number(value.median) });
  const ofN = (part: number, whole: number) => t("results.ofN", { part: number(part), whole: number(whole) });
  return { pct, secs, ofN };
}

/* --- what was measured ----------------------------------------------------------------- */

function Measured() {
  const { t, number, label } = useI18n();
  const rag = runOf(DATA, "rag");
  return (
    <Card icon="inbox" tone="teal" title={t("results.measured.title")}>
      <p>
        {t("results.measured.line", {
          questions: number(DATA.questions.length),
          categories: number(DATA.categories.length),
          model: rag.model,
        })}
      </p>
      <ul className="results__chips">
        {categoryCounts(DATA).map((item) => (
          <li key={item.key}>
            <Badge tone="plain">
              {t("results.categoryCount", { name: label("evalCategories", item.key), n: number(item.questions) })}
            </Badge>
          </li>
        ))}
      </ul>
      <Table caption={t("results.measured.runsCaption")}>
        <thead>
          <tr>
            <th scope="col">{t("results.measured.run")}</th>
            <th scope="col">{t("results.measured.folder")}</th>
            <th scope="col">{t("results.measured.date")}</th>
            <th scope="col">{t("results.measured.prompt")}</th>
            <th scope="col">{t("results.measured.hand")}</th>
          </tr>
        </thead>
        <tbody>
          {ROLES.map((role) => {
            const run = runOf(DATA, role);
            return (
              <tr key={role}>
                <th scope="row">{label("evalRuns", role)}</th>
                <td>
                  <Folder run={run} />
                </td>
                <td>
                  <bdi>{run.date}</bdi>
                </td>
                <td>
                  <code dir="ltr">{run.answerPrompt}</code>
                </td>
                <td>{run.hand ? t("results.measured.yes", { n: number(run.hand.checked) }) : t("results.measured.no")}</td>
              </tr>
            );
          })}
        </tbody>
      </Table>
    </Card>
  );
}

/* --- the judge's score ----------------------------------------------------------------- */

function Scores({ graphRole, onGraph }: { graphRole: RoleKey; onGraph: (role: RoleKey) => void }) {
  const { t, label } = useI18n();
  const { pct } = useFormat();
  const rag = runOf(DATA, "rag");
  const graph = runOf(DATA, graphRole);
  const keys: (CategoryKey | "all")[] = ["all", ...DATA.categories];
  return (
    <Card
      icon="chart"
      tone="warm"
      title={t("results.score.title")}
      action={
        <Segmented
          label={t("results.score.graphRun")}
          value={graphRole}
          onChange={onGraph}
          options={(["graph1", "graph2"] as RoleKey[]).map((role) => ({ value: role, label: label("evalRuns", role) }))}
        />
      }
    >
      <GroupedBars
        title={t("results.score.title")}
        series={[
          { name: `${label("evalRuns", "rag")} (${rag.folder})`, tone: "rag" },
          { name: `${label("evalRuns", graphRole)} (${graph.folder})`, tone: "graph" },
        ]}
        rows={scoreRows([rag, graph], keys)}
        rowLabel={(key) => label("evalCategories", key)}
        format={pct}
        itemHeading={t("results.questions.filter")}
      />
      <p className="muted">{t("results.score.note")}</p>
      <p className="muted">
        {t("results.score.both", {
          a: pct(runOf(DATA, "graph1").categories.all.score),
          b: pct(runOf(DATA, "graph2").categories.all.score),
        })}
      </p>
    </Card>
  );
}

/* --- retrieval, refusals and time ------------------------------------------------------ */

function Measures() {
  const { t, label } = useI18n();
  const { pct, secs, ofN } = useFormat();
  const runs = COMPARED.map((role) => runOf(DATA, role));
  const rows: { key: MessageKey; cell: (run: Run) => ReactNode }[] = [
    { key: "results.table.recall", cell: (run) => pct(run.categories.all.recall5) },
    {
      key: "results.table.wrongly",
      cell: (run) => ofN(run.categories.all.refusedWrongly, run.categories.all.shouldAnswer),
    },
    {
      key: "results.table.unanswerable",
      cell: (run) => ofN(run.categories.all.refusedRight, run.categories.all.shouldRefuse),
    },
    { key: "results.table.seconds", cell: (run) => secs(run.categories.all.seconds) },
  ];
  return (
    <Card icon="layers" title={t("results.table.title")}>
      <Table>
        <thead>
          <tr>
            <th scope="col">{t("results.table.measure")}</th>
            {runs.map((run) => (
              <th scope="col" key={run.role}>
                {label("evalRuns", run.role)}
                <br />
                <Folder run={run} />
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key}>
              <th scope="row">{t(row.key)}</th>
              {runs.map((run) => (
                <td key={run.role} className="results__figure">
                  {row.cell(run)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </Table>
    </Card>
  );
}

/* --- multi-hop ------------------------------------------------------------------------- */

function MultiHop() {
  const { t, label } = useI18n();
  const { pct, ofN } = useFormat();
  const runs = COMPARED.map((role) => runOf(DATA, role));
  return (
    <Card icon="graph" tone="violet" title={t("results.multi.title")}>
      <dl className="results__compare">
        <dt>{t("results.multi.correct")}</dt>
        <dd>
          {runs.map((run) => (
            <span key={run.role} className="results__pair">
              <span className="muted">{label("evalRuns", run.role)}</span>
              <strong>{ofN(run.multiHop.correct, run.multiHop.questions)}</strong>
            </span>
          ))}
        </dd>
        <dt>{t("results.multi.cited")}</dt>
        <dd>
          {runs.map((run) => (
            <span key={run.role} className="results__pair">
              <span className="muted">{label("evalRuns", run.role)}</span>
              <strong>
                {ofN(run.multiHop.citedExpected, run.multiHop.cited)}{" "}
                <span className="muted">
                  ({pct(run.multiHop.cited ? Math.round((100 * run.multiHop.citedExpected) / run.multiHop.cited) : null)})
                </span>
              </strong>
            </span>
          ))}
        </dd>
      </dl>
      <ul className="results__reasons">
        <li>{t("results.multi.reason1")}</li>
        <li>{t("results.multi.reason2")}</li>
        <li>{t("results.multi.reason3")}</li>
      </ul>
      <p className="muted">{t("results.multi.source")}</p>
    </Card>
  );
}

/* --- the hand checks ------------------------------------------------------------------- */

function HandChecks() {
  const { t, label, number } = useI18n();
  const { pct, ofN } = useFormat();
  const runs = DATA.runs.filter((run) => run.hand !== null);
  const rows: { key: MessageKey; cell: (run: Run) => ReactNode }[] = [
    {
      key: "results.hand.verdicts",
      cell: (run) =>
        t("results.hand.verdictsValue", {
          c: number(run.hand!.byHand.correct),
          p: number(run.hand!.byHand.partly_correct),
          w: number(run.hand!.byHand.wrong),
        }),
    },
    { key: "results.hand.handScore", cell: (run) => pct(run.hand!.handScore) },
    { key: "results.hand.judgeScore", cell: (run) => pct(run.hand!.judgeScore) },
    {
      key: "results.hand.precision",
      cell: (run) => ofN(run.hand!.citationsHeld, run.hand!.citationsChecked),
    },
    { key: "results.hand.period", cell: (run) => ofN(run.hand!.periodRight, run.hand!.periodChecked) },
    { key: "results.hand.agree", cell: (run) => ofN(run.hand!.agreeing, run.hand!.compared) },
  ];
  return (
    <Card icon="check" tone="teal" title={t("results.hand.title")}>
      <p className="muted">{t("results.hand.intro")}</p>
      <Table>
        <thead>
          <tr>
            <th scope="col">{t("results.table.measure")}</th>
            {runs.map((run) => (
              <th scope="col" key={run.role}>
                {label("evalRuns", run.role)}
                <br />
                <Folder run={run} />
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key}>
              <th scope="row">{t(row.key)}</th>
              {runs.map((run) => (
                <td key={run.role} className="results__figure">
                  {row.cell(run)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </Table>
      <p>
        {t("results.hand.notChecked", {
          runs: notHandChecked(DATA).join(", "),
        })}
      </p>
    </Card>
  );
}

/* --- the two bonuses ------------------------------------------------------------------- */

function Reranker() {
  const { t, number } = useI18n();
  const { pct, secs, ofN } = useFormat();
  const off = runOf(DATA, "rerankOff");
  const on = runOf(DATA, "rerankOn");
  const rows: { key: MessageKey; cell: (run: Run) => ReactNode }[] = [
    { key: "results.bonus.rerank.recall", cell: (run) => pct(run.categories.all.recall5) },
    { key: "results.bonus.rerank.multiRecall", cell: (run) => pct(run.categories.multi_hop.recall5) },
    { key: "results.bonus.rerank.score", cell: (run) => pct(run.categories.all.score) },
    {
      key: "results.bonus.rerank.wrongly",
      cell: (run) => ofN(run.categories.all.refusedWrongly, run.categories.all.shouldAnswer),
    },
    { key: "results.bonus.rerank.steps", cell: (run) => secs(run.stepSeconds) },
    {
      key: "results.bonus.rerank.rerank",
      cell: (run) =>
        run.rerankSeconds.mean === null || run.rerankSeconds.max === null
          ? "–"
          : t("results.meanMax", { mean: number(run.rerankSeconds.mean), max: number(run.rerankSeconds.max) }),
    },
  ];
  return (
    <Card icon="spark" tone="warm" title={t("results.bonus.rerank.title")}>
      <p className="muted">{t("results.bonus.rerank.intro")}</p>
      <Table>
        <thead>
          <tr>
            <th scope="col">{t("results.table.measure")}</th>
            {[off, on].map((run) => (
              <th scope="col" key={run.role}>
                {t(run.role === "rerankOff" ? "results.bonus.off" : "results.bonus.on")}
                <br />
                <Folder run={run} />
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.key}>
              <th scope="row">{t(row.key)}</th>
              {[off, on].map((run) => (
                <td key={run.role} className="results__figure">
                  {row.cell(run)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </Table>
      <p className="muted">{t("results.bonus.rerank.stepsNote")}</p>
    </Card>
  );
}

function LinkLayer() {
  const { t, number } = useI18n();
  const { pct, secs } = useFormat();
  const layer = DATA.linkLayer;
  const { off, on } = layer.runs;
  const changed = changedVerdicts(off.verdicts, on.verdicts);
  const touched = Object.keys(off.verdicts).length;
  const nothingButTime = changed.length === 0 && layer.recall5.off === layer.recall5.on;
  return (
    <Card icon="link" tone="blue" title={t("results.bonus.link.title")}>
      <p className="muted">{t("results.bonus.link.intro", { prompt: off.answerPrompt })}</p>
      <Table>
        <thead>
          <tr>
            <th scope="col">{t("results.table.measure")}</th>
            {[off, on].map((run, index) => (
              <th scope="col" key={run.folder}>
                {t(index === 0 ? "results.bonus.off" : "results.bonus.on")}
                <br />
                <Folder run={run} />
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">{t("results.bonus.link.recall", { n: number(layer.answerable) })}</th>
            <td className="results__figure">{pct(layer.recall5.off)}</td>
            <td className="results__figure">{pct(layer.recall5.on)}</td>
          </tr>
          <tr>
            <th scope="row">{t("results.bonus.link.seconds", { n: number(touched) })}</th>
            <td className="results__figure">{secs(off.seconds)}</td>
            <td className="results__figure">{secs(on.seconds)}</td>
          </tr>
        </tbody>
      </Table>
      <p>
        {changed.length === 0
          ? t("results.bonus.link.same", { n: number(touched), ids: Object.keys(off.verdicts).join(", ") })
          : t("results.bonus.link.changed", { ids: changed.join(", ") })}
      </p>
      {nothingButTime && <p className="results__finding">{t("results.bonus.link.reading")}</p>}
    </Card>
  );
}

/* --- the 30 questions ------------------------------------------------------------------ */

function VerdictBadge({ run, id }: { run: Run; id: string }) {
  const { t, label } = useI18n();
  const badge = verdictBadge(run.answers[id]);
  const name = t(`results.verdict.${badge.key}`);
  return (
    <span className="results__verdict" title={`${label("evalRuns", run.role)}: ${name}`}>
      <Badge tone={badge.tone}>
        <span aria-hidden="true">{badge.mark}</span>
        <span className="visually-hidden">{name}</span>
        {badge.refused && <span className="results__refused"> {t("results.refused")}</span>}
      </Badge>
    </span>
  );
}

function StoredAnswerView({ id, role, onRole }: { id: string; role: RoleKey; onRole: (role: RoleKey) => void }) {
  const { t, label, number } = useI18n();
  const run = runOf(DATA, role);
  const answer = run.answers[id];
  const hand = run.hand?.marks[id];
  const verdictName = (verdict: Verdict | null) => t(`results.verdict.${verdict ?? "none"}`);
  return (
    <div className="results__answer">
      <Segmented
        label={t("results.answer.run")}
        value={role}
        onChange={onRole}
        options={ROLES.map((item) => ({ value: item, label: label("evalRuns", item) }))}
      />
      <p className="muted">
        <Folder run={run} /> · {t("results.answer.judge", { verdict: verdictName(answer?.verdict ?? null) })}
        {hand !== undefined && <> · {t("results.answer.hand", { verdict: verdictName(hand) })}</>}
        {answer?.seconds != null && <> · {t("results.answer.seconds", { n: number(answer.seconds) })}</>}
      </p>
      {answer === undefined || (answer.answer === null && !answer.refused) ? (
        <p>{t("results.answer.empty")}</p>
      ) : (
        <>
          {answer.refused && (
            <p className="results__refusal">
              {t("results.answer.refusal", {
                reason:
                  answer.refusal === "retrieval" || answer.refusal === "model"
                    ? t(`results.answer.refusals.${answer.refusal}`)
                    : (answer.refusal ?? "–"),
              })}
            </p>
          )}
          {answer.answer && (
            <blockquote className="results__text" dir="auto">
              {answer.answer}
            </blockquote>
          )}
          <h4 className="results__cited">{t("results.answer.citations")}</h4>
          {answer.sources.length === 0 ? (
            <p className="muted">{t("results.answer.none")}</p>
          ) : (
            <ol className="results__sources">
              {citedSources(answer).map((source) => (
                <li key={source.n} value={source.n}>
                  <Link to={`/documents/${source.document}`}>{t("results.answer.listing", { id: String(source.document) })}</Link>{" "}
                  <Badge tone="blue">{source.site}</Badge>{" "}
                  <a href={source.url} target="_blank" rel="noreferrer noopener" className="results__url" dir="ltr">
                    {source.url}
                  </a>
                </li>
              ))}
            </ol>
          )}
        </>
      )}
    </div>
  );
}

function Questions({
  category,
  open,
  role,
  onChange,
}: {
  category: CategoryFilter;
  open: string | null;
  role: RoleKey;
  onChange: (patch: { cat?: CategoryFilter; q?: string | null; run?: RoleKey }) => void;
}) {
  const { t, label, number } = useI18n();
  const shown = questionsIn(DATA.questions, category);
  const runs = ROLES.map((item) => runOf(DATA, item));
  return (
    <Card icon="list" title={t("results.questions.title")}>
      <Tabs
        label={t("results.questions.filter")}
        value={category}
        onChange={(value) => onChange({ cat: value, q: null })}
        tabs={[
          { value: "all" as CategoryFilter, label: t("results.questions.all", { n: number(DATA.questions.length) }) },
          ...categoryCounts(DATA).map((item) => ({
            value: item.key as CategoryFilter,
            label: `${label("evalCategories", item.key)} (${number(item.questions)})`,
          })),
        ]}
      />
      <p className="muted">{t("results.questions.legend")}</p>
      <Table>
        <thead>
          <tr>
            <th scope="col">{t("results.questions.id")}</th>
            <th scope="col">{t("results.questions.question")}</th>
            {runs.map((run) => (
              <th scope="col" key={run.role} className="results__run-head">
                {label("evalRuns", run.role)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {shown.map((question) => (
            <Fragment key={question.id}>
              <tr className={open === question.id ? "results__row results__row--open" : "results__row"}>
                <th scope="row">
                  <button
                    type="button"
                    className="results__open"
                    aria-expanded={open === question.id}
                    aria-label={t("results.questions.open", { id: question.id })}
                    onClick={() => onChange({ q: open === question.id ? null : question.id })}
                  >
                    <Icon name={open === question.id ? "chevronUp" : "chevronDown"} />
                    <bdi>{question.id}</bdi>
                  </button>
                </th>
                <td>
                  <span dir="auto" lang={question.lang}>
                    {question.question}
                  </span>
                  <br />
                  <span className="muted">{label("evalCategories", question.category)}</span>
                </td>
                {runs.map((run) => (
                  <td key={run.role}>
                    <VerdictBadge run={run} id={question.id} />
                  </td>
                ))}
              </tr>
              {open === question.id && (
                <tr className="results__detail">
                  <td colSpan={2 + runs.length}>
                    <StoredAnswerView id={question.id} role={role} onRole={(value) => onChange({ run: value })} />
                  </td>
                </tr>
              )}
            </Fragment>
          ))}
        </tbody>
      </Table>
    </Card>
  );
}

/* --- limits ---------------------------------------------------------------------------- */

function Limits() {
  const { t, number } = useI18n();
  const { pct, ofN } = useFormat();
  const rag = runOf(DATA, "rag");
  const again = runOf(DATA, "rerankOff");
  const graph1 = runOf(DATA, "graph1");
  const graph2 = runOf(DATA, "graph2");
  return (
    <Card icon="alert" tone="plain" title={t("results.limits.title")}>
      <ul className="results__limits">
        <li>
          {t("results.limits.judge", {
            model: rag.model,
            a: ofN(rag.hand?.agreeing ?? 0, rag.hand?.compared ?? 0),
            b: ofN(graph1.hand?.agreeing ?? 0, graph1.hand?.compared ?? 0),
          })}
        </li>
        <li>
          {t("results.limits.noise", {
            a: pct(rag.categories.all.score),
            b: pct(again.categories.all.score),
            ra: rag.folder,
            rb: again.folder,
            moved: number(verdictsMoved(rag, again).length),
            n: number(DATA.questions.length),
          })}
        </li>
        <li>{t("results.limits.small", { n: number(DATA.questions.length) })}</li>
        <li>{t("results.limits.graph2", { folder: graph2.folder })}</li>
        <li>{t("results.limits.prompts", { p1: graph1.answerPrompt, p2: graph2.answerPrompt })}</li>
        <li>{t("results.limits.recall")}</li>
        <li>{t("results.limits.notChecked", { runs: notHandChecked(DATA).join(", ") })}</li>
      </ul>
      <p className="muted">{t("results.limits.source")}</p>
    </Card>
  );
}

/* --- the page -------------------------------------------------------------------------- */

export function Results() {
  const { t } = useI18n();
  const [params, setParams] = useSearchParams();
  const state = readResultsAddress((name) => params.get(name), ["all", ...DATA.categories], ROLES);
  const graphRole: RoleKey = params.get("graph") === "graph2" ? "graph2" : "graph1";

  const update = (patch: Record<string, string | null>) => {
    const next = new URLSearchParams(params);
    for (const [key, value] of Object.entries(patch)) {
      if (value === null || value === "" || (key === "cat" && value === "all") || (key === "run" && value === "rag") || (key === "graph" && value === "graph1")) {
        next.delete(key);
      } else {
        next.set(key, value);
      }
    }
    setParams(next, { replace: true });
  };

  return (
    <div className="stack results">
      <PageHeader
        icon="chart"
        title={t("results.title")}
        intro={t("pages.results")}
        action={
          <ButtonLink to="/ask" icon="ask" variant="warm">
            {t("results.action")}
          </ButtonLink>
        }
      />
      <Measured />
      <Scores graphRole={graphRole} onGraph={(role) => update({ graph: role })} />
      <div className="results__pair-grid">
        <Measures />
        <MultiHop />
      </div>
      <HandChecks />
      <div className="results__pair-grid">
        <Reranker />
        <LinkLayer />
      </div>
      <Questions
        category={state.category}
        open={state.open}
        role={state.role}
        onChange={(patch) =>
          update({
            ...(patch.cat !== undefined ? { cat: patch.cat } : {}),
            ...(patch.q !== undefined ? { q: patch.q } : {}),
            ...(patch.run !== undefined ? { run: patch.run } : {}),
          })
        }
      />
      <Limits />
    </div>
  );
}
