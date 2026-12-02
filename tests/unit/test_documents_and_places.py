"""The document schema, and the text rules of place matching.

Storing versions and matching against the places table need a database;
they are covered by tests/scenarios.
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml

from crawler.core.documents import validate
from crawler.core.extract import extract_listing
from crawler.core.places import location_parts, normalize_alias
from crawler.core.sites import load_sites

ROOT = Path(__file__).resolve().parents[2]
SITES = load_sites(ROOT / "config" / "sites.yaml").sites
NOW = datetime(2026, 12, 1, 20, 0, tzinfo=UTC)
URL = "https://pbm-leb.com/en/property/87602739"


def extracted():
    html = (ROOT / "tests" / "fixtures" / "pbm" / "listing_en.html").read_text(encoding="utf-8")
    return extract_listing(html, url=URL, site=SITES["pbm"], carried={"offer_type": "rent"})


def check(document):
    return validate(document, url=URL, site_key="pbm", site=SITES["pbm"], crawl_time=NOW)


def test_a_real_listing_passes_the_schema():
    document, reasons = check(extracted())

    assert reasons is None
    assert document.site == "pbm"
    assert document.url == URL
    assert document.title
    assert len(document.blocks) >= 5
    assert len(document.content_hash) == 64
    assert document.crawl_time == NOW
    assert document.fields.price_monthly == 1000


def reasons_for(change) -> str:
    document = extracted()
    change(document)
    result, reasons = check(document)
    assert result is None
    return "; ".join(f"{item['field']}: {item['problem']}" for item in reasons)


def test_a_document_without_a_title_is_rejected_with_the_reason():
    def no_title(document):
        document.title = ""

    assert "title" in reasons_for(no_title)


def test_a_document_without_content_is_rejected():
    def no_blocks(document):
        document.blocks = []

    assert "blocks" in reasons_for(no_blocks)


def test_a_price_out_of_bounds_is_rejected():
    def negative(document):
        document.fields["price_amount"] = -5

    assert "price_amount" in reasons_for(negative)


def test_a_price_without_a_currency_is_rejected():
    def no_currency(document):
        del document.fields["price_currency"]

    assert "a price needs a currency" in reasons_for(no_currency)


def test_a_price_in_another_currency_is_rejected_with_a_reason_that_names_it():
    # Confidence lists some properties in Dubai among its rentals, in dirhams.
    def dirhams(document):
        document.fields["price_currency"] = "AED"

    def euros(document):
        document.fields["price_currency"] = "EUR"

    assert "price in a currency other than USD or LBP (AED)" in reasons_for(dirhams)
    assert "price in a currency other than USD or LBP (EUR)" in reasons_for(euros)


def test_an_unknown_currency_is_rejected():
    def odd_currency(document):
        document.fields["price_currency"] = "XYZ"

    assert "other than USD or LBP (XYZ)" in reasons_for(odd_currency)


def test_impossible_numbers_are_rejected():
    def too_many_rooms(document):
        document.fields["bedrooms"] = 400

    def too_small(document):
        document.fields["area_m2"] = 1

    assert "bedrooms" in reasons_for(too_many_rooms)
    assert "area_m2" in reasons_for(too_small)


def test_a_field_nobody_declared_is_rejected():
    def extra(document):
        document.fields["owner_phone"] = "something"
        document.field_sources["owner_phone"] = "stated:page"

    assert "owner_phone" in reasons_for(extra)


def test_a_value_without_a_recorded_source_is_rejected():
    def no_source(document):
        del document.field_sources["bedrooms"]

    assert "no source recorded for: bedrooms" in reasons_for(no_source)


def test_a_listing_that_is_not_a_rental_is_rejected():
    def for_sale(document):
        document.fields["offer_type"] = "sale"

    assert "offer_type" in reasons_for(for_sale)


def test_a_monthly_price_needs_a_known_period():
    def unknown_period(document):
        document.fields["price_period"] = "unknown"

    assert "a monthly price needs a period" in reasons_for(unknown_period)


# --- places: the text rules ---------------------------------------------------------


@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("Achrafieh", "achrafieh"),
        ("El Metn", "Metn"),
        ("Al-Hadath", "Hadath"),
        ("Beit-Mery", "Beit Mery"),
        ("  Zouk   Mikael ", "zouk mikael"),
        ("الأشرفية", "الاشرفيه"),
        ("بَيْروت", "بيروت"),
        ("المتن", "متن"),
    ],
)
def test_two_spellings_of_one_name_are_equal(first, second):
    assert normalize_alias(first) == normalize_alias(second)


def test_different_names_stay_different():
    assert normalize_alias("Jbeil") != normalize_alias("Bint Jbeil")
    assert normalize_alias("Baabda") != normalize_alias("Baalbek")


@pytest.mark.parametrize(
    ("text", "parts"),
    [
        ("Hadath, Baabda", ["Hadath", "Baabda"]),
        ("Hadath, Baabda, Lebanon", ["Hadath", "Baabda"]),
        ("Koraytem, Beirut", ["Koraytem", "Beirut"]),
        ("Beit Mery", ["Beit Mery"]),
        ("Jounieh - Keserwan", ["Jounieh", "Keserwan"]),
        ("Beirut > Achrafieh", ["Beirut", "Achrafieh"]),
        ("بيت مري، المتن", ["بيت مري", "المتن"]),
        ("Lebanon", []),
    ],
)
def test_a_location_text_is_split_into_its_places(text, parts):
    assert location_parts(text) == parts


def test_the_seed_file_lists_the_governorates_and_their_districts():
    seed = yaml.safe_load((ROOT / "config" / "places.yaml").read_text(encoding="utf-8"))
    governorates = seed["governorates"]
    districts = [district for governorate in governorates for district in governorate["districts"]]

    assert len(governorates) == 8
    assert len(districts) == 26
    assert all(place["en"] and place["ar"] for place in governorates + districts)
    names = {district["en"] for district in districts}
    assert {"Beirut", "Baabda", "Metn", "Keserwan", "Jbeil", "Tripoli", "Zahle", "Sidon"} <= names


def test_the_seed_file_lists_localities_with_their_district_and_both_names():
    seed = yaml.safe_load((ROOT / "config" / "places.yaml").read_text(encoding="utf-8"))
    districts = {
        district["en"]
        for governorate in seed["governorates"]
        for district in governorate["districts"]
    }
    localities = seed["localities"]

    assert len(localities) >= 25
    for locality in localities:
        assert locality["district"] in districts, locality
        assert locality["en"] and locality["ar"], locality
    # No spelling belongs to two localities of the same district.
    seen = {}
    for locality in localities:
        for spelling in [locality["en"], locality["ar"], *locality.get("aliases", [])]:
            key = (locality["district"], normalize_alias(spelling))
            assert seen.setdefault(key, locality["en"]) == locality["en"], spelling
