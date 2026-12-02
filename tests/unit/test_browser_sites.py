"""Browser sites: their configuration, their queues, and what a page may request.

The browser itself is tested by the scenarios, against the JavaScript
catalogue of the test site.
"""

from pathlib import Path

import pytest
from pydantic import ValidationError

from crawler.core.browser_fetcher import failed_data_status
from crawler.core.robots import RobotsPolicy
from crawler.core.sites import Site, load_sites, queue_name
from crawler.worker.__main__ import worker_arguments
from crawler.worker.job import _allowed_for_page

CONFIG = load_sites(Path(__file__).resolve().parents[2] / "config" / "sites.yaml")
UA = "test-crawler/1.0"


def site(**values) -> Site:
    base = {
        "name": "A site",
        "fetcher": "browser",
        "allowed_hosts": ["example.test"],
        "start_urls": ["https://example.test/list"],
        "render": {
            "list": {"wait_for": ".card"},
            "listing": {"wait_for": ".price", "filled": [".price"]},
        },
    }
    base.update(values)
    return Site.model_validate(base)


def test_a_browser_site_must_say_what_proves_rendering_for_each_page_type():
    with pytest.raises(ValidationError, match="render rule for: listing"):
        site(render={"list": {"wait_for": ".card"}})


def test_a_static_site_cannot_have_render_rules():
    with pytest.raises(ValidationError, match="browser sites"):
        site(fetcher="http")


def test_the_render_proof_of_every_browser_site_names_the_data_not_the_frame():
    for key, entry in CONFIG.sites.items():
        if entry.fetcher != "browser" or not entry.start_urls:
            continue
        listing = entry.render["listing"]
        # Values that must not be empty: at least the price.
        assert listing.filled, key
        assert entry.render["list"].wait_for, key


def test_each_kind_of_worker_takes_only_the_queues_of_its_sites():
    browser = CONFIG.queue_names_for("browser")
    http = CONFIG.queue_names_for("http")

    assert queue_name("testsite_js") in browser
    assert queue_name("confidence") in browser
    assert queue_name("isold") in http and queue_name("pbm") in http
    assert not set(browser) & set(http)
    assert sorted(browser + http) == CONFIG.queue_names

    arguments = worker_arguments("host", browser)
    assert f"--queues={','.join(browser)}" in arguments
    assert "--concurrency=1" in arguments


def test_links_are_followed_from_list_pages_only():
    # The follow rules of every site apply to list pages. Listing pages
    # have no follow rules at all ("similar properties" are never followed).
    for key, entry in CONFIG.sites.items():
        assert all(rule.to in ("list", "listing") for rule in entry.follow), key


@pytest.mark.parametrize(
    ("status", "failed"),
    [
        (200, False),
        (304, False),
        (404, False),
        (429, True),
        (503, True),
        (401, True),
        (403, True),
        (500, True),
    ],
)
def test_which_answers_to_a_data_request_fail_the_page(status, failed):
    assert failed_data_status(status) is failed


def test_a_page_may_request_only_what_robots_txt_allows():
    origin = "https://example.test"
    data = "https://data.example.test"
    own = RobotsPolicy("rules", "User-agent: *\nDisallow: /private/\n")
    policies = {data: RobotsPolicy("rules", "User-agent: *\nDisallow: /admin/\n")}

    def allowed(url):
        return _allowed_for_page(url, origin, own, policies, UA)

    assert allowed("https://example.test/static/app.js")
    assert not allowed("https://example.test/private/data.json")
    assert allowed("https://data.example.test/api/properties?page=1")
    assert not allowed("https://data.example.test/admin/users")
    # A host whose robots.txt was not read is never asked.
    assert not allowed("https://other.example.test/anything")
