"""The contact check of the sample export, without a database."""

from crawler.core.export import contacts_in


def record(**changes):
    base = {
        "id": 7,
        "url": "https://example.test/property/7",
        "site": "isold",
        "title": "Apartment for rent in Hadath",
        "blocks": [
            {"type": "paragraph", "text": "Bright apartment. Call [removed] for a visit."},
            {"type": "table", "rows": [["Bedrooms", "2"], ["Size", "120 m²"]]},
        ],
        # A hash and a time can look like numbers; they are not website text.
        "content_hash": "70000000" + "a" * 56,
        "crawl_time": "2026-12-02T05:34:56.400809+00:00",
        "fields": {"price_amount": 900.0, "location_text": "Hadath, Baabda"},
        "field_sources": {"price_amount": "stated:page"},
        "place": {"name_en": "Hadath", "path": "Mount Lebanon > Baabda > Hadath"},
    }
    base.update(changes)
    return base


def test_a_clean_record_passes():
    assert contacts_in(record()) == []


def test_a_contact_detail_anywhere_in_the_website_text_is_found():
    in_block = record(blocks=[{"type": "paragraph", "text": "Call 70 000 000"}])
    in_table = record(blocks=[{"type": "table", "rows": [["Phone", "03/000000"]]}])
    in_field = record(fields={"location_text": "Hadath, write to office@example.com"})
    in_title = record(title="Office for rent, 81 000000")

    assert contacts_in(in_block) == ["70 000 000"]
    assert contacts_in(in_table) == ["03/000000"]
    assert contacts_in(in_field) == ["office@example.com"]
    assert contacts_in(in_title) == ["81 000000"]
