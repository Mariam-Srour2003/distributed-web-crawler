"""Turn a saved page of a real website into a test fixture.

    python scripts/make_fixture.py <saved.html> <fixture.html> "<site name>" [--cards N] [--date D]

A fixture keeps the structure of the real page, because that is what
the extraction rules are tested against, and nothing personal:

- every phone number and e-mail address, in text and in links, is
  replaced by an invented one (the same invented ones everywhere);
- scripts (except structured data), styles, images and comments are
  removed;
- on list pages only the first N cards are kept.

The script refuses to write a fixture in which a phone number or an
e-mail address other than the invented ones can still be found.
"""

import json
import re
import sys
from pathlib import Path

from bs4 import BeautifulSoup, Comment

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from crawler.core.contacts import find_contacts, replace_contacts

FAKE_PHONE = "+961 1 000 000"
FAKE_LOCAL = "70 000 000"
FAKE_DIGITS = "9611000000"
FAKE_EMAIL = "office@example.com"
CARD_SELECTORS = ["a.card", "li.property", 'a[href^="/property/"]']


def fake(found: str, kind: str) -> str:
    if kind == "email":
        return FAKE_EMAIL
    return FAKE_PHONE if found.lstrip().startswith(("+", "00")) else FAKE_LOCAL


def scrub_text(text: str) -> str:
    return replace_contacts(text, fake)[0]


def scrub_href(href: str) -> str:
    lowered = href.lower()
    if lowered.startswith("tel:"):
        return f"tel:+{FAKE_DIGITS}"
    if lowered.startswith("mailto:"):
        return f"mailto:{FAKE_EMAIL}"
    if "wa.me/" in lowered or "whatsapp.com" in lowered:
        return f"https://wa.me/{FAKE_DIGITS}"
    return scrub_text(href)


def scrub_json(node):
    if isinstance(node, dict):
        return {
            key: (
                FAKE_PHONE
                if key.lower() in ("telephone", "phone", "faxnumber")
                else FAKE_EMAIL
                if key.lower() == "email"
                else scrub_json(value)
            )
            for key, value in node.items()
        }
    if isinstance(node, list):
        return [scrub_json(item) for item in node]
    return scrub_text(node) if isinstance(node, str) else node


def leftovers(html: str) -> list[str]:
    """Contact details that are still in the page and are not the invented ones."""
    allowed = {FAKE_PHONE, FAKE_LOCAL, FAKE_EMAIL, f"+{FAKE_DIGITS}", FAKE_DIGITS}
    found = {html[start:end].strip() for start, end, _ in find_contacts(html)}
    return sorted(found - allowed)


def make_fixture(source: Path, site_name: str, cards: int, fetched: str) -> str:
    soup = BeautifulSoup(source.read_text(encoding="utf-8"), "lxml")

    for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
        comment.extract()
    for script in soup.find_all("script"):
        if script.get("type") == "application/ld+json":
            try:
                script.string = json.dumps(
                    scrub_json(json.loads(script.string or "")), ensure_ascii=False, indent=1
                )
            except ValueError:
                script.decompose()
        else:
            script.decompose()
    for element in soup.find_all(["style", "svg", "noscript", "picture", "source", "iframe"]):
        element.decompose()
    for link in soup.find_all("link"):
        if "alternate" not in (link.get("rel") or []) and "canonical" not in (
            link.get("rel") or []
        ):
            link.decompose()
    for image in soup.find_all("img"):
        image.attrs = {"alt": scrub_text(image.get("alt", ""))}

    for selector in CARD_SELECTORS:
        for extra in soup.select(selector)[cards:]:
            extra.decompose()

    for element in soup.find_all(True):
        for name, value in list(element.attrs.items()):
            if name == "href" and isinstance(value, str):
                element[name] = scrub_href(value)
            elif isinstance(value, str) and name not in ("class", "id"):
                element[name] = scrub_text(value)
    for text in soup.find_all(string=True):
        if text.parent is not None and text.parent.name != "script":
            cleaned = scrub_text(str(text))
            if cleaned != str(text):
                text.replace_with(cleaned)

    note = (
        f"Test fixture. A trimmed copy of a page of {site_name}, as fetched on {fetched}. "
        "Scripts, styles and images were removed. Every phone number and e-mail address "
        "was replaced by an invented one. Made with scripts/make_fixture.py."
    )
    html = f"<!-- {note} -->\n{soup}"
    html = re.sub(r"\n\s*\n+", "\n", html)

    remaining = leftovers(html)
    if remaining:
        raise SystemExit(f"refusing to write: contact details remain: {remaining}")
    return html


def main() -> None:
    arguments = sys.argv[1:]
    cards = 3
    if "--cards" in arguments:
        position = arguments.index("--cards")
        cards = int(arguments[position + 1])
        del arguments[position : position + 2]
    fetched = "2026-11-30"
    if "--date" in arguments:
        position = arguments.index("--date")
        fetched = arguments[position + 1]
        del arguments[position : position + 2]
    source, target, site_name = Path(arguments[0]), Path(arguments[1]), arguments[2]
    html = make_fixture(source, site_name, cards, fetched)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8", newline="\n")
    print(f"{target}: {len(html):,} characters")


if __name__ == "__main__":
    main()
