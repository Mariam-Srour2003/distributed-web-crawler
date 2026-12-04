"""The job a worker runs for one task (architecture, sections 4 and 5).

Order of events:

1. Claim the task with one conditional update. A message for a task that
   is not `queued` is dropped: it is a duplicate, or the task is waiting
   for a retry, or it is finished.
2. Check robots.txt, the host pause and the circuit breaker.
3. Take a token from the host's bucket, then fetch.
4. Write everything in one transaction that first checks the lock token:
   the fetch, the raw body, the page, the new tasks and the task's final
   state. Only after the commit is the URL added to the seen set.

Every way out of this function leaves the task in a state from which the
scheduler or an admin can move it on. Leaving through a pause or a retry
is a "controlled exit" and resets `unfinished_deliveries`; only a worker
that dies or freezes leaves that counter raised.
"""

import hashlib
import logging
import time
import uuid
import zlib
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urljoin, urlsplit

from celery.exceptions import SoftTimeLimitExceeded
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.browser_fetcher import browser_fetch
from crawler.core.coordination import Coordinator, effective_rate
from crawler.core.db import session_scope
from crawler.core.documents import store_links, store_listing
from crawler.core.extract import extract_listing, extractor_version, page_flags, parse
from crawler.core.fetcher import FetchResult, fetch
from crawler.core.links import discover_links, next_page_url, pagination_has_ended
from crawler.core.retry import backoff_delay, classify, host_pause, parse_retry_after
from crawler.core.robots import RobotsPolicy, policy_from_response
from crawler.core.settings import Settings, get_settings
from crawler.core.sites import Site, load_sites
from crawler.core.urls import NotCrawlable, host_of, normalize_url, origin_of, url_hash

logger = logging.getLogger("crawler.worker.job")

ROBOTS_RETRY_SECONDS = 30.0
ROBOTS_BUSY_SECONDS = 2.0


@dataclass
class Claimed:
    """The task as it was at the moment this worker claimed it."""

    id: int
    crawl_id: int
    site_key: str
    url: str
    url_hash: str
    kind: str
    depth: int
    carried: dict[str, Any]
    attempts: int
    unfinished_deliveries: int
    token: str


class LostLock(Exception):
    """The task was given to another worker while this one was busy."""


def run(task_id: int, worker_name: str) -> str:
    """Process one task. Returns a short word saying how it ended."""
    settings = get_settings()
    coordinator = Coordinator()
    claimed = _claim(task_id, worker_name)
    if claimed is None:
        return "dropped"
    try:
        return _process(claimed, settings, coordinator)
    except LostLock:
        logger.warning("task %s: lock lost, result discarded", task_id)
        return "lost-lock"
    except SoftTimeLimitExceeded:
        return _retry(claimed, settings, "time limit reached", pause=0.0)
    except Exception as error:
        # Nothing may leave a task `in_progress`: an error that was not
        # foreseen counts as a failed attempt and is retried, and after
        # the last attempt the URL goes to the dead-letter list with it.
        logger.exception("task %s: unexpected error", task_id)
        try:
            return _retry(claimed, settings, f"unexpected error: {type(error).__name__}", 0.0)
        except LostLock:
            return "lost-lock"


# --- claiming ---------------------------------------------------------------


def _claim(task_id: int, worker_name: str) -> Claimed | None:
    token = str(uuid.uuid4())
    with session_scope() as session:
        row = session.execute(
            update(m.CrawlTask)
            .where(m.CrawlTask.id == task_id, m.CrawlTask.state == m.QUEUED)
            .values(
                state=m.IN_PROGRESS,
                lock_token=token,
                locked_by=worker_name,
                unfinished_deliveries=m.CrawlTask.unfinished_deliveries + 1,
                state_changed_at=func.now(),
            )
            .returning(
                m.CrawlTask.id,
                m.CrawlTask.crawl_id,
                m.CrawlTask.site_key,
                m.CrawlTask.url,
                m.CrawlTask.url_hash,
                m.CrawlTask.kind,
                m.CrawlTask.depth,
                m.CrawlTask.carried,
                m.CrawlTask.attempts,
                m.CrawlTask.unfinished_deliveries,
            )
        ).first()
    if row is None:
        return None
    return Claimed(*row, token=token)


def _locked_task(session: Session, claimed: Claimed) -> m.CrawlTask:
    """Lock the task row and make sure it is still ours."""
    task = session.execute(
        select(m.CrawlTask).where(m.CrawlTask.id == claimed.id).with_for_update()
    ).scalar_one()
    if task.state != m.IN_PROGRESS or task.lock_token != claimed.token:
        raise LostLock
    return task


def _release(task: m.CrawlTask, state: str, *, outcome: str | None = None, detail: str | None):
    """A controlled exit: the worker came back, so the crash counter is cleared."""
    task.state = state
    task.outcome = outcome
    task.detail = detail
    task.lock_token = None
    task.unfinished_deliveries = 0
    task.state_changed_at = datetime.now(UTC)


# --- the steps --------------------------------------------------------------


def _process(claimed: Claimed, settings: Settings, coordinator: Coordinator) -> str:
    if claimed.unfinished_deliveries > settings.max_unfinished_deliveries:
        reason = (
            f"workers stopped {claimed.unfinished_deliveries - 1} times while handling this URL"
        )
        with session_scope() as session:
            _kill(session, _locked_task(session, claimed), reason)
        return "dead"

    with session_scope() as session:
        crawl = session.get(m.Crawl, claimed.crawl_id)
        crawl_status = crawl.status if crawl else "missing"
        rate_override = crawl.rate_override if crawl else None
        crawl_mode = crawl.mode if crawl else "full"
    if crawl_status != "running":
        with session_scope() as session:
            _release(_locked_task(session, claimed), m.CANCELLED, detail=f"crawl is {crawl_status}")
        return "cancelled"

    site = load_sites(settings.sites_file).sites[claimed.site_key]
    origin = origin_of(claimed.url)
    user_agent = settings.user_agent

    policy = _robots_policy(claimed, site, origin, settings, coordinator)
    if policy is None:
        return _defer(claimed, ROBOTS_BUSY_SECONDS, "another worker is reading robots.txt")
    if policy.status == "unavailable":
        return _defer(claimed, ROBOTS_RETRY_SECONDS, "robots.txt could not be read")
    if not policy.allows(claimed.url, user_agent):
        with session_scope() as session:
            _release(_locked_task(session, claimed), m.SKIPPED, detail="disallowed by robots.txt")
        return "skipped"

    # The hosts a rendered page reads its data from have a robots.txt
    # too. It is read before the first page load, like any host's.
    data_policies: dict[str, RobotsPolicy] = {}
    for host in site.page_request_hosts:
        data_origin = f"{urlsplit(claimed.url).scheme}://{host}"
        data_policy = _robots_policy(claimed, site, data_origin, settings, coordinator)
        if data_policy is None:
            return _defer(claimed, ROBOTS_BUSY_SECONDS, "another worker is reading robots.txt")
        if data_policy.status == "unavailable":
            return _defer(claimed, ROBOTS_RETRY_SECONDS, "robots.txt could not be read")
        data_policies[data_origin] = data_policy

    paused = coordinator.host_pause_remaining(origin)
    if paused > 0:
        return _defer(claimed, paused, "host is paused")
    breaker = coordinator.breaker_check(origin)
    if not breaker.allowed:
        return _defer(claimed, breaker.wait_seconds, "circuit breaker is open")

    rate = effective_rate(
        rate_override or site.rate.pages_per_second,
        policy.crawl_delay(user_agent),
        settings.rate_safety_margin,
    )
    while (wait := coordinator.take_token(origin, rate)) > 0:
        paused = coordinator.host_pause_remaining(origin)
        if paused > 0:
            return _defer(claimed, paused, "host is paused")
        time.sleep(min(wait, 1.0))

    if site.fetcher == "browser":
        result = browser_fetch(
            claimed.url,
            user_agent=user_agent,
            rule=site.render[claimed.kind],
            hosts=set(site.allowed_hosts) | set(site.page_request_hosts),
            may_request=lambda url: _allowed_for_page(
                url, origin, policy, data_policies, user_agent
            ),
        )
    else:
        result = fetch(
            claimed.url,
            user_agent=user_agent,
            timeout_seconds=site.timeout_seconds,
            extra_headers=_conditional_headers(claimed, site, crawl_mode),
        )
    return _handle(claimed, site, result, settings, coordinator, crawl_mode)


def _allowed_for_page(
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


def _conditional_headers(claimed: Claimed, site: Site, crawl_mode: str) -> dict[str, str]:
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


def _robots_policy(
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
            task = _locked_task(session, claimed)
            _record_fetch(session, task, claimed, site, result, purpose="robots", page_id=None)
        return policy
    finally:
        coordinator.robots_unlock(origin)


def _handle(
    claimed: Claimed,
    site: Site,
    result: FetchResult,
    settings: Settings,
    coordinator: Coordinator,
    crawl_mode: str = "full",
) -> str:
    origin = origin_of(claimed.url)
    verdict = result.verdict or classify(result.status_code)
    said = result.error or f"HTTP {result.status_code}"

    if verdict in ("retry", "refused"):
        coordinator.breaker_failure(origin)
    elif verdict != "throttled":
        coordinator.breaker_success(origin)

    if verdict == "throttled":
        pause = host_pause(
            parse_retry_after(result.headers.get("retry-after")),
            fallback=backoff_delay(
                claimed.attempts,
                base=settings.backoff_base_seconds,
                cap=settings.backoff_cap_seconds,
            ),
            cap=settings.retry_after_cap_seconds,
        )
        coordinator.pause_host(origin, pause)
        return _retry(claimed, settings, said, pause, site, result)
    if verdict == "retry":
        return _retry(claimed, settings, said, 0.0, site, result)

    with session_scope() as session:
        task = _locked_task(session, claimed)

        if verdict in ("refused", "client_error"):
            _record_fetch(session, task, claimed, site, result, purpose="page", page_id=None)
            why = "refused, never retried" if verdict == "refused" else "client error"
            _kill(session, task, f"{said}: {why}")
            return "dead"

        if verdict == "redirect":
            _record_fetch(session, task, claimed, site, result, purpose="page", page_id=None)
            if _redirects_to_not_found(claimed, site, result):
                # Some sites answer a missing listing with a redirect
                # to one "not found" page. That page is not fetched.
                _release(
                    task,
                    m.DONE,
                    outcome="missing",
                    detail=f"HTTP {result.status_code} to the not-found page of the site",
                )
            else:
                detail = _follow_redirect(session, claimed, site, result)
                _release(task, m.DONE, outcome="redirected", detail=detail)
        elif verdict == "missing":
            _record_fetch(session, task, claimed, site, result, purpose="page", page_id=None)
            _release(task, m.DONE, outcome="missing", detail=said)
        elif verdict == "not_modified":
            _record_fetch(session, task, claimed, site, result, purpose="page", page_id=None)
            session.execute(
                update(m.Page)
                .where(m.Page.site_key == claimed.site_key, m.Page.url_hash == claimed.url_hash)
                .values(last_seen_at=result.fetched_at)
            )
            _release(
                task, m.DONE, outcome="not_modified", detail="the site answered 304: unchanged"
            )
        else:
            # A page can say "not found" with status 200. Then it is a
            # missing listing, not a page to store.
            flags = None
            if claimed.kind == "listing" and site.extract is not None:
                flags = page_flags(parse(result.text()), result.headers, site.extract)
            if flags is not None and flags.not_found:
                _record_fetch(session, task, claimed, site, result, purpose="page", page_id=None)
                _release(
                    task,
                    m.DONE,
                    outcome="missing",
                    detail="the page says that the listing does not exist",
                )
            else:
                _mark_reappeared(session, claimed)
                page_id = _upsert_page(session, claimed, result)
                fetch_id, body_hash = _record_fetch(
                    session, task, claimed, site, result, purpose="page", page_id=page_id
                )
                values = {
                    "last_fetch_id": fetch_id,
                    "last_body_hash": body_hash,
                    "etag": result.headers.get("etag"),
                    "last_modified": result.headers.get("last-modified"),
                }
                if claimed.carried.get("card_hash"):
                    values["card_hash"] = claimed.carried["card_hash"]
                session.execute(update(m.Page).where(m.Page.id == page_id).values(**values))

                outcome, detail = "stored", None
                if claimed.kind == "list":
                    detail = _enqueue_links(
                        session, claimed, site, result, coordinator, crawl_mode, page_id
                    )
                elif flags is not None and flags.noindex:
                    outcome, detail = "no_document", "the page asks not to be indexed"
                elif site.extract is not None and fetch_id is not None and body_hash:
                    outcome, detail = _store_document(
                        session, claimed, site, result, settings, page_id, fetch_id, body_hash
                    )
                _release(task, m.DONE, outcome=outcome, detail=detail)

    # Only now, after the commit, is the URL "seen".
    coordinator.mark_seen(claimed.crawl_id, claimed.url_hash)
    return "done"


# --- writing ----------------------------------------------------------------


def _record_fetch(
    session: Session,
    task: m.CrawlTask,
    claimed: Claimed,
    site: Site,
    result: FetchResult,
    *,
    purpose: str,
    page_id: int | None,
) -> tuple[int | None, str | None]:
    """Store one request and, if it has one, its body. Returns (fetch id, body hash)."""
    body_hash = None
    if result.body and result.status_code is not None and 200 <= result.status_code < 300:
        body_hash = hashlib.sha256(result.body).hexdigest()
        session.execute(
            insert(m.RawBody)
            .values(
                hash=body_hash,
                body=zlib.compress(result.body),
                size=len(result.body),
                content_type=result.content_type,
            )
            .on_conflict_do_nothing(index_elements=["hash"])
        )

    task.fetch_seq += 1
    fetch_id = session.execute(
        insert(m.Fetch)
        .values(
            task_id=claimed.id,
            fetch_seq=task.fetch_seq,
            crawl_id=claimed.crawl_id,
            page_id=page_id,
            purpose=purpose,
            url=result.url,
            final_url=result.url,
            fetcher=site.fetcher,
            status_code=result.status_code,
            request_headers=result.request_headers,
            response_headers=result.headers,
            fetched_at=result.fetched_at,
            duration_ms=result.duration_ms,
            body_hash=body_hash,
            carried=claimed.carried,
            error=result.error,
        )
        .on_conflict_do_nothing(constraint="uq_fetches_task_seq")
        .returning(m.Fetch.id)
    ).scalar_one_or_none()
    return fetch_id, body_hash


def _upsert_page(session: Session, claimed: Claimed, result: FetchResult) -> int:
    statement = insert(m.Page).values(
        site_key=claimed.site_key,
        url=claimed.url,
        url_hash=claimed.url_hash,
        kind=claimed.kind,
        last_seen_at=result.fetched_at,
    )
    return session.execute(
        statement.on_conflict_do_update(
            constraint="uq_pages_site_url",
            set_={"last_seen_at": result.fetched_at, "missing_count": 0, "state": "active"},
        ).returning(m.Page.id)
    ).scalar_one()


def _insert_tasks(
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


def _enqueue_links(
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

    new_listings = _insert_tasks(
        session,
        claimed,
        to_fetch,
        kind="listing",
        depth=claimed.depth + 1,
        carried=dict(site.carry),
        carried_by_url=carried_by_url,
        max_depth=site.max_depth,
    )
    not_fetched = _insert_tasks(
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
    new_lists = _insert_tasks(
        session,
        claimed,
        [*found.lists, *([following] if following and following not in found.lists else [])],
        kind="list",
        depth=claimed.depth,
        carried={"parent_fingerprint": fingerprint},
        max_depth=site.max_depth,
    )
    return f"{note}; {new_lists} new list pages"


def _store_document(
    session: Session,
    claimed: Claimed,
    site: Site,
    result: FetchResult,
    settings: Settings,
    page_id: int,
    fetch_id: int,
    body_hash: str,
) -> tuple[str, str | None]:
    """Extract, validate and store the listing of a fetched page."""
    try:
        extracted = extract_listing(
            result.text(),
            url=claimed.url,
            site=site,
            carried=claimed.carried,
            home_threshold=settings.price_home_threshold,
            commercial_threshold=settings.price_commercial_threshold,
        )
    except Exception as error:
        # A page the extractor cannot read is a reject with a reason. It
        # is not retried: fetching it again would give the same page.
        logger.exception("task %s: the extractor failed", claimed.id)
        reason = f"extractor error: {type(error).__name__}: {error}"[:500]
        session.execute(
            insert(m.ExtractionReject)
            .values(
                fetch_id=fetch_id,
                page_id=page_id,
                site_key=claimed.site_key,
                url=claimed.url,
                reason=reason,
                details=[],
                extractor_version=extractor_version(site),
            )
            .on_conflict_do_nothing(constraint="uq_rejects_fetch_extractor")
        )
        return "rejected", reason

    outcome, note = store_listing(
        session,
        extracted=extracted,
        site_key=claimed.site_key,
        site=site,
        url=claimed.url,
        page_id=page_id,
        fetch_id=fetch_id,
        body_hash=body_hash,
        crawl_id=claimed.crawl_id,
        crawl_time=result.fetched_at,
    )
    if outcome == "rejected":
        return outcome, note

    store_links(
        session,
        page_id=page_id,
        links=extracted.links,
        followed=set(),  # links on a listing page are never followed
        crawl_id=claimed.crawl_id,
        seen_at=result.fetched_at,
    )
    variants = _enqueue_variants(session, claimed, site, extracted.variants)
    if extracted.contacts_removed:
        note = f"{note or ''}; {extracted.contacts_removed} contact detail(s) removed".lstrip("; ")
    if variants:
        note = f"{note or ''}; {variants} language version(s) queued".lstrip("; ")
    return outcome, note


def _enqueue_variants(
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
        queued += _insert_tasks(
            session,
            claimed,
            [target],
            kind="listing",
            depth=claimed.depth,
            carried={**site.carry, "lang": language, "variant_of": claimed.url},
        )
    return queued


def _mark_reappeared(session: Session, claimed: Claimed) -> None:
    """A listing that had been marked removed is back."""
    page_id = session.execute(
        update(m.Page)
        .where(
            m.Page.site_key == claimed.site_key,
            m.Page.url_hash == claimed.url_hash,
            m.Page.state == "removed",
        )
        .values(state="active", removed_at=None, missing_count=0)
        .returning(m.Page.id)
    ).scalar_one_or_none()
    if page_id is not None:
        session.execute(
            insert(m.PageEvent)
            .values(page_id=page_id, crawl_id=claimed.crawl_id, event="reappeared")
            .on_conflict_do_nothing(constraint="uq_page_events_once")
        )


def _redirects_to_not_found(claimed: Claimed, site: Site, result: FetchResult) -> bool:
    if claimed.kind != "listing" or site.extract is None:
        return False
    location = result.headers.get("location")
    if not location:
        return False
    path = urlsplit(urljoin(claimed.url, location)).path.rstrip("/")
    return path in {known.rstrip("/") for known in site.extract.not_found_redirects}


def _follow_redirect(session: Session, claimed: Claimed, site: Site, result: FetchResult) -> str:
    """A redirect's target becomes a new task, checked like any new URL.

    Here: is it a web URL, and is it inside the site? robots.txt is
    checked when that task runs, before anything is requested, and the
    unique key makes a target that is already known a no-op.
    """
    location = result.headers.get("location")
    if not location:
        return "redirect without a Location header"
    try:
        target = normalize_url(location, base=claimed.url, keep_params=site.keep_query_params)
    except NotCrawlable:
        return f"redirect to something that is not a web page: {location}"
    if host_of(target) not in {host.lower() for host in site.allowed_hosts}:
        return f"redirect out of scope, not followed: {target}"
    new = _insert_tasks(
        session,
        claimed,
        [target],
        kind=claimed.kind,
        depth=claimed.depth,
        carried=claimed.carried,
    )
    return f"redirect to {target}" + ("" if new else " (already known)")


def _kill(session: Session, task: m.CrawlTask, reason: str) -> None:
    """Move a task to the dead-letter list."""
    task.times_dead += 1
    task.last_error = reason
    session.execute(
        insert(m.DeadLetter)
        .values(
            task_id=task.id,
            death_no=task.times_dead,
            crawl_id=task.crawl_id,
            url=task.url,
            last_error=reason,
            attempts=task.attempts,
            unfinished_deliveries=task.unfinished_deliveries,
        )
        .on_conflict_do_nothing(constraint="uq_dead_letters_task_death")
    )
    _release(task, m.DEAD, detail=reason)


def _defer(claimed: Claimed, seconds: float, reason: str) -> str:
    """Wait without counting an attempt: the URL itself has not failed."""
    with session_scope() as session:
        task = _locked_task(session, claimed)
        task.next_attempt_at = datetime.now(UTC) + timedelta(seconds=max(seconds, 0.1))
        _release(task, m.RETRY_WAIT, detail=reason)
    return "deferred"


def _retry(
    claimed: Claimed,
    settings: Settings,
    error: str,
    pause: float,
    site: Site | None = None,
    result: FetchResult | None = None,
) -> str:
    """Count a failed attempt; retry later, or give up after the last one."""
    with session_scope() as session:
        task = _locked_task(session, claimed)
        if site is not None and result is not None:
            _record_fetch(session, task, claimed, site, result, purpose="page", page_id=None)
        task.attempts += 1
        task.last_error = error
        if task.attempts >= settings.max_attempts:
            _kill(session, task, f"{error} (after {task.attempts} attempts)")
            return "dead"
        delay = max(
            pause,
            backoff_delay(
                task.attempts,
                base=settings.backoff_base_seconds,
                cap=settings.backoff_cap_seconds,
            ),
        )
        task.next_attempt_at = datetime.now(UTC) + timedelta(seconds=delay)
        _release(task, m.RETRY_WAIT, detail=f"retry after: {error}")
    return "retry"
