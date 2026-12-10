"""The endpoints behind a sign-in (architecture, section 10), one module per area.

Every endpoint here needs a token. Reading needs any role, the raw page
of a website included (its contact details are masked, D-072); starting
a crawl and everything about dead letters need the admin role.

Phase 2 adds its routers here (hybrid search, answers, the graph).
The order of `ROUTERS` is the order of the API's documentation.
"""

from crawler.api.routers import (
    auth,
    catalogue,
    crawling,
    dead_letters,
    documents,
    graph,
    rag,
    search,
)

ROUTERS = (
    auth.router,
    catalogue.router,
    crawling.router,
    dead_letters.router,
    documents.router,
    documents.raw,
    search.router,
    rag.router,
    graph.router,
)
