"""The latest failed requests of a crawl."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from crawler.core import models as m


def recent_errors(session: Session, crawl_id: int, limit: int = 20) -> list[dict[str, Any]]:
    """The latest requests of a crawl that failed or were refused."""
    rows = session.scalars(
        select(m.Fetch)
        .where(
            m.Fetch.crawl_id == crawl_id,
            m.Fetch.purpose == "page",
            (m.Fetch.error.is_not(None)) | (m.Fetch.status_code >= 400),
        )
        .order_by(m.Fetch.fetched_at.desc())
        .limit(limit)
    )
    return [
        {
            "url": row.url,
            "status_code": row.status_code,
            "error": row.error,
            "at": row.fetched_at,
            "purpose": row.purpose,
        }
        for row in rows
    ]
