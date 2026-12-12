/*
 * The Home page (P18): the first page after sign-in. A question box, what
 * is stored in numbers and hand-drawn charts, the latest listings, a small
 * drawn neighbourhood of one landmark, and RAG against GraphRAG.
 */
import { Suspense, lazy, useMemo, useState } from "react";
import type { FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";

import { api, ApiError } from "../api";
import type { DocumentSummary, GraphNeighbors, Overview, Page, RentRow } from "../api";
import { usePlaceName, Waiting } from "../components";
import { useLoad } from "../hooks";
import { useI18n } from "../i18n";
import type { MessageKey } from "../i18n";
import { BarChart } from "../ui/BarChart";
import { EVALUATION, percent, rentRows } from "../ui/homeParts";
import { Icon } from "../ui/icons";
import { Badge, Button, ButtonLink, Card, EmptyState, ErrorMessage, Segmented, Skeleton, StatTile } from "../ui/parts";
import { drawnElements } from "./graphParts";

const GraphCanvas = lazy(() => import("./GraphCanvas"));

const EXAMPLES: MessageKey[] = [
  "home.examples.single",
  "home.examples.landmark",
  "home.examples.otherLanguage",
  "home.examples.refused",
];

/** Districts in the rent chart, and the listings a district needs to be in it. */
const RENT_DISTRICTS = 10;
const RENT_MIN_LISTINGS = 5;
/** Nodes drawn in the teaser. */
const TEASER_CAP = 24;
const LATEST = 6;

function Hero() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState<"rag" | "graph">("rag");
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState<number | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (question.trim() === "") {
      return;
    }
    setSending(true);
    setFailed(null);
    try {
      const job = await api.ask(question.trim(), "", mode);
      navigate(`/ask?id=${job.id}`);
    } catch (error) {
      setFailed(error instanceof ApiError ? error.status : 0);
      setSending(false);
    }
  }

  return (
    <section className="hero">
      <p className="hero__eyebrow">
        <Icon name="spark" />
        {t("home.eyebrow")}
      </p>
      <h1 className="hero__title">{t("home.title")}</h1>
      <p className="hero__intro">{t("home.intro")}</p>
      <form className="hero__form" onSubmit={submit}>
        <label className="visually-hidden" htmlFor="home-question">
          {t("ask.question")}
        </label>
        <input
          id="home-question"
          className="hero__input"
          dir="auto"
          maxLength={500}
          placeholder={t("home.placeholder")}
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
        />
        <Segmented
          dark
          label={t("ask.mode")}
          value={mode}
          onChange={setMode}
          options={[
            { value: "rag", label: t("home.modeRag"), hint: t("ask.modes.rag") },
            { value: "graph", label: t("home.modeGraph"), hint: t("ask.modes.graph") },
          ]}
        />
        <Button type="submit" variant="warm" icon="arrow" disabled={sending || question.trim() === ""}>
          {sending ? t("ask.sending") : t("home.ask")}
        </Button>
      </form>
      {failed !== null && <ErrorMessage status={failed} />}
      <div className="hero__examples">
        <span className="hero__examples-label">{t("home.tryOne")}</span>
        <ul className="chips">
          {EXAMPLES.map((key) => (
            <li key={key}>
              <button className="chip chip--hero" type="button" dir="auto" onClick={() => setQuestion(t(key))}>
                {t(key)}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}

function Stored({ overview }: { overview: Overview | null }) {
  const { t, number, date } = useI18n();
  const last =
    overview?.last_crawl_at == null
      ? undefined
      : date(overview.last_crawl_at);
  return (
    <section className="tiles" aria-label={t("home.storedHeading")}>
      <StatTile icon="building" label={t("home.stats.listings")} value={overview?.listings} hint={t("home.stats.listingsHint")} />
      <StatTile icon="globe" label={t("home.stats.sites")} value={overview?.sites.length} hint={overview?.sites.map((site) => site.name).join(" · ")} tone="blue" />
      <StatTile
        icon="layers"
        label={t("home.stats.passages")}
        value={overview?.passages}
        hint={overview ? t("home.stats.passagesHint", { setting: overview.passage_setting }) : undefined}
        tone="violet"
      />
      <StatTile icon="nodes" label={t("home.stats.nodes")} value={overview?.graph_nodes} hint={t("home.stats.nodesHint")} />
      <StatTile
        icon="link"
        label={t("home.stats.edges")}
        value={overview?.graph_edges}
        hint={overview ? t("home.stats.edgesHint", { n: number(overview.graph_link_edges) }) : undefined}
        tone="blue"
      />
      <StatTile icon="flag" label={t("home.stats.landmarks")} value={overview?.landmarks} hint={t("home.stats.landmarksHint")} tone="warm" />
      <StatTile icon="pin" label={t("home.stats.projects")} value={overview?.projects} hint={t("home.stats.projectsHint")} tone="warm" />
      <StatTile
        icon="clock"
        label={t("home.stats.lastCrawl")}
        value={overview === null ? null : undefined}
        text={overview === null ? undefined : (last ?? t("app.none"))}
        hint={t("home.stats.lastCrawlHint")}
        tone="violet"
      />
    </section>
  );
}

function Charts({ overview }: { overview: Overview | null }) {
  const { t, number, language } = useI18n();
  const [rents] = useLoad<RentRow[]>(
    () => api.rents({ property_type: "apartment" }, "district", RENT_MIN_LISTINGS),
    [],
  );
  const count = (value: number) => number(value);
  return (
    <div className="chart-grid">
      <Card icon="globe" tone="teal" title={t("home.charts.bySite")}>
        {overview === null ? (
          <Skeleton lines={3} />
        ) : (
          <BarChart
            title={t("home.charts.bySite")}
            valueHeading={t("home.charts.listings")}
            format={count}
            rows={overview.sites.map((site) => ({ key: site.key, label: site.name, value: site.listings }))}
          />
        )}
      </Card>
      <Card icon="pin" tone="teal" title={t("home.charts.byDistrict")}>
        {overview === null ? (
          <Skeleton lines={6} />
        ) : (
          <BarChart
            title={t("home.charts.byDistrict")}
            valueHeading={t("home.charts.listings")}
            format={count}
            rows={overview.districts.map((district) => ({
              key: String(district.id),
              label: language === "ar" && district.name_ar ? district.name_ar : district.name_en,
              value: district.listings,
            }))}
          />
        )}
      </Card>
      <Card icon="chart" tone="warm" title={t("home.charts.rent")}>
        <p className="muted">{t("home.charts.rentNote", { n: number(RENT_MIN_LISTINGS) })}</p>
        {rents.state !== "ready" ? (
          <Waiting result={rents} />
        ) : (
          <BarChart
            title={t("home.charts.rent")}
            valueHeading={t("home.charts.median")}
            tone="warm"
            format={(value) => t("home.charts.usd", { amount: number(value) })}
            rows={rentRows(rents.data, language === "ar", RENT_DISTRICTS).map((row) => ({
              key: String(row.place.id),
              label: row.name,
              value: row.median_monthly,
              detail: t("search.listings", { n: number(row.listings) }),
            }))}
          />
        )}
      </Card>
    </div>
  );
}

function ListingCard({ item, siteName }: { item: DocumentSummary; siteName: string }) {
  const { t, number, label } = useI18n();
  const placeName = usePlaceName();
  const place = placeName(item.place) ?? item.location_text;
  return (
    <article className="listing-card">
      <div className="listing-card__top">
        <Badge tone="blue">{siteName}</Badge>
        {item.property_type && <Badge tone="teal">{label("types", item.property_type)}</Badge>}
      </div>
      <h3 className="listing-card__title" dir="auto">
        <Link to={`/documents/${item.id}`}>{item.title}</Link>
      </h3>
      <p className="listing-card__price">
        {item.price_monthly === null
          ? t("search.noPrice")
          : t("search.perMonth", { amount: number(item.price_monthly) })}
        {item.price_monthly !== null && item.price_period_source?.startsWith("inferred") && (
          <Badge tone="warm">{t("search.inferred")}</Badge>
        )}
      </p>
      <ul className="listing-card__facts">
        {place && (
          <li dir="auto">
            <Icon name="pin" />
            {place}
          </li>
        )}
        {item.bedrooms !== null && (
          <li>
            <Icon name="bed" />
            {t("search.bedroomsN", { n: number(item.bedrooms) })}
          </li>
        )}
        {item.area_m2 !== null && (
          <li>
            <Icon name="area" />
            {t("search.area", { n: number(item.area_m2) })}
          </li>
        )}
      </ul>
      <Link className="listing-card__open" to={`/documents/${item.id}`}>
        {t("home.openListing")}
        <Icon name="arrow" />
      </Link>
    </article>
  );
}

function Latest({ overview }: { overview: Overview | null }) {
  const { t } = useI18n();
  const [latest, reload] = useLoad<Page<DocumentSummary>>(() => api.documents({}, LATEST, 0), []);
  const names = new Map(overview?.sites.map((site) => [site.key, site.name]) ?? []);
  return (
    <Card
      icon="building"
      tone="teal"
      title={t("home.latest")}
      action={
        <ButtonLink to="/search" variant="quiet" icon="search">
          {t("home.allListings")}
        </ButtonLink>
      }
    >
      {latest.state !== "ready" ? (
        <Waiting result={latest} onRetry={reload} />
      ) : latest.data.items.length === 0 ? (
        <EmptyState
          title={t("home.noListings")}
          text={t("home.noListingsNext")}
          action={
            <ButtonLink to="/dashboard" icon="dashboard">
              {t("nav.dashboard")}
            </ButtonLink>
          }
        />
      ) : (
        <div className="listing-grid">
          {latest.data.items.map((item) => (
            <ListingCard key={item.id} item={item} siteName={names.get(item.site) ?? item.site} />
          ))}
        </div>
      )}
    </Card>
  );
}

function GraphTeaser({ landmark }: { landmark: { id: number; name: string } }) {
  const { t, language } = useI18n();
  const navigate = useNavigate();
  const [walk] = useLoad<GraphNeighbors>(() => api.graphNeighbors(landmark.id, 1), [landmark.id]);
  const drawing = useMemo(
    () =>
      walk.state === "ready"
        ? drawnElements(walk.data.nodes, walk.data.edges, walk.data.start, language, TEASER_CAP)
        : null,
    [walk, language],
  );
  const open = `/graph?node=${landmark.id}`;
  return (
    <Card
      icon="graph"
      tone="violet"
      title={t("home.graphTitle", { name: landmark.name })}
      action={
        <ButtonLink to={open} variant="quiet" icon="arrow">
          {t("home.openGraph")}
        </ButtonLink>
      }
    >
      <p className="muted">{t("home.graphIntro")}</p>
      {drawing === null ? (
        <Waiting result={walk} />
      ) : (
        <Suspense fallback={<Skeleton lines={4} />}>
          <GraphCanvas
            compact
            drawing={drawing}
            label={t("graph.drawingLabel", { name: landmark.name })}
            onNode={(node) => navigate(`/graph?node=${node}`)}
            onEdge={() => navigate(open)}
          />
        </Suspense>
      )}
    </Card>
  );
}

function CompareRow({
  label,
  rag,
  graph,
  ragText,
  graphText,
  scale,
  lowerIsBetter,
}: {
  label: string;
  rag: number;
  graph: number;
  ragText: string;
  graphText: string;
  scale: number;
  lowerIsBetter?: boolean;
}) {
  const { t } = useI18n();
  return (
    <div className="compare">
      <p className="compare__label">
        {label}
        {lowerIsBetter && <span className="muted"> · {t("home.eval.lowerBetter")}</span>}
      </p>
      {[
        { key: "rag", name: t("home.modeRag"), value: rag, text: ragText },
        { key: "graph", name: t("home.modeGraph"), value: graph, text: graphText },
      ].map((side) => (
        <div className={`compare__row compare__row--${side.key}`} key={side.key}>
          <span className="compare__name">{side.name}</span>
          <svg className="compare__svg" focusable="false" aria-hidden="true">
            <rect className="compare__bar" x="0" y="15%" height="70%" rx="4" width={`${(100 * side.value) / scale}%`} />
          </svg>
          <span className="compare__value">{side.text}</span>
        </div>
      ))}
    </div>
  );
}

function Evaluation() {
  const { t, number } = useI18n();
  const { rag, graph } = EVALUATION;
  const ragCited = percent(rag.multiHopCited[0], rag.multiHopCited[1]);
  const graphCited = percent(graph.multiHopCited[0], graph.multiHopCited[1]);
  return (
    <Card icon="chart" tone="warm" title={t("home.eval.title")}>
      <p className="muted">{t("home.eval.intro")}</p>
      <CompareRow
        label={t("home.eval.judge")}
        rag={rag.judge}
        graph={graph.judge}
        ragText={`${number(rag.judge)}%`}
        graphText={`${number(graph.judge)}%`}
        scale={100}
      />
      <CompareRow
        label={t("home.eval.cited")}
        rag={ragCited}
        graph={graphCited}
        ragText={t("home.eval.ofN", { part: number(rag.multiHopCited[0]), whole: number(rag.multiHopCited[1]) })}
        graphText={t("home.eval.ofN", {
          part: number(graph.multiHopCited[0]),
          whole: number(graph.multiHopCited[1]),
        })}
        scale={100}
      />
      <CompareRow
        label={t("home.eval.seconds")}
        rag={rag.seconds}
        graph={graph.seconds}
        ragText={t("home.eval.secondsN", { n: number(rag.seconds) })}
        graphText={t("home.eval.secondsN", { n: number(graph.seconds) })}
        scale={50}
        lowerIsBetter
      />
      <p className="compare__runs">
        {t("home.eval.runs", { rag: rag.run, ragDate: rag.date, graph: graph.run, graphDate: graph.date })}
      </p>
      <p className="muted">{t("home.eval.later")}</p>
    </Card>
  );
}

export function Home() {
  const { t } = useI18n();
  const [overview, reload] = useLoad<Overview>(() => api.overview(), []);
  const data = overview.state === "ready" ? overview.data : null;
  return (
    <div className="stack stack--page">
      <Hero />
      {overview.state === "error" && <ErrorMessage status={overview.status} onRetry={reload} />}
      <div className="section-head">
        <h2 className="section-head__title">{t("home.storedHeading")}</h2>
        <p className="section-head__intro">{t("home.storedIntro")}</p>
      </div>
      <Stored overview={data} />
      <Charts overview={data} />
      <Latest overview={data} />
      <div className="split">
        {data?.featured_landmark ? (
          <GraphTeaser landmark={data.featured_landmark} />
        ) : (
          <Card icon="graph" tone="violet" title={t("home.graphEmpty")}>
            <EmptyState
              icon="graph"
              title={t("home.graphEmpty")}
              text={t("home.graphEmptyNext")}
              action={
                <ButtonLink to="/graph" icon="graph">
                  {t("nav.graph")}
                </ButtonLink>
              }
            />
          </Card>
        )}
        <Evaluation />
      </div>
    </div>
  );
}
