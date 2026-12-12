import { Suspense, lazy, useMemo, useState } from "react";
import type { FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { api } from "../api";
import type { GraphEdge, GraphNeighbors, GraphNode, GraphNodePage, GraphWalkNode } from "../api";
import { Waiting } from "../components";
import { useLoad } from "../hooks";
import { useI18n } from "../i18n";
import { ButtonLink, EmptyState, PageHeader } from "../ui/parts";
import { typeColorVar } from "./graphColors";
import { DRAW_CAP, GRAPH_NODE_TYPES, drawnElements, edgeGroups, nodeLabel } from "./graphParts";

/** Find a node by a name, in English or Arabic. */
function Finder({ onPick }: { onPick: (id: number) => void }) {
  const { t, language } = useI18n();
  const [params, setParams] = useSearchParams();
  const [words, setWords] = useState(params.get("q") ?? "");
  const [type, setType] = useState(params.get("type") ?? "");
  const asked = params.get("q") ?? "";
  const askedType = params.get("type") ?? "";
  const [found] = useLoad<GraphNodePage | null>(
    () => (asked.length < 2 ? Promise.resolve(null) : api.graphNodes(asked, askedType)),
    [asked, askedType],
  );

  function submit(event: FormEvent) {
    event.preventDefault();
    const next: Record<string, string> = { q: words.trim() };
    if (type !== "") {
      next.type = type;
    }
    setParams(next);
  }

  return (
    <>
      <form className="form form--row" onSubmit={submit}>
        <label className="field">
          <span className="field__label">{t("graph.find")}</span>
          <input
            className="input"
            dir="auto"
            placeholder={t("graph.placeholder")}
            value={words}
            onChange={(event) => setWords(event.target.value)}
          />
        </label>
        <label className="field">
          <span className="field__label">{t("graph.type")}</span>
          <select className="input" value={type} onChange={(event) => setType(event.target.value)}>
            <option value="">{t("app.all")}</option>
            {GRAPH_NODE_TYPES.map((item) => (
              <option key={item} value={item}>
                {t(`graph.types.${item}`)}
              </option>
            ))}
          </select>
        </label>
        <button className="button" type="submit" disabled={words.trim().length < 2}>
          {t("graph.search")}
        </button>
      </form>
      {asked.length >= 2 && found.state !== "ready" && <Waiting result={found} />}
      {found.state === "ready" && found.data !== null && found.data.items.length === 0 && (
        <EmptyState
          icon="graph"
          title={t("pages.nothingTitle")}
          text={t("graph.nothing")}
          action={
            <ButtonLink to="/ask" variant="quiet" icon="ask">
              {t("pages.askInstead")}
            </ButtonLink>
          }
        />
      )}
      {found.state === "ready" && found.data !== null && found.data.items.length > 0 && (
        <ul className="chips">
          {found.data.items.map((node) => (
            <li key={node.id}>
              <button className="button button--quiet" type="button" onClick={() => onPick(node.id)}>
                <span dir="auto">{nodeLabel(node, language)}</span>{" "}
                <span className="badge">{t(`graph.types.${typeKey(node.type)}`)}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

// Cytoscape is loaded only when a graph is drawn, not with every page.
const GraphCanvas = lazy(() => import("./GraphCanvas"));

function typeKey(type: string): (typeof GRAPH_NODE_TYPES)[number] | "other" {
  return (GRAPH_NODE_TYPES as readonly string[]).includes(type)
    ? (type as (typeof GRAPH_NODE_TYPES)[number])
    : "other";
}

/** A node as a link that makes it the centre of the view. */
function NodeLink({ node, onPick }: { node: GraphNode; onPick: (id: number) => void }) {
  const { t, language } = useI18n();
  return (
    <>
      <button className="button button--quiet" type="button" onClick={() => onPick(node.id)}>
        <span dir="auto">{nodeLabel(node, language)}</span>
      </button>{" "}
      <span className="badge">{t(`graph.types.${typeKey(node.type)}`)}</span>
      {node.type === "Listing" && (
        <>
          {" "}
          <Link to={`/documents/${node.key}`}>{t("graph.openListing")}</Link>
        </>
      )}
    </>
  );
}

/** The passages an edge was taken from, each with its listing and source URL. */
function EvidenceList({ edge }: { edge: GraphEdge }) {
  const { t, number } = useI18n();
  return (
    <>
      {edge.evidence.length === 0 && <p className="muted">{edge.why || t("graph.noEvidence")}</p>}
      <ul className="results">
        {edge.evidence.map((item, index) => (
          <li key={index}>
            <p className="result__snippet" dir="auto">
              “{item.passage}”
            </p>
            <p className="muted">
              {item.field !== null ? t("graph.fromField", { field: item.field }) : t("graph.fromText")}
              {" · "}
              <Link to={`/documents/${item.document_id}`}>
                {t("graph.listing", { id: item.document_id })}
              </Link>
              {" · "}
              {item.site_key}
              {": "}
              <a href={item.url} target="_blank" rel="noreferrer noopener" dir="ltr" className="url">
                {item.url}
              </a>
            </p>
          </li>
        ))}
      </ul>
      {edge.evidence_count > edge.evidence.length && edge.evidence.length > 0 && (
        <p className="muted">
          {t("graph.moreEvidence", { n: number(edge.evidence_count - edge.evidence.length) })}
        </p>
      )}
    </>
  );
}

/** One edge. Its evidence opens on click. */
function Edge({
  edge,
  other,
  outgoing,
  onPick,
}: {
  edge: GraphEdge;
  other: GraphWalkNode | undefined;
  outgoing: boolean;
  onPick: (id: number) => void;
}) {
  const { t, number } = useI18n();
  return (
    <li className="result">
      <details className="details">
        <summary className="details__title">
          <span dir="ltr">{outgoing ? "→" : "←"}</span>{" "}
          {other !== undefined && <span dir="auto">{other.name}</span>}{" "}
          <span className="muted">
            {t("graph.edgeMeta", {
              origin: t(`graph.origins.${originKey(edge.origin)}`),
              n: number(edge.evidence_count),
            })}
          </span>
        </summary>
        <EvidenceList edge={edge} />
        {other !== undefined && (
          <p>
            <NodeLink node={other} onPick={onPick} />
            {other.hub && <span className="muted"> {t("graph.hub", { n: number(other.degree) })}</span>}
          </p>
        )}
      </details>
    </li>
  );
}

function originKey(origin: string): "fields" | "seed" | "model" | "rule" | "other" {
  return origin === "fields" || origin === "seed" || origin === "model" || origin === "rule"
    ? origin
    : "other";
}

/** The edges of the walk as nested lists: nothing is left out. */
function EdgeLists({ data, onPick }: { data: GraphNeighbors; onPick: (id: number) => void }) {
  const { t, number } = useI18n();
  const nodes = new Map(data.nodes.map((node) => [node.id, node]));
  const groups = edgeGroups(data.edges, data.start);
  return (
    <>
      {groups.map((group) => (
        <details key={`${group.depth}-${group.type}`} className="details" open={groups.length <= 4}>
          <summary className="details__title">
            <span dir="ltr">{group.type}</span>{" "}
            <span className="muted">
              {t(group.depth === 1 ? "graph.groupDirect" : "graph.groupSecond", {
                n: number(group.edges.length),
              })}
            </span>
          </summary>
          <ul className="results">
            {group.edges.map((edge) => {
              const outgoing = group.depth === 1 ? edge.source === data.start : true;
              const otherId =
                group.depth === 1
                  ? edge.source === data.start
                    ? edge.target
                    : edge.source
                  : edge.target;
              return (
                <Edge
                  key={edge.id}
                  edge={edge}
                  other={nodes.get(otherId)}
                  outgoing={outgoing}
                  onPick={onPick}
                />
              );
            })}
          </ul>
          {group.depth === 2 && <p className="muted">{t("graph.secondHelp")}</p>}
        </details>
      ))}
    </>
  );
}

/** What was clicked in the drawing. */
type Picked = { kind: "edge"; id: number } | { kind: "listing"; id: number } | null;

function Legend({ types }: { types: string[] }) {
  const { t } = useI18n();
  return (
    <ul className="legend" aria-label={t("graph.legend")}>
      <li className="legend__item">
        <span className="legend__swatch legend__swatch--start" aria-hidden="true" />
        {t("graph.startNode")}
      </li>
      {types.map((type) => (
        <li key={type} className="legend__item">
          <span
            className={`legend__swatch legend__swatch--${typeColorVar(type).replace("--graph-node-", "")}`}
            aria-hidden="true"
          />
          {t(`graph.types.${typeKey(type)}`)}
        </li>
      ))}
    </ul>
  );
}

/** The panel under the drawing: the clicked edge, or the clicked listing. */
function PickedPanel({
  picked,
  data,
  onPick,
}: {
  picked: Picked;
  data: GraphNeighbors;
  onPick: (id: number) => void;
}) {
  const { t, number, language } = useI18n();
  const nodes = new Map(data.nodes.map((node) => [node.id, node]));
  if (picked === null) {
    return <p className="muted">{t("graph.clickHelp")}</p>;
  }
  if (picked.kind === "listing") {
    const node = nodes.get(picked.id);
    if (node === undefined) {
      return null;
    }
    return (
      <div className="graph-panel stack">
        <p>
          <span dir="auto">{nodeLabel(node, language)}</span>{" "}
          <span className="badge">{t("graph.types.Listing")}</span>
        </p>
        <p className="form form--row">
          <Link className="button" to={`/documents/${node.key}`}>
            {t("graph.openListing")}
          </Link>
          <button className="button button--quiet" type="button" onClick={() => onPick(node.id)}>
            {t("graph.centre")}
          </button>
        </p>
      </div>
    );
  }
  const edge = data.edges.find((item) => item.id === picked.id);
  if (edge === undefined) {
    return null;
  }
  const from = nodes.get(edge.source);
  const to = nodes.get(edge.target);
  return (
    <div className="graph-panel stack">
      <p>
        <strong dir="ltr">{edge.type}</strong>{" "}
        <span className="muted">
          {t("graph.edgeMeta", {
            origin: t(`graph.origins.${originKey(edge.origin)}`),
            n: number(edge.evidence_count),
          })}
        </span>
      </p>
      <p>
        {from !== undefined && <NodeLink node={from} onPick={onPick} />}
        {/* From the source to the target, in the page's reading direction. */}
        <span> {language === "ar" ? "←" : "→"} </span>
        {to !== undefined && <NodeLink node={to} onPick={onPick} />}
      </p>
      <EvidenceList edge={edge} />
    </div>
  );
}

function Neighbours({ id, onPick }: { id: number; onPick: (id: number) => void }) {
  const { t, number, language } = useI18n();
  const [depth, setDepth] = useState(1);
  const [view, setView] = useState<"drawn" | "list">("drawn");
  const [picked, setPicked] = useState<Picked>(null);
  const [walk] = useLoad<GraphNeighbors>(() => api.graphNeighbors(id, depth), [id, depth]);
  const data = walk.state === "ready" ? walk.data : null;
  const drawing = useMemo(
    () => (data === null ? null : drawnElements(data.nodes, data.edges, data.start, language)),
    [data, language],
  );

  if (walk.state !== "ready" || data === null || drawing === null) {
    return <Waiting result={walk} />;
  }
  const start = data.nodes.find((node) => node.id === data.start);
  const types = GRAPH_NODE_TYPES.filter((type) => data.nodes.some((node) => node.type === type));

  function clicked(node: number, type: string) {
    if (type === "Listing") {
      setPicked({ kind: "listing", id: node });
    } else if (node !== data?.start) {
      onPick(node);
    }
  }

  return (
    <section className="card stack">
      {start !== undefined && (
        <h2 className="card__title">
          <span dir="auto">{nodeLabel(start, language)}</span>{" "}
          <span className="badge">{t(`graph.types.${typeKey(start.type)}`)}</span>
        </h2>
      )}
      {start !== undefined && start.type === "Listing" && (
        <p>
          <Link to={`/documents/${start.key}`}>{t("graph.openListing")}</Link>
        </p>
      )}
      {data.asked !== data.start && <p className="muted">{t("graph.folded")}</p>}
      <div className="form form--row">
        <label className="field">
          <span className="field__label">{t("graph.depth")}</span>
          <select
            className="input"
            value={depth}
            onChange={(event) => {
              setPicked(null);
              setDepth(Number(event.target.value));
            }}
          >
            <option value={1}>{t("graph.depth1")}</option>
            <option value={2}>{t("graph.depth2")}</option>
            <option value={3}>{t("graph.depth3")}</option>
          </select>
        </label>
        <p className="muted">
          {t("graph.reached", { nodes: number(data.reached - 1), edges: number(data.edges.length) })}
          {data.truncated && ` ${t("graph.truncated")}`}
        </p>
      </div>
      {data.edges.length === 0 && (
        <EmptyState
          icon="nodes"
          title={t("pages.aloneTitle")}
          text={t("graph.alone")}
          action={
            <ButtonLink to="/graph" variant="quiet" icon="search">
              {t("pages.otherNode")}
            </ButtonLink>
          }
        />
      )}
      {data.edges.length > 0 && (
        <>
          <div className="tabs" role="group" aria-label={t("graph.view")}>
            <button
              className="button"
              type="button"
              aria-pressed={view === "drawn"}
              onClick={() => setView("drawn")}
            >
              {t("graph.drawn")}
            </button>
            <button
              className="button"
              type="button"
              aria-pressed={view === "list"}
              onClick={() => setView("list")}
            >
              {t("graph.asList")}
            </button>
          </div>
          {view === "drawn" && (
            <>
              {drawing.capped && (
                <p className="notice">
                  {t("graph.capped", {
                    shown: number(drawing.nodes.length),
                    total: number(drawing.reached),
                    cap: number(DRAW_CAP),
                  })}
                </p>
              )}
              <Legend types={types} />
              <Suspense fallback={<p className="muted">{t("app.loading")}</p>}>
                <GraphCanvas
                  drawing={drawing}
                  label={t("graph.drawingLabel", { name: start?.name ?? "" })}
                  onNode={clicked}
                  onEdge={(edge) => setPicked({ kind: "edge", id: edge })}
                />
              </Suspense>
              <PickedPanel picked={picked} data={data} onPick={onPick} />
            </>
          )}
          {view === "list" && <EdgeLists data={data} onPick={onPick} />}
        </>
      )}
    </section>
  );
}

export function Graph() {
  const { t } = useI18n();
  const [params, setParams] = useSearchParams();
  const id = Number(params.get("node")) || null;

  function pick(next: number) {
    const kept: Record<string, string> = { node: String(next) };
    for (const name of ["q", "type"]) {
      const value = params.get(name);
      if (value) {
        kept[name] = value;
      }
    }
    setParams(kept);
  }

  return (
    <div className="stack">
      <PageHeader
        icon="graph"
        title={t("graph.heading")}
        intro={t("pages.graph")}
        action={
          <ButtonLink to="/ask" variant="quiet" icon="ask">
            {t("pages.askInstead")}
          </ButtonLink>
        }
      />
      <section className="card card--violet stack">
        <p className="muted">{t("graph.intro")}</p>
        <Finder onPick={pick} />
      </section>
      {id !== null && <Neighbours key={id} id={id} onPick={pick} />}
    </div>
  );
}
