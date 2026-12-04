"""Removing personal contact details (decision D-015).

Phone numbers and e-mail addresses must never reach a cleaned document
or an export. They hide in two places: in visible text ("call 71 66 55
71"), and in the targets of links (`tel:`, `mailto:`, WhatsApp,
Telegram). Both are handled here, with rules only.

The rules prefer to remove too much. A long reference number written in
the middle of a sentence may be taken for a phone number and removed;
that is the accepted price. Labelled values such as "Property ID" are
read from their own field and are not passed through these rules.
"""

import re

REMOVED = "[removed]"

# Arabic-Indic and Eastern Arabic-Indic digits, as written on Arabic pages.
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

# Area codes and mobile prefixes of Lebanese numbers, without the leading 0.
_PREFIX = r"(?:1|3|4|5|6|7|8|9|70|71|76|78|79|81)"
_MOBILE = r"(?:70|71|76|78|79|81)"
_SEP = r"[\s.\-]"

# Where a number may start and end. Not inside a longer number, a
# decimal ("71000000.5") or a word, hash or code ("a3f70123456b"); but a
# full stop, comma or colon right before or after it is ordinary
# punctuation: "contact us at 71000000." and "معنا.81000000" (found in
# stored Confidence descriptions on 2026-12-03).
_START = r"(?<![0-9A-Za-z])(?<![0-9][.,])"
_END = r"(?![0-9A-Za-z])(?![.,][0-9])"

# Words that announce a contact detail, in English and Arabic.
_CONTACT_WORD = (
    r"(?:call|contact|whats\s?app|phone|mobile|tel\b|text\s+us|reach|info\b|inquir\w*"
    r"|اتصل|الاتصال|اتصال|التواصل|تواصل|هاتف|الهاتف|واتس\w*|الرقم|رقم|للاستفسار)"
)

_PHONES = [
    # international: +961 ..., 00961 ..., and any other +country number
    re.compile(rf"(?:\+|00)\s?\d{{1,3}}(?:{_SEP}?\(?\d\)?){{6,12}}"),
    # national with separators: 03 000 000, 70-000-000, 71 00 00 00, 01 000 000
    # (every example number in this file is invented)
    re.compile(rf"{_START}0?{_PREFIX}{_SEP}\d{{2,3}}(?:{_SEP}\d{{2,3}}){{1,2}}{_END}"),
    # prefix, one separator, six digits: 81/000000, 03-000000 (found in
    # stored Confidence descriptions on 2026-12-02). Without a slash, the
    # prefix must be a full one, so that "3 250000" stays a price.
    re.compile(rf"{_START}(?:(?:0{_PREFIX}|{_MOBILE})[\s.\-/]|{_PREFIX}/)\d{{6,7}}{_END}"),
    # a full prefix, then four and two digits or two and four: 70 0000 00
    re.compile(
        rf"{_START}(?:0{_PREFIX}|{_MOBILE}){_SEP}"
        rf"(?:\d{{4}}{_SEP}\d{{2}}|\d{{2}}{_SEP}\d{{4}}){_END}"
    ),
    # prefix, a slash, then groups: 03/000 000, 70/000-000, and with
    # spaces around the slash, 81 / 000 000 (found in the export of
    # 2026-12-03)
    re.compile(rf"{_START}0?{_PREFIX}\s*/\s*\d{{2,3}}(?:{_SEP}\d{{2,3}}){{1,2}}{_END}"),
    # written together, with or without 961 in front: 03000000, 70000000,
    # 96171000000, and a mobile number a digit short, 8100000 (a form seen
    # in a stored Confidence description, 2026-12-03)
    re.compile(rf"{_START}(?:961)?(?:0[13-9]\d{{6}}|{_MOBILE}\d{{5,6}}){_END}"),
]

# A run of 7 or 8 digits (with 961 or a leading 0 in front, or not) right
# after a contact word, whatever its first digits: "contact us at:
# 71000000", "التواصل معنا على الرقم 81000000".
#
# Right after a contact word any shape counts, as long as it holds 7 to
# 12 digits on one line: glued to the word ("contact us on71000000"),
# the country code without "+" in groups ("961 71 00 000"), a slash and
# a short group ("81/00000"), 9 digits (all found in stored Confidence
# descriptions, 2026-12-03). Only a digit or a decimal before it, or a
# letter or digit after it, stops it.
_AFTER_CONTACT_WORD = re.compile(
    rf"{_CONTACT_WORD}[^0-9\n]{{0,40}}\n?[^0-9\n]{{0,10}}?"
    rf"(?<![0-9])(?<![0-9][.,])((?:\+|00)?[0-9](?:[ \t./\-]?[0-9]){{6,11}}){_END}",
    re.IGNORECASE,
)

_CONTACT_SCHEMES = ("tel:", "mailto:", "sms:", "callto:", "whatsapp:", "viber:", "tg:", "skype:")
_CONTACT_HOSTS = (
    "wa.me",
    "api.whatsapp.com",
    "web.whatsapp.com",
    "chat.whatsapp.com",
    "t.me",
    "telegram.me",
    "telegram.org",
    "m.me",
)


def find_contacts(text: str) -> list[tuple[int, int, str]]:
    """Where the phone numbers and e-mail addresses of a text are.

    Returns (start, end, kind) with kind "email" or "phone", in order,
    without overlaps.
    """
    if not text:
        return []
    # Match on a copy with Western digits; both strings have the same
    # length, so positions found in one are valid in the other.
    western = text.translate(_DIGITS)
    spans = [(*match.span(), "email") for match in _EMAIL.finditer(western)]
    for pattern in _PHONES:
        for match in pattern.finditer(western):
            if sum(character.isdigit() for character in match.group()) >= 7:
                spans.append((*match.span(), "phone"))
    for match in _AFTER_CONTACT_WORD.finditer(western):
        spans.append((*match.span(1), "phone"))
    spans.sort()
    merged: list[tuple[int, int, str]] = []
    for start, end, kind in spans:
        if merged and start < merged[-1][1]:
            previous = merged[-1]
            merged[-1] = (previous[0], max(end, previous[1]), previous[2])
        else:
            merged.append((start, end, kind))
    return merged


def replace_contacts(text: str, replacement) -> tuple[str, int]:
    """Replace every contact detail by `replacement(found_text, kind)`."""
    found = find_contacts(text)
    if not found:
        return text, 0
    pieces, position = [], 0
    for start, end, kind in found:
        pieces.append(text[position:start])
        pieces.append(replacement(text[start:end], kind))
        position = end
    pieces.append(text[position:])
    return "".join(pieces), len(found)


def remove_contacts(text: str) -> tuple[str, int]:
    """Replace phone numbers and e-mail addresses. Returns (text, how many)."""
    return replace_contacts(text, lambda _found, _kind: REMOVED)


_CONTACT_URL = re.compile(
    r"(?:(?:tel|mailto|sms|callto|whatsapp|viber|tg|skype):"
    r"|(?:https?:)?//(?:www\.)?(?:"
    + "|".join(re.escape(host) for host in _CONTACT_HOSTS)
    + r")(?=[/?\"'\s<>]|$))"
    r"[^\s\"'<>]*",
    re.IGNORECASE,
)


def mask_html(html: str) -> tuple[str, int]:
    """Raw HTML with every contact detail replaced. Returns (html, how many).

    For showing a stored page to a person: the stored page itself stays
    as it was fetched. Contact links (`tel:`, `mailto:`, WhatsApp,
    Telegram and the like) are masked wherever they stand, in attributes
    and in scripts; then phone numbers and e-mail addresses in the rest.
    """
    masked, links = _CONTACT_URL.subn(REMOVED, html)
    masked, texts = remove_contacts(masked)
    return masked, links + texts


def is_contact_link(href: str) -> bool:
    """True for a link whose target is a way to reach a person."""
    target = href.strip().lower()
    if target.startswith(_CONTACT_SCHEMES):
        return True
    without_scheme = re.sub(r"^https?://", "", target).removeprefix("www.")
    return without_scheme.startswith(tuple(f"{host}/" for host in _CONTACT_HOSTS)) or (
        without_scheme.split("?")[0].rstrip("/") in _CONTACT_HOSTS
    )
