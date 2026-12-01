"""A site that answers a missing listing with a redirect to one page."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from crawler.core.sites import load_sites
from crawler.worker.job import _redirects_to_not_found

SITES = load_sites(Path(__file__).resolve().parents[2] / "config" / "sites.yaml").sites
URL = "https://pbm-leb.com/en/property/10000001"


def answer(location):
    headers = {"location": location} if location else {}
    return SimpleNamespace(headers=headers, status_code=302)


def task(kind="listing"):
    return SimpleNamespace(kind=kind, url=URL)


@pytest.mark.parametrize("location", ["/not-found", "/not-found/", "https://pbm-leb.com/not-found"])
def test_a_redirect_to_the_not_found_page_means_the_listing_is_gone(location):
    assert _redirects_to_not_found(task(), SITES["pbm"], answer(location))


@pytest.mark.parametrize("location", ["/en/property/87602739", "/en/rent", None])
def test_any_other_redirect_is_followed_as_usual(location):
    assert not _redirects_to_not_found(task(), SITES["pbm"], answer(location))


def test_the_rule_applies_to_listings_of_sites_that_declare_it():
    assert not _redirects_to_not_found(task("list"), SITES["pbm"], answer("/not-found"))
    assert not _redirects_to_not_found(task(), SITES["isold"], answer("/not-found"))
