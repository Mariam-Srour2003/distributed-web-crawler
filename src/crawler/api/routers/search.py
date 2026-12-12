"""Full-text search, the median rent by place, and what is stored."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query

from crawler.api import queries, schemas
from crawler.api.auth import current_user
from crawler.api.routers.deps import AppSettings, Filters, Limit, Offset, site_keys, sites_config
from crawler.core.db import session_scope

router = APIRouter(tags=["search and rents"], dependencies=[Depends(current_user)])


@router.get("/search", response_model=schemas.SearchPage)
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


@router.get("/stats/rents", response_model=list[schemas.RentRow])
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


@router.get("/stats/overview", response_model=schemas.Overview)
def overview(settings: AppSettings) -> dict:
    """What is stored, in a few numbers, for the real sites.

    Listings per site and in the ten largest districts, the passages of
    the retrieval index, the knowledge graph's nodes and edges, and the
    end of the last completed crawl. Read-only and aggregate: no text of
    a listing, so no contact detail.
    """
    sites = site_keys(settings, None)
    names = {key: site.name for key, site in sites_config(settings).sites.items()}
    with session_scope() as session:
        return queries.overview(session, sites, names, settings.rag_setting)
