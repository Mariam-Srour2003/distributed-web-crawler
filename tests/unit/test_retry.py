import random
from datetime import UTC, datetime

import pytest

from crawler.core.retry import backoff_delay, classify, host_pause, parse_retry_after


@pytest.mark.parametrize(
    ("status", "verdict"),
    [
        (200, "ok"),
        (204, "ok"),
        (304, "not_modified"),
        (301, "redirect"),
        (302, "redirect"),
        (307, "redirect"),
        (308, "redirect"),
        (404, "missing"),
        (410, "missing"),
        (401, "refused"),
        (403, "refused"),
        (429, "throttled"),
        (503, "throttled"),
        (500, "retry"),
        (502, "retry"),
        (504, "retry"),
        (None, "retry"),
        (400, "client_error"),
        (405, "client_error"),
    ],
)
def test_every_answer_has_one_verdict(status, verdict):
    assert classify(status) == verdict


def test_refused_requests_are_a_verdict_of_their_own_and_never_a_retry():
    assert classify(401) != "retry"
    assert classify(403) != "retry"


def test_backoff_grows_and_is_capped():
    rng = random.Random(7)
    ceilings = [2, 4, 8, 16, 32, 64, 128, 256, 300, 300]

    for attempts, ceiling in enumerate(ceilings):
        delays = [backoff_delay(attempts, base=2, cap=300, rng=rng) for _ in range(200)]
        assert all(0 <= delay <= ceiling for delay in delays)
        # full jitter: the delays spread over the whole range
        assert max(delays) > 0.8 * ceiling
        assert min(delays) < 0.2 * ceiling


def test_backoff_is_random_so_workers_do_not_return_together():
    rng = random.Random(1)

    delays = {round(backoff_delay(3, base=2, cap=300, rng=rng), 6) for _ in range(50)}

    assert len(delays) > 40


def test_retry_after_in_seconds():
    assert parse_retry_after("120") == 120.0
    assert parse_retry_after(" 5 ") == 5.0
    assert parse_retry_after("0") == 0.0


def test_retry_after_as_a_date():
    now = datetime(2026, 12, 1, 10, 0, 0, tzinfo=UTC)

    assert parse_retry_after("Tue, 01 Dec 2026 10:00:30 GMT", now=now) == 30.0


def test_a_retry_after_date_in_the_past_means_no_wait():
    now = datetime(2026, 12, 1, 10, 0, 0, tzinfo=UTC)

    assert parse_retry_after("Tue, 01 Dec 2026 09:00:00 GMT", now=now) == 0.0


@pytest.mark.parametrize("value", [None, "", "   ", "soon", "-5", "1.5 minutes"])
def test_an_unreadable_retry_after_is_ignored(value):
    assert parse_retry_after(value) is None


def test_the_host_pause_honours_retry_after_up_to_the_cap():
    assert host_pause(30, fallback=4, cap=600) == 30
    assert host_pause(3600, fallback=4, cap=600) == 600
    assert host_pause(None, fallback=4, cap=600) == 4
    assert host_pause(0, fallback=4, cap=600) == 0
