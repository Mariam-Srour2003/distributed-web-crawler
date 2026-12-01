import pytest

from crawler.core.coordination import effective_rate
from crawler.core.settings import Settings


def test_the_default_margin_leaves_fifteen_percent():
    assert Settings().rate_safety_margin == 0.85


def test_the_margin_can_be_set_from_the_environment(monkeypatch):
    monkeypatch.setenv("RATE_SAFETY_MARGIN", "0.7")

    assert Settings().rate_safety_margin == 0.7


@pytest.mark.parametrize("margin", ["0", "-0.1", "1.5"])
def test_a_margin_that_is_not_a_share_is_refused(monkeypatch, margin):
    monkeypatch.setenv("RATE_SAFETY_MARGIN", margin)

    with pytest.raises(ValueError):
        Settings()


def test_we_always_go_slower_than_the_limit():
    # limit 4 pages per second: tokens come 0.294 s apart, not 0.250 s
    rate = effective_rate(4.0, None, 0.85)

    assert rate == pytest.approx(3.4)
    assert 1 / rate == pytest.approx(0.294, abs=0.001)
    assert 1 / rate > 1 / 4.0


def test_the_slower_of_our_rate_and_the_crawl_delay_wins():
    # our rate allows 20 per second; the site asks for one request every 2 s
    assert effective_rate(20.0, 2.0, 0.85) == pytest.approx(0.425)
    # our rate is the slower one
    assert effective_rate(0.33, 1.0, 0.85) == pytest.approx(0.2805)
    # a crawl delay of zero or none changes nothing
    assert effective_rate(5.0, 0, 0.85) == pytest.approx(4.25)
    assert effective_rate(5.0, None, 0.85) == pytest.approx(4.25)
