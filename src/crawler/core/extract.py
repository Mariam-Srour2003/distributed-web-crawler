"""From a fetched listing page to a cleaned document.

Everything here is a pure function of four inputs: the page's HTML, the
values carried from the list page, the site's configuration, and this
code (its version is `EXTRACTOR_VERSION`). Nothing is read from the
network, the database or the clock. That is what allows extraction to
be run again later on stored pages (data model, section 9).

No AI is involved: parsers, selectors and rules only.
"""

import hashlib
import json
import re
from dataclasses import dataclass, field
from typing import Any

from bs4 import BeautifulSoup, Tag

from crawler.core.contacts import is_contact_link, remove_contacts
from crawler.core.prices import (
    LAND_IS_NOT_RENTED,
    NOT_PLAUSIBLE,
    PriceText,
    is_land,
    monthly_price,
    parse_price,
    plausible_monthly,
    resolve_period,
)
from crawler.core.sites import DetailsRule, ExtractConfig, Site, TitleLocationRule
from crawler.core.urls import NotCrawlable, host_of, normalize_url

# Raise this when extraction changes in a way that can change its result.
EXTRACTOR_VERSION = "8"


def extractor_version(site: Site) -> str:
    """The version of the code and of the site's extraction rules together.

    A changed selector changes how a page is read, just as changed code
    does. Stored with every version, it says by which rules the version
    was produced, and lets extraction be run again when either changes.
    """
    rules = site.extract.model_dump_json() if site.extract else ""
    return f"{EXTRACTOR_VERSION}.{hashlib.sha256(rules.encode('utf-8')).hexdigest()[:8]}"


HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")
NEVER_CONTENT = (
    "script",
    "style",
    "noscript",
    "template",
    "svg",
    "iframe",
    "form",
    "nav",
    "footer",
    "header",
    "aside",
    "button",
    "input",
    "select",
    "textarea",
)

_SPACE = re.compile(r"[ \t\r\f\v ]+")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٬٫", "01234567890123456789,.")
_ARABIC_MARKS = re.compile("[ً-ٰٟـ]")  # diacritics and elongation

PROPERTY_TYPES = {
    "apartment": "apartment",
    "flat": "apartment",
    "duplex": "apartment",
    "triplex": "apartment",
    "penthouse": "apartment",
    "studio": "apartment",
    "loft": "apartment",
    "شقة": "apartment",
    "house": "house",
    "villa": "villa",
    "فيلا": "villa",
    "chalet": "chalet",
    "شاليه": "chalet",
    "office": "office",
    "مكتب": "office",
    "shop": "shop",
    "store": "shop",
    "retail": "shop",
    "showroom": "shop",
    "محل": "shop",
    "warehouse": "warehouse",
    "مستودع": "warehouse",
    "factory": "factory",
    "business": "commercial",
    "commercial": "commercial",
    "تجارة": "commercial",
    "building": "building",
    "land": "land",
    "أرض": "land",
    "ارض": "land",
}


@dataclass
class Extracted:
    title: str
    blocks: list[dict[str, Any]]
    text: str
    fields: dict[str, Any]
    field_sources: dict[str, str]
    links: list[dict[str, str]]
    lang: str | None
    contacts_removed: int
    variants: dict[str, str] = field(default_factory=dict)  # language -> URL

    def content_hash(self, volatile: list[str]) -> str:
        """Hash of what the listing says, without values that change by themselves."""
        stable = {name: value for name, value in self.fields.items() if name not in volatile}
        payload = json.dumps(
            {"title": self.title, "blocks": self.blocks, "fields": stable},
            sort_keys=True,
            ensure_ascii=False,
            default=str,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass
class PageFlags:
    not_found: bool = False
    noindex: bool = False
    nofollow: bool = False


def parse(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "lxml")


def page_flags(soup: BeautifulSoup, headers: dict[str, str], config: ExtractConfig) -> PageFlags:
    """Is this page really a listing? (architecture, section 8.5)"""
    flags = PageFlags()
    robots = " ".join(
        [headers.get("x-robots-tag", "")]
        + [str(tag.get("content", "")) for tag in soup.select('meta[name="robots" i]')]
    ).lower()
    flags.noindex = "noindex" in robots
    flags.nofollow = "nofollow" in robots

    if any(soup.select_one(selector) for selector in config.not_found_selectors):
        flags.not_found = True
    elif config.not_found_texts:
        text = soup.get_text(" ", strip=True).lower()
        flags.not_found = any(marker.lower() in text for marker in config.not_found_texts)
    return flags


# --- text helpers -------------------------------------------------------------


def _text(element: Tag) -> str:
    """Visible text of an element; <br> becomes a line break."""
    parts: list[str] = []
    for node in element.descendants:
        if isinstance(node, Tag):
            if node.name == "br":
                parts.append("\n")
        elif node.parent is not None and node.parent.name not in ("script", "style"):
            parts.append(str(node))
    lines = [_SPACE.sub(" ", line).strip() for line in "".join(parts).split("\n")]
    return "\n".join(line for line in lines if line)


def _number(text: str | None) -> float | None:
    if not text:
        return None
    match = _NUMBER.search(text.translate(_DIGITS).replace(",", ""))
    return float(match.group().replace(",", ".")) if match else None


def _whole(text: str | None) -> int | None:
    number = _number(text)
    return int(number) if number is not None and number == int(number) else None


def _first(soup: BeautifulSoup | Tag, selectors: list[str]) -> Tag | None:
    for selector in selectors:
        found = soup.select_one(selector)
        if found is not None:
            return found
    return None


# --- structured data ----------------------------------------------------------


def json_ld_objects(soup: BeautifulSoup) -> list[dict[str, Any]]:
    """Every object of the page's JSON-LD blocks, flattened."""
    objects: list[dict[str, Any]] = []

    def collect(node: Any) -> None:
        if isinstance(node, list):
            for item in node:
                collect(item)
        elif isinstance(node, dict):
            objects.append(node)
            for key in ("@graph", "about", "offers", "itemOffered", "mainEntity"):
                if key in node:
                    collect(node[key])

    for script in soup.select('script[type="application/ld+json"]'):
        try:
            collect(json.loads(script.string or ""))
        except (ValueError, TypeError):
            continue
    return objects


def _of_type(objects: list[dict[str, Any]], *names: str) -> dict[str, Any] | None:
    for item in objects:
        kinds = item.get("@type")
        kinds = kinds if isinstance(kinds, list) else [kinds]
        if any(kind in names for kind in kinds):
            return item
    return None


def structured_fields(soup: BeautifulSoup) -> dict[str, Any]:
    """Listing fields that the page states as structured data."""
    objects = json_ld_objects(soup)
    found: dict[str, Any] = {}
    listing = _of_type(objects, "RealEstateListing") or {}
    home = (
        _of_type(objects, "Apartment", "House", "SingleFamilyResidence", "Residence", "Place") or {}
    )
    offer = _of_type(objects, "Offer") or {}

    for name, key in (("date_posted", "datePosted"), ("date_modified", "dateModified")):
        if isinstance(listing.get(key), str):
            found[name] = listing[key][:10]
    if offer.get("price") not in (None, ""):
        # Some listings carry a price of 0 for "price on request".
        amount = _number(str(offer["price"]))
        if amount is not None and amount > 0:
            found["price_amount"] = amount
        if isinstance(offer.get("priceCurrency"), str):
            found["price_currency"] = offer["priceCurrency"].upper()
    business = str(offer.get("businessFunction", "")).lower()
    if business.endswith("#sell"):
        found["offer_is_sale"] = True
    elif business.endswith(("#leaseout", "#lease")):
        found["offer_is_sale"] = False

    if home.get("numberOfBedrooms") not in (None, ""):
        found["bedrooms"] = _whole(str(home["numberOfBedrooms"]))
    if home.get("numberOfBathroomsTotal") not in (None, ""):
        found["bathrooms"] = _whole(str(home["numberOfBathroomsTotal"]))
    size = home.get("floorSize")
    if isinstance(size, dict) and size.get("value") not in (None, ""):
        found["area_m2"] = _number(str(size["value"]))
    geo = home.get("geo") or listing.get("geo")
    if isinstance(geo, dict):
        latitude, longitude = _number(str(geo.get("latitude"))), _number(str(geo.get("longitude")))
        if latitude is not None and longitude is not None:
            found["latitude"], found["longitude"] = latitude, longitude
    for source in (home, listing.get("contentLocation") or {}):
        address = source.get("address") if isinstance(source, dict) else None
        if isinstance(address, dict) and isinstance(address.get("addressLocality"), str):
            found["locality"] = address["addressLocality"].strip()
            break
    return {name: value for name, value in found.items() if value is not None}


# --- blocks -------------------------------------------------------------------


def _table_from_markup(table: Tag) -> dict[str, Any] | None:
    rows: list[list[str]] = []
    header_rows = 0
    for row in table.find_all("tr"):
        cells = row.find_all(["th", "td"])
        if not cells:
            continue
        values = [_SPACE.sub(" ", cell.get_text(" ", strip=True)) for cell in cells]
        if all(cell.name == "th" for cell in cells) and len(rows) == header_rows:
            header_rows += 1
        rows.append(values)
    if not rows:
        return None
    caption = table.find("caption")
    return {
        "type": "table",
        "source": "table_markup",
        "caption": caption.get_text(" ", strip=True) if caption else None,
        "header_rows": header_rows,
        "rows": rows,
    }


def _detail_pairs(rule: DetailsRule, root: BeautifulSoup | Tag) -> list[tuple[Tag, str, str]]:
    pairs = []
    for row in root.select(rule.rows):
        if rule.label and rule.value:
            label, value = row.select_one(rule.label), row.select_one(rule.value)
            if label is None or value is None:
                continue
            name = (
                str(label.get(rule.label_attr, ""))
                if rule.label_attr
                else label.get_text(" ", strip=True)
            )
            pair = (name, value.get_text(" ", strip=True))
        else:
            text = " ".join(row.get_text(" ", strip=True).split())
            if ":" not in text:
                continue
            left, right = text.split(":", 1)
            pair = (left.strip(), right.strip())
        if pair[0] and pair[1]:
            pairs.append((row, pair[0].rstrip(":").strip(), pair[1]))
    return pairs


def _inside(element: Tag, consumed: set[int]) -> bool:
    return any(id(parent) in consumed for parent in element.parents)


def build_blocks(
    roots: list[Tag], details: list[tuple[DetailsRule, list[tuple[Tag, str, str]]]]
) -> list[dict[str, Any]]:
    """The listing's content as an ordered list of blocks."""
    # Where each details table goes: at its first row, in reading order.
    detail_at: dict[int, dict[str, Any]] = {}
    consumed: set[int] = set()
    holds_details: set[int] = set()  # lists that only wrap detail rows
    for rule, pairs in details:
        if not pairs:
            continue
        detail_at[id(pairs[0][0])] = {
            "type": "table",
            "source": "detail_list",
            "caption": rule.title,
            "header_rows": 0,
            "rows": [[label, value] for _, label, value in pairs],
        }
        consumed.update(id(row) for row, _, _ in pairs[1:])
        for row, _, _ in pairs:
            holds_details.update(id(parent) for parent in row.parents)

    blocks: list[dict[str, Any]] = []
    for root in roots:
        for element in [root, *root.find_all(True)]:
            if id(element) in consumed or _inside(element, consumed):
                continue
            if id(element) in detail_at:
                blocks.append(detail_at[id(element)])
                consumed.add(id(element))
            elif element.name in HEADINGS:
                text = _SPACE.sub(" ", element.get_text(" ", strip=True))
                if text:
                    blocks.append({"type": "heading", "level": int(element.name[1]), "text": text})
                consumed.add(id(element))
            elif element.name == "p":
                text = _text(element)
                if text:
                    blocks.append({"type": "paragraph", "text": text})
                consumed.add(id(element))
            elif element.name in ("ul", "ol") and id(element) in holds_details:
                continue  # its rows are a details table, not a list
            elif element.name in ("ul", "ol"):
                items = [
                    " ".join(item.get_text(" ", strip=True).split()).lstrip("-–•· ")
                    for item in element.find_all("li", recursive=False)
                ]
                items = [item for item in items if item]
                if items:
                    blocks.append({"type": "list", "ordered": element.name == "ol", "items": items})
                consumed.add(id(element))
            elif element.name == "table":
                table = _table_from_markup(element)
                if table:
                    blocks.append(table)
                consumed.add(id(element))
    return blocks


def clean_blocks(blocks: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], int]:
    """Remove contact details from every text of every block."""
    removed = 0

    def clean(text: str) -> str:
        nonlocal removed
        cleaned, count = remove_contacts(text)
        removed += count
        return cleaned

    cleaned_blocks = []
    for block in blocks:
        block = dict(block)
        if "text" in block:
            block["text"] = clean(block["text"])
        if "items" in block:
            block["items"] = [clean(item) for item in block["items"]]
        if block.get("caption"):
            block["caption"] = clean(block["caption"])
        if "rows" in block and block.get("source") == "table_markup":
            block["rows"] = [[clean(cell) for cell in row] for row in block["rows"]]
        cleaned_blocks.append(block)
    return cleaned_blocks, removed


def blocks_text(title: str, blocks: list[dict[str, Any]]) -> str:
    """The same content as plain text, for search and snippets."""
    lines = [title]
    for block in blocks:
        if "text" in block:
            lines.append(block["text"])
        if "items" in block:
            lines.extend(block["items"])
        if "rows" in block:
            if block.get("caption"):
                lines.append(block["caption"])
            lines.extend(
                ": ".join(row) if len(row) == 2 else " | ".join(row) for row in block["rows"]
            )
    return "\n".join(line for line in lines if line)


# --- links --------------------------------------------------------------------


def collect_links(
    roots: list[Tag], *, page_url: str, site: Site
) -> tuple[list[dict[str, str]], int]:
    """Links of the listing: target and text. Contact links are dropped."""
    allowed = {host.lower() for host in site.allowed_hosts}
    links: dict[str, dict[str, str]] = {}
    dropped = 0
    for root in roots:
        for anchor in root.select("a[href]"):
            href = str(anchor.get("href", "")).strip()
            if not href or href.startswith("#"):
                continue
            if is_contact_link(href):
                dropped += 1
                continue
            try:
                target = normalize_url(href, base=page_url, keep_params=site.keep_query_params)
            except NotCrawlable:
                continue
            if target == page_url or target in links:
                continue
            text, _ = remove_contacts(_SPACE.sub(" ", anchor.get_text(" ", strip=True)))
            links[target] = {
                "url": target,
                "text": text,
                "kind": "internal" if host_of(target) in allowed else "external",
            }
    return list(links.values()), dropped


# --- the listing --------------------------------------------------------------


def _title_location(title: str, rule: TitleLocationRule) -> str | None:
    """ "Office for rent in Beirut , Hamra" -> "Hamra, Beirut" (narrow place first)."""
    found = re.search(rule.pattern, title, re.IGNORECASE)
    if not found:
        return None
    parts = [part.strip() for part in re.split("[,،]", found.group(1)) if part.strip()]
    if rule.broad_first:
        parts.reverse()
    return ", ".join(parts) or None


def _property_type(*texts: str | None) -> str | None:
    for text in texts:
        if not text:
            continue
        lowered = _ARABIC_MARKS.sub("", text.lower())
        for word, kind in PROPERTY_TYPES.items():
            if re.search(rf"(?<![\w]){re.escape(word)}(?![\w])", lowered):
                return kind
    return None


def _label_lookup(config: ExtractConfig) -> dict[str, str]:
    return {
        label.lower().strip(): name for name, labels in config.labels.items() for label in labels
    }


def extract_listing(
    html: str,
    *,
    url: str,
    site: Site,
    carried: dict[str, Any] | None = None,
    home_threshold: float = 10_000,
    commercial_threshold: float = 25_000,
) -> Extracted:
    """Read one listing page. Raises ValueError if the site has no rules."""
    config = site.extract
    if config is None:
        raise ValueError(f"site {site.name!r} has no extraction rules")
    carried = carried or {}
    soup = parse(html)
    fields: dict[str, Any] = {}
    sources: dict[str, str] = {}

    def put(name: str, value: Any, source: str) -> None:
        if value is not None and value != "" and name not in fields:
            fields[name] = value
            sources[name] = source

    # 1. Read what must be read before anything is removed.
    structured = structured_fields(soup)
    lang = (soup.html.get("lang") if soup.html else None) or carried.get("lang")
    variants = {
        str(link.get("hreflang")).lower(): str(link.get("href"))
        for link in soup.select('link[rel="alternate"][hreflang][href]')
    }
    also_for_sale = bool(config.also_for_sale_when and soup.select_one(config.also_for_sale_when))

    price_texts = [
        element.get_text(" ", strip=True)
        for selector in config.price
        for element in soup.select(selector)
    ]
    reference = None
    if config.reference:
        holder = soup.select_one(config.reference.selector)
        match = (
            re.search(config.reference.pattern, holder.get_text(" ", strip=True))
            if holder
            else None
        )
        reference = match.group(1).strip() if match else None
    location_parts: list[str] = []
    if config.location:
        parts = [
            " ".join(element.get_text(" ", strip=True).split())
            for element in soup.select(config.location.selector)
        ]
        if config.location.strip:
            parts = [re.sub(config.location.strip, "", part).strip() for part in parts]
        end = len(parts) - config.location.skip_last
        location_parts = [part for part in parts[config.location.skip_first : end] if part]

    # 2. Clean: what is never content, then what this site marks as not content.
    for element in soup.find_all(NEVER_CONTENT):
        element.decompose()
    for selector in config.drop:
        for element in soup.select(selector):
            element.decompose()
    for selector in config.headings:
        for element in soup.select(selector):
            element.name = "h2"
    for selector in config.paragraphs:
        for element in soup.select(selector):
            element.name = "p"

    # Buttons and links whose target is a phone number, an e-mail address
    # or a messaging app are removed whole, with their label.
    for anchor in soup.select("a[href]"):
        if is_contact_link(str(anchor.get("href", ""))):
            anchor.decompose()

    roots = [element for selector in config.roots for element in soup.select(selector)]
    title_element = _first(soup, config.title)
    title = _SPACE.sub(" ", title_element.get_text(" ", strip=True)) if title_element else ""
    title, title_removed = remove_contacts(title)

    # 3. Details: label and value pairs become a table and feed the fields.
    lookup = _label_lookup(config)
    details = [(rule, _detail_pairs(rule, soup)) for rule in config.details]
    labelled: dict[str, str] = {}
    for _, pairs in details:
        for _, label, value in pairs:
            name = lookup.get(label.lower().strip())
            if name and name not in labelled:
                labelled[name] = value

    links, _ = collect_links(roots, page_url=url, site=site)
    blocks, blocks_removed = clean_blocks(build_blocks(roots, details))
    text = blocks_text(title, blocks)

    # 4. Fields. Order of trust: structured data, a labelled field on the
    #    page, a value carried from the list. All three are "stated".
    for name in ("bedrooms", "bathrooms", "parking"):
        put(name, structured.get(name), "stated:json_ld")
        put(name, _whole(labelled.get(name)), "stated:page")
    put("area_m2", structured.get("area_m2"), "stated:json_ld")
    put("area_m2", _number(labelled.get("area_m2")), "stated:page")
    put("floor", labelled.get("floor"), "stated:page")
    if labelled.get("furnished"):
        put(
            "furnished",
            labelled["furnished"].strip().lower() not in ("no", "unfurnished", "لا"),
            "stated:page",
        )
    put("reference", labelled.get("reference"), "stated:page")
    put("reference", reference, "stated:page")
    for name in ("date_posted", "date_modified", "latitude", "longitude"):
        put(name, structured.get(name), "stated:json_ld")

    put("property_type", _property_type(labelled.get("property_type")), "stated:page")
    put("property_type", _property_type(title), "stated:page")

    location = ", ".join(reversed(location_parts)) if location_parts else None
    put("location_text", location, "stated:page")
    if config.location_from_title is not None:
        put("location_text", _title_location(title, config.location_from_title), "stated:title")
    put("location_text", structured.get("locality"), "stated:json_ld")
    if "location_text" in fields:
        fields["location_text"], _ = remove_contacts(fields["location_text"])

    # The offer. Every listing reaches us through a list of rentals.
    put("offer_type", carried.get("offer_type"), "stated:list")
    fields["also_for_sale"] = also_for_sale
    sources["also_for_sale"] = "stated:page"

    # The price: the label that states a period wins; then the first one.
    parsed = [parse_price(label) for label in price_texts]
    with_amount = [price for price in parsed if price.has_amount]
    chosen: PriceText | None = next((price for price in with_amount if price.period), None)
    chosen = chosen or (with_amount[0] if with_amount else None)
    if chosen is not None:
        put("price_amount", chosen.amount, "stated:page")
        put("price_currency", chosen.currency, "stated:page")
    elif not structured.get("offer_is_sale"):
        put("price_amount", structured.get("price_amount"), "stated:json_ld")
        chosen = PriceText(structured.get("price_amount"), structured.get("price_currency"), None)
    if "price_amount" in fields:
        put("price_currency", structured.get("price_currency"), "stated:json_ld")
        resolved = resolve_period(
            chosen,
            listing_text=text,
            property_type=fields.get("property_type"),
            home_threshold=home_threshold,
            commercial_threshold=commercial_threshold,
            area_m2=fields.get("area_m2"),
        )
        fields["price_period"] = resolved.period
        sources["price_period"] = resolved.source
        monthly = monthly_price(fields["price_amount"], resolved.period)
        if is_land(fields.get("property_type")):
            # The price is kept as stated; land is not compared as a rental.
            sources["price_monthly"] = LAND_IS_NOT_RENTED
        elif resolved.period == "month" and not plausible_monthly(
            fields["price_amount"],
            fields.get("property_type"),
            home_threshold,
            commercial_threshold,
            area_m2=fields.get("area_m2"),
            stated=resolved.source.startswith("stated"),
        ):
            # Too high to be one month's rent, in all or per square metre.
            sources["price_monthly"] = NOT_PLAUSIBLE
        elif monthly is not None:
            fields["price_monthly"] = monthly
            sources["price_monthly"] = (
                "inferred:default_month"
                if resolved.source.startswith("inferred")
                else f"derived:from {resolved.period}"
            )

    return Extracted(
        title=title,
        blocks=blocks,
        text=text,
        fields=fields,
        field_sources=sources,
        links=links,
        lang=str(lang).lower()[:8] if lang else None,
        contacts_removed=title_removed + blocks_removed,
        variants=variants,
    )
