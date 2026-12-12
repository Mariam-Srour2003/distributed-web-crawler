import { useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";

import { api } from "../api";
import type { Block, DocumentDetail, FieldValue, RawPage, VersionInfo } from "../api";
import { Waiting, usePlaceName } from "../components";
import { useLoad } from "../hooks";
import { useI18n } from "../i18n";
import { Icon } from "../ui/icons";
import { PageHeader } from "../ui/parts";

/** The cleaned content, block by block, in the order of the page. */
function Blocks({ blocks }: { blocks: Block[] }) {
  const { t } = useI18n();
  return (
    <div className="content">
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
                <table className="table">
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
    return field === "property_type" ? label("types", value) : value;
  };
}

function Fields({ document }: { document: DocumentDetail }) {
  const { t, label } = useI18n();
  const show = useValue();
  return (
    <div className="table-wrap">
      <table className="table">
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

function History({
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
    <ol className="history">
      {versions.map((version) => (
        <li className="history__item" key={version.version}>
          <div className="history__head">
            <strong>{t("document.version", { n: version.version })}</strong>
            <span className="muted">{date(version.crawl_time)}</span>
            {!version.first && (
              <span className={`badge badge--${version.change_source}`}>
                {version.change_source === "extractor"
                  ? t("document.changedByExtractor")
                  : t("document.changedBySite")}
              </span>
            )}
            {version.version === shown ? (
              <span className="muted">{t("document.viewing")}</span>
            ) : (
              <button
                className="button button--quiet"
                type="button"
                onClick={() => onView(version.version)}
              >
                {t("document.view")}
              </button>
            )}
          </div>
          {version.first && <p className="muted">{t("document.firstVersion")}</p>}
          {version.title_changed && <p className="muted">{t("document.titleChanged")}</p>}
          {version.text_changed && <p className="muted">{t("document.textChanged")}</p>}
          {version.changed_fields.length > 0 && (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>{t("document.field")}</th>
                    <th>{t("document.before")}</th>
                    <th>{t("document.after")}</th>
                  </tr>
                </thead>
                <tbody>
                  {version.changed_fields.map((change) => (
                    <tr key={change.field}>
                      <td>{label("fields", change.field)}</td>
                      <td dir="auto">{show(change.field, change.before)}</td>
                      <td dir="auto" className="strong">
                        {show(change.field, change.after)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </li>
      ))}
    </ol>
  );
}

/** The raw page, for admins: fetched on request and shown as text only. */
function Raw({ pageId }: { pageId: number }) {
  const { t, number, date } = useI18n();
  const [open, setOpen] = useState(false);
  const [result] = useLoad<RawPage | null>(
    () => (open ? api.rawPage(pageId) : Promise.resolve(null)),
    [pageId, open],
  );
  return (
    <>
      <button className="button button--quiet" type="button" onClick={() => setOpen(!open)}>
        {open ? t("document.rawHide") : t("document.rawShow")}
      </button>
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
    </>
  );
}

export function DocumentView() {
  const { t, label, date } = useI18n();
  const placeName = usePlaceName();
  const { id } = useParams();
  const [params, setParams] = useSearchParams();
  const documentId = Number(id);
  const version = params.get("version") === null ? null : Number(params.get("version"));
  const [result] = useLoad(() => api.document(documentId, version), [documentId, version]);
  const [versions] = useLoad(() => api.versions(documentId), [documentId]);

  if (result.state !== "ready") {
    return (
      <section className="card">
        <Waiting result={result} />
        <Link to="/search">{t("document.back")}</Link>
      </section>
    );
  }
  const document = result.data;
  const where = placeName(document.place);
  const hasRemovedMark = document.blocks.some(
    (block) => "text" in block && block.text.includes("[removed]"),
  );

  return (
    <div className="stack">
      <p>
        <Link to="/search">{t("document.back")}</Link>
      </p>
      <PageHeader
        icon="building"
        title={document.title}
        intro={t("pages.document")}
        action={
          <a className="button button--warm" href={document.url} target="_blank" rel="noreferrer">
            <Icon name="arrow" />
            {t("pages.openOnSite")}
          </a>
        }
      />
      <section className="card card--teal">
        {document.removed && <p className="notice notice--bad">{t("document.removed")}</p>}
        {!document.is_current && (
          <p className="notice">
            {t("document.oldVersion", { n: document.shown_version })}{" "}
            <button className="button button--quiet" type="button" onClick={() => setParams({})}>
              {t("document.showCurrent")}
            </button>
          </p>
        )}
        <dl className="stats">
          <div className="stat">
            <dt className="stat__label">{t("document.site")}</dt>
            <dd className="stat__value">{document.site}</dd>
          </div>
          <div className="stat">
            <dt className="stat__label">{t("document.language")}</dt>
            <dd className="stat__value">{label("languages", document.lang ?? "en")}</dd>
          </div>
          <div className="stat">
            <dt className="stat__label">
              {t("document.version", { n: document.shown_version })}
            </dt>
            <dd className="stat__value">{document.is_current ? t("document.current") : ""}</dd>
          </div>
          <div className="stat">
            <dt className="stat__label">{t("document.crawled")}</dt>
            <dd className="stat__value">{date(document.crawl_time)}</dd>
          </div>
          {where !== null && (
            <div className="stat">
              <dt className="stat__label">{t("search.place")}</dt>
              <dd className="stat__value">{where}</dd>
            </div>
          )}
        </dl>
        <p>
          {t("document.source")}:{" "}
          <a className="url" dir="ltr" href={document.url} target="_blank" rel="noreferrer noopener">
            {document.url}
          </a>
        </p>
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
      </section>

      <section className="card">
        <h2 className="card__title">{t("document.content")}</h2>
        {hasRemovedMark && <p className="muted">{t("document.contactsNote")}</p>}
        <Blocks blocks={document.blocks} />
      </section>

      <section className="card">
        <h2 className="card__title">{t("document.fields")}</h2>
        <Fields document={document} />
      </section>

      <section className="card">
        <h2 className="card__title">{t("document.history")}</h2>
        <p className="muted">{t("document.historyIntro")}</p>
        <Waiting result={versions} />
        {versions.state === "ready" && (
          <History
            versions={versions.data}
            shown={document.shown_version}
            onView={(next) => {
              setParams(next === document.version ? {} : { version: String(next) });
              window.scrollTo({ top: 0 });
            }}
          />
        )}
      </section>

      <section className="card">
        <h2 className="card__title">{t("document.raw")}</h2>
        <p className="muted">{t("document.rawIntro")}</p>
        <Raw pageId={document.page_id} />
      </section>
    </div>
  );
}
