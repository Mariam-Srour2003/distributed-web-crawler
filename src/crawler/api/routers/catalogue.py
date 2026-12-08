"""The configured sites and the places of Lebanon."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select

from crawler.api import queries, schemas
from crawler.api.auth import current_user
from crawler.api.routers.deps import AppSettings, site_keys, sites_config
from crawler.core import models as m
from crawler.core.db import session_scope

router = APIRouter(tags=["sites and places"], dependencies=[Depends(current_user)])


@router.get("/sites", response_model=list[schemas.SiteInfo])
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
        for key, site in sorted(sites_config(settings).sites.items())
    ]


@router.get("/places", response_model=list[schemas.PlaceInfo])
def list_places(settings: AppSettings) -> list[schemas.PlaceInfo]:
    """Governorates, districts and localities, with their number of listings."""
    with session_scope() as session:
        return queries.list_places(session, site_keys(settings, None))
