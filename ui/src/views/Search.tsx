/*
 * The Search page (P19 step 3): words, or words and meaning, over the
 * listings; filters in a side column (a drawer on a narrow screen),
 * the active filters as chips, the results as cards or a compact table,
 * and the address holding everything so a search can be shared.
 */
import { useEffect, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { api } from "../api";
import type {
  DocumentDetail,
  DocumentSummary,
  HybridHit,
  HybridPage,
  ListingFilters,
  Page,
  PlaceInfo,
  RentRow,
  SearchResult,
  SiteInfo,
} from "../api";
import { Waiting, namesIn, usePlaceName } from "../components";
import { useLoad } from "../hooks";
import { useI18n } from "../i18n";
import { Icon } from "../ui/icons";
import { ListingCard, Price, TYPE_ICON } from "../ui/ListingCard";
import { Badge, Button, ButtonLink, EmptyState, PageHeader, Segmented, Skeleton } from "../ui/parts";
import {
  activeFilters,
  askAddress,
  change,
  documentsSort,
  filtersOffered,
  foundBy,
  pageCount,
  readCriteria,
  readView,
  sortsOffered,
  toAddress,
  toLoosen,
  typeGroup,
  withoutFilter,
  withoutFilters,
} from "./searchParts";
import type { Criteria, FilterKey, ResultView, SearchMode, SortKey } from "./searchParts";

const PAGE_SIZE = 12;
/** Hybrid search has no paging: this many hits are fetched and paged here. */
const HYBRID_HITS = 48;
const RENT_ROWS = 12;
const VIEW_KEY = "search.view";
const TYPES = [
  "apartment",
  "office",
  "commercial",
  "shop",
  "warehouse",
  "chalet",
  "building",
  "land",
  "villa",
  "factory",
  "house",
];
const BEDROOMS = ["1", "2", "3", "4", "5"];

function toFilters(criteria: Criteria): ListingFilters {
  return {
    site: criteria.site,
    place: criteria.place === "" ? null : Number(criteria.place),
    property_type: criteria.type,
    min_price: criteria.minPrice === "" ? null : Number(criteria.minPrice),
    max_price: criteria.maxPrice === "" ? null : Number(criteria.maxPrice),
    bedrooms: criteria.bedrooms === "" ? null : Number(criteria.bedrooms),
  };
}

function useView(): [ResultView, (view: ResultView) => void] {
  const [view, setView] = useState<ResultView>(() => {
    try {
      return readView(window.localStorage.getItem(VIEW_KEY));
    } catch {
      return "cards";
    }
  });
  return [
    view,
    (next) => {
      setView(next);
      try {
        window.localStorage.setItem(VIEW_KEY, next);
      } catch {
        // A browser that keeps nothing still switches for this visit.
      }
    },
  ];
}

/* --- the words ----------------------------------------------------------------- */

function SearchBar({ criteria, onSearch }: { criteria: Criteria; onSearch: (q: string, mode: SearchMode) => void }) {
  const { t } = useI18n();
  const [words, setWords] = useState(criteria.q);
  const [mode, setMode] = useState<SearchMode>(criteria.mode);
  useEffect(() => {
    setWords(criteria.q);
    setMode(criteria.mode);
  }, [criteria.q, criteria.mode]);

  function submit(event: FormEvent) {
    event.preventDefault();
    onSearch(words.trim(), mode);
  }

  return (
    <form className="search-bar" onSubmit={submit} role="search">
      <label className="visually-hidden" htmlFor="search-words">
        {t("search.query")}
      </label>
      <div className="search-bar__row">
        <span className="search-bar__icon">
          <Icon name="search" />
        </span>
        <input
          id="search-words"
          className="search-bar__input"
          type="search"
          dir="auto"
          maxLength={200}
          placeholder={t("search.placeholder")}
          value={words}
          onChange={(event) => setWords(event.target.value)}
        />
        <Button type="submit" variant="warm">
          {t("search.submit")}
        </Button>
      </div>
      <div className="search-bar__options">
        <Segmented<SearchMode>
          label={t("search.mode.label")}
          value={mode}
          onChange={(next) => {
            setMode(next);
            if (words.trim() !== "") {
              onSearch(words.trim(), next);
            }
          }}
          options={[
            { value: "words", label: t("search.mode.words"), hint: t("search.mode.wordsHint") },
            { value: "meaning", label: t("search.mode.meaning"), hint: t("search.mode.meaningHint") },
          ]}
        />
        <p className="muted search-bar__help">{t(mode === "meaning" ? "search.mode.meaningHint" : "search.help")}</p>
      </div>
    </form>
  );
}

/* --- the filters ------------------------------------------------------------------ */

function FilterGroup({ title, children }: { title: string; children: ReactNode }) {
  return (
    <fieldset className="filter-group">
      <legend className="filter-group__title">{title}</legend>
      {children}
    </fieldset>
  );
}

function Filters({
  criteria,
  sites,
  places,
  onChange,
  onClose,
}: {
  criteria: Criteria;
  sites: SiteInfo[];
  places: PlaceInfo[];
  onChange: (patch: Partial<Criteria>) => void;
  onClose: () => void;
}) {
  const { t, label, language, number } = useI18n();
  const offered = filtersOffered(criteria);
  const [prices, setPrices] = useState({ min: criteria.minPrice, max: criteria.maxPrice });
  useEffect(() => setPrices({ min: criteria.minPrice, max: criteria.maxPrice }), [criteria.minPrice, criteria.maxPrice]);
  const shownPlaces = places.filter((place) => place.level !== "locality" || place.listings > 0);
  const placeName = (place: PlaceInfo) => (language === "ar" && place.name_ar) || place.name_en;
  const only = (key: FilterKey) => offered.includes(key);

  return (
    <div className="search-filters__inner">
      <div className="search-filters__head">
        <h2 className="search-filters__title">
          <Icon name="layers" />
          {t("search.filters.heading")}
        </h2>
        <button className="icon-button search-filters__close" type="button" onClick={onClose} aria-label={t("search.filters.close")}>
          <Icon name="close" />
        </button>
      </div>
      {offered.length === 1 && <p className="muted">{t("search.filters.meaningOnly")}</p>}

      <FilterGroup title={t("search.site")}>
        <select className="input" value={criteria.site} onChange={(event) => onChange({ site: event.target.value })}>
          <option value="">{t("app.all")}</option>
          {sites.map((site) => (
            <option key={site.key} value={site.key}>
              {site.test ? `${site.name} (${t("search.includeTest")})` : site.name}
            </option>
          ))}
        </select>
      </FilterGroup>

      {only("place") && (
        <FilterGroup title={t("search.place")}>
          <select className="input" value={criteria.place} onChange={(event) => onChange({ place: event.target.value })}>
            <option value="">{t("app.all")}</option>
            {(["governorate", "district", "locality"] as const).map((level) => (
              <optgroup key={level} label={t(`levels.${level}`)}>
                {shownPlaces
                  .filter((place) => place.level === level)
                  .map((place) => (
                    <option key={place.id} value={place.id}>
                      {level === "locality" ? `${placeName(place)} (${number(place.listings)})` : placeName(place)}
                    </option>
                  ))}
              </optgroup>
            ))}
          </select>
        </FilterGroup>
      )}

      {only("type") && (
        <FilterGroup title={t("search.type")}>
          <div className="type-picks">
            {TYPES.map((type) => (
              <button
                key={type}
                type="button"
                className={`type-pick type-pick--${typeGroup(type)}`}
                aria-pressed={criteria.type === type}
                onClick={() => onChange({ type: criteria.type === type ? "" : type })}
              >
                <Icon name={TYPE_ICON[typeGroup(type)]} />
                {label("types", type)}
              </button>
            ))}
          </div>
        </FilterGroup>
      )}

      {only("minPrice") && (
        <FilterGroup title={t("search.filters.price")}>
          <form
            className="price-range"
            onSubmit={(event) => {
              event.preventDefault();
              onChange({ minPrice: prices.min.trim(), maxPrice: prices.max.trim() });
            }}
          >
            <label className="price-range__field">
              <span className="field__label">{t("search.filters.from")}</span>
              <input
                className="input"
                type="number"
                inputMode="numeric"
                min={0}
                value={prices.min}
                onChange={(event) => setPrices({ ...prices, min: event.target.value })}
              />
            </label>
            <label className="price-range__field">
              <span className="field__label">{t("search.filters.to")}</span>
              <input
                className="input"
                type="number"
                inputMode="numeric"
                min={0}
                value={prices.max}
                onChange={(event) => setPrices({ ...prices, max: event.target.value })}
              />
            </label>
            <Button type="submit" variant="quiet">
              {t("search.filters.applyPrice")}
            </Button>
          </form>
          <p className="muted filter-group__note">{t("search.filters.priceNote")}</p>
        </FilterGroup>
      )}

      {only("bedrooms") && (
        <FilterGroup title={t("search.bedrooms")}>
          <div className="type-picks">
            {BEDROOMS.map((value) => (
              <button
                key={value}
                type="button"
                className="type-pick"
                aria-pressed={criteria.bedrooms === value}
                onClick={() => onChange({ bedrooms: criteria.bedrooms === value ? "" : value })}
              >
                {number(Number(value))}
              </button>
            ))}
          </div>
        </FilterGroup>
      )}
    </div>
  );
}

/** The active filters as chips, each removable, and "clear all". */
function FilterChips({
  criteria,
  sites,
  places,
  onChange,
}: {
  criteria: Criteria;
  sites: Map<string, string>;
  places: PlaceInfo[];
  onChange: (next: Criteria) => void;
}) {
  const { t, label, language, number } = useI18n();
  const active = activeFilters(criteria);
  if (active.length === 0) {
    return null;
  }
  const shown = (key: FilterKey, value: string): string => {
    switch (key) {
      case "site":
        return sites.get(value) ?? value;
      case "place": {
        const place = places.find((item) => String(item.id) === value);
        return place === undefined ? value : (language === "ar" && place.name_ar) || place.name_en;
      }
      case "type":
        return label("types", value);
      case "minPrice":
        return t("search.chips.min", { amount: number(Number(value)) });
      case "maxPrice":
        return t("search.chips.max", { amount: number(Number(value)) });
      case "bedrooms":
        return t("search.bedroomsN", { n: number(Number(value)) });
    }
  };
  return (
    <div className="filter-chips" aria-label={t("search.chips.label")}>
      {active.map((filter) => (
        <button
          key={filter.key}
          type="button"
          className="filter-chip"
          onClick={() => onChange(withoutFilter(criteria, filter.key))}
          aria-label={t("search.chips.remove", { what: shown(filter.key, filter.value) })}
        >
          <span dir="auto">{shown(filter.key, filter.value)}</span>
          <Icon name="close" />
        </button>
      ))}
      {active.length > 1 && (
        <button type="button" className="inline-link filter-chips__clear" onClick={() => onChange(withoutFilters(criteria))}>
          {t("search.chips.clear")}
        </button>
      )}
    </div>
  );
}

/* --- the results ------------------------------------------------------------------ */

function ResultTable({ items, siteNames }: { items: DocumentSummary[]; siteNames: Map<string, string> }) {
  const { t, label, number } = useI18n();
  const placeName = usePlaceName();
  return (
    <div className="table-wrap">
      <table className="table table--compact">
        <caption className="visually-hidden">{t("search.table.caption")}</caption>
        <thead>
          <tr>
            <th>{t("search.table.listing")}</th>
            <th>{t("listing.price")}</th>
            <th>{t("search.place")}</th>
            <th>{t("search.type")}</th>
            <th className="num">{t("listing.area")}</th>
            <th className="num">{t("search.bedrooms")}</th>
            <th>{t("search.site")}</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item) => (
            <tr key={item.id} className={item.removed ? "row--removed" : undefined}>
              <td dir="auto">
                <Link to={`/documents/${item.id}`}>{item.title}</Link>
                {item.removed && (
                  <>
                    {" "}
                    <Badge tone="bad">{t("search.removed")}</Badge>
                  </>
                )}
              </td>
              <td>
                <Price item={item} />
              </td>
              <td dir="auto">{placeName(item.place) ?? item.location_text ?? t("app.none")}</td>
              <td>{item.property_type ? label("types", item.property_type) : t("app.none")}</td>
              <td className="num">{item.area_m2 === null ? t("app.none") : number(item.area_m2)}</td>
              <td className="num">{item.bedrooms === null ? t("app.none") : number(item.bedrooms)}</td>
              <td>{siteNames.get(item.site) ?? item.site}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function isSearchResult(item: DocumentSummary | SearchResult): item is SearchResult {
  return "snippet_html" in item;
}

/** A hybrid hit carries no fields: its card loads the listing. */
function HybridCard({ hit, siteName }: { hit: HybridHit; siteName: string }) {
  const [document] = useLoad<DocumentDetail>(() => api.document(hit.document_id, null), [hit.document_id]);
  if (document.state !== "ready") {
    return (
      <article className="listing-card">
        <p className="listing-card__title" dir="auto">
          {hit.title}
        </p>
        <Skeleton lines={2} />
      </article>
    );
  }
  return (
    <ListingCard
      item={document.data}
      siteName={siteName}
      excerpt={hit.excerpt}
      variants={document.data.variants}
      found={foundBy(hit)}
    />
  );
}

function Pager({ page, pages, onPage }: { page: number; pages: number; onPage: (page: number) => void }) {
  const { t, number } = useI18n();
  if (pages <= 1) {
    return null;
  }
  return (
    <nav className="pager" aria-label={t("search.pager")}>
      <Button variant="quiet" disabled={page <= 1} onClick={() => onPage(page - 1)}>
        {t("search.previous")}
      </Button>
      <span className="muted">{t("search.pageOf", { page: number(page), pages: number(pages) })}</span>
      <Button variant="quiet" disabled={page >= pages} onClick={() => onPage(page + 1)}>
        {t("search.next")}
      </Button>
    </nav>
  );
}

/** Nothing found: say so calmly, offer what to loosen and the question. */
function Nothing({ criteria, onChange }: { criteria: Criteria; onChange: (next: Criteria) => void }) {
  const { t } = useI18n();
  const loosen = toLoosen(criteria);
  const anyFilter = loosen.some((key) => key !== "mode" && key !== "q");
  return (
    <EmptyState
      icon="search"
      title={t("search.empty.title")}
      text={t(anyFilter ? "search.empty.loosen" : "search.empty.words")}
      action={
        <div className="empty-actions">
          {loosen.map((key) =>
            key === "mode" ? (
              <Button key={key} variant="quiet" icon="spark" onClick={() => onChange(change(criteria, { mode: "meaning" }))}>
                {t("search.empty.meaning")}
              </Button>
            ) : key === "q" ? null : (
              <Button key={key} variant="quiet" icon="close" onClick={() => onChange(withoutFilter(criteria, key))}>
                {t(`search.empty.without.${key}`)}
              </Button>
            ),
          )}
          {criteria.q !== "" && (
            <ButtonLink to={askAddress(criteria)} variant="warm" icon="ask">
              {t("search.empty.ask")}
            </ButtonLink>
          )}
        </div>
      }
    />
  );
}

function Toolbar({
  total,
  criteria,
  view,
  onView,
  onChange,
  hybrid,
}: {
  total: number | null;
  criteria: Criteria;
  view: ResultView;
  onView: (view: ResultView) => void;
  onChange: (next: Criteria) => void;
  hybrid: boolean;
}) {
  const { t, number } = useI18n();
  const sorts = sortsOffered(criteria);
  return (
    <div className="results-bar">
      <p className="results-bar__count" role="status">
        {total === null
          ? t("search.counting")
          : t(criteria.q === "" ? "search.listings" : "search.results", { n: number(total) })}
      </p>
      <div className="results-bar__controls">
        {hybrid ? (
          <span className="muted">{t("search.sort.fused")}</span>
        ) : sorts.length > 1 ? (
          <label className="results-bar__sort">
            <span className="field__label">{t("search.sort.label")}</span>
            <select
              className="input"
              value={criteria.sort}
              onChange={(event) => onChange(change(criteria, { sort: event.target.value as SortKey }))}
            >
              {sorts.map((sort) => (
                <option key={sort} value={sort}>
                  {t(`search.sort.${sort}`)}
                </option>
              ))}
            </select>
          </label>
        ) : (
          <span className="muted" title={t("search.sort.onlyRelevanceWhy")}>
            {t("search.sort.onlyRelevance")}
          </span>
        )}
        <Segmented<ResultView>
          label={t("search.view.label")}
          value={view}
          onChange={onView}
          options={[
            { value: "cards", label: t("search.view.cards") },
            { value: "table", label: t("search.view.table") },
          ]}
        />
      </div>
    </div>
  );
}

function WordResults({
  criteria,
  view,
  onView,
  siteNames,
  onChange,
}: {
  criteria: Criteria;
  view: ResultView;
  onView: (view: ResultView) => void;
  siteNames: Map<string, string>;
  onChange: (next: Criteria) => void;
}) {
  const offset = (criteria.page - 1) * PAGE_SIZE;
  const searching = criteria.q !== "";
  const key = JSON.stringify({ ...criteria, mode: "words" });
  const [result, reload] = useLoad<Page<DocumentSummary | SearchResult>>(
    () =>
      searching
        ? api.search(criteria.q, toFilters(criteria), PAGE_SIZE, offset)
        : api.documents(toFilters(criteria), PAGE_SIZE, offset, documentsSort(criteria)),
    [key],
  );
  const total = result.state === "ready" ? result.data.total : null;
  return (
    <>
      <Toolbar total={total} criteria={criteria} view={view} onView={onView} onChange={onChange} hybrid={false} />
      {result.state !== "ready" ? (
        <Waiting result={result} onRetry={reload} />
      ) : result.data.total === 0 ? (
        <Nothing criteria={criteria} onChange={onChange} />
      ) : (
        <>
          {view === "table" ? (
            <ResultTable items={result.data.items} siteNames={siteNames} />
          ) : (
            <div className="listing-grid">
              {result.data.items.map((item) => (
                <ListingCard
                  key={item.id}
                  item={item}
                  siteName={siteNames.get(item.site) ?? item.site}
                  titleHtml={isSearchResult(item) ? item.title_html : undefined}
                  snippetHtml={isSearchResult(item) ? item.snippet_html : undefined}
                  variants={isSearchResult(item) ? item.variants : undefined}
                />
              ))}
            </div>
          )}
          <Pager
            page={criteria.page}
            pages={pageCount(result.data.total, PAGE_SIZE)}
            onPage={(page) => {
              onChange(change(criteria, { page }));
              window.scrollTo({ top: 0 });
            }}
          />
        </>
      )}
    </>
  );
}

function MeaningResults({
  criteria,
  view,
  onView,
  siteNames,
  onChange,
}: {
  criteria: Criteria;
  view: ResultView;
  onView: (view: ResultView) => void;
  siteNames: Map<string, string>;
  onChange: (next: Criteria) => void;
}) {
  const { t, number } = useI18n();
  const [result, reload] = useLoad<HybridPage>(() => api.hybrid(criteria.q, criteria.site, HYBRID_HITS), [
    criteria.q,
    criteria.site,
  ]);
  if (result.state !== "ready") {
    return (
      <>
        <p className="muted" role="status">
          {t("search.meaning.waiting")}
        </p>
        <Waiting result={result} onRetry={reload} />
      </>
    );
  }
  const hits = result.data.items;
  const page = hits.slice((criteria.page - 1) * PAGE_SIZE, criteria.page * PAGE_SIZE);
  return (
    <>
      <Toolbar total={hits.length} criteria={criteria} view={view} onView={onView} onChange={onChange} hybrid />
      {!result.data.vector.used && (
        <p className="notice">
          {t("search.meaning.notReady", { s: number(Math.round(result.data.vector.waited_seconds)) })}
        </p>
      )}
      {result.data.total > hits.length && (
        <p className="muted">{t("search.meaning.capped", { n: number(hits.length), total: number(result.data.total) })}</p>
      )}
      {hits.length === 0 ? (
        <Nothing criteria={criteria} onChange={onChange} />
      ) : (
        <>
          {view === "table" ? (
            <div className="table-wrap">
              <table className="table table--compact">
                <caption className="visually-hidden">{t("search.table.caption")}</caption>
                <thead>
                  <tr>
                    <th>{t("search.table.listing")}</th>
                    <th>{t("search.table.found")}</th>
                    <th>{t("search.site")}</th>
                  </tr>
                </thead>
                <tbody>
                  {page.map((hit) => (
                    <tr key={hit.document_id}>
                      <td dir="auto">
                        <Link to={`/documents/${hit.document_id}`}>{hit.title}</Link>
                      </td>
                      <td>{t(`search.found.${foundBy(hit)}`)}</td>
                      <td>{siteNames.get(hit.site_key) ?? hit.site_key}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="listing-grid">
              {page.map((hit) => (
                <HybridCard key={hit.document_id} hit={hit} siteName={siteNames.get(hit.site_key) ?? hit.site_key} />
              ))}
            </div>
          )}
          <Pager
            page={criteria.page}
            pages={pageCount(hits.length, PAGE_SIZE)}
            onPage={(next) => {
              onChange(change(criteria, { page: next }));
              window.scrollTo({ top: 0 });
            }}
          />
        </>
      )}
    </>
  );
}

/* --- the rents (kept from the old page) ------------------------------------------- */

function Rents({ criteria, onShow }: { criteria: Criteria; onShow: (placeId: number, type: string) => void }) {
  const { t, label, language, number } = useI18n();
  const [level, setLevel] = useState("district");
  const [all, setAll] = useState(false);
  const filters = { site: criteria.site, property_type: criteria.type };
  const [result] = useLoad<RentRow[]>(() => api.rents(filters, level, 5), [criteria.site, criteria.type, level]);
  const arabic = language === "ar";
  return (
    <details className="card fold rents">
      <summary className="fold__title">
        <Icon name="chart" />
        {t("rents.heading")}
      </summary>
      <p className="muted">{t("rents.intro")}</p>
      <label className="field rents__level">
        <span className="field__label">{t("rents.level")}</span>
        <select className="input" value={level} onChange={(event) => setLevel(event.target.value)}>
          {(["governorate", "district", "locality"] as const).map((value) => (
            <option key={value} value={value}>
              {t(`levels.${value}`)}
            </option>
          ))}
        </select>
      </label>
      <Waiting result={result} />
      {result.state === "ready" && result.data.length === 0 && <p className="muted">{t("rents.empty")}</p>}
      {result.state === "ready" && result.data.length > 0 && (
        <>
          <div className="table-wrap">
            <table className="table table--compact">
              <thead>
                <tr>
                  <th>{t("rents.place")}</th>
                  <th>{t("rents.within")}</th>
                  <th>{t("rents.type")}</th>
                  <th className="num">{t("rents.listings")}</th>
                  <th className="num">{t("rents.median")}</th>
                  <th className="num">{t("rents.range")}</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {(all ? result.data : result.data.slice(0, RENT_ROWS)).map((row) => {
                  const [own, parent] = namesIn(arabic, [
                    { en: row.place.name_en, ar: row.place.name_ar },
                    { en: row.place.parent_en, ar: row.place.parent_ar },
                  ]);
                  return (
                    <tr key={`${row.place.id}-${row.property_type}`}>
                      <td>{own}</td>
                      <td>{parent ?? t("app.none")}</td>
                      <td>{label("types", row.property_type)}</td>
                      <td className="num">{number(row.listings)}</td>
                      <td className="num strong">{number(row.median_monthly)}</td>
                      <td className="num" dir="ltr">
                        {number(row.quarter_low)} – {number(row.quarter_high)}
                      </td>
                      <td>
                        <Button variant="quiet" onClick={() => onShow(row.place.id, row.property_type)}>
                          {t("rents.show")}
                        </Button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {result.data.length > RENT_ROWS && (
            <Button variant="quiet" onClick={() => setAll(!all)}>
              {all ? t("rents.less") : t("rents.more", { n: number(result.data.length) })}
            </Button>
          )}
        </>
      )}
    </details>
  );
}

/* --- the page ------------------------------------------------------------------------ */

export function Search() {
  const { t } = useI18n();
  const [params, setParams] = useSearchParams();
  const criteria = readCriteria((name) => params.get(name));
  const [view, setView] = useView();
  const [drawer, setDrawer] = useState(false);
  const [sites] = useLoad<SiteInfo[]>(() => api.sites(), []);
  const [places] = useLoad<PlaceInfo[]>(() => api.places(), []);
  const siteNames = new Map(sites.state === "ready" ? sites.data.map((site) => [site.key, site.name]) : []);
  const go = (next: Criteria) => setParams(toAddress(next));
  const active = activeFilters(criteria).length;

  useEffect(() => {
    if (!drawer) {
      return;
    }
    const close = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setDrawer(false);
      }
    };
    window.addEventListener("keydown", close);
    return () => window.removeEventListener("keydown", close);
  }, [drawer]);

  const meaning = criteria.mode === "meaning" && criteria.q !== "";
  return (
    <div className="stack">
      <PageHeader
        icon="search"
        title={t("search.heading")}
        intro={t("pages.search")}
        action={
          <ButtonLink to={askAddress(criteria)} variant="quiet" icon="ask">
            {t("pages.askInstead")}
          </ButtonLink>
        }
      />
      <section className="card card--teal">
        <SearchBar criteria={criteria} onSearch={(q, mode) => go(change(criteria, { q, mode }))} />
      </section>

      <div className="search-layout">
        <aside className={drawer ? "search-filters search-filters--open" : "search-filters"} aria-label={t("search.filters.heading")}>
          <Filters
            criteria={criteria}
            sites={sites.state === "ready" ? sites.data : []}
            places={places.state === "ready" ? places.data : []}
            onChange={(patch) => go(change(criteria, patch))}
            onClose={() => setDrawer(false)}
          />
        </aside>
        {drawer && <button className="search-filters__backdrop" type="button" aria-label={t("search.filters.close")} onClick={() => setDrawer(false)} />}

        <section className="search-results">
          <div className="search-results__top">
            <Button variant="quiet" icon="layers" className="filters-toggle" onClick={() => setDrawer(true)}>
              {active > 0 ? t("search.filters.openN", { n: active }) : t("search.filters.open")}
            </Button>
            <FilterChips
              criteria={criteria}
              sites={siteNames}
              places={places.state === "ready" ? places.data : []}
              onChange={go}
            />
          </div>
          {meaning ? (
            <MeaningResults criteria={criteria} view={view} onView={setView} siteNames={siteNames} onChange={go} />
          ) : (
            <WordResults criteria={criteria} view={view} onView={setView} siteNames={siteNames} onChange={go} />
          )}
        </section>
      </div>

      <Rents
        criteria={criteria}
        onShow={(placeId, type) => {
          go(change(criteria, { q: "", mode: "words", place: String(placeId), type }));
          window.scrollTo({ top: 0 });
        }}
      />
    </div>
  );
}
