/*
 * The listing page (P19 step 3): a header with the title, the price
 * and the facts; the text; what the graph knows about the listing,
 * each fact with the words it rests on; the versions as a timeline;
 * similar listings; the fields and the raw page, folded.
 */
import { useState } from "react";
import type { ReactNode } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";

import { api } from "../api";
import type {
  Block,
  DocumentDetail,
  DocumentSummary,
  FieldValue,
  GraphNeighbors,
  Page,
  RawPage,
  SiteInfo,
  VersionInfo,
} from "../api";
import { Waiting, usePlaceName } from "../components";
import { useLoad } from "../hooks";
import { useI18n } from "../i18n";
import { Icon } from "../ui/icons";
import type { IconName } from "../ui/iconNames";
import { ListingCard, Price, TYPE_ICON } from "../ui/ListingCard";
import { Badge, Button, ButtonLink, Card, EmptyState, Skeleton } from "../ui/parts";
import { GRAPH_GROUPS, agreedFacts, graphFacts, plainChanges, ruleReason, seenAndChanged, typeGroup } from "./searchParts";
import type { AgreeKey, GraphFact, GraphGroupKey } from "./searchParts";

const SIMILAR = 4;

/* --- the text ---------------------------------------------------------------------- */

/** The cleaned content, block by block, in the order of the page. */
function Blocks({ blocks }: { blocks: Block[] }) {
  const { t } = useI18n();
  return (
    <div className="content reading">
      {blocks.map((block, index) => {
        switch (block.type) {
          case "heading":
            return (
              <h3 className="content__heading" dir="auto" key={index}>
                {block.text}
              </h3>
            );
          case "paragraph":
            return (
              <p className="content__text" dir="auto" key={index}>
                {block.text}
              </p>
            );
          case "list":
            return (
              <ul className="content__list" dir="auto" key={index}>
                {block.items.map((item, position) => (
                  <li key={position}>{item}</li>
                ))}
              </ul>
            );
          case "table": {
            const headerRows = block.header_rows ?? 0;
            return (
              <div className="table-wrap" key={index}>
                <table className="table table--compact">
                  <caption className="table__caption" dir="auto">
                    {block.caption || t("document.tableCaption")}
                  </caption>
                  {headerRows > 0 && (
                    <thead>
                      {block.rows.slice(0, headerRows).map((row, position) => (
                        <tr key={position}>
                          {row.map((cell, column) => (
                            <th dir="auto" key={column}>
                              {cell}
                            </th>
                          ))}
                        </tr>
                      ))}
                    </thead>
                  )}
                  <tbody>
                    {block.rows.slice(headerRows).map((row, position) => (
                      <tr key={position}>
                        {row.map((cell, column) => (
                          <td dir="auto" key={column}>
                            {cell}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            );
          }
          default:
            return null;
        }
      })}
    </div>
  );
}

function useValue(): (field: string, value: FieldValue) => string {
  const { t, label, number } = useI18n();
  return (field, value) => {
    if (value === null || value === undefined) {
      return t("app.none");
    }
    if (typeof value === "boolean") {
      return value ? t("app.yes") : t("app.no");
    }
    if (typeof value === "number") {
      return field === "latitude" || field === "longitude" ? String(value) : number(value);
    }
    if (field === "property_type") {
      return label("types", value);
    }
    if (field === "price_period") {
      return value === "unknown" ? t("listing.noPeriod") : label("periods", value);
    }
    return value;
  };
}

/* --- the header ---------------------------------------------------------------------- */

function Fact({ icon, label, children }: { icon: IconName; label: string; children: ReactNode }) {
  return (
    <div className="fact">
      <dt className="fact__label">
        <Icon name={icon} />
        {label}
      </dt>
      <dd className="fact__value">{children}</dd>
    </div>
  );
}

function Header({
  document,
  versions,
  siteName,
  graphNode,
}: {
  document: DocumentDetail;
  versions: VersionInfo[] | null;
  siteName: string;
  graphNode: number | null;
}) {
  const { t, label, number, date } = useI18n();
  const placeName = usePlaceName();
  const where = placeName(document.place) ?? document.location_text;
  const group = typeGroup(document.property_type);
  const seen = versions === null ? null : seenAndChanged(versions);
  return (
    <header className={`listing-hero listing-hero--${group}`}>
      <div className="listing-hero__main">
        <div className="listing-hero__badges">
          <span className="listing-card__type">
            <Icon name={TYPE_ICON[group]} />
            {document.property_type ? label("types", document.property_type) : t("listing.noType")}
          </span>
          <Badge tone="blue">{siteName}</Badge>
          {document.removed && <Badge tone="bad">{t("search.removed")}</Badge>}
        </div>
        <h1 className="listing-hero__title" dir="auto">
          {document.title}
        </h1>
        {where && (
          <p className="listing-hero__where" dir="auto">
            <Icon name="pin" />
            {where}
          </p>
        )}
        <Price item={document} large />
        <div className="listing-hero__actions">
          <a className="button button--warm" href={document.url} target="_blank" rel="noreferrer noopener">
            <Icon name="external" />
            {t("pages.openOnSite")}
          </a>
          {graphNode !== null && (
            <ButtonLink to={`/graph?node=${graphNode}`} variant="quiet" icon="graph">
              {t("listing.graph.open")}
            </ButtonLink>
          )}
        </div>
        {document.variants.length > 0 && (
          <p className="muted">
            {t("document.otherLanguage")}{" "}
            {document.variants.map((variant) => (
              <Link key={variant.id} className="inline-link" to={`/documents/${variant.id}`}>
                {label("languages", variant.lang ?? "en")}
              </Link>
            ))}
          </p>
        )}
      </div>
      <dl className="listing-hero__facts">
        <Fact icon="pin" label={t("search.place")}>
          <span dir="auto">{where ?? t("app.none")}</span>
        </Fact>
        <Fact icon={TYPE_ICON[group]} label={t("search.type")}>
          {document.property_type ? label("types", document.property_type) : t("app.none")}
        </Fact>
        <Fact icon="area" label={t("listing.area")}>
          {document.area_m2 === null ? t("app.none") : t("search.area", { n: number(document.area_m2) })}
        </Fact>
        <Fact icon="bed" label={t("search.bedrooms")}>
          {document.bedrooms === null ? t("app.none") : number(document.bedrooms)}
        </Fact>
        <Fact icon="globe" label={t("search.site")}>
          {siteName}
        </Fact>
        <Fact icon="clock" label={t("listing.firstSeen")}>
          {seen === null ? <Skeleton lines={1} /> : seen.first === null ? t("app.none") : date(seen.first)}
        </Fact>
        <Fact icon="history" label={t("listing.lastChanged")}>
          {seen === null ? (
            <Skeleton lines={1} />
          ) : seen.changed === null ? (
            t("listing.neverChanged")
          ) : (
            date(seen.changed)
          )}
        </Fact>
      </dl>
    </header>
  );
}

/* --- the graph box ------------------------------------------------------------------- */

const GROUP_ICON: Record<GraphGroupKey, IconName> = {
  NEAR: "flag",
  IN_PROJECT: "building",
  HAS_AMENITY: "spark",
  SAME_PROPERTY_AS: "link",
};

/**
 * "Probably the same property", in words: what this listing and the
 * other one both state alike (from their stored fields), with the
 * resolver's own reason in small muted text.
 */
function SameProperty({ fact, self, siteNames }: { fact: GraphFact; self: DocumentDetail; siteNames: Map<string, string> }) {
  const { t, label, number } = useI18n();
  const placeName = usePlaceName();
  const [other] = useLoad<DocumentDetail | null>(
    () => (fact.document === null ? Promise.resolve(null) : api.document(fact.document, null)),
    [fact.document],
  );
  const stored = fact.rests.map(ruleReason);
  const value = (key: AgreeKey): string => {
    switch (key) {
      case "type":
        return label("types", self.property_type ?? "");
      case "place":
        return placeName(self.place) ?? "";
      case "area":
        return t("listing.graph.same.area", { n: number(self.area_m2 ?? 0) });
      case "price":
        return t("listing.graph.same.price", { n: number(Math.round(self.price_monthly ?? 0)) });
      case "bedrooms":
        return t("listing.graph.same.bedrooms", { n: number(self.bedrooms ?? 0) });
    }
  };
  return (
    <li className="graph-fact">
      <div className="graph-fact__head">
        <Link to={`/documents/${fact.document}`} dir="auto">
          {(other.state === "ready" && other.data?.title) || fact.name}
        </Link>
      </div>
      {other.state !== "ready" ? (
        <Skeleton lines={1} />
      ) : other.data === null ? null : (
        (() => {
          const agreed = agreedFacts(self, other.data);
          const sites = {
            a: siteNames.get(self.site) ?? self.site,
            b: siteNames.get(other.data.site) ?? other.data.site,
          };
          return (
            <p className="graph-fact__sentence">
              {agreed.length > 0
                ? t("listing.graph.same.agree", { ...sites, facts: agreed.map(value).join(t("listing.graph.same.joiner")) })
                : t("listing.graph.same.none", sites)}
            </p>
          );
        })()
      )}
      {stored.map((item) => (
        <p key={item.reason} className="graph-fact__rule muted" dir="ltr">
          {item.rule !== null && <span>{t("listing.graph.same.rule", { rule: item.rule })} </span>}
          {item.reason}
        </p>
      ))}
    </li>
  );
}

function FactLine({ fact, group }: { fact: GraphFact; group: GraphGroupKey }) {
  const { t, language } = useI18n();
  const name = (language === "ar" && fact.name_ar) || fact.name;
  return (
    <li className="graph-fact">
      <div className="graph-fact__head">
        {group === "SAME_PROPERTY_AS" && fact.document !== null ? (
          <Link to={`/documents/${fact.document}`} dir="auto">
            {name}
          </Link>
        ) : (
          <Link to={`/graph?node=${fact.node}`} dir="auto">
            {name}
          </Link>
        )}
        {fact.distance !== null && (
          <Badge tone="warm">
            <bdi>{fact.distance}</bdi>
          </Badge>
        )}
      </div>
      {fact.rests.length > 0 && (
        <ul className="graph-fact__rests">
          {fact.rests.map((text) => (
            <li key={text} dir="auto">
              <q>{text}</q>
            </li>
          ))}
        </ul>
      )}
      {fact.rests.length === 0 && <p className="muted">{t("listing.graph.noWords")}</p>}
    </li>
  );
}

function InGraph({
  document,
  siteNames,
  onNode,
}: {
  document: DocumentDetail;
  siteNames: Map<string, string>;
  onNode: (id: number | null) => void;
}) {
  const documentId = document.id;
  const { t, number } = useI18n();
  const [found] = useLoad<{ node: number | null; walk: GraphNeighbors | null }>(async () => {
    const nodes = await api.graphNodes(String(documentId), "Listing");
    const node = nodes.items.find((item) => item.key === String(documentId)) ?? null;
    onNode(node?.id ?? null);
    if (node === null) {
      return { node: null, walk: null };
    }
    return { node: node.id, walk: await api.graphNeighbors(node.id, 1) };
  }, [documentId]);

  return (
    <Card icon="graph" tone="violet" title={t("listing.graph.heading")}>
      <p className="muted">{t("listing.graph.intro")}</p>
      {found.state !== "ready" ? (
        <Waiting result={found} />
      ) : found.data.walk === null || found.data.node === null ? (
        <EmptyState
          icon="graph"
          title={t("listing.graph.notThere")}
          text={t("listing.graph.notThereNext")}
          action={
            <ButtonLink to="/graph" variant="quiet" icon="graph">
              {t("nav.graph")}
            </ButtonLink>
          }
        />
      ) : (
        (() => {
          const facts = graphFacts(found.data.node, found.data.walk.nodes, found.data.walk.edges);
          const any = GRAPH_GROUPS.some((group) => facts[group].length > 0);
          return (
            <>
              {any ? (
                <div className="graph-groups">
                  {GRAPH_GROUPS.filter((group) => facts[group].length > 0).map((group) => (
                    <section key={group} className="graph-group">
                      <h3 className="graph-group__title">
                        <Icon name={GROUP_ICON[group]} />
                        {t(`listing.graph.groups.${group}`)}
                        <span className="muted"> ({number(facts[group].length)})</span>
                      </h3>
                      <ul className="graph-group__list">
                        {facts[group].map((fact) =>
                          group === "SAME_PROPERTY_AS" && fact.document !== null ? (
                            <SameProperty key={fact.edge} fact={fact} self={document} siteNames={siteNames} />
                          ) : (
                            <FactLine key={fact.edge} fact={fact} group={group} />
                          ),
                        )}
                      </ul>
                    </section>
                  ))}
                </div>
              ) : (
                <p className="muted">{t("listing.graph.onlyFields")}</p>
              )}
              <ButtonLink to={`/graph?node=${found.data.node}`} variant="quiet" icon="graph">
                {t("listing.graph.open")}
              </ButtonLink>
            </>
          );
        })()
      )}
    </Card>
  );
}

/* --- the versions -------------------------------------------------------------------- */

function Timeline({
  versions,
  shown,
  onView,
}: {
  versions: VersionInfo[];
  shown: number;
  onView: (version: number) => void;
}) {
  const { t, label, date } = useI18n();
  const show = useValue();
  return (
    <ol className="timeline">
      {versions.map((version) => {
        const changes = plainChanges(version);
        return (
          <li className={version.version === shown ? "timeline__item timeline__item--shown" : "timeline__item"} key={version.version}>
            <span className="timeline__dot" aria-hidden="true" />
            <div className="timeline__body">
              <div className="timeline__head">
                <strong>{t("document.version", { n: version.version })}</strong>
                <span className="muted">{date(version.crawl_time)}</span>
                {!version.first && (
                  <Badge tone={version.change_source === "extractor" ? "violet" : "teal"}>
                    {version.change_source === "extractor" ? t("document.changedByExtractor") : t("document.changedBySite")}
                  </Badge>
                )}
                {version.version === shown ? (
                  <span className="muted">{t("document.viewing")}</span>
                ) : (
                  <Button variant="quiet" onClick={() => onView(version.version)}>
                    {t("document.view")}
                  </Button>
                )}
              </div>
              {version.first && <p className="muted">{t("listing.firstStored")}</p>}
              {changes.length > 0 && (
                <ul className="timeline__changes">
                  {changes.map((item) => (
                    <li key={item.field}>
                      <span className="timeline__field">{label("fields", item.field)}</span>{" "}
                      {t("listing.changed", {
                        before: show(item.field, item.before as FieldValue),
                        after: show(item.field, item.after as FieldValue),
                      })}
                    </li>
                  ))}
                </ul>
              )}
              {version.title_changed && <p className="muted">{t("document.titleChanged")}</p>}
              {version.text_changed && <p className="muted">{t("document.textChanged")}</p>}
              {!version.first && changes.length === 0 && !version.title_changed && !version.text_changed && (
                <p className="muted">{t("listing.nothingShown")}</p>
              )}
            </div>
          </li>
        );
      })}
    </ol>
  );
}

/* --- similar listings ---------------------------------------------------------------- */

function Similar({ document, siteNames }: { document: DocumentDetail; siteNames: Map<string, string> }) {
  const { t } = useI18n();
  const place = document.place?.id ?? null;
  const type = document.property_type ?? "";
  const [result] = useLoad<Page<DocumentSummary> | null>(
    () =>
      place === null
        ? Promise.resolve(null)
        : api.documents({ place, property_type: type }, SIMILAR + 1 + document.variants.length, 0),
    [place, type, document.id],
  );
  if (place === null) {
    return null;
  }
  const hidden = new Set([document.id, ...document.variants.map((variant) => variant.id)]);
  const items = result.state === "ready" && result.data !== null ? result.data.items.filter((item) => !hidden.has(item.id)).slice(0, SIMILAR) : [];
  const searchAddress = `/search?place=${place}${type ? `&type=${encodeURIComponent(type)}` : ""}`;
  return (
    <Card
      icon="layers"
      tone="teal"
      title={t("listing.similar.heading")}
      action={
        <ButtonLink to={searchAddress} variant="quiet" icon="search">
          {t("listing.similar.all")}
        </ButtonLink>
      }
    >
      <p className="muted">{t("listing.similar.intro")}</p>
      {result.state !== "ready" ? (
        <Waiting result={result} />
      ) : items.length === 0 ? (
        <p className="muted">{t("listing.similar.none")}</p>
      ) : (
        <div className="listing-grid">
          {items.map((item) => (
            <ListingCard key={item.id} item={item} siteName={siteNames.get(item.site) ?? item.site} />
          ))}
        </div>
      )}
    </Card>
  );
}

/* --- folded: the fields and the raw page ---------------------------------------------- */

function Fields({ document }: { document: DocumentDetail }) {
  const { t, label } = useI18n();
  const show = useValue();
  return (
    <div className="table-wrap">
      <table className="table table--compact">
        <thead>
          <tr>
            <th>{t("document.field")}</th>
            <th>{t("document.value")}</th>
            <th>{t("document.from")}</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(document.fields).map(([field, value]) => {
            const source = document.field_sources[field] ?? "";
            const kind = source.split(":")[0];
            return (
              <tr key={field}>
                <td>{label("fields", field)}</td>
                <td dir="auto">{show(field, value)}</td>
                <td>
                  {source !== "" && (
                    <span className={`badge badge--${kind}`} title={source}>
                      {label("sources", kind)}
                    </span>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

/** The raw page: fetched on request and shown as text only, contact details masked. */
function Raw({ pageId }: { pageId: number }) {
  const { t, number, date } = useI18n();
  const [open, setOpen] = useState(false);
  const [result] = useLoad<RawPage | null>(() => (open ? api.rawPage(pageId) : Promise.resolve(null)), [pageId, open]);
  return (
    <details className="card fold" onToggle={(event) => setOpen((event.target as HTMLDetailsElement).open)}>
      <summary className="fold__title">
        <Icon name="layers" />
        {t("document.raw")}
      </summary>
      <p className="muted">{t("document.rawIntro")}</p>
      {open && <Waiting result={result} />}
      {open && result.state === "ready" && result.data !== null && (
        <>
          {result.data.html === null || result.data.fetch === null ? (
            <p className="muted">{t("document.rawNone")}</p>
          ) : (
            <>
              <p className="muted">
                {t("document.rawFetched", {
                  time: date(result.data.fetch.fetched_at),
                  code: result.data.fetch.status_code ?? 0,
                  size: number(result.data.size ?? 0),
                  masked: number(result.data.contacts_masked),
                })}
              </p>
              <pre className="raw" dir="ltr">
                {result.data.html}
              </pre>
            </>
          )}
        </>
      )}
    </details>
  );
}

/* --- the page ---------------------------------------------------------------------- */

export function DocumentView() {
  const { t } = useI18n();
  const { id } = useParams();
  const [params, setParams] = useSearchParams();
  const documentId = Number(id);
  const version = params.get("version") === null ? null : Number(params.get("version"));
  const [result, reload] = useLoad(() => api.document(documentId, version), [documentId, version]);
  const [versions] = useLoad(() => api.versions(documentId), [documentId]);
  const [sites] = useLoad<SiteInfo[]>(() => api.sites(), []);
  const [graphNode, setGraphNode] = useState<number | null>(null);
  const siteNames = new Map(sites.state === "ready" ? sites.data.map((site) => [site.key, site.name]) : []);

  if (result.state !== "ready") {
    return (
      <div className="stack">
        <p>
          <Link to="/search">{t("document.back")}</Link>
        </p>
        {result.state === "error" && result.status === 404 ? (
          <EmptyState
            icon="search"
            title={t("listing.missing")}
            text={t("listing.missingNext")}
            action={
              <ButtonLink to="/search" icon="search">
                {t("search.heading")}
              </ButtonLink>
            }
          />
        ) : (
          <section className="card">
            <Waiting result={result} onRetry={reload} />
          </section>
        )}
      </div>
    );
  }
  const document = result.data;
  const hasRemovedMark = document.blocks.some((block) => "text" in block && block.text.includes("[removed]"));

  return (
    <div className="stack">
      <p>
        <Link to="/search" className="back-link">
          <Icon name="arrow" />
          {t("document.back")}
        </Link>
      </p>
      {document.removed && <p className="notice notice--bad">{t("document.removed")}</p>}
      {!document.is_current && (
        <p className="notice">
          {t("document.oldVersion", { n: document.shown_version })}{" "}
          <Button variant="quiet" onClick={() => setParams({})}>
            {t("document.showCurrent")}
          </Button>
        </p>
      )}
      <Header
        document={document}
        versions={versions.state === "ready" ? versions.data : null}
        siteName={siteNames.get(document.site) ?? document.site}
        graphNode={graphNode}
      />

      <div className="listing-layout">
        <Card icon="inbox" title={t("listing.text")}>
          {hasRemovedMark && <p className="muted">{t("document.contactsNote")}</p>}
          <Blocks blocks={document.blocks} />
        </Card>
        <InGraph document={document} siteNames={siteNames} onNode={setGraphNode} />
      </div>

      <Card icon="history" tone="warm" title={t("document.history")}>
        <p className="muted">{t("document.historyIntro")}</p>
        <Waiting result={versions} />
        {versions.state === "ready" && (
          <Timeline
            versions={versions.data}
            shown={document.shown_version}
            onView={(next) => {
              setParams(next === document.version ? {} : { version: String(next) });
              window.scrollTo({ top: 0 });
            }}
          />
        )}
      </Card>

      <Similar document={document} siteNames={siteNames} />

      <details className="card fold">
        <summary className="fold__title">
          <Icon name="nodes" />
          {t("listing.allFields")}
        </summary>
        <Fields document={document} />
      </details>

      <Raw pageId={document.page_id} />
    </div>
  );
}
