import pytest

from crawler.core.urls import NotCrawlable, host_of, normalize_url, origin_of, url_hash


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # scheme and host are case-insensitive; the path is not
        ("HTTP://Example.COM/Listing/A", "http://example.com/Listing/A"),
        # default ports say nothing
        ("http://example.com:80/a", "http://example.com/a"),
        ("https://example.com:443/a", "https://example.com/a"),
        ("http://example.com:8000/a", "http://example.com:8000/a"),
        # a fragment never reaches the server
        ("https://example.com/a#photos", "https://example.com/a"),
        # an empty path is the root
        ("https://example.com", "https://example.com/"),
        # dot segments and doubled slashes
        ("https://example.com/a/./b/../c", "https://example.com/a/c"),
        ("https://example.com//a///b", "https://example.com/a/b"),
        # a trailing slash is kept: it can be a different page
        ("https://example.com/a/", "https://example.com/a/"),
        # a trailing dot on the host
        ("https://example.com./a", "https://example.com/a"),
    ],
)
def test_equivalent_urls_become_the_same_text(raw, expected):
    assert normalize_url(raw) == expected


def test_query_parameters_are_sorted():
    assert normalize_url("https://e.com/s?b=2&a=1") == "https://e.com/s?a=1&b=2"


def test_tracking_parameters_are_removed():
    url = "https://e.com/s?utm_source=x&page=2&fbclid=abc&gclid=1&UTM_Medium=y"

    assert normalize_url(url) == "https://e.com/s?page=2"


def test_only_the_listed_parameters_are_kept_when_a_site_lists_them():
    url = "https://e.com/all?sort=price&page=3&session=abc123"

    assert normalize_url(url, keep_params=["page"]) == "https://e.com/all?page=3"
    assert normalize_url(url, keep_params=[]) == "https://e.com/all"


def test_percent_encoding_is_made_uniform():
    # an encoded letter is decoded, a space is encoded, Arabic is encoded as UTF-8
    assert normalize_url("https://e.com/%61partment") == "https://e.com/apartment"
    assert normalize_url("https://e.com/a b") == "https://e.com/a%20b"
    assert normalize_url("https://e.com/شقة") == normalize_url("https://e.com/%D8%B4%D9%82%D8%A9")


def test_relative_links_are_resolved_against_the_page():
    base = "https://e.com/en/rent?page=2"

    assert normalize_url("../property/7", base=base) == "https://e.com/property/7"
    assert normalize_url("/en/property/7", base=base) == "https://e.com/en/property/7"
    assert normalize_url("?page=3", base=base) == "https://e.com/en/rent?page=3"
    assert normalize_url("//cdn.e.com/x", base=base) == "https://cdn.e.com/x"


@pytest.mark.parametrize(
    "link",
    ["mailto:someone@example.com", "tel:+123", "javascript:void(0)", "ftp://e.com/x", "", "#top"],
)
def test_links_that_are_not_web_pages_are_refused(link):
    with pytest.raises(NotCrawlable):
        normalize_url(link)


def test_normalizing_twice_changes_nothing():
    once = normalize_url("HTTPS://E.com:443/a/../b/?z=1&a=2&utm_campaign=x#frag")

    assert normalize_url(once) == once


def test_the_hash_identifies_the_normalized_url():
    first = url_hash(normalize_url("https://E.com/a?b=1&a=2"))
    second = url_hash(normalize_url("https://e.com/a?a=2&b=1#x"))

    assert first == second
    assert len(first) == 64
    assert first != url_hash(normalize_url("https://e.com/a?a=2&b=2"))


def test_host_and_origin():
    assert host_of("http://Bench.Testsite:8000/x") == "bench.testsite"
    assert origin_of("http://Bench.Testsite:8000/x?y=1") == "http://bench.testsite:8000"
