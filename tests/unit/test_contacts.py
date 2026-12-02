"""Contact removal (decision D-015).

The examples are the forms found on the three real websites and on
Lebanese listings in general. Every number and address here is invented.
"""

import pytest

from crawler.core.contacts import REMOVED, find_contacts, is_contact_link, remove_contacts


@pytest.mark.parametrize(
    "text",
    [
        "Call +961 1 000 000 for a visit",
        "Call +9611000000 for a visit",
        "Call 00961 70 000 000 for a visit",
        "Call +961-70-000-000 for a visit",
        "Call 01 000 000 for a visit",
        "Call 03 000 000 for a visit",
        "Call 03-000-000 for a visit",
        "Call 70 000 000 for a visit",
        "Call 70000000 for a visit",
        "Call 03000000 for a visit",
        # the form on an iSOLD listing: four pairs
        "kindly contact us on 71 00 00 00 or message us",
        "Call 76.000.000 for a visit",
        # the forms in Confidence descriptions: a slash after the prefix
        "contact us: 81/000000 for a visit",
        "contact us: 03/000000 for a visit",
        "contact us: 70/000 000 for a visit",
        "contact us: 03-000000 for a visit",
        # a digit too many, as typed on one listing
        "contact us: 81/0000000 for a visit",
        # the form on an iSOLD listing: two, four and two digits
        "kindly contact us on 70 0000 00 or message us",
        "Write to office@example.com for a visit",
        "Write to first.last+rent@agency.example.com.lb for a visit",
        # Arabic-Indic digits, as on Arabic pages
        "اتصل على ٧٠ ٠٠٠ ٠٠٠ للمعاينة",
        "اتصل على ٠٣٠٠٠٠٠٠ للمعاينة",
        # a foreign number
        "Call +33 1 00 00 00 00 for a visit",
    ],
)
def test_phone_numbers_and_emails_are_removed_from_text(text):
    cleaned, count = remove_contacts(text)

    assert count == 1
    assert REMOVED in cleaned
    assert not any(character.isdigit() for character in cleaned.translate(_WESTERN))
    assert "@" not in cleaned


_WESTERN = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def test_several_contacts_in_one_text():
    text = "For a visit call 70 000 000 or +961 1 000 000, or write to office@example.com."

    cleaned, count = remove_contacts(text)

    assert count == 3
    assert cleaned == f"For a visit call {REMOVED} or {REMOVED}, or write to {REMOVED}."


@pytest.mark.parametrize(
    "text",
    [
        "Rent: $1,700 / month",
        "US$12,000 / Yearly",
        "Size 345 m², 3 bedrooms, 4 bathrooms, 2 parking",
        "Price per m²: $2,000",
        "Built in 2019, renovated in 2024",
        "Floor: 1st, 3rd, 4th (Available)",
        "Selling Price: 502,000$ - Rental Price: 1700$",
        "Brokerage fees: 2.5 % in case of selling / 1 month rental value",
        "Ref TK59.A.415",
        "Zalka Highway, Zalka 690 Bld. 6th Floor",
        "updated 27 Nov 2026",
        "updated 03/12/2026, open 24/7",
        "3/4 of the floor, 1/2 share, plot 71/2045",
        "3 bedrooms, 250000 USD; 5 100000",
        "33.87266, 35.60462",
        "",
    ],
)
def test_prices_sizes_dates_and_references_are_left_alone(text):
    assert remove_contacts(text) == (text, 0)


def test_what_was_found_can_be_listed():
    text = "Call 70 000 000 or write to office@example.com"

    found = [(text[start:end], kind) for start, end, kind in find_contacts(text)]

    assert found == [("70 000 000", "phone"), ("office@example.com", "email")]


@pytest.mark.parametrize(
    "href",
    [
        "tel:+9611000000",
        "TEL:+961 1 000 000",
        "mailto:office@example.com",
        "mailto:office@example.com?Subject=&body=Hi",
        "sms:+9611000000",
        "whatsapp://send?phone=9611000000",
        "https://wa.me/9611000000",
        "https://wa.me/9611000000?text=Hello",
        "http://wa.me/9611000000",
        "https://api.whatsapp.com/send?phone=9611000000",
        "https://web.whatsapp.com/send?phone=9611000000",
        "https://t.me/example_office",
        "https://telegram.me/example_office",
        "tg://resolve?domain=example_office",
        "viber://chat?number=9611000000",
        "https://www.wa.me/9611000000",
    ],
)
def test_links_that_reach_a_person_are_recognised(href):
    assert is_contact_link(href)


@pytest.mark.parametrize(
    "href",
    [
        "/real-estate/property/53663-apartment-for-sale-hadath",
        "https://pbm-leb.com/en/property/87602739",
        "https://www.google.com/maps/search/?api=1&query=Hadath",
        "https://real.org.lb/",
        "/edit/floorplan/2",
        "https://example.com/telegram-building",
        "https://example.com/wa.me",
        "#contact",
    ],
)
def test_ordinary_links_are_not_taken_for_contact_links(href):
    assert not is_contact_link(href)
