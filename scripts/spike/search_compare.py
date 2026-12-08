"""Throwaway: Phase 1 search on one database, 10 queries, printed as JSON.

Run once against `lr-dev` and once against the pgvector copy, then diff.
Read only: the session is set to read-only before any query.
"""

import json
import os

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from crawler.api.queries import ListingFilter, search

QUERIES = [
    "apartment Achrafieh",
    "office Badaro",
    "furnished studio LAU",
    "sea view Jounieh",
    "generator elevator",
    '"walking distance"',
    "shop -office",
    "شقة للإيجار",
    "الأشرفية",
    "RB141394",
]


def main() -> None:
    engine = create_engine(os.environ["DATABASE_URL"])
    out = {}
    with Session(engine) as session:
        session.execute(text("SET TRANSACTION READ ONLY"))
        for query in QUERIES:
            sites = ListingFilter(sites=["isold", "confidence", "pbm"])
            total, results = search(session, query, sites, limit=20, offset=0)
            out[query] = {"total": total, "results": results}
    print(json.dumps(out, ensure_ascii=False, sort_keys=True, default=str))


if __name__ == "__main__":
    main()
