"""Validating a cleaned document and storing it as a version.

A document is stored only if it passes the schema. A new version is
created only if the content changed. Old versions are never changed.
Everything here runs inside the caller's transaction and is safe to run
twice (data model, section 10).
"""

import logging
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from crawler.core import models as m
from crawler.core.extract import Extracted, extractor_version
from crawler.core.places import match_place
from crawler.core.sites import Site
from crawler.core.urls import url_hash
from crawler.pipeline.outbox import enqueue_index, enqueue_reindex, is_indexed

logger = logging.getLogger("crawler.documents")

DATE = r"^\d{4}-\d{2}-\d{2}$"


ACCEPTED_CURRENCIES = ("USD", "LBP")


class ListingFields(BaseModel):
    """The fields of a listing, with the bounds a sane value must respect."""

    model_config = ConfigDict(extra="forbid")

    offer_type: Literal["rent"]
    also_for_sale: bool = False
    property_type: str | None = None
    price_amount: float | None = Field(default=None, gt=0, lt=1e10)
    # Any code can arrive here; only the two below are accepted.
    price_currency: str | None = Field(default=None, max_length=3)
    price_period: Literal["month", "year", "week", "day", "unknown"] | None = None
    price_monthly: float | None = Field(default=None, gt=0, lt=1e10)
    bedrooms: int | None = Field(default=None, ge=0, le=50)
    bathrooms: int | None = Field(default=None, ge=0, le=50)
    parking: int | None = Field(default=None, ge=0, le=500)
    area_m2: float | None = Field(default=None, ge=5, le=1_000_000)
    floor: str | None = Field(default=None, max_length=64)
    furnished: bool | None = None
    reference: str | None = Field(default=None, max_length=128)
    date_posted: str | None = Field(default=None, pattern=DATE)
    date_modified: str | None = Field(default=None, pattern=DATE)
    location_text: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def price_is_complete(self) -> "ListingFields":
        if self.price_amount is not None and self.price_currency is None:
            raise ValueError("a price needs a currency")
        if self.price_currency is not None and self.price_currency not in ACCEPTED_CURRENCIES:
            # Rents in Lebanon are asked in dollars or in pounds. A price
            # in dirhams belongs to a property abroad (Confidence lists
            # some in Dubai among its rentals).
            raise ValueError(f"price in a currency other than USD or LBP ({self.price_currency})")
        if self.price_amount is not None and self.price_period is None:
            raise ValueError("a price needs a period, even if it is 'unknown'")
        if self.price_monthly is not None and self.price_period not in ("month", "year"):
            raise ValueError("a monthly price needs a period of month or year")
        return self


class CleanDocument(BaseModel):
    """The schema every cleaned document must satisfy before it is stored.

    The brief's minimum: ID, URL, site, title, content blocks, content
    hash, crawl time and version. The ID and the version are given by the
    database when the document is stored; the rest is checked here.
    """

    model_config = ConfigDict(extra="forbid")

    url: str = Field(pattern=r"^https?://")
    site: str = Field(min_length=1)
    title: str = Field(min_length=3, max_length=500)
    blocks: list[dict[str, Any]] = Field(min_length=1)
    text: str = Field(min_length=20)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    crawl_time: datetime
    lang: str | None = None
    fields: ListingFields
    field_sources: dict[str, str]

    @model_validator(mode="after")
    def every_field_has_a_source(self) -> "CleanDocument":
        stated = self.fields.model_dump(exclude_none=True)
        missing = sorted(name for name in stated if name not in self.field_sources)
        if missing:
            raise ValueError(f"no source recorded for: {', '.join(missing)}")
        return self


def validate(extracted: Extracted, *, url: str, site_key: str, site: Site, crawl_time: datetime):
    """Returns (document, None) or (None, list of reasons)."""
    volatile = site.extract.volatile_fields if site.extract else []
    try:
        document = CleanDocument(
            url=url,
            site=site_key,
            title=extracted.title,
            blocks=extracted.blocks,
            text=extracted.text,
            content_hash=extracted.content_hash(volatile),
            crawl_time=crawl_time,
            lang=extracted.lang,
            fields=extracted.fields,
            field_sources=extracted.field_sources,
        )
        return document, None
    except ValidationError as error:
        reasons = [
            {
                "field": ".".join(str(part) for part in item["loc"]) or "document",
                "problem": item["msg"],
            }
            for item in error.errors()
        ]
        return None, reasons


def store_listing(
    session: Session,
    *,
    extracted: Extracted,
    site_key: str,
    site: Site,
    url: str,
    page_id: int,
    fetch_id: int,
    body_hash: str,
    crawl_id: int | None,
    crawl_time: datetime,
    change_source: str = "content",
) -> tuple[str, str | None]:
    """Validate and store one listing. Returns (outcome, note).

    Outcomes: `stored` (a new version), `unchanged`, `rejected`.
    """
    document, reasons = validate(
        extracted, url=url, site_key=site_key, site=site, crawl_time=crawl_time
    )
    if document is None:
        reason = "; ".join(f"{item['field']}: {item['problem']}" for item in reasons)
        session.execute(
            insert(m.ExtractionReject)
            .values(
                fetch_id=fetch_id,
                page_id=page_id,
                site_key=site_key,
                url=url,
                reason=reason,
                details=reasons,
                extractor_version=extractor_version(site),
            )
            .on_conflict_do_nothing(constraint="uq_rejects_fetch_extractor")
        )
        logger.warning("rejected %s: %s", url, reason)
        return "rejected", reason

    fields = document.fields.model_dump()
    reference = fields.get("reference")
    session.execute(
        insert(m.Document)
        .values(
            page_id=page_id,
            site_key=site_key,
            url=url,
            site_ref=reference,
            variant_group=f"{site_key}:{reference}" if reference else None,
            lang=document.lang,
        )
        .on_conflict_do_nothing(index_elements=["page_id"])
    )
    stored = session.execute(
        select(m.Document).where(m.Document.page_id == page_id).with_for_update()
    ).scalar_one()

    current = session.execute(
        select(m.DocumentVersion).where(
            m.DocumentVersion.document_id == stored.id,
            m.DocumentVersion.version == stored.current_version,
        )
    ).scalar_one_or_none()
    if current is not None and current.content_hash == document.content_hash:
        return "unchanged", None

    version_id = session.execute(
        insert(m.DocumentVersion)
        .values(
            document_id=stored.id,
            version=stored.current_version + 1,
            content_hash=document.content_hash,
            title=document.title,
            blocks=document.blocks,
            text=document.text,
            fields={name: value for name, value in fields.items() if value is not None},
            field_sources=document.field_sources,
            lang=document.lang,
            crawl_id=crawl_id,
            fetch_id=fetch_id,
            raw_body_hash=body_hash,
            extractor_version=extractor_version(site),
            change_source=change_source,
            created_at=crawl_time,
        )
        .on_conflict_do_nothing(constraint="uq_versions_document_fetch")
        .returning(m.DocumentVersion.id)
    ).scalar_one_or_none()
    if version_id is None:
        return "unchanged", "this fetch was already stored"

    stored.current_version += 1
    stored.site_ref = reference
    stored.lang = document.lang
    _project_listing(session, stored.id, site_key, fields, document.field_sources)
    # The outbox row of the Phase 2 pipeline, in this same transaction.
    if is_indexed(site):
        enqueue_index(session, stored.id, version_id)
    return "stored", f"version {stored.current_version}"


def _project_listing(
    session: Session, document_id: int, site_key: str, fields: dict[str, Any], sources: dict
) -> None:
    """Write the current fields into the `listings` table."""
    place_id, method = match_place(session, fields.get("location_text"), source=site_key)
    values = {
        **fields,
        "site_key": site_key,
        "field_sources": sources,
        "place_id": place_id,
        "place_match_method": method,
        "place_matched_at": datetime.now().astimezone() if method else None,
    }
    session.execute(
        insert(m.Listing)
        .values(document_id=document_id, **values)
        .on_conflict_do_update(index_elements=["document_id"], set_=values)
    )


def store_links(
    session: Session,
    *,
    page_id: int,
    links: list[dict[str, str]],
    followed: set[str],
    crawl_id: int | None,
    seen_at: datetime,
) -> int:
    """Store the links a page contains. Links no longer there are marked absent."""
    rows = [
        {
            "source_page_id": page_id,
            "target_url": link["url"],
            "target_url_hash": url_hash(link["url"]),
            "link_text": link.get("text", "")[:500],
            "kind": link["kind"],
            "followed": link["url"] in followed,
            "first_seen_at": seen_at,
            "last_seen_at": seen_at,
            "last_seen_crawl_id": crawl_id,
            "present": True,
        }
        for link in links
    ]
    rows.sort(key=lambda row: row["target_url_hash"])
    hashes = [row["target_url_hash"] for row in rows]
    if rows:
        statement = insert(m.Link).values(rows)
        session.execute(
            statement.on_conflict_do_update(
                constraint="uq_links_source_target",
                set_={
                    "link_text": statement.excluded.link_text,
                    "followed": statement.excluded.followed,
                    "last_seen_at": statement.excluded.last_seen_at,
                    "last_seen_crawl_id": statement.excluded.last_seen_crawl_id,
                    "present": True,
                },
            )
        )
    gone = update(m.Link).where(m.Link.source_page_id == page_id, m.Link.present.is_(True))
    if hashes:
        gone = gone.where(m.Link.target_url_hash.not_in(hashes))
    session.execute(gone.values(present=False))
    return len(rows)


SEEN_OUTCOMES = ("stored", "unchanged", "not_modified", "rejected", "no_document", "alias")


def apply_removals(session: Session, crawl: m.Crawl, threshold: int) -> dict[str, int]:
    """After a complete full crawl: count missing listings, mark removed ones.

    A listing is missing if this crawl has no task for its URL, or if
    its task ended as `missing`. A reject, a failure or a dead letter is
    not "missing". Running this twice for one crawl counts once, because
    the count changes only when the page event is new.
    """
    seen = select(m.CrawlTask.url_hash).where(
        m.CrawlTask.crawl_id == crawl.id,
        m.CrawlTask.state.in_((m.DONE, m.DEAD, m.SKIPPED, m.RETRY_WAIT)),
        (m.CrawlTask.outcome.is_(None)) | (m.CrawlTask.outcome != "missing"),
    )
    missing_pages = session.scalars(
        select(m.Page)
        .where(
            m.Page.site_key == crawl.site_key,
            m.Page.kind == "listing",
            m.Page.url_hash.not_in(seen),
        )
        .with_for_update()
    ).all()

    counts = {"missing": 0, "removed": 0}
    for page in missing_pages:
        new_event = session.execute(
            insert(m.PageEvent)
            .values(page_id=page.id, crawl_id=crawl.id, event="missing")
            .on_conflict_do_nothing(constraint="uq_page_events_once")
            .returning(m.PageEvent.id)
        ).scalar_one_or_none()
        if new_event is None:
            continue
        page.missing_count += 1
        counts["missing"] += 1
        if page.missing_count >= threshold and page.state != "removed":
            page.state = "removed"
            page.removed_at = datetime.now().astimezone()
            session.execute(
                insert(m.PageEvent)
                .values(page_id=page.id, crawl_id=crawl.id, event="removed")
                .on_conflict_do_nothing(constraint="uq_page_events_once")
            )
            counts["removed"] += 1
            # The outbox again: the Phase 2 side learns that the page is gone.
            for document_id in session.scalars(
                select(m.Document.id).where(m.Document.page_id == page.id)
            ):
                enqueue_reindex(session, document_id)
    return counts
