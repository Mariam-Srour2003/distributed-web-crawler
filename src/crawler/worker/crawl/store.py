"""Writing what a fetch brought: the request, the body, the page, the document."""

from __future__ import annotations

import hashlib
import logging
import zlib
from typing import TYPE_CHECKING

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.documents import store_links, store_listing
from crawler.core.extract import extract_listing, extractor_version
from crawler.core.fetcher import FetchResult
from crawler.core.settings import Settings
from crawler.core.sites import Site
from crawler.pipeline.outbox import enqueue_reindex
from crawler.worker.crawl.discover import enqueue_variants

if TYPE_CHECKING:
    from crawler.worker.crawl.task import Claimed

logger = logging.getLogger("crawler.worker.job")


def record_fetch(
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


def upsert_page(session: Session, claimed: Claimed, result: FetchResult) -> int:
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


def store_document(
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
    variants = enqueue_variants(session, claimed, site, extracted.variants)
    if extracted.contacts_removed:
        note = f"{note or ''}; {extracted.contacts_removed} contact detail(s) removed".lstrip("; ")
    if variants:
        note = f"{note or ''}; {variants} language version(s) queued".lstrip("; ")
    return outcome, note


def mark_reappeared(session: Session, claimed: Claimed) -> None:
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
        # The outbox: the Phase 2 side learns that the page is back.
        for document_id in session.scalars(
            select(m.Document.id).where(m.Document.page_id == page_id)
        ):
            enqueue_reindex(session, document_id)
