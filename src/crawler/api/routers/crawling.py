"""Crawls: start one, list them, follow one."""

from typing import Annotated, Literal

from fastapi import APIRouter, Query, status

from crawler.api import queries, schemas
from crawler.api.routers.deps import (
    CONFLICT,
    FORBIDDEN,
    NOT_FOUND,
    Admin,
    AppSettings,
    Limit,
    Viewer,
    http_error,
    site_keys,
)
from crawler.core import crawls
from crawler.core.db import session_scope

router = APIRouter(tags=["crawls"])


@router.post(
    "/crawls",
    response_model=schemas.CrawlStarted,
    status_code=status.HTTP_201_CREATED,
    responses={**FORBIDDEN, **NOT_FOUND, **CONFLICT},
)
def start_crawl(body: schemas.CrawlStart, _: Admin) -> schemas.CrawlStarted:
    """Start a crawl of one site. Admin only.

    Refused with 409 while that site has a crawl running. The request
    rate is the site's own, from the configuration; it cannot be raised
    here.
    """
    try:
        crawl_id = crawls.start_crawl(body.site, mode=body.mode, max_pages=body.max_pages)
    except crawls.CrawlError as error:
        raise http_error(error) from error
    return schemas.CrawlStarted(crawl_id=crawl_id)


@router.get("/crawls", response_model=list[schemas.CrawlSummary])
def list_crawls(
    _: Viewer,
    settings: AppSettings,
    site: str | None = None,
    state: Annotated[
        Literal["running", "completed", "failed"] | None, Query(alias="status")
    ] = None,
    limit: Limit = 10,
) -> list[dict]:
    """The latest crawls, newest first, with counts by task state."""
    if site is not None:
        site_keys(settings, site)
    return crawls.list_crawls(site_key=site, status=state, limit=limit)


@router.get("/crawls/{crawl_id}", response_model=schemas.CrawlDetail, responses=NOT_FOUND)
def get_crawl(crawl_id: int, _: Viewer) -> dict:
    """Progress of one crawl, and its latest failed requests."""
    try:
        summary = crawls.crawl_summary(crawl_id)
    except crawls.CrawlError as error:
        raise http_error(error) from error
    with session_scope() as session:
        summary["recent_errors"] = queries.recent_errors(session, crawl_id)
    return summary
