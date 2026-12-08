"""The steps of one crawl task, from the claim to the fetch (architecture, section 5)."""

import time
from urllib.parse import urlsplit

from crawler.core import models as m
from crawler.core.browser_fetcher import browser_fetch
from crawler.core.coordination import Coordinator, effective_rate
from crawler.core.db import session_scope
from crawler.core.fetcher import fetch
from crawler.core.robots import RobotsPolicy
from crawler.core.settings import Settings
from crawler.core.sites import load_sites
from crawler.core.urls import origin_of
from crawler.worker.crawl.outcome import handle
from crawler.worker.crawl.politeness import (
    ROBOTS_BUSY_SECONDS,
    ROBOTS_RETRY_SECONDS,
    allowed_for_page,
    conditional_headers,
    robots_policy,
)
from crawler.worker.crawl.task import Claimed, defer, kill, locked_task, release


def process(claimed: Claimed, settings: Settings, coordinator: Coordinator) -> str:
    if claimed.unfinished_deliveries > settings.max_unfinished_deliveries:
        reason = (
            f"workers stopped {claimed.unfinished_deliveries - 1} times while handling this URL"
        )
        with session_scope() as session:
            kill(session, locked_task(session, claimed), reason)
        return "dead"

    with session_scope() as session:
        crawl = session.get(m.Crawl, claimed.crawl_id)
        crawl_status = crawl.status if crawl else "missing"
        rate_override = crawl.rate_override if crawl else None
        crawl_mode = crawl.mode if crawl else "full"
    if crawl_status != "running":
        with session_scope() as session:
            release(locked_task(session, claimed), m.CANCELLED, detail=f"crawl is {crawl_status}")
        return "cancelled"

    site = load_sites(settings.sites_file).sites[claimed.site_key]
    origin = origin_of(claimed.url)
    user_agent = settings.user_agent

    policy = robots_policy(claimed, site, origin, settings, coordinator)
    if policy is None:
        return defer(claimed, ROBOTS_BUSY_SECONDS, "another worker is reading robots.txt")
    if policy.status == "unavailable":
        return defer(claimed, ROBOTS_RETRY_SECONDS, "robots.txt could not be read")
    if not policy.allows(claimed.url, user_agent):
        with session_scope() as session:
            release(locked_task(session, claimed), m.SKIPPED, detail="disallowed by robots.txt")
        return "skipped"

    # The hosts a rendered page reads its data from have a robots.txt
    # too. It is read before the first page load, like any host's.
    data_policies: dict[str, RobotsPolicy] = {}
    for host in site.page_request_hosts:
        data_origin = f"{urlsplit(claimed.url).scheme}://{host}"
        data_policy = robots_policy(claimed, site, data_origin, settings, coordinator)
        if data_policy is None:
            return defer(claimed, ROBOTS_BUSY_SECONDS, "another worker is reading robots.txt")
        if data_policy.status == "unavailable":
            return defer(claimed, ROBOTS_RETRY_SECONDS, "robots.txt could not be read")
        data_policies[data_origin] = data_policy

    paused = coordinator.host_pause_remaining(origin)
    if paused > 0:
        return defer(claimed, paused, "host is paused")
    breaker = coordinator.breaker_check(origin)
    if not breaker.allowed:
        return defer(claimed, breaker.wait_seconds, "circuit breaker is open")

    rate = effective_rate(
        rate_override or site.rate.pages_per_second,
        policy.crawl_delay(user_agent),
        settings.rate_safety_margin,
    )
    while (wait := coordinator.take_token(origin, rate)) > 0:
        paused = coordinator.host_pause_remaining(origin)
        if paused > 0:
            return defer(claimed, paused, "host is paused")
        time.sleep(min(wait, 1.0))

    if site.fetcher == "browser":
        result = browser_fetch(
            claimed.url,
            user_agent=user_agent,
            rule=site.render[claimed.kind],
            hosts=set(site.allowed_hosts) | set(site.page_request_hosts),
            may_request=lambda url: allowed_for_page(
                url, origin, policy, data_policies, user_agent
            ),
        )
    else:
        result = fetch(
            claimed.url,
            user_agent=user_agent,
            timeout_seconds=site.timeout_seconds,
            extra_headers=conditional_headers(claimed, site, crawl_mode),
        )
    return handle(claimed, site, result, settings, coordinator, crawl_mode)
