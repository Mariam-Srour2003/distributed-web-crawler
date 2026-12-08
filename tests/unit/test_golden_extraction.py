"""Golden extraction test: the saved real pages give exactly the stored output.

Every listing fixture is read by the extractor and every list fixture by
the link finder, with the site's real rules. The whole result (title,
blocks, text, fields, field sources, links, language, variants, contact
count, content hash, page flags, extractor version, discovered links and
card hashes) must equal `tests/golden/extraction.json`, key for key.

It was written before the Phase 2 refactor (P11) moved any file, so it
proves that moving code changed nothing the extractor produces. Rewrite
the golden file only for an intended extractor change, and say so in
the pull request:

    uv run python tests/unit/test_golden_extraction.py --write
"""

import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

from crawler.core.extract import extract_listing, extractor_version, page_flags, parse
from crawler.core.links import discover_links
from crawler.core.sites import load_sites

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures"
GOLDEN = ROOT / "tests" / "golden" / "extraction.json"
SITES = load_sites(ROOT / "config" / "sites.yaml").sites

RENT = {"offer_type": "rent"}
PBM = "https://pbm-leb.com"
CONFIDENCE = "https://confidencerealestate.com/property/52071"

# (fixture, site, URL the page was read from, carried values)
LISTINGS = [
    (
        "isold/listing_for_sale_also_for_rent.html",
        "isold",
        "https://www.isoldrealestate.com/real-estate/property/53663-apartment-for-sale-hadath",
        RENT,
    ),
    ("pbm/listing_en.html", "pbm", f"{PBM}/en/property/87602739", RENT),
    ("pbm/listing_ar.html", "pbm", f"{PBM}/ar/property/87602739", RENT),
    ("confidence/listing_apartment.html", "confidence", CONFIDENCE, None),
    ("confidence/listing_commercial.html", "confidence", CONFIDENCE, None),
    ("confidence/listing_empty_frame.html", "confidence", CONFIDENCE, None),
]

LISTS = [
    (
        "isold/list_for_rent.html",
        "isold",
        "https://www.isoldrealestate.com/real-estate/lebanon/for-rent",
    ),
    ("pbm/list_rent.html", "pbm", "https://pbm-leb.com/en/rent"),
    ("confidence/list_rentals.html", "confidence", None),
    ("confidence/list_frame_before_data.html", "confidence", None),
]


def _listing(name: str, site_key: str, url: str, carried: dict[str, Any] | None) -> dict[str, Any]:
    site = SITES[site_key]
    html = (FIXTURES / name).read_text(encoding="utf-8")
    extracted = extract_listing(
        html, url=url, site=site, carried=carried if carried is not None else dict(site.carry)
    )
    volatile = site.extract.volatile_fields if site.extract else []
    flags = page_flags(parse(html), {}, site.extract)
    return {
        "extracted": asdict(extracted),
        "content_hash": extracted.content_hash(volatile),
        "flags": asdict(flags),
        "extractor_version": extractor_version(site),
    }


def _list(name: str, site_key: str, url: str | None) -> dict[str, Any]:
    site = SITES[site_key]
    found = discover_links(
        (FIXTURES / name).read_text(encoding="utf-8"),
        page_url=url or site.start_urls[0],
        rules=site.follow,
        allowed_hosts=site.allowed_hosts,
        keep_params=site.keep_query_params,
        card_selector=site.card_selector,
    )
    return {**asdict(found), "listings_fingerprint": found.listings_fingerprint}


def compute() -> dict[str, Any]:
    result = {f"listing:{name}": _listing(*row) for row in LISTINGS for name in [row[0]]}
    result.update({f"list:{name}": _list(*row) for row in LISTS for name in [row[0]]})
    # A round trip through JSON, so that the comparison sees what the file holds.
    return json.loads(json.dumps(result, ensure_ascii=False, sort_keys=True, default=str))


def test_the_extractor_output_is_exactly_the_golden_output():
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    actual = compute()
    assert sorted(actual) == sorted(golden)
    for key in golden:
        assert actual[key] == golden[key], f"{key} differs from the golden output"


if __name__ == "__main__":
    if sys.argv[1:] != ["--write"]:
        sys.exit("usage: test_golden_extraction.py --write")
    GOLDEN.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(compute(), ensure_ascii=False, sort_keys=True, indent=1) + "\n"
    GOLDEN.write_bytes(text.encode("utf-8"))  # LF on every system
    print(f"wrote {GOLDEN}")
