from crawler.core.links import discover_links, pagination_has_ended
from crawler.core.sites import FollowRule

RULES = [
    FollowRule(selector="a.listing", to="listing"),
    FollowRule(selector="a.next", to="list"),
]

PAGE = """
<html><body>
  <nav><a href="/about">About</a></nav>
  <a class="listing" href="/item/1">One</a>
  <a class="listing" href="/item/2?utm_source=home">Two</a>
  <a class="listing" href="/item/1#photos">One again</a>
  <a class="listing" href="https://elsewhere.example/item/9">Elsewhere</a>
  <a class="listing" href="mailto:agent@example.com">Mail</a>
  <a class="listing" href="tel:+96170000000">Call</a>
  <a class="listing">No href</a>
  <section class="similar"><a href="/item/77">Similar property</a></section>
  <a class="next" href="?page=3">Next</a>
</body></html>
"""


def discover(html=PAGE):
    return discover_links(
        html,
        page_url="http://shop.test/list?page=2",
        rules=RULES,
        allowed_hosts=["shop.test"],
        keep_params=["page"],
    )


def test_only_links_matched_by_a_rule_are_returned():
    found = discover()

    assert found.listings == ["http://shop.test/item/1", "http://shop.test/item/2"]
    assert found.lists == ["http://shop.test/list?page=3"]


def test_links_the_rules_do_not_name_are_not_followed():
    found = discover()
    everything = found.listings + found.lists

    assert "http://shop.test/about" not in everything
    assert "http://shop.test/item/77" not in everything  # "similar properties"


def test_links_to_other_hosts_are_out_of_scope():
    found = discover()

    assert found.out_of_scope == ["https://elsewhere.example/item/9"]


def test_contact_links_never_become_tasks():
    found = discover()

    assert not any("mailto" in url or "tel" in url for url in found.listings)


def test_two_pages_with_the_same_listings_have_the_same_fingerprint():
    same_listings_other_order = """
      <a class="listing" href="/item/2">Two</a>
      <a class="listing" href="/item/1">One</a>
      <a class="next" href="?page=99">Next</a>
    """

    assert (
        discover().listings_fingerprint == discover(same_listings_other_order).listings_fingerprint
    )


def test_pagination_goes_on_while_pages_bring_new_listings():
    assert (
        pagination_has_ended(
            listings_on_page=10, new_listings=10, fingerprint="b", parent_fingerprint="a"
        )
        is None
    )
    # a page may repeat some listings of the page before it
    assert (
        pagination_has_ended(
            listings_on_page=10, new_listings=3, fingerprint="b", parent_fingerprint="a"
        )
        is None
    )


def test_pagination_ends_on_an_empty_page():
    reason = pagination_has_ended(
        listings_on_page=0, new_listings=0, fingerprint="x", parent_fingerprint="a"
    )

    assert reason == "the page shows no listings"


def test_pagination_ends_when_the_site_repeats_the_previous_page():
    reason = pagination_has_ended(
        listings_on_page=10, new_listings=0, fingerprint="a", parent_fingerprint="a"
    )

    assert reason == "the page shows the same listings as the page that linked to it"


def test_pagination_ends_when_a_page_brings_nothing_new():
    # for example a site that answers a page past the end with page 1
    reason = pagination_has_ended(
        listings_on_page=10, new_listings=0, fingerprint="first", parent_fingerprint="last"
    )

    assert reason == "every listing on the page was already known"


def test_the_first_page_has_no_parent_and_is_not_an_end():
    assert (
        pagination_has_ended(
            listings_on_page=10, new_listings=10, fingerprint="a", parent_fingerprint=None
        )
        is None
    )
