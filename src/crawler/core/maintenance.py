"""Jobs that work on stored data only: no request to any website.

- seed the places table;
- match every listing to a place again, after the table improved;
- run extraction again on stored pages, after the rules improved;
- report prices, to tune the thresholds of the price-period rule.
"""

import zlib
from typing import Any

from sqlalchemy import func, select, text

from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.core.documents import store_links, store_listing
from crawler.core.extract import extract_listing
from crawler.core.places import match_place, seed_places
from crawler.core.settings import get_settings
from crawler.core.sites import load_sites


def seed() -> int:
    with session_scope() as session:
        return seed_places(session, get_settings().places_file)


def rematch_places() -> dict[str, int]:
    """Match every listing again from its stored location text."""
    counts = {"listings": 0, "matched": 0, "unmatched": 0}
    with session_scope() as session:
        for listing in session.scalars(select(m.Listing)):
            place_id, method = match_place(session, listing.location_text, source=listing.site_key)
            listing.place_id = place_id
            listing.place_match_method = method
            counts["listings"] += 1
            counts["matched" if place_id else "unmatched"] += 1
    return counts


def unmatched_locations(limit: int = 50) -> list[dict[str, Any]]:
    with session_scope() as session:
        rows = session.execute(
            select(m.Listing.site_key, m.Listing.location_text, func.count())
            .where(m.Listing.place_id.is_(None), m.Listing.location_text.is_not(None))
            .group_by(m.Listing.site_key, m.Listing.location_text)
            .order_by(func.count().desc())
            .limit(limit)
        ).all()
    return [
        {"site": site, "location": location, "listings": count} for site, location, count in rows
    ]


def reextract(site_key: str | None = None) -> dict[str, int]:
    """Run the current extractor on the stored body of every listing page.

    A result that differs becomes a new version marked
    `change_source = extractor`: the site did not change, our reading of
    it did. Nothing is fetched.
    """
    settings = get_settings()
    sites = load_sites(settings.sites_file).sites
    counts = {"pages": 0, "stored": 0, "unchanged": 0, "rejected": 0, "skipped": 0}

    with session_scope() as session:
        query = select(m.Page.id).where(m.Page.kind == "listing", m.Page.last_fetch_id.is_not(None))
        if site_key:
            query = query.where(m.Page.site_key == site_key)
        page_ids = list(session.scalars(query.order_by(m.Page.id)))

    for page_id in page_ids:
        with session_scope() as session:
            page = session.get(m.Page, page_id)
            site = sites.get(page.site_key)
            fetch = session.get(m.Fetch, page.last_fetch_id)
            body = session.get(m.RawBody, page.last_body_hash) if page.last_body_hash else None
            counts["pages"] += 1
            if site is None or site.extract is None or fetch is None or body is None:
                counts["skipped"] += 1
                continue
            html = zlib.decompress(body.body).decode("utf-8", errors="replace")
            extracted = extract_listing(
                html,
                url=page.url,
                site=site,
                carried=fetch.carried,
                home_threshold=settings.price_home_threshold,
                commercial_threshold=settings.price_commercial_threshold,
            )
            outcome, _ = store_listing(
                session,
                extracted=extracted,
                site_key=page.site_key,
                site=site,
                url=page.url,
                page_id=page.id,
                fetch_id=fetch.id,
                body_hash=body.hash,
                crawl_id=fetch.crawl_id,
                crawl_time=fetch.fetched_at,
                change_source="extractor",
            )
            if outcome != "rejected":
                store_links(
                    session,
                    page_id=page.id,
                    links=extracted.links,
                    followed=set(),
                    crawl_id=fetch.crawl_id,
                    seen_at=fetch.fetched_at,
                )
            counts[outcome] += 1
    return counts


PRICE_REPORT = text(
    """
    SELECT site_key,
           coalesce(property_type, '(unknown)') AS property_type,
           coalesce(price_currency, '-') AS currency,
           coalesce(price_period, '(no price)') AS period,
           coalesce(field_sources ->> 'price_period', '-') AS period_source,
           count(*) AS listings,
           min(price_amount) AS lowest,
           percentile_cont(0.25) WITHIN GROUP (ORDER BY price_amount) AS quarter,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY price_amount) AS median,
           percentile_cont(0.75) WITHIN GROUP (ORDER BY price_amount) AS three_quarters,
           percentile_cont(0.95) WITHIN GROUP (ORDER BY price_amount) AS p95,
           max(price_amount) AS highest
    FROM listings
    WHERE (CAST(:site AS text) IS NULL OR site_key = :site)
    GROUP BY 1, 2, 3, 4, 5
    ORDER BY 1, count(*) DESC
    """
)


def price_report(site_key: str | None = None) -> list[dict[str, Any]]:
    """Prices as the sites state them, per site, property type and period."""
    with session_scope() as session:
        rows = session.execute(PRICE_REPORT, {"site": site_key}).mappings().all()
    return [
        {key: (round(value) if isinstance(value, float) else value) for key, value in row.items()}
        for row in rows
    ]
