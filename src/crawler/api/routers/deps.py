"""What the routers share: roles, settings, paging, common answers, filters."""

from typing import Annotated, Literal

from fastapi import Depends, HTTPException, Query, status

from crawler.api import queries
from crawler.api.auth import Identity, admin_user, current_user
from crawler.core import crawls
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


def sites_config(settings: Settings) -> SitesConfig:
    return load_sites(settings.sites_file)


def site_keys(settings: Settings, site: str | None) -> list[str]:
    """The sites a query reads: the one asked for, or every real site.

    The catalogues of the local test site are read only when one of
    them is asked for by name.
    """
    known = sites_config(settings).sites
    if site is None:
        return sorted(key for key, value in known.items() if not value.test)
    if site not in known:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"unknown site {site!r}")
    return [site]


def http_error(error: crawls.CrawlError) -> HTTPException:
    if isinstance(error, crawls.NotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, str(error))
    if isinstance(error, crawls.ConflictError):
        return HTTPException(status.HTTP_409_CONFLICT, str(error))
    return HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error))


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
        sites=site_keys(settings, site),
        place_id=place,
        property_type=property_type,
        min_price=min_price,
        max_price=max_price,
        bedrooms=bedrooms,
        lang=lang,
        include_removed=include_removed,
    )


Filters = Annotated[queries.ListingFilter, Depends(listing_filter)]
