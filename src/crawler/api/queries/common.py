"""What every query shares: the current version, the summary columns, the filter."""

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from crawler.core import models as m

# Marks around a found word, put there by PostgreSQL. They are private-use
# characters, which no listing contains; they become <mark> only after
# the snippet was escaped, so text of a website can never become HTML.
MARK_START, MARK_END = "", ""
HEADLINE_OPTIONS = (
    f"StartSel={MARK_START}, StopSel={MARK_END}, "
    "MaxFragments=2, MaxWords=28, MinWords=8, FragmentDelimiter= … "
)

CURRENT = """
FROM documents d
JOIN document_versions v ON v.document_id = d.id AND v.version = d.current_version
JOIN listings l ON l.document_id = d.id
JOIN pages pg ON pg.id = d.page_id
LEFT JOIN places p ON p.id = l.place_id
LEFT JOIN places p1 ON p1.id = p.parent_id
LEFT JOIN places p2 ON p2.id = p1.parent_id
"""

SUMMARY_COLUMNS = """
  d.id, d.site_key, d.url, d.lang, d.site_ref, d.variant_group, d.current_version, d.page_id,
  v.title, v.created_at AS updated_at,
  l.property_type, l.price_amount, l.price_currency, l.price_period, l.price_monthly,
  l.field_sources ->> 'price_period' AS price_period_source,
  l.bedrooms, l.bathrooms, l.area_m2, l.furnished, l.location_text,
  (pg.state = 'removed') AS removed,
  p.id AS place_id, p.level AS place_level, p.name_en AS place_en, p.name_ar AS place_ar,
  p1.level AS p1_level, p1.name_en AS p1_en, p1.name_ar AS p1_ar,
  p2.name_en AS p2_en, p2.name_ar AS p2_ar
"""

# One row per property: the key that language versions share.
PROPERTY = "coalesce(d.variant_group, 'doc:' || d.id)"

SORTS = {
    "newest": "v.created_at DESC, d.id DESC",
    "price_asc": "l.price_monthly ASC NULLS LAST, d.id",
    "price_desc": "l.price_monthly DESC NULLS LAST, d.id",
}


@dataclass
class ListingFilter:
    """The filters that the document list, the search and the rents share."""

    sites: list[str]
    place_id: int | None = None
    property_type: str | None = None
    min_price: float | None = None
    max_price: float | None = None
    bedrooms: int | None = None
    lang: str | None = None
    include_removed: bool = False
    params: dict[str, Any] = field(default_factory=dict)

    def where(self) -> str:
        clauses = ["d.site_key = ANY(:sites)"]
        self.params["sites"] = self.sites
        if not self.include_removed:
            clauses.append("pg.state <> 'removed'")
        if self.place_id is not None:
            # The place itself and every place inside it.
            clauses.append(
                """l.place_id IN (
                     WITH RECURSIVE inside AS (
                       SELECT id FROM places WHERE id = :place_id
                       UNION ALL
                       SELECT child.id FROM places child JOIN inside ON child.parent_id = inside.id
                     ) SELECT id FROM inside)"""
            )
            self.params["place_id"] = self.place_id
        if self.property_type is not None:
            clauses.append("l.property_type = :property_type")
            self.params["property_type"] = self.property_type
        if self.min_price is not None:
            clauses.append("l.price_monthly >= :min_price")
            self.params["min_price"] = self.min_price
        if self.max_price is not None:
            clauses.append("l.price_monthly <= :max_price")
            self.params["max_price"] = self.max_price
        if self.bedrooms is not None:
            clauses.append("l.bedrooms = :bedrooms")
            self.params["bedrooms"] = self.bedrooms
        if self.lang is not None:
            clauses.append("d.lang = :lang")
            self.params["lang"] = self.lang
        return " AND ".join(clauses)


def place_info(row: Any) -> dict[str, Any] | None:
    """The matched place with the district and governorate it lies in."""
    if row["place_id"] is None:
        return None
    chain = [
        (row["place_level"], row["place_en"], row["place_ar"]),
        (row["p1_level"], row["p1_en"], row["p1_ar"]),
        ("governorate" if row["p2_en"] else None, row["p2_en"], row["p2_ar"]),
    ]
    names = {level: {"en": en, "ar": ar} for level, en, ar in chain if level}
    return {
        "id": row["place_id"],
        "level": row["place_level"],
        "name_en": row["place_en"],
        "name_ar": row["place_ar"],
        "district": names.get("district", {}).get("en"),
        "district_ar": names.get("district", {}).get("ar"),
        "governorate": names.get("governorate", {}).get("en"),
        "governorate_ar": names.get("governorate", {}).get("ar"),
    }


def summary_of(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "site": row["site_key"],
        "url": row["url"],
        "lang": row["lang"],
        "reference": row["site_ref"],
        "title": row["title"],
        "version": row["current_version"],
        "updated_at": row["updated_at"],
        "removed": row["removed"],
        "page_id": row["page_id"],
        "property_type": row["property_type"],
        "price_amount": row["price_amount"],
        "price_currency": row["price_currency"],
        "price_period": row["price_period"],
        "price_period_source": row["price_period_source"],
        "price_monthly": row["price_monthly"],
        "bedrooms": row["bedrooms"],
        "bathrooms": row["bathrooms"],
        "area_m2": row["area_m2"],
        "furnished": row["furnished"],
        "location_text": row["location_text"],
        "place": place_info(row),
    }


def variants_of(session: Session, rows: list[Any]) -> dict[int, list[dict[str, Any]]]:
    """For each document, the same property in its other languages."""
    groups = sorted({row["variant_group"] for row in rows if row["variant_group"]})
    if not groups:
        return {}
    others = session.execute(
        select(m.Document.id, m.Document.variant_group, m.Document.lang, m.Document.url).where(
            m.Document.variant_group.in_(groups)
        )
    ).all()
    found: dict[int, list[dict[str, Any]]] = {}
    for row in rows:
        found[row["id"]] = [
            {"id": other.id, "lang": other.lang, "url": other.url}
            for other in others
            if other.variant_group == row["variant_group"] and other.id != row["id"]
        ]
    return found
