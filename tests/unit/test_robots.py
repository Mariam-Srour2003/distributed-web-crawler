import pytest

from crawler.core.robots import RobotsPolicy, policy_from_response

AGENT = "lebanon-rentals-crawler/0.1 (+https://example.org)"

RULES = """
User-agent: *
Disallow: /private/
Disallow: /search?*sort=
Disallow: /*.pdf$
Allow: /private/open/
Crawl-delay: 2

User-agent: badbot
Disallow: /
"""


def test_a_normal_file_allows_and_disallows_by_path():
    policy = policy_from_response(200, RULES)

    assert policy.status == "rules"
    assert policy.allows("https://e.com/listing/1", AGENT)
    assert not policy.allows("https://e.com/private/x", AGENT)


def test_the_longer_rule_wins():
    policy = policy_from_response(200, RULES)

    assert policy.allows("https://e.com/private/open/page", AGENT)


def test_wildcards_and_end_markers_are_understood():
    # Python's built-in parser gets these wrong; this is why protego is used.
    policy = policy_from_response(200, RULES)

    assert not policy.allows("https://e.com/search?q=flat&sort=price", AGENT)
    assert policy.allows("https://e.com/search?q=flat", AGENT)
    assert not policy.allows("https://e.com/files/plan.pdf", AGENT)
    assert policy.allows("https://e.com/files/plan.pdf.html", AGENT)


def test_rules_for_another_agent_do_not_apply_to_us():
    policy = policy_from_response(200, RULES)

    assert policy.allows("https://e.com/anything", AGENT)
    assert not policy.allows("https://e.com/anything", "badbot")


def test_the_crawl_delay_is_read():
    assert policy_from_response(200, RULES).crawl_delay(AGENT) == 2.0
    assert policy_from_response(200, "User-agent: *\nDisallow:").crawl_delay(AGENT) is None


def test_an_empty_disallow_allows_everything():
    policy = policy_from_response(200, "User-agent: *\nDisallow:\n")

    assert policy.allows("https://e.com/any/path", AGENT)


@pytest.mark.parametrize("status", [404, 410])
def test_no_file_means_everything_is_allowed(status):
    policy = policy_from_response(status, "<html>Not found</html>")

    assert policy.status == "allow_all"
    assert policy.allows("https://e.com/private/x", AGENT)


@pytest.mark.parametrize("status", [401, 403])
def test_a_refused_file_means_nothing_is_allowed(status):
    policy = policy_from_response(status, "")

    assert policy.status == "disallow_all"
    assert not policy.allows("https://e.com/", AGENT)


@pytest.mark.parametrize("status", [500, 502, 503, None])
def test_an_error_means_the_rules_are_unknown_and_nothing_is_fetched(status):
    policy = policy_from_response(status, "")

    assert policy.status == "unavailable"
    assert not policy.allows("https://e.com/", AGENT)


def test_a_policy_survives_the_cache():
    policy = policy_from_response(200, RULES)

    restored = RobotsPolicy.from_cache(policy.to_cache())

    assert restored == policy
    assert not restored.allows("https://e.com/private/x", AGENT)
