"""Check a written export for contact details, independently of the export.

The export checks every text before it writes anything; this script
reads the written files again, line by line, and looks for:

- what the contact rules find (phone numbers, e-mail addresses);
- contact links and HTML (tel:, mailto:, WhatsApp, Telegram, tags);
- anything shaped like an e-mail address;
- **any run of 7 or more digits within 60 characters after a contact
  word** in English or Arabic, whatever the rules say: a second net,
  wider than the rules, so that a form the rules do not know shows up.

Values that are not text of a website (URL, content hash, crawl time,
extractor version) are left out of the search.

Usage:
    python scripts/check_export.py docs/export-sample

Exit code 1 and the masked findings if anything is found.
"""

import json
import re
import sys
from pathlib import Path

from crawler.core.contacts import find_contacts

NOT_TEXT = ("url", "content_hash", "crawl_time", "extractor_version")
LINKS = re.compile(r"tel:|mailto:|wa\.me/|whatsapp\.com|t\.me/|<html|<script|<a\s", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
CONTACT_THEN_DIGITS = re.compile(
    r"(call|contact|whats\s?app|phone|mobile|tel\b|reach|text\s+us|info|inquir"
    r"|اتصل|الاتصال|اتصال|التواصل|تواصل|هاتف|واتس|الرقم|رقم|للاستفسار)"
    r"[^0-9]{0,60}?(\d[\d \t./-]{5,}\d)",
    re.I,
)


def strings(value, key=None) -> list[str]:
    """Every string of a record that comes from a website."""
    if key in NOT_TEXT:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [found for item in value for found in strings(item)]
    if isinstance(value, dict):
        return [found for name, item in value.items() for found in strings(item, name)]
    return []


def digits(text: str) -> int:
    return sum(character.isdigit() for character in text)


def masked(text: str) -> str:
    return re.sub(r"\d", "N", text).replace("\n", " / ")


def check(directory: Path) -> int:
    problems = 0
    for path in sorted(directory.glob("*.jsonl")):
        counts = {"rules": 0, "links_or_html": 0, "email_shape": 0, "digits_after_contact_word": 0}
        for line in path.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            # Each text on its own: two values side by side (two dates)
            # could otherwise look like one number.
            for text in strings(record):
                counts["rules"] += len(find_contacts(text))
                counts["links_or_html"] += len(LINKS.findall(text))
                counts["email_shape"] += len(EMAIL.findall(text))
                for match in CONTACT_THEN_DIGITS.finditer(text):
                    if digits(match.group(2)) >= 7:
                        counts["digits_after_contact_word"] += 1
                        shown = masked(match.group(0))[-90:]
                        print(f"  {path.name} id {record.get('id')}: {shown}")
        found = sum(counts.values())
        problems += found
        print(f"{path.name}: {sum(1 for _ in path.open(encoding='utf-8'))} records, {counts}")
    return problems


if __name__ == "__main__":
    total = check(Path(sys.argv[1]))
    print("FOUND" if total else "clean", total)
    sys.exit(1 if total else 0)
