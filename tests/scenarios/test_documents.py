"""Documents, versions, incremental crawls and removed listings.

Run against the editable catalogue of the test site, whose listings can
be changed, removed and restored between two crawls.
"""

import json

import httpx
import pytest
from sqlalchemy import func, select, update

from crawler.core import maintenance
from crawler.core import models as m
from crawler.core.contacts import find_contacts
from crawler.core.db import session_scope
from crawler.core.settings import get_settings

SITE = "testsite_edit"
HOST = "edit.testsite"
TESTSITE = "http://testsite:8000"


@pytest.fixture
def catalogue(system):
    """The editable catalogue in its first state, and nothing stored about it."""
    system.forget(SITE)
    return system


def edit(action: str, **params) -> None:
    httpx.post(f"{TESTSITE}/__{action}", params=params, timeout=10).raise_for_status()


def document(item: int) -> m.Document:
    with session_scope() as session:
        return session.scalars(
            select(m.Document).where(m.Document.url.like(f"%/edit/item/{item}"))
        ).one()


def versions(item: int) -> list[m.DocumentVersion]:
    with session_scope() as session:
        return list(
            session.scalars(
                select(m.DocumentVersion)
                .where(m.DocumentVersion.document_id == document(item).id)
                .order_by(m.DocumentVersion.version)
            )
        )


def listing(item: int) -> m.Listing:
    with session_scope() as session:
        return session.get(m.Listing, document(item).id)


def page_of(item: int) -> m.Page:
    with session_scope() as session:
        return session.scalars(select(m.Page).where(m.Page.url.like(f"%/edit/item/{item}"))).one()


def requested(system, since: int = 0) -> list[str]:
    return [entry["path"] for entry in system.log(HOST).entries][since:]


def test_a_listing_becomes_a_clean_validated_document(catalogue):
    summary = catalogue.crawl(SITE)

    assert summary["status"] == "completed"
    assert summary["by_outcome"] == {"stored": 5}  # the list page and four listings

    [version] = versions(2)
    assert version.version == 1
    assert version.title == "Apartment 2 for rent in Jounieh, Keserwan"
    assert version.change_source == "content"
    assert len(version.content_hash) == 64
    assert version.raw_body_hash
    assert version.extractor_version

    # The structure of the page is kept as blocks.
    kinds = [block["type"] for block in version.blocks]
    assert kinds[0] == "heading"
    assert {"heading", "paragraph", "table"} <= set(kinds)

    # Navigation, advertisements, similar listings, the footer and
    # scripts are not part of the document.
    stored = json.dumps(version.blocks) + version.text
    for unwanted in ("All listings", "Advertisement", "Similar properties", "all rights reserved"):
        assert unwanted not in stored, unwanted
    assert "tracking" not in stored


def test_tables_are_stored_as_rows_and_columns(catalogue):
    catalogue.crawl(SITE)
    tables = [block for block in versions(2)[0].blocks if block["type"] == "table"]

    # A real HTML <table> of the page ...
    [costs] = [table for table in tables if table["source"] == "table_markup"]
    assert costs["caption"] == "Costs in USD"
    assert costs["header_rows"] == 1
    assert costs["rows"] == [
        ["Item", "Amount", "Paid"],
        ["Rent", "14,400", "Yearly"],
        ["Building services", "1,200", "Yearly"],
        ["Generator subscription", "90", "Monthly"],
    ]
    # ... and the label and value pairs of the listing's details.
    [facts] = [table for table in tables if table["source"] == "detail_list"]
    assert ["Bedrooms", "3"] in facts["rows"]


def test_no_contact_detail_is_stored_in_text_or_in_links(catalogue):
    catalogue.crawl(SITE)

    for item in (1, 2, 3, 4):
        [version] = versions(item)
        stored = json.dumps({"t": version.title, "b": version.blocks, "x": version.text})
        # The page says "call 70 000 000 or +961 1 000 000, or write to
        # office@example.com", and has tel:, mailto:, WhatsApp and
        # Telegram links.
        assert find_contacts(stored) == [], item
        assert "[removed]" in version.text
        assert "example.com" not in stored

    with session_scope() as session:
        targets = list(
            session.scalars(
                select(m.Link.target_url)
                .join(m.Page, m.Page.id == m.Link.source_page_id)
                .where(m.Page.site_key == SITE)
            )
        )
    assert targets
    for target in targets:
        assert not target.startswith(("tel:", "mailto:")), target
        assert "wa.me" not in target and "t.me" not in target, target
    # The ordinary link of the listing is kept, and was not followed.
    assert any(target.endswith("/edit/floorplan/2") for target in targets)
    assert "/edit/floorplan/2" not in requested(catalogue)


def test_links_are_stored_for_list_pages_and_listing_pages(catalogue):
    catalogue.crawl(SITE)

    with session_scope() as session:
        rows = session.execute(
            select(m.Page.kind, m.Link.target_url, m.Link.link_text, m.Link.followed)
            .join(m.Page, m.Page.id == m.Link.source_page_id)
            .where(m.Page.site_key == SITE)
        ).all()
    from_list = [row for row in rows if row.kind == "list"]
    from_listings = [row for row in rows if row.kind == "listing"]

    assert sorted(row.link_text for row in from_list) == [f"Apartment {n}" for n in (1, 2, 3, 4)]
    assert all(row.followed for row in from_list)
    assert len(from_listings) == 4
    assert not any(row.followed for row in from_listings)


def test_prices_are_comparable_and_say_how_they_were_obtained(catalogue):
    catalogue.crawl(SITE)

    monthly, yearly, no_period = listing(1), listing(2), listing(3)

    # "USD 900 / month": stated.
    assert (monthly.price_amount, monthly.price_period, monthly.price_monthly) == (
        900,
        "month",
        900,
    )
    assert monthly.field_sources["price_period"] == "stated:page"
    # "USD 14,400 / year": the original is kept, the monthly price derived.
    assert (yearly.price_amount, yearly.price_period, yearly.price_monthly) == (14400, "year", 1200)
    assert yearly.price_currency == "USD"
    assert yearly.field_sources["price_monthly"] == "derived:from year"
    # "USD 650" with no period: inferred, and marked as inferred.
    assert (no_period.price_period, no_period.price_monthly) == ("month", 650)
    assert no_period.field_sources["price_period"] == "inferred:default_month"
    assert no_period.field_sources["price_monthly"] == "inferred:default_month"
    assert no_period.field_sources["price_amount"] == "stated:page"


def test_listings_are_matched_to_places(catalogue):
    catalogue.crawl(SITE)

    with session_scope() as session:

        def place(item):
            row = session.get(m.Listing, document(item).id)
            found = session.get(m.Place, row.place_id) if row.place_id else None
            parent = session.get(m.Place, found.parent_id) if found and found.parent_id else None
            return (
                found.name_en if found else None,
                found.level if found else None,
                parent.name_en if parent else None,
                row.place_match_method,
            )

        # "Hadath, Baabda": Baabda is a seeded district; Hadath is learned.
        assert place(1) == ("Hadath", "locality", "Baabda", "learned_locality")
        assert place(2)[:3] == ("Jounieh", "locality", "Keserwan")
        # "Achrafieh, Beirut": Beirut is a governorate and a district of the
        # same name; the district is meant.
        assert place(3) == ("Achrafieh", "locality", "Beirut", "learned_locality")
        # "Zahle" alone is a seeded district.
        assert place(4) == ("Zahle", "district", "Beqaa", "exact_alias")

    # Matching can be repeated from the stored text, without crawling.
    before = len(requested(catalogue))
    counts = maintenance.rematch_places()
    assert counts["matched"] >= 4
    assert len(requested(catalogue)) == before


def test_a_recrawl_of_unchanged_pages_creates_no_version(catalogue):
    catalogue.crawl(SITE)
    second = catalogue.crawl(SITE)

    assert second["by_outcome"] == {"stored": 1, "unchanged": 4}
    for item in (1, 2, 3, 4):
        assert [version.version for version in versions(item)] == [1]
    with session_scope() as session:
        bodies = session.scalar(
            select(func.count(func.distinct(m.Fetch.body_hash))).where(
                m.Fetch.url.like("%/edit/item/%")
            )
        )
    assert bodies == 4  # each distinct body is stored once, however often it is fetched


def test_a_changed_listing_gets_a_new_version_and_the_old_one_is_kept(catalogue):
    catalogue.crawl(SITE)
    edit("edit", item=1, rent=950)
    catalogue.crawl(SITE)

    first, second = versions(1)
    assert (first.version, first.fields["price_amount"]) == (1, 900)
    assert (second.version, second.fields["price_amount"]) == (2, 950)
    assert first.content_hash != second.content_hash
    assert second.change_source == "content"
    assert document(1).current_version == 2
    assert listing(1).price_amount == 950
    # The others did not change.
    assert [version.version for version in versions(2)] == [1]


def test_an_incremental_crawl_fetches_only_what_changed(catalogue):
    catalogue.crawl(SITE)
    edit("edit", item=1, rent=950)
    before = len(requested(catalogue))

    summary = catalogue.crawl(SITE, mode="incremental")

    # The list page is always read; of the four listings only the changed one is fetched.
    assert requested(catalogue, since=before) == ["/edit/list", "/edit/item/1"]
    assert summary["by_outcome"] == {"stored": 2, "unchanged": 3}
    assert [version.version for version in versions(1)] == [1, 2]
    skipped = [task for task in catalogue.tasks(summary["id"]) if task.outcome == "unchanged"]
    assert len(skipped) == 3
    assert all("not fetched" in task.detail for task in skipped)


def test_an_incremental_crawl_with_no_change_fetches_only_the_list_page(catalogue):
    catalogue.crawl(SITE)
    before = len(requested(catalogue))

    catalogue.crawl(SITE, mode="incremental")

    assert requested(catalogue, since=before) == ["/edit/list"]


def test_a_conditional_request_gets_a_304_and_creates_no_version(catalogue):
    catalogue.crawl(SITE)
    # Forget what the card of listing 3 looked like, so that the
    # incremental crawl has to ask the site about it.
    with session_scope() as session:
        session.execute(update(m.Page).where(m.Page.id == page_of(3).id).values(card_hash=None))
    assert page_of(3).etag

    summary = catalogue.crawl(SITE, mode="incremental")

    task = catalogue.task_for(summary["id"], "/edit/item/3")
    [fetch] = catalogue.fetches(task.id)
    assert (task.state, task.outcome) == ("done", "not_modified")
    assert fetch.status_code == 304
    assert fetch.request_headers["If-None-Match"] == page_of(3).etag
    assert fetch.body_hash is None
    assert [version.version for version in versions(3)] == [1]


def test_a_listing_is_removed_only_after_several_complete_crawls_and_comes_back(catalogue):
    threshold = get_settings().removal_missing_crawls
    catalogue.crawl(SITE)
    edit("remove", item=4)

    for missing in range(1, threshold):
        catalogue.crawl(SITE)
        page = page_of(4)
        assert (page.state, page.missing_count) == ("active", missing)

    catalogue.crawl(SITE)
    page = page_of(4)
    assert (page.state, page.missing_count) == ("removed", threshold)
    assert page.removed_at is not None
    # Marked, not deleted: the document and its version are still there.
    assert [version.version for version in versions(4)] == [1]

    edit("restore", item=4)
    catalogue.crawl(SITE)
    page = page_of(4)
    assert (page.state, page.missing_count, page.removed_at) == ("active", 0, None)

    with session_scope() as session:
        events = list(
            session.scalars(
                select(m.PageEvent.event)
                .where(m.PageEvent.page_id == page.id)
                .order_by(m.PageEvent.id)
            )
        )
    assert events == ["missing"] * threshold + ["removed", "reappeared"]


def test_an_incremental_crawl_never_marks_a_listing_as_missing(catalogue):
    catalogue.crawl(SITE)
    edit("remove", item=4)

    catalogue.crawl(SITE, mode="incremental")

    assert page_of(4).missing_count == 0


def test_extraction_can_be_run_again_on_stored_pages_without_any_request(catalogue):
    catalogue.crawl(SITE)
    before = len(requested(catalogue))

    counts = maintenance.reextract(SITE)

    # The rules did not change, so the result is the same and no version is added.
    assert counts == {"pages": 4, "stored": 0, "unchanged": 4, "rejected": 0, "skipped": 0}
    assert len(requested(catalogue)) == before
    assert [version.version for version in versions(1)] == [1]


def test_the_price_report_groups_by_type_and_period(catalogue):
    catalogue.crawl(SITE)

    rows = maintenance.price_report(SITE)

    by_period = {(row["period"], row["period_source"]): row for row in rows}
    assert by_period[("year", "stated:page")]["listings"] == 1
    assert by_period[("month", "inferred:default_month")]["median"] == 650
    assert sum(row["listings"] for row in rows) == 4
