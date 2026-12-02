"""Extraction, HTML cleaning and change detection, on saved pages.

The fixtures in tests/fixtures are trimmed copies of real pages of the
two static sites, with every contact detail replaced by an invented one
(scripts/make_fixture.py). No live site is used.
"""

import json
from pathlib import Path

import pytest

from crawler.core.contacts import REMOVED, find_contacts
from crawler.core.extract import (
    extract_listing,
    extractor_version,
    page_flags,
    parse,
    structured_fields,
)
from crawler.core.links import discover_links
from crawler.core.sites import load_sites

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures"
SITES = load_sites(ROOT / "config" / "sites.yaml").sites

ISOLD_URL = "https://www.isoldrealestate.com/real-estate/property/53663-apartment-for-sale-hadath"
PBM_URL = "https://pbm-leb.com/en/property/87602739"
PBM_AR_URL = "https://pbm-leb.com/ar/property/87602739"


def page(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def read(name: str, site: str, url: str, html: str | None = None):
    return extract_listing(
        html if html is not None else page(name),
        url=url,
        site=SITES[site],
        carried={"offer_type": "rent"},
    )


@pytest.fixture(scope="module")
def isold():
    return read("isold/listing_for_sale_also_for_rent.html", "isold", ISOLD_URL)


@pytest.fixture(scope="module")
def pbm():
    return read("pbm/listing_en.html", "pbm", PBM_URL)


@pytest.fixture(scope="module")
def pbm_arabic():
    return read("pbm/listing_ar.html", "pbm", PBM_AR_URL)


def everything(extracted) -> str:
    """All text that would be stored for a listing."""
    return json.dumps(
        {
            "title": extracted.title,
            "blocks": extracted.blocks,
            "text": extracted.text,
            "fields": extracted.fields,
            "links": extracted.links,
        },
        ensure_ascii=False,
    )


# --- fields -------------------------------------------------------------------


def test_isold_fields_are_read_from_the_page(isold):
    assert isold.title == "Apartment for sale in Hadath, Baabda"
    assert isold.fields["bedrooms"] == 3
    assert isold.fields["bathrooms"] == 4
    assert isold.fields["parking"] == 2
    assert isold.fields["area_m2"] == 345
    assert isold.fields["property_type"] == "apartment"
    assert isold.fields["reference"] == "TK59.A.415"
    assert isold.fields["location_text"] == "Hadath, Baabda"
    assert isold.fields["date_posted"] == "2026-11-27"
    assert isold.lang == "en"


def test_a_property_for_sale_that_is_also_for_rent_gets_its_rent_not_its_sale_price(isold):
    # The page shows "$690,000" and "also for rent: $1,700 / month".
    assert isold.fields["offer_type"] == "rent"
    assert isold.fields["also_for_sale"] is True
    assert isold.fields["price_amount"] == 1700
    assert isold.fields["price_currency"] == "USD"
    assert isold.fields["price_period"] == "month"
    assert isold.fields["price_monthly"] == 1700


def test_pbm_fields_come_from_structured_data_and_from_the_page(pbm):
    assert pbm.title == "Apartment for rent in Beit Mery"
    assert pbm.fields["bedrooms"] == 3
    assert pbm.fields["bathrooms"] == 2
    assert pbm.fields["area_m2"] == 180
    assert pbm.fields["reference"] == "11031564"
    assert pbm.fields["location_text"] == "Beit Mery"
    assert pbm.fields["latitude"] == pytest.approx(33.87266)
    assert pbm.fields["longitude"] == pytest.approx(35.60462)
    assert pbm.field_sources["bedrooms"] == "stated:json_ld"
    assert pbm.field_sources["bathrooms"] == "stated:page"


def test_a_yearly_price_is_kept_and_also_given_per_month(pbm):
    assert pbm.fields["price_amount"] == 12000
    assert pbm.fields["price_currency"] == "USD"
    assert pbm.fields["price_period"] == "year"
    assert pbm.fields["price_monthly"] == 1000
    assert pbm.field_sources["price_period"] == "stated:page"
    assert pbm.field_sources["price_monthly"] == "derived:from year"


def test_the_arabic_page_gives_the_same_numbers(pbm, pbm_arabic):
    assert pbm_arabic.lang == "ar"
    for name in ("bedrooms", "bathrooms", "area_m2", "reference", "price_amount", "price_period"):
        assert pbm_arabic.fields[name] == pbm.fields[name], name
    # "١٢٬٠٠٠ US$ / سنوي": Arabic digits, Arabic thousands separator
    assert pbm_arabic.fields["price_monthly"] == 1000
    assert pbm_arabic.fields["property_type"] == "apartment"
    assert pbm_arabic.fields["location_text"] == "بيت مري"


def test_every_field_says_where_its_value_came_from(isold, pbm, pbm_arabic):
    for extracted in (isold, pbm, pbm_arabic):
        assert set(extracted.fields) == set(extracted.field_sources)
        assert extracted.field_sources["offer_type"] == "stated:list"
        assert all(
            source.startswith(("stated:", "derived:", "inferred:", "none:"))
            for source in extracted.field_sources.values()
        )


def test_structured_data_of_a_page_is_read():
    fields = structured_fields(parse(page("pbm/listing_en.html")))

    assert fields["price_amount"] == 12000
    assert fields["price_currency"] == "USD"
    assert fields["bedrooms"] == 3
    assert fields["locality"] == "Beit Mery"


# --- HTML cleaning --------------------------------------------------------------


def test_the_structure_is_kept_as_blocks(isold):
    kinds = [block["type"] for block in isold.blocks]

    assert kinds[0] == "heading"
    assert isold.blocks[0] == {
        "type": "heading",
        "level": 1,
        "text": "Apartment for sale in Hadath, Baabda",
    }
    assert {"heading", "paragraph", "list", "table"} <= set(kinds)
    assert {"type": "heading", "level": 2, "text": "Features"} in isold.blocks
    assert {
        "type": "list",
        "ordered": False,
        "items": ["Parking", "Heating", "Solar water heating"],
    } in isold.blocks


def test_paragraph_breaks_inside_a_description_are_kept(isold):
    description = next(block["text"] for block in isold.blocks if block["type"] == "paragraph")

    assert description.split("\n")[:2] == ["Apartments for Rent/Sale in Hadath", "City: Hadath"]


def test_details_become_a_table_with_rows_and_columns(isold, pbm):
    isold_table = next(block for block in isold.blocks if block["type"] == "table")
    pbm_table = next(block for block in pbm.blocks if block["type"] == "table")

    assert isold_table["source"] == "detail_list"
    assert isold_table["rows"] == [
        ["Size", "345 m²"],
        ["Bedrooms", "3"],
        ["Bathrooms", "4"],
        ["Parking", "2"],
        ["Type", "Apartment"],
    ]
    assert ["Property ID", "11031564"] in pbm_table["rows"]
    assert all(len(row) == 2 for row in pbm_table["rows"])


def test_a_details_list_is_not_repeated_as_a_plain_list(pbm):
    lists = [block["items"] for block in pbm.blocks if block["type"] == "list"]

    assert not any("Property Type: Apartment" in items for items in lists)


def test_navigation_footers_forms_and_scripts_are_removed(isold, pbm):
    isold_text = everything(isold)
    pbm_text = everything(pbm)

    # iSOLD: top bar, main menu, contact box, similar listings, footer
    for unwanted in ("Follow us", "Sell your property", "Join our team", "Or send us a message"):
        assert unwanted not in isold_text, unwanted
    assert "Similar apartments nearby" not in isold_text
    # PBM: search form, contact form, agency text, similar properties
    for unwanted in ("Similar properties", "I have read and accept", "Fill the details below"):
        assert unwanted not in pbm_text, unwanted
    for text in (isold_text, pbm_text):
        assert "<script" not in text
        assert "function(" not in text
        assert "{" not in isold.text


def test_list_items_are_clean(pbm):
    lists = [block["items"] for block in pbm.blocks if block["type"] == "list"]

    assert [
        "1 Reception room",
        "1 Living-room",
        "2 Bathrooms",
        "3 Bedrooms",
        "5 Balconies",
        "6 Parkings",
    ] in lists
    assert ["Air-conditioning", "Connected thermostat", "Furnished"] in lists


# --- contact details ------------------------------------------------------------


def test_the_fixtures_do_contain_contact_details_in_text_and_links():
    # Otherwise the tests below would prove nothing.
    isold_page = page("isold/listing_for_sale_also_for_rent.html")
    pbm_list = page("pbm/list_rent.html")

    assert "tel:" in isold_page
    assert "wa.me/" in isold_page
    assert find_contacts(parse(isold_page).select_one(".pmain").get_text(" "))
    assert "mailto:" in pbm_list
    assert "tel:" in pbm_list


def test_a_phone_number_in_a_description_is_removed(isold):
    paragraph = next(
        block["text"] for block in isold.blocks if "kindly contact us" in block.get("text", "")
    )

    assert REMOVED in paragraph
    assert isold.contacts_removed == 1
    assert find_contacts(paragraph) == []


@pytest.mark.parametrize("name", ["isold", "pbm", "pbm_arabic"])
def test_nothing_that_is_stored_contains_a_contact_detail(name, request):
    extracted = request.getfixturevalue(name)

    # No phone number and no e-mail address anywhere in what is stored.
    assert find_contacts(everything(extracted)) == []
    # No link that reaches a person. (The word "WhatsApp" in a sentence
    # is not a contact detail; a link to WhatsApp is.)
    targets = " ".join(link["url"].lower() for link in extracted.links)
    for marker in ("tel:", "mailto:", "wa.me", "whatsapp", "t.me/", "telegram"):
        assert marker not in targets, marker


def test_contact_links_are_not_among_the_stored_links(isold):
    targets = [link["url"] for link in isold.links]

    assert targets  # the page does have an ordinary link
    assert not any(
        target.startswith(("tel:", "mailto:")) or "wa.me" in target for target in targets
    )


def test_contact_buttons_on_list_cards_never_become_tasks():
    site = SITES["pbm"]
    found = discover_links(
        page("pbm/list_rent.html"),
        page_url="https://pbm-leb.com/en/rent",
        rules=site.follow,
        allowed_hosts=site.allowed_hosts,
        keep_params=site.keep_query_params,
        card_selector=site.card_selector,
    )

    assert len(found.listings) == 3
    assert all("/en/property/" in url for url in found.listings)
    assert all(url.startswith("https://pbm-leb.com/") for url in found.listings + found.lists)
    assert set(found.cards) == set(found.listings)


def test_list_pages_give_listings_and_next_pages():
    site = SITES["isold"]
    found = discover_links(
        page("isold/list_for_rent.html"),
        page_url="https://www.isoldrealestate.com/real-estate/lebanon/for-rent",
        rules=site.follow,
        allowed_hosts=site.allowed_hosts,
        keep_params=site.keep_query_params,
        card_selector=site.card_selector,
    )

    assert len(found.listings) == 4
    assert "https://www.isoldrealestate.com/real-estate/lebanon/for-rent?page=2" in found.lists
    assert "https://www.isoldrealestate.com/real-estate/lebanon/for-rent?page=33" in found.lists
    # "nearby searches" and the main menu are not followed
    assert not any("for-sale" in url and "property" not in url for url in found.lists)


# --- change detection -----------------------------------------------------------


def content_hash(extracted, site="isold"):
    return extracted.content_hash(SITES[site].extract.volatile_fields)


def test_the_same_page_gives_the_same_hash(isold):
    again = read("isold/listing_for_sale_also_for_rent.html", "isold", ISOLD_URL)

    assert content_hash(again) == content_hash(isold)


def test_a_changed_price_changes_the_hash(isold):
    html = page("isold/listing_for_sale_also_for_rent.html")
    changed = read("", "isold", ISOLD_URL, html.replace("$1,700 / month", "$1,800 / month"))

    assert changed.fields["price_amount"] == 1800
    assert content_hash(changed) != content_hash(isold)


def test_a_changed_description_changes_the_hash(isold):
    html = page("isold/listing_for_sale_also_for_rent.html")
    changed = read("", "isold", ISOLD_URL, html.replace("City: Hadath", "City: Hadath (new)"))

    assert content_hash(changed) != content_hash(isold)


def test_changes_outside_the_listing_do_not_change_the_hash(isold):
    html = page("isold/listing_for_sale_also_for_rent.html")
    changed = html.replace("Similar apartments nearby", "You may also like")
    changed = changed.replace("</body>", '<div class="ad">Buy furniture today!</div></body>')
    changed = changed.replace("<head>", "<head><script>var visit = 42;</script>")
    assert changed != html

    assert content_hash(read("", "isold", ISOLD_URL, changed)) == content_hash(isold)


def test_a_date_that_changes_by_itself_does_not_change_the_hash(pbm):
    html = page("pbm/listing_en.html")
    changed = read(
        "",
        "pbm",
        PBM_URL,
        html.replace('"dateModified": "2026-11-17"', '"dateModified": "2026-12-01"'),
    )

    assert changed.fields["date_modified"] == "2026-12-01"
    assert content_hash(changed, "pbm") == content_hash(pbm, "pbm")


def test_the_extractor_version_changes_with_the_rules():
    site = SITES["isold"]
    other = site.model_copy(update={"extract": site.extract.model_copy(update={"title": ["h2"]})})

    assert extractor_version(site) == extractor_version(site)
    assert extractor_version(other) != extractor_version(site)


# --- pages that are not listings --------------------------------------------------


def test_a_not_found_message_is_recognised_whatever_the_status():
    config = SITES["testsite_edit"].extract
    gone = '<html><body><p class="not-found">This listing is no longer available.</p></body></html>'

    assert page_flags(parse(gone), {}, config).not_found is True
    assert (
        page_flags(parse("<html><body><h1>Apartment</h1></body></html>"), {}, config).not_found
        is False
    )


def test_noindex_is_read_from_the_page_and_from_the_headers():
    config = SITES["isold"].extract
    meta = '<html><head><meta name="robots" content="noindex, follow"></head><body></body></html>'

    assert page_flags(parse(meta), {}, config).noindex is True
    assert page_flags(parse(meta), {}, config).nofollow is False
    assert page_flags(
        parse("<html></html>"), {"x-robots-tag": "noindex, nofollow"}, config
    ).nofollow
    assert (
        page_flags(parse(page("isold/listing_for_sale_also_for_rent.html")), {}, config).noindex
        is False
    )


def test_a_real_html_table_is_stored_as_rows_and_columns():
    html = """
    <html lang="en"><body><main class="listing">
      <h1>Apartment 2 for rent in Jounieh, Keserwan</h1>
      <p class="price">USD 14,400 / year</p>
      <table class="costs"><caption>Costs in USD</caption>
        <thead><tr><th>Item</th><th>Amount</th><th>Paid</th></tr></thead>
        <tbody>
          <tr><td>Rent</td><td>14,400</td><td>Yearly</td></tr>
          <tr><td>Generator subscription</td><td>90</td><td>Monthly</td></tr>
        </tbody>
      </table>
    </main></body></html>
    """
    extracted = extract_listing(
        html,
        url="http://edit.testsite:8000/edit/item/2",
        site=SITES["testsite_edit"],
        carried={"offer_type": "rent"},
    )
    table = next(block for block in extracted.blocks if block["type"] == "table")

    assert table == {
        "type": "table",
        "source": "table_markup",
        "caption": "Costs in USD",
        "header_rows": 1,
        "rows": [
            ["Item", "Amount", "Paid"],
            ["Rent", "14,400", "Yearly"],
            ["Generator subscription", "90", "Monthly"],
        ],
    }
    assert "Generator subscription | 90 | Monthly" in extracted.text


# --- the location, when only the title states it --------------------------------------


@pytest.mark.parametrize(
    ("title", "location"),
    [
        ("Office for rent in Beirut , Down Town", "Down Town, Beirut"),
        ("Warehouse for rent in Halate", "Halate"),
        ("Apartment in a quiet street", None),
    ],
)
def test_the_location_is_read_from_the_title_narrow_place_first(title, location):
    from crawler.core.extract import _title_location

    assert _title_location(title, SITES["pbm"].extract.location_from_title) == location


def test_a_business_is_a_commercial_property():
    from crawler.core.extract import _property_type

    assert _property_type("Business") == "commercial"
    assert _property_type("Factory for rent in Zouk Mosbeh, Keserwan") == "factory"


# --- a price stated as monthly that cannot be monthly ---------------------------------


def pbm_with_price(label: str):
    html = (FIXTURES / "pbm" / "listing_en.html").read_text(encoding="utf-8")
    assert html.count("US$12,000 / Yearly") >= 1
    return extract_listing(
        html.replace("US$12,000 / Yearly", label),
        url="https://pbm-leb.com/en/property/87602739",
        site=SITES["pbm"],
        carried={"offer_type": "rent"},
    )


def test_a_stated_monthly_price_that_is_too_high_stays_out_of_the_monthly_prices():
    listing = pbm_with_price("US$60,000 / Month")

    # Kept as the site states it ...
    assert listing.fields["price_amount"] == 60000
    assert listing.fields["price_period"] == "month"
    assert listing.field_sources["price_period"] == "stated:page"
    # ... and not comparable, with the reason.
    assert "price_monthly" not in listing.fields
    assert listing.field_sources["price_monthly"] == "none:stated, not plausible"


def test_a_plausible_stated_monthly_price_is_a_monthly_price():
    listing = pbm_with_price("US$1,500 / Month")

    assert listing.fields["price_monthly"] == 1500
    assert listing.field_sources["price_monthly"] == "derived:from month"
