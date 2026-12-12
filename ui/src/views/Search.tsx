import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { api } from "../api";
import type { DocumentSummary, ListingFilters, PlaceInfo, RentRow, SearchResult, SiteInfo } from "../api";
import { Marked, Waiting, namesIn, usePlaceName } from "../components";
import { useLoad } from "../hooks";
import { useI18n } from "../i18n";
import { ButtonLink, EmptyState, PageHeader } from "../ui/parts";

const PAGE_SIZE = 10;
const RENT_ROWS = 12;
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

interface Criteria {
  q: string;
  site: string;
  place: string;
  type: string;
  maxPrice: string;
  bedrooms: string;
}

function readCriteria(params: URLSearchParams): Criteria {
  return {
    q: params.get("q") ?? "",
    site: params.get("site") ?? "",
    place: params.get("place") ?? "",
    type: params.get("type") ?? "",
    maxPrice: params.get("max") ?? "",
    bedrooms: params.get("beds") ?? "",
  };
}

function toParams(criteria: Criteria, page = 1): Record<string, string> {
  const params: Record<string, string> = {};
  const names: [keyof Criteria, string][] = [
    ["q", "q"],
    ["site", "site"],
    ["place", "place"],
    ["type", "type"],
    ["maxPrice", "max"],
    ["bedrooms", "beds"],
  ];
  for (const [field, name] of names) {
    if (criteria[field].trim() !== "") {
      params[name] = criteria[field].trim();
    }
  }
  if (page > 1) {
    params.page = String(page);
  }
  return params;
}

function toFilters(criteria: Criteria): ListingFilters {
  return {
    site: criteria.site,
    place: criteria.place === "" ? null : Number(criteria.place),
    property_type: criteria.type,
    max_price: criteria.maxPrice === "" ? null : Number(criteria.maxPrice),
    bedrooms: criteria.bedrooms === "" ? null : Number(criteria.bedrooms),
  };
}

function Filters({
  criteria,
  sites,
  places,
  onApply,
}: {
  criteria: Criteria;
  sites: SiteInfo[];
  places: PlaceInfo[];
  onApply: (criteria: Criteria) => void;
}) {
  const { t, label, language, number } = useI18n();
  const [draft, setDraft] = useState(criteria);
  // The address changed (a rent row, the back button): show its values.
  const address = JSON.stringify(criteria);
  useEffect(() => setDraft(JSON.parse(address) as Criteria), [address]);

  const set = (field: keyof Criteria) => (event: { target: { value: string } }) =>
    setDraft({ ...draft, [field]: event.target.value });

  function submit(event: FormEvent) {
    event.preventDefault();
    onApply(draft);
  }

  // Governorates and districts always; towns only when they have listings.
  const offered = places.filter((place) => place.level !== "locality" || place.listings > 0);
  const placeName = (place: PlaceInfo) => (language === "ar" && place.name_ar) || place.name_en;

  return (
    <form className="form" onSubmit={submit}>
      <label className="field">
        <span className="field__label">{t("search.query")}</span>
        <input
          className="input"
          type="search"
          dir="auto"
          placeholder={t("search.placeholder")}
          value={draft.q}
          onChange={set("q")}
        />
      </label>
      <p className="muted">{t("search.help")}</p>
      <div className="form form--row">
        <label className="field">
          <span className="field__label">{t("search.site")}</span>
          <select className="input" value={draft.site} onChange={set("site")}>
            <option value="">{t("app.all")}</option>
            {sites.map((site) => (
              <option key={site.key} value={site.key}>
                {site.test ? `${site.name} (${t("search.includeTest")})` : site.name}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span className="field__label">{t("search.place")}</span>
          <select className="input" value={draft.place} onChange={set("place")}>
            <option value="">{t("app.all")}</option>
            {(["governorate", "district", "locality"] as const).map((level) => (
              <optgroup key={level} label={t(`levels.${level}`)}>
                {offered
                  .filter((place) => place.level === level)
                  .map((place) => (
                    <option key={place.id} value={place.id}>
                      {level === "locality"
                        ? `${placeName(place)} (${number(place.listings)})`
                        : placeName(place)}
                    </option>
                  ))}
              </optgroup>
            ))}
          </select>
        </label>
        <label className="field">
          <span className="field__label">{t("search.type")}</span>
          <select className="input" value={draft.type} onChange={set("type")}>
            <option value="">{t("app.all")}</option>
            {TYPES.map((type) => (
              <option key={type} value={type}>
                {label("types", type)}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span className="field__label">{t("search.maxPrice")}</span>
          <input
            className="input"
            type="number"
            min={0}
            value={draft.maxPrice}
            onChange={set("maxPrice")}
          />
        </label>
        <label className="field">
          <span className="field__label">{t("search.bedrooms")}</span>
          <input
            className="input"
            type="number"
            min={0}
            value={draft.bedrooms}
            onChange={set("bedrooms")}
          />
        </label>
        <button className="button" type="submit">
          {t("search.submit")}
        </button>
        <button
          className="button button--quiet"
          type="button"
          onClick={() =>
            onApply({ q: "", site: "", place: "", type: "", maxPrice: "", bedrooms: "" })
          }
        >
          {t("search.reset")}
        </button>
      </div>
    </form>
  );
}

function isSearchResult(item: DocumentSummary | SearchResult): item is SearchResult {
  return "snippet_html" in item;
}

function Result({ item, siteName }: { item: DocumentSummary | SearchResult; siteName: string }) {
  const { t, label, number } = useI18n();
  const placeName = usePlaceName();
  const where = placeName(item.place) ?? item.location_text;

  return (
    <li className="result">
      <h3 className="result__title" dir="auto">
        <Link to={`/documents/${item.id}`}>
          {isSearchResult(item) ? <Marked html={item.title_html} /> : item.title}
        </Link>
      </h3>
      <ul className="chips">
        <li className="chip">{siteName}</li>
        {item.property_type !== null && (
          <li className="chip">{label("types", item.property_type)}</li>
        )}
        <li className="chip chip--strong">
          {item.price_monthly === null
            ? t("search.noPrice")
            : t("search.perMonth", { amount: number(item.price_monthly) })}
          {item.price_monthly !== null && item.price_period_source?.startsWith("inferred") && (
            <span className="muted"> ({t("search.inferred")})</span>
          )}
        </li>
        {where && (
          <li className="chip" dir="auto">
            {where}
          </li>
        )}
        {item.bedrooms !== null && (
          <li className="chip">{t("search.bedroomsN", { n: item.bedrooms })}</li>
        )}
        {item.area_m2 !== null && (
          <li className="chip">{t("search.area", { n: number(item.area_m2) })}</li>
        )}
        {item.removed && <li className="chip chip--bad">{t("search.removed")}</li>}
      </ul>
      {isSearchResult(item) && (
        <p className="result__snippet" dir="auto">
          <Marked html={item.snippet_html} />
        </p>
      )}
      {isSearchResult(item) && item.variants.length > 0 && (
        <p className="muted">
          {t("search.alsoIn")}{" "}
          {item.variants.map((variant) => (
            <Link key={variant.id} className="inline-link" to={`/documents/${variant.id}`}>
              {label("languages", variant.lang ?? "en")}
            </Link>
          ))}
        </p>
      )}
    </li>
  );
}

function Results({
  criteria,
  page,
  siteNames,
  onPage,
}: {
  criteria: Criteria;
  page: number;
  siteNames: Map<string, string>;
  onPage: (page: number) => void;
}) {
  const { t, number } = useI18n();
  const offset = (page - 1) * PAGE_SIZE;
  const searching = criteria.q.trim() !== "";
  const [result] = useLoad(
    () =>
      searching
        ? api.search(criteria.q.trim(), toFilters(criteria), PAGE_SIZE, offset)
        : api.documents(toFilters(criteria), PAGE_SIZE, offset),
    [JSON.stringify(criteria), page],
  );

  if (result.state !== "ready") {
    return <Waiting result={result} />;
  }
  const pages = Math.max(1, Math.ceil(result.data.total / PAGE_SIZE));
  return (
    <>
      <p className="muted" role="status">
        {t(searching ? "search.results" : "search.listings", { n: number(result.data.total) })}
      </p>
      {result.data.total === 0 && (
        <EmptyState
          icon="search"
          title={t("pages.noResultsTitle")}
          text={t("search.noResults")}
          action={
            <ButtonLink to="/search" variant="quiet">
              {t("search.reset")}
            </ButtonLink>
          }
        />
      )}
      <ul className="results">
        {result.data.items.map((item) => (
          <Result key={item.id} item={item} siteName={siteNames.get(item.site) ?? item.site} />
        ))}
      </ul>
      {pages > 1 && (
        <nav className="pager">
          <button
            className="button button--quiet"
            type="button"
            disabled={page <= 1}
            onClick={() => onPage(page - 1)}
          >
            {t("search.previous")}
          </button>
          <span className="muted">
            {t("search.pageOf", { page: number(page), pages: number(pages) })}
          </span>
          <button
            className="button button--quiet"
            type="button"
            disabled={page >= pages}
            onClick={() => onPage(page + 1)}
          >
            {t("search.next")}
          </button>
        </nav>
      )}
    </>
  );
}

function Rents({
  criteria,
  onShow,
}: {
  criteria: Criteria;
  onShow: (placeId: number, type: string) => void;
}) {
  const { t, label, language, number } = useI18n();
  const [level, setLevel] = useState("district");
  const [minListings, setMinListings] = useState(5);
  const [all, setAll] = useState(false);
  const filters = { site: criteria.site, property_type: criteria.type };
  const [result] = useLoad<RentRow[]>(
    () => api.rents(filters, level, minListings),
    [criteria.site, criteria.type, level, minListings],
  );
  const arabic = language === "ar";

  return (
    <section className="card">
      <h2 className="card__title">{t("rents.heading")}</h2>
      <p className="muted">{t("rents.intro")}</p>
      <div className="form form--row">
        <label className="field">
          <span className="field__label">{t("rents.level")}</span>
          <select className="input" value={level} onChange={(event) => setLevel(event.target.value)}>
            {(["governorate", "district", "locality"] as const).map((value) => (
              <option key={value} value={value}>
                {t(`levels.${value}`)}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span className="field__label">{t("rents.minListings")}</span>
          <input
            className="input"
            type="number"
            min={1}
            value={minListings}
            onChange={(event) => setMinListings(Math.max(1, Number(event.target.value) || 1))}
          />
        </label>
      </div>
      <Waiting result={result} />
      {result.state === "ready" && result.data.length === 0 && (
        <p className="muted">{t("rents.empty")}</p>
      )}
      {result.state === "ready" && result.data.length > 0 && (
        <>
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>{t("rents.place")}</th>
                  <th>{t("rents.within")}</th>
                  <th>{t("rents.type")}</th>
                  <th className="num">{t("rents.listings")}</th>
                  <th className="num">{t("rents.median")}</th>
                  <th className="num">{t("rents.range")}</th>
                  <th className="num">{t("rents.sites")}</th>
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
                    <td className="num">{number(row.sites)}</td>
                    <td>
                      <button
                        className="button button--quiet"
                        type="button"
                        onClick={() => onShow(row.place.id, row.property_type)}
                      >
                        {t("rents.show")}
                      </button>
                    </td>
                  </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {result.data.length > RENT_ROWS && (
            <button className="button button--quiet" type="button" onClick={() => setAll(!all)}>
              {all ? t("rents.less") : t("rents.more", { n: number(result.data.length) })}
            </button>
          )}
        </>
      )}
    </section>
  );
}

export function Search() {
  const { t } = useI18n();
  const [params, setParams] = useSearchParams();
  const criteria = readCriteria(params);
  const page = Math.max(1, Number(params.get("page")) || 1);
  const [sites] = useLoad<SiteInfo[]>(() => api.sites(), []);
  const [places] = useLoad<PlaceInfo[]>(() => api.places(), []);

  const siteNames = new Map(
    sites.state === "ready" ? sites.data.map((site) => [site.key, site.name]) : [],
  );

  return (
    <div className="stack">
      <PageHeader
        icon="search"
        title={t("search.heading")}
        intro={t("pages.search")}
        action={
          <ButtonLink to="/ask" variant="quiet" icon="ask">
            {t("pages.askInstead")}
          </ButtonLink>
        }
      />
      <section className="card card--teal">
        <Filters
          criteria={criteria}
          sites={sites.state === "ready" ? sites.data : []}
          places={places.state === "ready" ? places.data : []}
          onApply={(next) => setParams(toParams(next))}
        />
      </section>

      <section className="card">
        <Results
          criteria={criteria}
          page={page}
          siteNames={siteNames}
          onPage={(next) => {
            setParams(toParams(criteria, next));
            window.scrollTo({ top: 0 });
          }}
        />
      </section>

      <Rents
        criteria={criteria}
        onShow={(placeId, type) => {
          setParams(toParams({ ...criteria, q: "", place: String(placeId), type }));
          window.scrollTo({ top: 0 });
        }}
      />
    </div>
  );
}
