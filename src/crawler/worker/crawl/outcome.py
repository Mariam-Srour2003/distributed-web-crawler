"""What a fetch's answer means for the task (architecture, sections 5 and 8)."""

from urllib.parse import urljoin, urlsplit

from sqlalchemy import update
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.coordination import Coordinator
from crawler.core.db import session_scope
from crawler.core.extract import page_flags, parse
from crawler.core.fetcher import FetchResult
from crawler.core.retry import backoff_delay, classify, host_pause, parse_retry_after
from crawler.core.settings import Settings
from crawler.core.sites import Site
from crawler.core.urls import NotCrawlable, host_of, normalize_url, origin_of
from crawler.worker.crawl.discover import enqueue_links, insert_tasks
from crawler.worker.crawl.store import mark_reappeared, record_fetch, store_document, upsert_page
from crawler.worker.crawl.task import Claimed, kill, locked_task, release, retry


def handle(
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
        return retry(claimed, settings, said, pause, site, result)
    if verdict == "retry":
        return retry(claimed, settings, said, 0.0, site, result)

    with session_scope() as session:
        task = locked_task(session, claimed)

        if verdict in ("refused", "client_error"):
            record_fetch(session, task, claimed, site, result, purpose="page", page_id=None)
            why = "refused, never retried" if verdict == "refused" else "client error"
            kill(session, task, f"{said}: {why}")
            return "dead"

        if verdict == "redirect":
            record_fetch(session, task, claimed, site, result, purpose="page", page_id=None)
            if redirects_to_not_found(claimed, site, result):
                # Some sites answer a missing listing with a redirect
                # to one "not found" page. That page is not fetched.
                release(
                    task,
                    m.DONE,
                    outcome="missing",
                    detail=f"HTTP {result.status_code} to the not-found page of the site",
                )
            else:
                detail = follow_redirect(session, claimed, site, result)
                release(task, m.DONE, outcome="redirected", detail=detail)
        elif verdict == "missing":
            record_fetch(session, task, claimed, site, result, purpose="page", page_id=None)
            release(task, m.DONE, outcome="missing", detail=said)
        elif verdict == "not_modified":
            record_fetch(session, task, claimed, site, result, purpose="page", page_id=None)
            session.execute(
                update(m.Page)
                .where(m.Page.site_key == claimed.site_key, m.Page.url_hash == claimed.url_hash)
                .values(last_seen_at=result.fetched_at)
            )
            release(task, m.DONE, outcome="not_modified", detail="the site answered 304: unchanged")
        else:
            # A page can say "not found" with status 200. Then it is a
            # missing listing, not a page to store.
            flags = None
            if claimed.kind == "listing" and site.extract is not None:
                flags = page_flags(parse(result.text()), result.headers, site.extract)
            if flags is not None and flags.not_found:
                record_fetch(session, task, claimed, site, result, purpose="page", page_id=None)
                release(
                    task,
                    m.DONE,
                    outcome="missing",
                    detail="the page says that the listing does not exist",
                )
            else:
                mark_reappeared(session, claimed)
                page_id = upsert_page(session, claimed, result)
                fetch_id, body_hash = record_fetch(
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
                    detail = enqueue_links(
                        session, claimed, site, result, coordinator, crawl_mode, page_id
                    )
                elif flags is not None and flags.noindex:
                    outcome, detail = "no_document", "the page asks not to be indexed"
                elif site.extract is not None and fetch_id is not None and body_hash:
                    outcome, detail = store_document(
                        session, claimed, site, result, settings, page_id, fetch_id, body_hash
                    )
                release(task, m.DONE, outcome=outcome, detail=detail)

    # Only now, after the commit, is the URL "seen".
    coordinator.mark_seen(claimed.crawl_id, claimed.url_hash)
    return "done"


def redirects_to_not_found(claimed: Claimed, site: Site, result: FetchResult) -> bool:
    if claimed.kind != "listing" or site.extract is None:
        return False
    location = result.headers.get("location")
    if not location:
        return False
    path = urlsplit(urljoin(claimed.url, location)).path.rstrip("/")
    return path in {known.rstrip("/") for known in site.extract.not_found_redirects}


def follow_redirect(session: Session, claimed: Claimed, site: Site, result: FetchResult) -> str:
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
    new = insert_tasks(
        session,
        claimed,
        [target],
        kind=claimed.kind,
        depth=claimed.depth,
        carried=claimed.carried,
    )
    return f"redirect to {target}" + ("" if new else " (already known)")
