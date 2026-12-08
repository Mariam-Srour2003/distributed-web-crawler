"""New tasks: the links of a list page and the language versions of a listing."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.coordination import Coordinator
from crawler.core.documents import store_links
from crawler.core.fetcher import FetchResult
from crawler.core.links import discover_links, next_page_url, pagination_has_ended
from crawler.core.sites import Site
from crawler.core.urls import NotCrawlable, host_of, normalize_url, url_hash

if TYPE_CHECKING:
    from crawler.worker.crawl.task import Claimed


def insert_tasks(
    session: Session,
    claimed: Claimed,
    urls: list[str],
    *,
    kind: str,
    depth: int,
    carried: dict[str, Any],
    carried_by_url: dict[str, dict[str, Any]] | None = None,
    state: str = m.PENDING,
    outcome: str | None = None,
    detail: str | None = None,
    max_depth: int | None = None,
) -> int:
    """Insert tasks (as `pending` by default). Returns how many were new in this crawl.

    A task deeper than `max_depth` is inserted as `skipped`, outcome
    `too_deep`: it is never published or fetched, and the crawl shows how
    many links the limit cut off.

    URLs that already have a task are left out before the insert. That is
    not an optimisation: inserting a URL whose task row is locked by the
    worker that is processing it would wait for that worker. Two list
    pages that link to each other, handled by two workers at the same
    time, would then wait for each other for ever. A plain read waits
    for nobody.
    """
    if not urls:
        return 0
    hashes = {url: url_hash(url) for url in urls}
    known = set(
        session.scalars(
            select(m.CrawlTask.url_hash).where(
                m.CrawlTask.crawl_id == claimed.crawl_id,
                m.CrawlTask.url_hash.in_(list(hashes.values())),
            )
        )
    )
    urls = [url for url in urls if hashes[url] not in known]
    if not urls:
        return 0
    if max_depth is not None and depth > max_depth and state == m.PENDING:
        state, outcome = m.SKIPPED, "too_deep"
        detail = f"deeper than the depth limit of the site ({max_depth})"
    rows = [
        {
            "crawl_id": claimed.crawl_id,
            "site_key": claimed.site_key,
            "url": url,
            "url_hash": hashes[url],
            "kind": kind,
            "depth": depth,
            "discovered_from": claimed.id,
            "carried": {**carried, **(carried_by_url or {}).get(url, {})},
            "state": state,
            "outcome": outcome,
            "detail": detail,
        }
        for url in urls
    ]
    # Two workers can still discover the same new URL at the same moment.
    # The unique key lets one of them win. They insert in the same order,
    # so they wait for each other in turn and cannot deadlock.
    rows.sort(key=lambda row: row["url_hash"])
    inserted = session.execute(
        insert(m.CrawlTask)
        .values(rows)
        .on_conflict_do_nothing(constraint="uq_crawl_tasks_crawl_url")
        .returning(m.CrawlTask.id)
    ).all()
    return len(inserted)


def enqueue_links(
    session: Session,
    claimed: Claimed,
    site: Site,
    result: FetchResult,
    coordinator: Coordinator,
    crawl_mode: str = "full",
    page_id: int | None = None,
) -> str:
    """Turn the links of a list page into tasks. Returns a note for the task."""
    found = discover_links(
        result.text(),
        page_url=claimed.url,
        rules=site.follow,
        allowed_hosts=site.allowed_hosts,
        keep_params=site.keep_query_params,
        card_selector=site.card_selector,
    )
    # The seen set is a fast filter; the unique key is the real guard.
    unseen = [
        url for url in found.listings if not coordinator.is_seen(claimed.crawl_id, url_hash(url))
    ]
    carried_by_url = {url: {"card_hash": found.cards[url]} for url in unseen if url in found.cards}

    # Incremental crawl: a listing whose card on the list page is the same
    # as at the last crawl is not fetched again.
    unchanged: list[str] = []
    if crawl_mode == "incremental" and found.cards:
        known = dict(
            session.execute(
                select(m.Page.url_hash, m.Page.card_hash)
                .join(m.Document, m.Document.page_id == m.Page.id)
                .where(
                    m.Page.site_key == claimed.site_key,
                    m.Page.state == "active",
                    m.Page.url_hash.in_([url_hash(url) for url in unseen]),
                )
            ).all()
        )
        unchanged = [
            url
            for url in unseen
            if url in found.cards and known.get(url_hash(url)) == found.cards[url]
        ]
    to_fetch = [url for url in unseen if url not in unchanged]

    new_listings = insert_tasks(
        session,
        claimed,
        to_fetch,
        kind="listing",
        depth=claimed.depth + 1,
        carried=dict(site.carry),
        carried_by_url=carried_by_url,
        max_depth=site.max_depth,
    )
    not_fetched = insert_tasks(
        session,
        claimed,
        unchanged,
        kind="listing",
        depth=claimed.depth + 1,
        carried=dict(site.carry),
        carried_by_url=carried_by_url,
        state=m.DONE,
        outcome="unchanged",
        detail="its card on the list page is unchanged; not fetched",
    )

    fingerprint = found.listings_fingerprint
    ended = pagination_has_ended(
        listings_on_page=len(found.listings),
        new_listings=new_listings + not_fetched,
        fingerprint=fingerprint,
        parent_fingerprint=claimed.carried.get("parent_fingerprint"),
    )
    note = f"{len(found.listings)} listings on the page, {new_listings} to fetch"
    if not_fetched:
        note += f", {not_fetched} unchanged"

    if page_id is not None:
        allowed = {host.lower() for host in site.allowed_hosts}
        followed = set(found.listings) | set(found.lists)
        store_links(
            session,
            page_id=page_id,
            links=[
                {
                    "url": url,
                    "text": found.texts.get(url, ""),
                    "kind": "internal" if host_of(url) in allowed else "external",
                }
                for url in [*found.listings, *found.lists]
            ],
            followed=followed,
            crawl_id=claimed.crawl_id,
            seen_at=result.fetched_at,
        )

    if ended is not None:
        return f"{note}; pagination ended: {ended}"

    # Pagination by buttons that are not links: the next page number.
    following = next_page_url(claimed.url, site.next_page) if site.next_page else None
    new_lists = insert_tasks(
        session,
        claimed,
        [*found.lists, *([following] if following and following not in found.lists else [])],
        kind="list",
        depth=claimed.depth,
        carried={"parent_fingerprint": fingerprint},
        max_depth=site.max_depth,
    )
    return f"{note}; {new_lists} new list pages"


def enqueue_variants(
    session: Session, claimed: Claimed, site: Site, variants: dict[str, str]
) -> int:
    """Queue other language versions of a listing, up to the site's limit.

    This is the one case in which something is followed from a listing
    page (architecture, section 8.6).
    """
    rule = site.language_variants
    if rule is None or claimed.carried.get("variant_of"):
        return 0
    allowed_hosts = {host.lower() for host in site.allowed_hosts}
    queued = 0
    for language in rule.allow:
        href = variants.get(language.lower())
        if not href:
            continue
        try:
            target = normalize_url(href, base=claimed.url, keep_params=site.keep_query_params)
        except NotCrawlable:
            continue
        if host_of(target) not in allowed_hosts or target == claimed.url:
            continue
        already = session.scalar(
            select(func.count())
            .select_from(m.CrawlTask)
            .where(
                m.CrawlTask.crawl_id == claimed.crawl_id,
                m.CrawlTask.carried["lang"].astext == language,
            )
        )
        if already >= rule.limit:
            continue
        queued += insert_tasks(
            session,
            claimed,
            [target],
            kind="listing",
            depth=claimed.depth,
            carried={**site.carry, "lang": language, "variant_of": claimed.url},
        )
    return queued
