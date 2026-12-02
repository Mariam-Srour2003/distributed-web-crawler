"""Which links of a list page become tasks, and when pagination has ended."""

import hashlib
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from bs4 import BeautifulSoup

from crawler.core.sites import FollowRule, NextPage
from crawler.core.urls import NotCrawlable, host_of, normalize_url, url_hash


@dataclass
class DiscoveredLinks:
    """Links of one list page, already normalized and inside the site."""

    by_kind: dict[str, list[str]] = field(default_factory=dict)
    out_of_scope: list[str] = field(default_factory=list)
    # For each link: a hash of the text of its card on the list page.
    cards: dict[str, str] = field(default_factory=dict)
    # For each link: its visible text.
    texts: dict[str, str] = field(default_factory=dict)

    @property
    def listings(self) -> list[str]:
        return self.by_kind.get("listing", [])

    @property
    def lists(self) -> list[str]:
        return self.by_kind.get("list", [])

    @property
    def listings_fingerprint(self) -> str:
        """The same for two pages that show the same listings."""
        joined = "\n".join(sorted(url_hash(url) for url in self.listings))
        return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def discover_links(
    html: str,
    *,
    page_url: str,
    rules: list[FollowRule],
    allowed_hosts: list[str],
    keep_params: list[str] | None,
    card_selector: str | None = None,
) -> DiscoveredLinks:
    """Apply the site's follow rules to a page.

    Only links matched by a rule are returned: the crawl follows what the
    configuration names and nothing else.
    """
    soup = BeautifulSoup(html, "lxml")
    found = DiscoveredLinks()
    allowed = {host.lower() for host in allowed_hosts}
    cards = {id(card) for card in soup.select(card_selector)} if card_selector else set()

    for rule in rules:
        seen: set[str] = set()
        urls: list[str] = []
        for element in soup.select(rule.selector):
            href = element.get("href")
            if not isinstance(href, str) or not href.strip():
                continue
            try:
                url = normalize_url(href, base=page_url, keep_params=keep_params)
            except NotCrawlable:
                continue
            if host_of(url) not in allowed:
                found.out_of_scope.append(url)
                continue
            if url not in seen:
                seen.add(url)
                urls.append(url)
                found.texts[url] = " ".join(element.get_text(" ", strip=True).split())[:300]
                card = next(
                    (node for node in [element, *element.parents] if id(node) in cards), None
                )
                if card is not None:
                    text = " ".join(card.get_text(" ", strip=True).split())
                    found.cards[url] = hashlib.sha256(text.encode("utf-8")).hexdigest()
        found.by_kind.setdefault(rule.to, []).extend(urls)

    return found


def next_page_url(url: str, rule: NextPage) -> str | None:
    """The address of the list page after `url`, or None after the last allowed one."""
    parts = urlsplit(url)
    query = parse_qsl(parts.query, keep_blank_values=True)
    current = next((value for name, value in query if name == rule.param), "1")
    if not current.isdigit() or int(current) >= rule.max_page:
        return None
    following = str(int(current) + 1)
    if any(name == rule.param for name, _ in query):
        query = [(name, following if name == rule.param else value) for name, value in query]
    else:
        query.append((rule.param, following))
    return urlunsplit(parts._replace(query=urlencode(query)))


def pagination_has_ended(
    *,
    listings_on_page: int,
    new_listings: int,
    fingerprint: str,
    parent_fingerprint: str | None,
) -> str | None:
    """Return the reason pagination ends at this page, or None to go on.

    Some sites answer a page number past the end with the last page
    again, or with page 1, instead of a 404. Following "next" would then
    never stop. A list page ends the pagination when it brings nothing
    new.
    """
    if listings_on_page == 0:
        return "the page shows no listings"
    if parent_fingerprint is not None and fingerprint == parent_fingerprint:
        return "the page shows the same listings as the page that linked to it"
    if new_listings == 0:
        return "every listing on the page was already known"
    return None
