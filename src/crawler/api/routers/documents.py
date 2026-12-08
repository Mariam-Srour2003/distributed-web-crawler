"""Cleaned documents, their versions, and the raw page they come from."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status

from crawler.api import queries, schemas
from crawler.api.auth import current_user
from crawler.api.routers.deps import NOT_FOUND, Filters, Limit, Offset, Viewer
from crawler.core.contacts import mask_html
from crawler.core.db import session_scope

router = APIRouter(tags=["documents"], dependencies=[Depends(current_user)])
# The raw page checks the role itself (any role, D-072).
raw = APIRouter(tags=["documents"])


@router.get("/documents", response_model=schemas.DocumentPage)
def list_documents(
    filters: Filters,
    sort: Literal["newest", "price_asc", "price_desc"] = "newest",
    limit: Limit = 20,
    offset: Offset = 0,
) -> dict:
    """Cleaned documents, filtered and paginated."""
    with session_scope() as session:
        total, items = queries.list_documents(
            session, filters, sort=sort, limit=limit, offset=offset
        )
    return {"total": total, "limit": limit, "offset": offset, "items": items}


@router.get("/documents/{document_id}", response_model=schemas.DocumentDetail, responses=NOT_FOUND)
def get_document(
    document_id: int,
    version: Annotated[
        int | None, Query(ge=1, description="A version number. Empty: the current version.")
    ] = None,
) -> dict:
    """One cleaned document: content blocks, fields and where each field comes from."""
    with session_scope() as session:
        document = queries.get_document(session, document_id, version)
    if document is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no such document or version")
    return document


@router.get(
    "/documents/{document_id}/versions",
    response_model=list[schemas.VersionInfo],
    responses=NOT_FOUND,
)
def list_versions(document_id: int) -> list[dict]:
    """Version history, newest first, with the fields that changed each time."""
    with session_scope() as session:
        history = queries.list_versions(session, document_id)
    if history is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"no document {document_id}")
    return history


@raw.get("/pages/{page_id}/raw", response_model=schemas.RawPage, responses=NOT_FOUND)
def get_raw_page(page_id: int, _: Viewer) -> schemas.RawPage:
    """The raw HTML of a page and the details of its latest fetch. Any role.

    The page is stored exactly as the website served it, with the
    agency's contact details. What this endpoint returns is masked:
    phone numbers, e-mail addresses and contact links are replaced by
    `[removed]`, and `contacts_masked` says how many. The stored page is
    not changed. Raw HTML is never part of an export.
    """
    with session_scope() as session:
        found = queries.raw_page(session, page_id)
        if found is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, f"no page {page_id}")
        page, fetch = found["page"], found["fetch"]
        html, masked = (None, 0) if found["html"] is None else mask_html(found["html"])
        return schemas.RawPage(
            page_id=page.id,
            site=page.site_key,
            url=page.url,
            kind=page.kind,
            state=page.state,
            fetch=None
            if fetch is None
            else schemas.FetchInfo(
                id=fetch.id,
                fetched_at=fetch.fetched_at,
                status_code=fetch.status_code,
                fetcher=fetch.fetcher,
                duration_ms=fetch.duration_ms,
                final_url=fetch.final_url,
                response_headers=fetch.response_headers,
            ),
            content_type=found["content_type"],
            size=found["size"],
            contacts_masked=masked,
            html=html,
        )
