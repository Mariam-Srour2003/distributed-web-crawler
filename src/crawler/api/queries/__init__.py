"""What the API reads from the database.

Every query here reads the *current* version of each document: the
version whose number is `documents.current_version`. Removed listings
are left out unless they are asked for (data model, section 6).

A property that a site publishes in two languages is two documents
with one `variant_group`. The search and the rent comparison count it
once (decision D-059).

One module per area; this package keeps every name the API module had.
"""

from crawler.api.queries.common import (
    CURRENT,
    HEADLINE_OPTIONS,
    MARK_END,
    MARK_START,
    PROPERTY,
    SORTS,
    SUMMARY_COLUMNS,
    ListingFilter,
)
from crawler.api.queries.crawls import recent_errors
from crawler.api.queries.documents import (
    changed_fields,
    get_document,
    list_documents,
    list_versions,
    raw_page,
)
from crawler.api.queries.overview import overview
from crawler.api.queries.rents import RENT_LEVELS, list_places, rents
from crawler.api.queries.search import highlight, search

__all__ = [
    "CURRENT",
    "HEADLINE_OPTIONS",
    "MARK_END",
    "MARK_START",
    "PROPERTY",
    "RENT_LEVELS",
    "SORTS",
    "SUMMARY_COLUMNS",
    "ListingFilter",
    "changed_fields",
    "get_document",
    "highlight",
    "list_documents",
    "list_places",
    "list_versions",
    "overview",
    "raw_page",
    "recent_errors",
    "rents",
    "search",
]
