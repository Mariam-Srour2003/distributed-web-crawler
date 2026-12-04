"""The endpoints behind a sign-in (architecture, section 10).

Every endpoint here needs a token. Reading needs any role, the raw page
of a website included (its contact details are masked, D-072); starting
a crawl and everything about dead letters need the admin role.
"""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select

from crawler.api import queries, schemas
from crawler.api.auth import (
    Identity,
    admin_user,
    authenticate,
    create_token,
    current_user,
)
from crawler.core import crawls
from crawler.core import models as m
from crawler.core.contacts import mask_html
from crawler.core.db import session_scope
from crawler.core.settings import Settings, get_settings
from crawler.core.sites import SitesConfig, load_sites

Viewer = Annotated[Identity, Depends(current_user)]
Admin = Annotated[Identity, Depends(admin_user)]
AppSettings = Annotated[Settings, Depends(get_settings)]

Limit = Annotated[int, Query(ge=1, le=100, description="Results per page.")]
Offset = Annotated[int, Query(ge=0, description="Results to skip.")]

NOT_FOUND = {404: {"description": "It does not exist."}}
FORBIDDEN = {403: {"description": "The admin role is needed."}}
CONFLICT = {409: {"description": "Valid, but not possible now."}}

auth = APIRouter(prefix="/auth", tags=["sign-in"])
catalogue = APIRouter(tags=["sites and places"], dependencies=[Depends(current_user)])
crawl = APIRouter(tags=["crawls"])
dead = APIRouter(prefix="/dlq", tags=["dead letters"], responses=FORBIDDEN)
documents = APIRouter(tags=["documents"], dependencies=[Depends(current_user)])
raw = APIRouter(tags=["documents"])
find = APIRouter(tags=["search and rents"], dependencies=[Depends(current_user)])


def _sites(settings: Settings) -> SitesConfig:
    return load_sites(settings.sites_file)


def _site_keys(settings: Settings, site: str | None) -> list[str]:
    """The sites a query reads: the one asked for, or every real site.

    The catalogues of the local test site are read only when one of
    them is asked for by name.
    """
    known = _sites(settings).sites
    if site is None:
        return sorted(key for key, value in known.items() if not value.test)
    if site not in known:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown site {site!r}")
    return [site]


def _fail(error: crawls.CrawlError) -> HTTPException:
    if isinstance(error, crawls.NotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, str(error))
    if isinstance(error, crawls.ConflictError):
        return HTTPException(status.HTTP_409_CONFLICT, str(error))
    return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error))


# --- sign-in ------------------------------------------------------------------


@auth.post(
    "/login",
    response_model=schemas.LoginResponse,
    responses={401: {"description": "Wrong username or password."}},
)
def login(body: schemas.LoginRequest, settings: AppSettings) -> schemas.LoginResponse:
    """Exchange a username and a password for a token. Public.

    Send the token with every other request:
    `Authorization: Bearer <token>`. It is valid for eight hours.
    """
    identity = authenticate(body.username, body.password, settings)
    if identity is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "wrong username or password")
    token, expires = create_token(identity, settings)
    return schemas.LoginResponse(
        access_token=token, expires_at=expires, username=identity.username, role=identity.role
    )


@auth.get("/me", response_model=schemas.Me)
def me(identity: Viewer) -> schemas.Me:
    """Who the token belongs to."""
    return schemas.Me(username=identity.username, role=identity.role)


# --- sites and places -----------------------------------------------------------


@catalogue.get("/sites", response_model=list[schemas.SiteInfo])
def list_sites(settings: AppSettings) -> list[schemas.SiteInfo]:
    """The configured websites, with their running crawl if they have one."""
    with session_scope() as session:
        running = dict(
            session.execute(
                select(m.Crawl.site_key, m.Crawl.id).where(m.Crawl.status == "running")
            ).all()
        )
        stored = dict(
            session.execute(
                select(m.Document.site_key, func.count()).group_by(m.Document.site_key)
            ).all()
        )
    return [
        schemas.SiteInfo(
            key=key,
            name=site.name,
            fetcher=site.fetcher,
            test=site.test,
            can_crawl=bool(site.start_urls),
            running_crawl_id=running.get(key),
            documents=stored.get(key, 0),
        )
        for key, site in sorted(_sites(settings).sites.items())
    ]


@catalogue.get("/places", response_model=list[schemas.PlaceInfo])
def list_places(settings: AppSettings) -> list[schemas.PlaceInfo]:
    """Governorates, districts and localities, with their number of listings."""
    with session_scope() as session:
        return queries.list_places(session, _site_keys(settings, None))


# --- crawls -------------------------------------------------------------------


@crawl.post(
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
        raise _fail(error) from error
    return schemas.CrawlStarted(crawl_id=crawl_id)


@crawl.get("/crawls", response_model=list[schemas.CrawlSummary])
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
        _site_keys(settings, site)
    return crawls.list_crawls(site_key=site, status=state, limit=limit)


@crawl.get("/crawls/{crawl_id}", response_model=schemas.CrawlDetail, responses=NOT_FOUND)
def get_crawl(crawl_id: int, _: Viewer) -> dict:
    """Progress of one crawl, and its latest failed requests."""
    try:
        summary = crawls.crawl_summary(crawl_id)
    except crawls.CrawlError as error:
        raise _fail(error) from error
    with session_scope() as session:
        summary["recent_errors"] = queries.recent_errors(session, crawl_id)
    return summary


# --- dead letters ---------------------------------------------------------------


@dead.get("", response_model=list[schemas.DeadLetterInfo])
def list_dead_letters(
    _: Admin,
    site: str | None = None,
    crawl_id: int | None = None,
    state: Annotated[Literal["open", "retried", "all"], Query(alias="status")] = "open",
    limit: Limit = 50,
) -> list[dict]:
    """Jobs that failed for good, newest first. Admin only."""
    return crawls.list_dead_letters(
        crawl_id,
        site_key=site,
        status=None if state == "all" else state,
        limit=limit,
        newest_first=True,
    )


@dead.post(
    "/{dead_letter_id}/retry", response_model=schemas.Retried, responses={**NOT_FOUND, **CONFLICT}
)
def retry_dead_letter(dead_letter_id: int, identity: Admin) -> schemas.Retried:
    """Give a failed job another chance. Admin only.

    The job goes back to the queue with its attempts counted from zero.
    409 if it was already retried.
    """
    try:
        task_id = crawls.retry_dead_letter(dead_letter_id, by=identity.username)
    except crawls.CrawlError as error:
        raise _fail(error) from error
    return schemas.Retried(task_id=task_id)


# --- documents ----------------------------------------------------------------


def listing_filter(
    settings: AppSettings,
    site: Annotated[str | None, Query(description="Key of one site.")] = None,
    place: Annotated[
        int | None, Query(description="ID of a place; places inside it are included.")
    ] = None,
    property_type: Annotated[str | None, Query(description="apartment, office, shop, …")] = None,
    min_price: Annotated[float | None, Query(ge=0, description="Monthly, in US dollars.")] = None,
    max_price: Annotated[float | None, Query(ge=0, description="Monthly, in US dollars.")] = None,
    bedrooms: Annotated[int | None, Query(ge=0)] = None,
    lang: Annotated[Literal["en", "ar"] | None, Query()] = None,
    include_removed: Annotated[
        bool, Query(description="Also listings that the site no longer shows.")
    ] = False,
) -> queries.ListingFilter:
    return queries.ListingFilter(
        sites=_site_keys(settings, site),
        place_id=place,
        property_type=property_type,
        min_price=min_price,
        max_price=max_price,
        bedrooms=bedrooms,
        lang=lang,
        include_removed=include_removed,
    )


Filters = Annotated[queries.ListingFilter, Depends(listing_filter)]


@documents.get("/documents", response_model=schemas.DocumentPage)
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


@documents.get(
    "/documents/{document_id}", response_model=schemas.DocumentDetail, responses=NOT_FOUND
)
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


@documents.get(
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


# --- search and rents -----------------------------------------------------------


@find.get("/search", response_model=schemas.SearchPage)
def search(
    filters: Filters,
    q: Annotated[
        str,
        Query(
            min_length=1,
            max_length=200,
            description='Words, "a phrase", or -excluded. English or Arabic.',
        ),
    ],
    limit: Limit = 20,
    offset: Offset = 0,
) -> dict:
    """Full-text search with highlighted snippets.

    PostgreSQL full-text search over a GIN index, in two configurations:
    `english` (stemming) and `simple` over normalized text (Arabic in
    any spelling, references, numbers). A property published in two
    languages is one result; the other language is under `variants`.
    """
    with session_scope() as session:
        total, items = queries.search(session, q, filters, limit=limit, offset=offset)
    return {"query": q, "total": total, "limit": limit, "offset": offset, "items": items}


@find.get("/stats/rents", response_model=list[schemas.RentRow])
def rents(
    filters: Filters,
    level: Literal["governorate", "district", "locality"] = "district",
    min_listings: Annotated[
        int, Query(ge=1, description="Leave out groups with fewer listings than this.")
    ] = 3,
) -> list[dict]:
    """Monthly asking rent per place and property type.

    Median and quartiles, in US dollars. These are asking rents from
    three agencies' websites, not agreed rents.
    """
    with session_scope() as session:
        return queries.rents(session, filters, level=level, min_listings=min_listings)


ROUTERS = (auth, catalogue, crawl, dead, documents, raw, find)
