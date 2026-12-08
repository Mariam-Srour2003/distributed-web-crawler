"""robots.txt, validators and the requests a rendered page may send."""

import time

from sqlalchemy import select

from crawler.core import models as m
from crawler.core.coordination import Coordinator, effective_rate
from crawler.core.db import session_scope
from crawler.core.fetcher import fetch
from crawler.core.robots import RobotsPolicy, policy_from_response
from crawler.core.settings import Settings
from crawler.core.sites import Site
from crawler.core.urls import origin_of
from crawler.worker.crawl.store import record_fetch
from crawler.worker.crawl.task import Claimed, locked_task

ROBOTS_RETRY_SECONDS = 30.0
ROBOTS_BUSY_SECONDS = 2.0


def allowed_for_page(
    url: str,
    origin: str,
    policy: RobotsPolicy,
    data_policies: dict[str, RobotsPolicy],
    user_agent: str,
) -> bool:
    """May the browser send this request of the page? robots.txt decides."""
    request_origin = origin_of(url)
    if request_origin == origin:
        return policy.allows(url, user_agent)
    known = data_policies.get(request_origin)
    return known is not None and known.allows(url, user_agent)


def conditional_headers(claimed: Claimed, site: Site, crawl_mode: str) -> dict[str, str]:
    """Validators of the last fetch, so that the site can answer 304.

    Only for listing pages of a static site, and only in an incremental
    crawl. Never for list pages: the crawl must always read which
    listings a list page shows. Never for JavaScript sites: their
    validators describe the empty shell, not the content.
    """
    if not site.conditional_requests or site.fetcher != "http":
        return {}
    if claimed.kind != "listing" or crawl_mode != "incremental":
        return {}
    with session_scope() as session:
        page = session.execute(
            select(m.Page.etag, m.Page.last_modified).where(
                m.Page.site_key == claimed.site_key, m.Page.url_hash == claimed.url_hash
            )
        ).first()
    headers = {}
    if page and page.etag:
        headers["If-None-Match"] = page.etag
    if page and page.last_modified:
        headers["If-Modified-Since"] = page.last_modified
    return headers


def robots_policy(
    claimed: Claimed,
    site: Site,
    origin: str,
    settings: Settings,
    coordinator: Coordinator,
) -> RobotsPolicy | None:
    """The host's robots.txt policy, from the cache or freshly fetched.

    Returns None when another worker is fetching it right now.
    """
    cached = coordinator.cached_robots(origin)
    if cached is not None:
        return cached
    if not coordinator.robots_lock(origin):
        return None
    try:
        # robots.txt is a request to the host like any other: it waits for
        # a token. The Crawl-delay is not known yet, so our own rate is used.
        rate = effective_rate(site.rate.pages_per_second, None, settings.rate_safety_margin)
        while (wait := coordinator.take_token(origin, rate)) > 0:
            time.sleep(min(wait, 1.0))
        result = fetch(
            f"{origin}/robots.txt",
            user_agent=settings.user_agent,
            timeout_seconds=site.timeout_seconds,
        )
        policy = policy_from_response(result.status_code, result.text())
        coordinator.store_robots(origin, policy)
        with session_scope() as session:
            task = locked_task(session, claimed)
            record_fetch(session, task, claimed, site, result, purpose="robots", page_id=None)
        return policy
    finally:
        coordinator.robots_unlock(origin)
