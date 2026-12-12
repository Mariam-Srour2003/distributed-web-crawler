"""What is stored, in a few numbers: the Home page of the UI (P18).

Read-only and aggregate: counts and names of sites, districts and the
graph. Nothing from a listing's text, so no contact detail can be in it.
"""

from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

# The districts shown on the Home page.
TOP_DISTRICTS = 10

# Edges of the optional link layer (D-126), counted apart from the ten types.
LINK_EDGE_TYPES = ("CO_LISTED",)


def overview(
    session: Session, sites: list[str], site_names: dict[str, str], setting: str
) -> dict[str, Any]:
    """Counts of what is stored, for the real sites."""
    by_site = dict(
        session.execute(
            text(
                """
                SELECT d.site_key, count(*)
                FROM documents d JOIN pages pg ON pg.id = d.page_id
                WHERE pg.state <> 'removed' AND d.current_version > 0
                  AND d.site_key = ANY(:sites)
                GROUP BY d.site_key
                """
            ),
            {"sites": sites},
        ).all()
    )
    # A listing counts for its district when its place is the district or
    # a locality inside it.
    districts = session.execute(
        text(
            """
            SELECT dist.id, dist.name_en, dist.name_ar, count(*) AS listings
            FROM listings l
            JOIN documents d ON d.id = l.document_id
            JOIN pages pg ON pg.id = d.page_id
            JOIN places p ON p.id = l.place_id
            JOIN places dist ON dist.id = CASE WHEN p.level = 'district' THEN p.id
                                               ELSE p.parent_id END
            WHERE pg.state <> 'removed' AND d.site_key = ANY(:sites)
              AND p.level IN ('district', 'locality') AND dist.level = 'district'
            GROUP BY dist.id, dist.name_en, dist.name_ar
            ORDER BY listings DESC, dist.name_en
            LIMIT :top
            """
        ),
        {"sites": sites, "top": TOP_DISTRICTS},
    ).mappings()
    passages = session.execute(
        text(
            "SELECT count(*) FROM chunks WHERE active AND setting = :setting "
            "AND site_key = ANY(:sites)"
        ),
        {"setting": setting, "sites": sites},
    ).scalar_one()
    nodes = dict(
        session.execute(
            text("SELECT type, count(*) FROM kg_nodes WHERE merged_into IS NULL GROUP BY type")
        ).all()
    )
    edges = dict(session.execute(text("SELECT type, count(*) FROM kg_edges GROUP BY type")).all())
    # The landmark with most edges: the Home page draws its neighbourhood.
    featured = (
        session.execute(
            text(
                """
                SELECT n.id, n.name
                FROM kg_nodes n
                JOIN kg_edges e ON n.id IN (e.source_id, e.target_id)
                WHERE n.type = 'Landmark' AND n.merged_into IS NULL
                  AND e.type <> ALL(:link_types)
                GROUP BY n.id, n.name
                ORDER BY count(*) DESC, n.name
                LIMIT 1
                """
            ),
            {"link_types": list(LINK_EDGE_TYPES)},
        )
        .mappings()
        .first()
    )
    last_crawl = session.execute(
        text(
            "SELECT max(finished_at) FROM crawls WHERE status = 'completed' "
            "AND site_key = ANY(:sites)"
        ),
        {"sites": sites},
    ).scalar_one()
    return {
        "listings": sum(by_site.values()),
        "sites": [
            {"key": key, "name": site_names.get(key, key), "listings": by_site.get(key, 0)}
            for key in sites
        ],
        "districts": [dict(row) for row in districts],
        "passages": passages,
        "passage_setting": setting,
        "graph_nodes": sum(nodes.values()),
        "graph_edges": sum(n for kind, n in edges.items() if kind not in LINK_EDGE_TYPES),
        "graph_link_edges": sum(n for kind, n in edges.items() if kind in LINK_EDGE_TYPES),
        "landmarks": nodes.get("Landmark", 0),
        "projects": nodes.get("Project", 0),
        "featured_landmark": dict(featured) if featured else None,
        "last_crawl_at": last_crawl,
    }
