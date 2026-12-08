"""Documents, their versions and the raw page."""

import zlib
from typing import Any

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from crawler.api.queries.common import (
    CURRENT,
    SORTS,
    SUMMARY_COLUMNS,
    ListingFilter,
    summary_of,
    variants_of,
)
from crawler.core import models as m


def list_documents(
    session: Session, filters: ListingFilter, *, sort: str, limit: int, offset: int
) -> tuple[int, list[dict[str, Any]]]:
    where = filters.where()
    total = session.execute(text(f"SELECT count(*) {CURRENT} WHERE {where}"), filters.params)
    rows = (
        session.execute(
            text(
                f"SELECT {SUMMARY_COLUMNS} {CURRENT} WHERE {where} "
                f"ORDER BY {SORTS[sort]} LIMIT :limit OFFSET :offset"
            ),
            {**filters.params, "limit": limit, "offset": offset},
        )
        .mappings()
        .all()
    )
    return total.scalar_one(), [summary_of(row) for row in rows]


def get_document(
    session: Session, document_id: int, version: int | None = None
) -> dict[str, Any] | None:
    """One document with its content: the current version, or a given one."""
    row = (
        session.execute(
            text(f"SELECT {SUMMARY_COLUMNS} {CURRENT} WHERE d.id = :id"), {"id": document_id}
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        return None
    shown = session.scalar(
        select(m.DocumentVersion).where(
            m.DocumentVersion.document_id == document_id,
            m.DocumentVersion.version == (version or row["current_version"]),
        )
    )
    if shown is None:
        return None
    document = summary_of(row)
    document.update(
        {
            # The list fields above are those of the current version; the
            # content below is that of the version shown.
            "shown_version": shown.version,
            "is_current": shown.version == row["current_version"],
            "title": shown.title,
            "blocks": shown.blocks,
            "fields": shown.fields,
            "field_sources": shown.field_sources,
            "content_hash": shown.content_hash,
            "crawl_time": shown.created_at,
            "crawl_id": shown.crawl_id,
            "extractor_version": shown.extractor_version,
            "change_source": shown.change_source,
            "variants": variants_of(session, [row]).get(row["id"], []),
        }
    )
    return document


def changed_fields(before: dict[str, Any], after: dict[str, Any]) -> list[dict[str, Any]]:
    """The fields whose value differs between two versions, by name."""
    return [
        {"field": name, "before": before.get(name), "after": after.get(name)}
        for name in sorted(set(before) | set(after))
        if before.get(name) != after.get(name)
    ]


def list_versions(session: Session, document_id: int) -> list[dict[str, Any]] | None:
    """Every version, newest first, each with what changed since the one before."""
    if session.get(m.Document, document_id) is None:
        return None
    versions = list(
        session.scalars(
            select(m.DocumentVersion)
            .where(m.DocumentVersion.document_id == document_id)
            .order_by(m.DocumentVersion.version)
        )
    )
    history = []
    for earlier, version in zip([None, *versions], versions, strict=False):
        history.append(
            {
                "version": version.version,
                "crawl_time": version.created_at,
                "crawl_id": version.crawl_id,
                # "content": the website changed. "extractor": our reading changed.
                "change_source": version.change_source,
                "extractor_version": version.extractor_version,
                "content_hash": version.content_hash,
                "title": version.title,
                "first": earlier is None,
                "title_changed": earlier is not None and earlier.title != version.title,
                "text_changed": earlier is not None and earlier.text != version.text,
                "changed_fields": (
                    [] if earlier is None else changed_fields(earlier.fields, version.fields)
                ),
            }
        )
    return history[::-1]


def raw_page(session: Session, page_id: int) -> dict[str, Any] | None:
    """The page as the website served it at its latest fetch with a body."""
    page = session.get(m.Page, page_id)
    if page is None:
        return None
    fetch = session.scalar(
        select(m.Fetch)
        .where(m.Fetch.page_id == page_id, m.Fetch.body_hash.is_not(None))
        .order_by(m.Fetch.fetched_at.desc(), m.Fetch.id.desc())
        .limit(1)
    )
    if fetch is None:
        return {"page": page, "fetch": None, "html": None, "size": None, "content_type": None}
    body = session.get(m.RawBody, fetch.body_hash)
    return {
        "page": page,
        "fetch": fetch,
        "html": zlib.decompress(body.body).decode("utf-8", errors="replace"),
        "size": body.size,
        "content_type": body.content_type,
    }
