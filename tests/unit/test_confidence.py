"""The rules of the JavaScript site, on saved rendered pages.

The fixtures are trimmed copies of pages of Confidence Real Estate as a
browser rendered them on 2026-12-02, with invented contact details.
Two of them are pages caught before their data arrived: the frame that
must never be taken for content.
"""

import json
from pathlib import Path

import pytest
from bs4 import BeautifulSoup

from crawler.core.contacts import find_contacts
from crawler.core.extract import extract_listing
from crawler.core.links import discover_links, next_page_url, pagination_has_ended
from crawler.core.sites import load_sites

ROOT = Path(__file__).resolve().parents[2]
SITE = load_sites(ROOT / "config" / "sites.yaml").sites["confidence"]
LIST_URL = SITE.start_urls[0]


def page(name: str) -> str:
    return (ROOT / "tests" / "fixtures" / "confidence" / f"{name}.html").read_text(encoding="utf-8")


def listing(name: str):
    return extract_listing(
        page(name),
        url="https://confidencerealestate.com/property/52071",
        site=SITE,
        carried=dict(SITE.carry),
    )


def links_of(name: str):
    return discover_links(
        page(name),
        page_url=LIST_URL,
        rules=SITE.follow,
        allowed_hosts=SITE.allowed_hosts,
        keep_params=SITE.keep_query_params,
        card_selector=SITE.card_selector,
    )


def rendered(html: str, kind: str) -> bool:
    """The render proof of the site's rule, applied to saved HTML."""
    rule = SITE.render[kind]
    soup = BeautifulSoup(html, "lxml")
    if soup.select_one(rule.wait_for) is None:
        return False
    return all(
        (found := soup.select_one(selector)) is not None and found.get_text(strip=True)
        for selector in rule.filled
    )


# --- proof of rendering ---------------------------------------------------------------


def test_pages_with_their_data_pass_the_render_proof():
    assert rendered(page("list_rentals"), "list")
    assert rendered(page("listing_apartment"), "listing")
    assert rendered(page("listing_commercial"), "listing")  # no rooms: area is enough


def test_a_list_page_caught_before_its_data_fails_the_render_proof():
    html = page("list_frame_before_data")

    # The frame is there: menu, filters' title, pagination buttons.
    assert "All Properties" in html and "Next" in html
    assert not rendered(html, "list")


def test_a_listing_frame_with_an_empty_price_fails_the_render_proof():
    html = page("listing_empty_frame")
    soup = BeautifulSoup(html, "lxml")

    # The price element exists, and is empty.
    assert soup.select_one(".basic-info span.price") is not None
    assert soup.select_one(".basic-info span.price").get_text(strip=True) == ""
    assert not rendered(html, "listing")


def test_the_site_is_loaded_slower_than_the_static_sites():
    assert SITE.rate.pages_per_second <= 0.25  # one page load every 4 seconds
    assert SITE.page_request_hosts == ["api.mearealestate.com"]


# --- following ------------------------------------------------------------------------


def test_listing_links_are_taken_from_the_cards_of_the_rental_list():
    found = links_of("list_rentals")

    assert len(found.listings) == 3
    assert all("/property/" in url for url in found.listings)
    assert found.lists == []  # the pagination has no links
    assert set(found.cards) == set(found.listings)


def test_a_card_that_does_not_say_rental_is_not_followed():
    # The same page with the first card marked "Sale".
    html = page("list_rentals").replace(
        '<span class="type">Rental</span>', '<span class="type">Sale</span>', 1
    )
    found = discover_links(
        html,
        page_url=LIST_URL,
        rules=SITE.follow,
        allowed_hosts=SITE.allowed_hosts,
        keep_params=SITE.keep_query_params,
    )

    assert len(found.listings) == 2


def test_no_rule_follows_a_link_of_a_listing_page():
    # A listing page has "Similar Properties", sales among them.
    html = page("listing_apartment")
    assert "Similar Properties" in html and "/property/" in html

    # The follow rules match nothing outside the list section ...
    assert links_of("listing_apartment").listings == []
    # ... and the stored document does not contain them either.
    document = listing("listing_apartment")
    assert "Similar Properties" not in document.text
    assert not [link for link in document.links if "/property/" in link["url"]]


def test_the_next_list_page_is_the_next_page_number():
    second = next_page_url(LIST_URL, SITE.next_page)

    assert second == LIST_URL.replace("page=1", "page=2")
    assert next_page_url(LIST_URL.replace("page=1", "page=166"), SITE.next_page).count("167") == 1
    assert next_page_url(LIST_URL.replace("page=1", "page=167"), SITE.next_page) is None
    assert next_page_url(LIST_URL.replace("page=1", "page=x"), SITE.next_page) is None


def test_a_page_number_past_the_end_shows_page_one_and_ends_the_pagination():
    # Checked on the site: page=999 shows the listings of page 1 again.
    found = links_of("list_rentals")

    reason = pagination_has_ended(
        listings_on_page=len(found.listings),
        new_listings=0,
        fingerprint=found.listings_fingerprint,
        parent_fingerprint="another-page",
    )
    assert reason == "every listing on the page was already known"


# --- extraction -----------------------------------------------------------------------


def test_the_fields_of_an_apartment():
    fields = listing("listing_apartment").fields

    assert fields["price_amount"] == 2500
    assert fields["price_currency"] == "USD"
    assert (fields["bedrooms"], fields["bathrooms"], fields["area_m2"]) == (4, 5, 355)
    assert fields["property_type"] == "apartment"
    assert fields["parking"] == 2
    assert fields["reference"] == "IH143115"
    assert fields["location_text"] == "Koraytem, Beirut"
    assert fields["offer_type"] == "rent"


def test_the_price_period_is_inferred_and_says_so():
    # The label states "USD 600" and no period, and nothing else does.
    document = listing("listing_commercial")
    assert document.fields["price_period"] == "month"
    assert document.field_sources["price_period"] == "inferred:default_month"
    assert document.field_sources["price_monthly"] == "inferred:default_month"
    assert document.field_sources["price_amount"] == "stated:page"


def test_a_yearly_amount_in_the_description_confirms_a_monthly_label():
    # The label states "USD 2,500"; the Arabic description states the
    # yearly rent, 30,000 $: twelve times the label.
    document = listing("listing_apartment")

    assert document.fields["price_amount"] == 2500
    assert document.fields["price_period"] == "month"
    assert document.field_sources["price_period"] == "stated:description"
    assert document.fields["price_monthly"] == 2500


def test_a_commercial_property_has_an_area_and_no_rooms():
    fields = listing("listing_commercial").fields

    assert fields["property_type"] == "commercial"
    assert fields["area_m2"] == 160
    assert "bedrooms" not in fields
    assert fields["location_text"] == "Mtayleb, Metn"


def test_the_document_keeps_headings_tables_and_the_description():
    document = listing("listing_apartment")
    kinds = [block["type"] for block in document.blocks]
    headings = [block["text"] for block in document.blocks if block["type"] == "heading"]
    tables = [block for block in document.blocks if block["type"] == "table"]

    assert {"heading", "paragraph", "table"} <= set(kinds)
    assert headings[-2:] == ["Amenities", "Description"]
    assert ["Reference", "IH143115"] in tables[1]["rows"]
    assert "Spacious 355 SQM apartment" in document.text
    # Menus, filters and the footer are not part of it.
    for unwanted in ("Sign In", "Add a Property", "Privacy Policy", "Sale or Rental"):
        assert unwanted not in document.text, unwanted


@pytest.mark.parametrize("name", ["listing_apartment", "listing_commercial"])
def test_no_contact_detail_is_kept(name):
    document = listing(name)
    stored = json.dumps({"t": document.title, "b": document.blocks, "x": document.text})

    # The descriptions end with the agent's number; the page has "Call"
    # and "Whatsapp" buttons.
    assert document.contacts_removed >= 1
    assert find_contacts(stored) == []
    targets = " ".join(link["url"] for link in document.links)
    assert "tel:" not in targets and "wa.me" not in targets
