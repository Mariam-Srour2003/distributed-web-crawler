"""The median rent by place, and the places."""

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from crawler.api.queries.common import (
    CURRENT,
    PROPERTY,
    ListingFilter,
)

RENT_LEVELS = {
    # For each level: the place a listing counts for, from the matched
    # place (p), its parent (p1) and its grandparent (p2).
    "locality": "CASE WHEN p.level = 'locality' THEN p.id END",
    "district": "CASE p.level WHEN 'district' THEN p.id WHEN 'locality' THEN p1.id END",
    "governorate": (
        "CASE p.level WHEN 'governorate' THEN p.id WHEN 'district' THEN p1.id "
        "WHEN 'locality' THEN p2.id END"
    ),
}


def rents(
    session: Session, filters: ListingFilter, *, level: str, min_listings: int
) -> list[dict[str, Any]]:
    """Monthly asking rent per place and property type.

    Counts each property once, only listings with a monthly price in US
    dollars. A stated monthly price that is not plausible has no
    monthly price and so stays out (decision D-053).
    """
    where = filters.where()
    rows = (
        session.execute(
            text(
                f"""
                WITH properties AS (
                  SELECT DISTINCT ON ({PROPERTY})
                         {RENT_LEVELS[level]} AS area_id, l.property_type, l.price_monthly,
                         d.site_key
                  {CURRENT}
                  WHERE {where} AND l.price_monthly IS NOT NULL AND l.price_currency = 'USD'
                  ORDER BY {PROPERTY}, d.lang = 'en' DESC, d.id
                )
                SELECT area.id, area.level, area.name_en, area.name_ar,
                       parent.name_en AS parent_en, parent.name_ar AS parent_ar,
                       x.property_type, count(*) AS listings,
                       count(DISTINCT x.site_key) AS sites,
                       percentile_cont(0.5) WITHIN GROUP (ORDER BY x.price_monthly) AS median,
                       percentile_cont(0.25) WITHIN GROUP (ORDER BY x.price_monthly) AS low,
                       percentile_cont(0.75) WITHIN GROUP (ORDER BY x.price_monthly) AS high
                FROM properties x
                JOIN places area ON area.id = x.area_id
                LEFT JOIN places parent ON parent.id = area.parent_id
                WHERE x.property_type IS NOT NULL
                GROUP BY area.id, parent.id, x.property_type
                HAVING count(*) >= :min_listings
                ORDER BY count(*) DESC, area.name_en, x.property_type
                """
            ),
            {**filters.params, "min_listings": min_listings},
        )
        .mappings()
        .all()
    )
    return [
        {
            "place": {
                "id": row["id"],
                "level": row["level"],
                "name_en": row["name_en"],
                "name_ar": row["name_ar"],
                "parent_en": row["parent_en"],
                "parent_ar": row["parent_ar"],
            },
            "property_type": row["property_type"],
            "listings": row["listings"],
            "sites": row["sites"],
            "median_monthly": round(row["median"]),
            "quarter_low": round(row["low"]),
            "quarter_high": round(row["high"]),
            "currency": "USD",
        }
        for row in rows
    ]


def list_places(session: Session, sites: list[str]) -> list[dict[str, Any]]:
    """Every place, with the number of current listings matched to it."""
    rows = session.execute(
        text(
            """
            SELECT p.id, p.level, p.name_en, p.name_ar, p.parent_id,
                   (SELECT count(*) FROM listings l
                    JOIN documents d ON d.id = l.document_id
                    JOIN pages pg ON pg.id = d.page_id
                    WHERE l.place_id = p.id AND pg.state <> 'removed'
                      AND d.site_key = ANY(:sites)) AS listings
            FROM places p
            ORDER BY p.name_en
            """
        ),
        {"sites": sites},
    ).mappings()
    return [dict(row) for row in rows]
