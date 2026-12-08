"""The site configuration file.

All knowledge about a website lives here, not in code: where the crawl
starts, how fast it may go, and which links it follows from which kind
of page (architecture, section 8.6). The extraction rules are added
with the storage phase.
"""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

QUEUE_PREFIX = "site."

PageKind = Literal["list", "listing"]


class FollowRule(BaseModel):
    """Links matched by `selector` become tasks of kind `to`."""

    model_config = ConfigDict(extra="forbid")

    selector: str = Field(min_length=1)
    to: PageKind


class NextPage(BaseModel):
    """Pagination without links: the next list page is the same address
    with one query parameter increased by one.

    Used when a site paginates with buttons that are not links. The
    crawl still stops by the usual rule: a list page that brings no new
    listing ends the pagination.
    """

    model_config = ConfigDict(extra="forbid")

    param: str = Field(min_length=1)
    max_page: int = Field(ge=1)


class Rate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pages_per_second: float = Field(gt=0)


class Limits(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_pages: int = Field(gt=0)


class DetailsRule(BaseModel):
    """A block of label and value pairs, such as "Bedrooms: 3".

    `rows` selects one element per pair. With `label` and `value`, those
    selectors are read inside each row. Without them the row's text is
    split at its first colon.
    """

    model_config = ConfigDict(extra="forbid")

    rows: str = Field(min_length=1)
    label: str | None = None
    # Read the label from this attribute of the label element instead of
    # its text: an icon whose `alt` says "bedrooms icon".
    label_attr: str | None = None
    value: str | None = None
    title: str | None = None


class ReferenceRule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    selector: str = Field(min_length=1)
    pattern: str = Field(min_length=1)  # a regular expression with one group


class LocationRule(BaseModel):
    """Where the page states its location, from the broad place to the narrow one."""

    model_config = ConfigDict(extra="forbid")

    selector: str = Field(min_length=1)
    skip_first: int = Field(default=0, ge=0)
    skip_last: int = Field(default=0, ge=0)
    # A text to cut out of each part, as a regular expression.
    strip: str | None = None


class TitleLocationRule(BaseModel):
    """The location, when the title states it: "Office for rent in Beirut , Hamra"."""

    model_config = ConfigDict(extra="forbid")

    pattern: str = Field(min_length=1)  # a regular expression with one group
    # The title names the broad place first ("Beirut , Hamra").
    broad_first: bool = False


class LanguageVariants(BaseModel):
    """Other language versions of a listing, found through hreflang links."""

    model_config = ConfigDict(extra="forbid")

    allow: list[str] = Field(min_length=1)
    limit: int = Field(default=100, ge=1)


class RenderRule(BaseModel):
    """When a page loaded in the browser counts as rendered (browser sites)."""

    model_config = ConfigDict(extra="forbid")

    # An element that holds the data of the page, not its frame: a
    # listing card on a list page, the price on a listing page.
    wait_for: str = Field(min_length=1)
    # Elements that must exist and must not be empty: price, area, rooms.
    filled: list[str] = Field(default_factory=list)
    # What the site shows for a listing that does not exist.
    not_found: str | None = None
    # Answers of the page's own data request that mean "this listing
    # does not exist", for sites that then leave the frame empty.
    data_missing_statuses: list[int] = Field(default_factory=list)
    timeout_seconds: float = Field(default=30.0, gt=0, le=60)


class ExtractConfig(BaseModel):
    """How a listing page of one site is read. Selectors and rules only."""

    model_config = ConfigDict(extra="forbid")

    # The parts of the page that are the listing, in reading order.
    roots: list[str] = Field(min_length=1)
    # Parts inside the roots that are not content: forms, share buttons.
    drop: list[str] = Field(default_factory=list)
    # Elements that are headings or paragraphs by their role but not by
    # their tag: a site built of <div> only.
    headings: list[str] = Field(default_factory=list)
    paragraphs: list[str] = Field(default_factory=list)
    title: list[str] = Field(min_length=1)
    # Price labels, in order of preference. One that states a period wins.
    price: list[str] = Field(default_factory=list)
    # If this selector matches, the property is also offered for sale.
    also_for_sale_when: str | None = None
    details: list[DetailsRule] = Field(default_factory=list)
    # Which labels of the details mean which field.
    labels: dict[str, list[str]] = Field(default_factory=dict)
    reference: ReferenceRule | None = None
    location: LocationRule | None = None
    location_from_title: TitleLocationRule | None = None
    # A page that shows one of these is "not found", whatever its status.
    not_found_selectors: list[str] = Field(default_factory=list)
    not_found_texts: list[str] = Field(default_factory=list)
    # Paths a site redirects to instead of answering 404.
    not_found_redirects: list[str] = Field(default_factory=list)
    # Values that change without the listing changing: kept, not hashed.
    volatile_fields: list[str] = Field(default_factory=lambda: ["date_modified"])


class IndexConfig(BaseModel):
    """How a site's documents are indexed for retrieval (Phase 2, D-081).

    `boilerplate`: paragraphs repeated on most pages of the site (contact
    line, fees, office address, breadcrumb), as regular expressions
    matched at the start of a block's text. They are left out of the
    chunks; the stored versions keep them.
    """

    model_config = ConfigDict(extra="forbid")

    boilerplate: list[str] = Field(default_factory=list)


class Site(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    fetcher: Literal["http", "browser"]
    # A catalogue of the local test site. Its documents stay out of
    # the search and the rent comparison unless the site is asked for.
    test: bool = False
    allowed_hosts: list[str] = Field(min_length=1)

    # Everything below is needed to crawl. A site without start URLs is
    # known to the system but cannot be crawled yet.
    start_urls: list[str] = Field(default_factory=list)
    rate: Rate = Rate(pages_per_second=0.33)
    limits: Limits = Limits(max_pages=1000)
    # How many links away from a start URL a page may be. A list page and
    # the pages of its pagination have depth 0 (they are siblings, not
    # children); a listing found on them has depth 1; a redirect or a
    # language version keeps the depth of the page it came from. 2 leaves
    # one level of margin over every crawl so far (decision D-073).
    max_depth: int = Field(default=2, ge=0)
    timeout_seconds: float = Field(default=10.0, gt=0)
    keep_query_params: list[str] | None = None
    # Links are followed from list pages only, through these rules.
    # Links on listing pages are never followed.
    follow: list[FollowRule] = Field(default_factory=list)
    next_page: NextPage | None = None
    # The element around a listing link on a list page. Its text is
    # hashed; an incremental crawl fetches a listing again only when its
    # card changed.
    card_selector: str | None = None
    # Values that the list states for every listing found from it.
    carry: dict[str, str] = Field(default_factory=dict)
    # Send If-None-Match / If-Modified-Since for listing pages.
    conditional_requests: bool = False
    language_variants: LanguageVariants | None = None
    extract: ExtractConfig | None = None
    # Present: the site's documents are chunked and embedded. A test site
    # is indexed only when the settings say so (index_test_sites).
    index: IndexConfig | None = None
    # Browser sites only. The rule per page type ("list", "listing").
    render: dict[Literal["list", "listing"], RenderRule] = Field(default_factory=dict)
    # Hosts the page itself reads its data from. The crawler never calls
    # them; the browser may, after their robots.txt was read.
    page_request_hosts: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def browser_sites_prove_rendering(self) -> "Site":
        if self.fetcher == "browser" and self.start_urls:
            missing = [kind for kind in ("list", "listing") if kind not in self.render]
            if missing:
                raise ValueError(f"a browser site needs a render rule for: {', '.join(missing)}")
        if self.fetcher == "http" and (self.render or self.page_request_hosts):
            raise ValueError("render rules and page_request_hosts are for browser sites")
        return self


class SitesConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sites: dict[str, Site] = Field(min_length=1)

    @field_validator("sites")
    @classmethod
    def keys_are_simple(cls, sites: dict[str, Site]) -> dict[str, Site]:
        for key in sites:
            if not key.replace("_", "").isalnum() or key != key.lower():
                raise ValueError(f"site key {key!r} must be lower-case letters, digits or '_'")
        return sites

    @property
    def queue_names(self) -> list[str]:
        """One queue per site, so a slow site cannot hold up the others."""
        return [queue_name(key) for key in sorted(self.sites)]

    def queue_names_for(self, fetcher: str) -> list[str]:
        """The queues of the sites that one kind of worker can fetch."""
        return [
            queue_name(key) for key, site in sorted(self.sites.items()) if site.fetcher == fetcher
        ]


def queue_name(site_key: str) -> str:
    return f"{QUEUE_PREFIX}{site_key}"


def load_sites(path: str | Path) -> SitesConfig:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return SitesConfig.model_validate(raw)
