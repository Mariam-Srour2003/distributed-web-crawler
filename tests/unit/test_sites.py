from pathlib import Path

import pytest
from pydantic import ValidationError

from crawler.core.sites import Site, SitesConfig, load_sites

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_the_shipped_configuration_is_valid():
    config = load_sites(REPO_ROOT / "config" / "sites.yaml")

    assert {"isold", "confidence", "pbm"} <= set(config.sites)
    assert all(
        key.startswith("testsite_") for key in set(config.sites) - {"isold", "confidence", "pbm"}
    )
    assert config.sites["confidence"].fetcher == "browser"
    assert config.sites["isold"].fetcher == "http"


def test_each_site_gets_its_own_queue():
    config = load_sites(REPO_ROOT / "config" / "sites.yaml")

    assert config.queue_names == [f"site.{key}" for key in sorted(config.sites)]
    assert "site.isold" in config.queue_names
    assert len(set(config.queue_names)) == len(config.sites)


def test_an_unknown_fetcher_is_rejected():
    with pytest.raises(ValidationError):
        SitesConfig.model_validate(
            {"sites": {"x": {"name": "X", "fetcher": "magic", "allowed_hosts": ["x.test"]}}}
        )


def test_an_unknown_key_is_rejected_so_typos_do_not_pass_silently():
    with pytest.raises(ValidationError):
        SitesConfig.model_validate(
            {
                "sites": {
                    "x": {
                        "name": "X",
                        "fetcher": "http",
                        "allowed_hosts": ["x.test"],
                        "alowed_hosts": ["typo.test"],
                    }
                }
            }
        )


@pytest.mark.parametrize("key", ["Has-Dash", "UPPER", "with space"])
def test_site_keys_must_be_simple(key):
    with pytest.raises(ValidationError):
        SitesConfig.model_validate(
            {"sites": {key: {"name": "X", "fetcher": "http", "allowed_hosts": ["x.test"]}}}
        )


def test_a_site_needs_at_least_one_host():
    with pytest.raises(ValidationError):
        SitesConfig.model_validate(
            {"sites": {"x": {"name": "X", "fetcher": "http", "allowed_hosts": []}}}
        )


def test_every_test_site_entry_can_be_crawled():
    config = load_sites(REPO_ROOT / "config" / "sites.yaml")

    for key, site in config.sites.items():
        if key.startswith("testsite_"):
            assert site.start_urls, key
            assert any(rule.to == "listing" for rule in site.follow), key


def test_a_follow_rule_must_name_a_known_page_kind():
    with pytest.raises(ValidationError):
        SitesConfig.model_validate(
            {
                "sites": {
                    "x": {
                        "name": "X",
                        "fetcher": "http",
                        "allowed_hosts": ["x.test"],
                        "follow": [{"selector": "a", "to": "everything"}],
                    }
                }
            }
        )


def test_a_rate_must_be_positive():
    with pytest.raises(ValidationError):
        SitesConfig.model_validate(
            {
                "sites": {
                    "x": {
                        "name": "X",
                        "fetcher": "http",
                        "allowed_hosts": ["x.test"],
                        "rate": {"pages_per_second": 0},
                    }
                }
            }
        )


def test_every_site_has_a_depth_limit_that_today_s_crawls_stay_within():
    sites = load_sites(REPO_ROOT / "config" / "sites.yaml").sites

    # List pages have depth 0 and listings depth 1: the real sites need 1.
    for key in ("isold", "confidence", "pbm"):
        assert sites[key].max_depth >= 1, key
    assert sites["testsite_shallow"].max_depth == 0
    assert Site.model_fields["max_depth"].default == 2


def test_a_negative_depth_limit_is_refused():
    with pytest.raises(ValidationError):
        Site(name="x", fetcher="http", allowed_hosts=["x.test"], max_depth=-1)
