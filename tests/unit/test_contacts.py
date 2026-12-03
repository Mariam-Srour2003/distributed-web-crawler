"""Contact removal (decision D-015).

The examples are the forms found on the three real websites and on
Lebanese listings in general. Every number and address here is invented.
"""

import pytest

from crawler.core.contacts import (
    REMOVED,
    find_contacts,
    is_contact_link,
    mask_html,
    remove_contacts,
)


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


def test_raw_html_is_masked_in_text_attributes_and_scripts():
    raw = (
        '<a href="tel:+9611000000">Call</a> '
        "<a href='https://wa.me/9611000000?text=Hello'>WhatsApp</a> "
        '<a href="https://api.whatsapp.com/send?phone=9611000000">Chat</a> '
        '<a href="https://t.me/example_office">Telegram</a> '
        '<script>var mail = "mailto:office@example.com"; var phone = "70 000 000";</script> '
        '<script type="application/ld+json">{"telephone": "+961 1 000 000"}</script> '
        "<p>Call 81/000000 or write to office@example.com.</p> "
        '<a href="/item/2">Next listing</a> <a href="https://wa.merchant.example/x">A shop</a> '
        "<p>Rent: $1,700 / month, 345 m²</p>"
    )

    masked, count = mask_html(raw)

    assert count == 9
    assert find_contacts(masked) == []
    for gone in ("9611000000", "example_office", "office@example.com", "000 000", "wa.me/"):
        assert gone not in masked, gone
    # The page is still the page: structure, ordinary links and prices stay.
    assert '<a href="/item/2">Next listing</a>' in masked
    assert "https://wa.merchant.example/x" in masked
    assert "Rent: $1,700 / month, 345 m²" in masked
    assert masked.count("<a href=") == raw.count("<a href=")
    assert mask_html("<p>Nothing to hide</p>") == ("<p>Nothing to hide</p>", 0)


@pytest.mark.parametrize(
    "text",
    [
        # The sentence found in the export of 2026-12-03 (number invented).
        "For further information, do not hesitate to contact us at 71000000.",
        "For more info contact us at: 81000000.",
        "For more information or to schedule a visit, call 71000000.",
        "For mire info\n71000000.",
        "لا تترددوا في التواصل معنا.81000000",
        "لا تتردد في الاتصال بنا على: .81000000",
        "لا تترددوا في التواصل معنا على الرقم 81000000.",
        "يرجى الاتصال على: 71000000.",
        # a mobile number a digit short, with and without a contact word
        "DO NOT HESITATE TO CONTACT US AT: 8100000",
        "This apartment consists of: 8100000",
        # after a contact word, any shape on one line (found in stored
        # Confidence descriptions, 2026-12-03; numbers invented)
        "For more info contact us on71000000",
        "يرجى الاتصال بنا على الرقم: 961 71 00 000",
        "do not hesitate to contact us on: 961000000",
        "للاستفسار يرجى الاتصال بنا على\n81/00000",
        # with spaces around the slash (found in the export of 2026-12-03)
        "do not hesitate to contact us at: 81 / 000 000",
        # with the country code written as digits
        "call 96171000000 for a visit",
        # any 7 or 8 digits right after a contact word
        "contact us on 01000000.",
    ],
)
def test_a_number_written_as_one_run_of_digits_is_removed(text):
    cleaned, count = remove_contacts(text)

    assert count == 1, cleaned
    assert REMOVED in cleaned
    assert not any(character.isdigit() for character in cleaned), cleaned


@pytest.mark.parametrize(
    "text",
    [
        # PBM's property IDs, in English and in Arabic
        "Type: Office\nProperty ID: 11234567",
        "نوع الملكية: مكتب\nمعرف الخاصية: 11234567",
        # an amount in pounds, written without separators
        "Common Charges : 3000000 LL",
        # a hash or a code that holds a run of digits
        "content hash 3f70123456ab9c00e1",
        "REF#WS710000",
        # decimals and amounts that end a sentence
        "Area 71000000.5 m²",
        "Price: 2500. 3 bedrooms.",
        "Reference 1234567 for rent",
    ],
)
def test_ids_amounts_and_hashes_are_not_taken_for_phone_numbers(text):
    assert remove_contacts(text) == (text, 0)
