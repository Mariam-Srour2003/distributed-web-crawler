"""The rate limit, throttling, retries and the dead-letter list."""

from statistics import mean

from sqlalchemy import select

from crawler.cli import wait_for_crawl
from crawler.core import models as m
from crawler.core.coordination import Coordinator
from crawler.core.crawls import list_dead_letters, retry_dead_letter
from crawler.core.db import session_scope
from crawler.core.settings import Settings, get_settings

# Requests that were already on their way when a 429 arrived cannot be
# called back. The whole-host pause is judged after this short moment.
IN_FLIGHT_SECONDS = 0.3


def test_the_rate_limit_is_shared_by_all_workers(system):
    # 62 requests, limit 4 pages per second, however many workers run.
    # Measured where it counts: in the website's own log of arrivals.
    rate = 4.0
    system.crawl("testsite_loop", rate=rate)

    log = system.log("loop.testsite")
    gaps = log.gaps()
    workers = system.coordinator.alive_workers()
    duration = log.entries[-1]["at"] - log.entries[0]["at"]
    observed = (len(log.entries) - 1) / duration

    print(
        f"\n{len(workers)} workers; {len(log.entries)} requests in {duration:.1f} s; "
        f"limit {rate:.2f}/s, observed {observed:.2f}/s; "
        f"gaps: min {min(gaps):.3f} s, mean {mean(gaps):.3f} s, limit {1 / rate:.3f} s"
    )
    assert len(workers) >= 2, "this scenario needs at least two workers to mean anything"
    assert len(log.entries) == 63
    # The bucket refills at 85% of the limit, so tokens are 0.294 s apart.
    # Arrival times also include network and scheduling jitter; the 15%
    # margin exists to absorb it. The assertions are the limit itself.
    assert observed <= rate
    assert min(gaps) >= 1 / rate, f"two requests arrived {min(gaps):.3f} s apart"


def test_failures_are_retried_and_hopeless_urls_reach_the_dead_letter_list(system):
    settings = get_settings()
    summary = system.crawl("testsite_fail", timeout=240)
    crawl_id = summary["id"]
    log = system.log("fail.testsite")
    paths = log.paths()

    assert summary["status"] == "completed"

    # Answers at once.
    assert system.task_for(crawl_id, "/fail/ok").outcome == "stored"

    # Times out twice, then answers: two failed attempts, then stored.
    timeouts = system.task_for(crawl_id, "/fail/timeout-twice")
    fetches = system.fetches(timeouts.id)
    assert (timeouts.state, timeouts.outcome, timeouts.attempts) == ("done", "stored", 2)
    assert [fetch.status_code for fetch in fetches] == [None, None, 200]
    assert all("timeout" in fetch.error for fetch in fetches[:2])
    assert paths["/fail/timeout-twice"] == 3

    # 503 once, then 200.
    unavailable = system.task_for(crawl_id, "/fail/unavailable-once")
    assert (unavailable.state, unavailable.outcome) == ("done", "stored")
    assert [fetch.status_code for fetch in system.fetches(unavailable.id)] == [503, 200]

    # 429 with Retry-After twice, then 200.
    throttled = system.task_for(crawl_id, "/fail/throttle-twice")
    assert (throttled.state, throttled.outcome) == ("done", "stored")
    assert [fetch.status_code for fetch in system.fetches(throttled.id)] == [429, 429, 200]

    # A URL that always fails: N attempts, then the dead-letter list.
    always = system.task_for(crawl_id, "/fail/always")
    assert always.state == "dead"
    assert always.attempts == settings.max_attempts
    assert paths["/fail/always"] == settings.max_attempts

    # 403 is never retried: one request, then the dead-letter list.
    forbidden = system.task_for(crawl_id, "/fail/forbidden")
    assert forbidden.state == "dead"
    assert paths["/fail/forbidden"] == 1
    assert len(system.fetches(forbidden.id)) == 1

    letters = {letter["url"].split(":8000")[1]: letter for letter in list_dead_letters(crawl_id)}
    assert set(letters) == {"/fail/always", "/fail/forbidden"}
    assert "HTTP 500" in letters["/fail/always"]["last_error"]
    assert letters["/fail/always"]["attempts"] == settings.max_attempts
    assert "HTTP 403" in letters["/fail/forbidden"]["last_error"]
    assert "never retried" in letters["/fail/forbidden"]["last_error"]


def test_a_429_pauses_the_whole_host_for_every_worker(system):
    system.crawl("testsite_fail", timeout=240)
    log = system.log("fail.testsite")
    arrivals = [entry["at"] for entry in log.entries]

    # The first two requests to this page were answered 429, Retry-After: 2.
    for throttled_at in log.times_of("/fail/throttle-twice")[:2]:
        during_pause = [
            at - throttled_at
            for at in arrivals
            if throttled_at + IN_FLIGHT_SECONDS < at < throttled_at + 2.0
        ]
        assert during_pause == [], (
            f"requests reached the paused host {during_pause} s after a 429 with Retry-After: 2"
        )


def test_an_admin_can_retry_a_dead_letter(system):
    summary = system.crawl("testsite_fail", timeout=240)
    crawl_id = summary["id"]
    letter = next(
        letter for letter in list_dead_letters(crawl_id) if letter["url"].endswith("/fail/always")
    )
    requests_before = system.log("fail.testsite").paths()["/fail/always"]

    task_id = retry_dead_letter(letter["id"], by="scenario")
    after = wait_for_crawl(crawl_id, 180)

    assert after["status"] == "completed"
    # It was really tried again, failed again, and is back in the list
    # as a second entry. The first entry is kept, marked as retried.
    settings = get_settings()
    assert (
        system.log("fail.testsite").paths()["/fail/always"]
        == requests_before + settings.max_attempts
    )
    letters = [entry for entry in list_dead_letters(crawl_id) if entry["task_id"] == task_id]
    assert [(entry["death_no"], entry["status"]) for entry in letters] == [
        (1, "retried"),
        (2, "open"),
    ]
    # The fetch records of both rounds are all there: nothing collided.
    assert len(system.fetches(task_id)) == 2 * settings.max_attempts


def test_the_circuit_breaker_opens_closes_and_lets_one_probe_through():
    # Its own settings, so that this test does not wait a minute.
    settings = Settings(breaker_failures=3, breaker_window_seconds=30, breaker_cooldown_seconds=2)
    coordinator = Coordinator(settings=settings)
    origin = "http://breaker.scenario:8000"
    for key in coordinator.redis.scan_iter("breaker:*breaker.scenario*"):
        coordinator.redis.delete(key)

    # Closed: requests pass. Two failures are not enough to open it.
    assert coordinator.breaker_check(origin).allowed
    assert coordinator.breaker_failure(origin) is False
    assert coordinator.breaker_failure(origin) is False
    assert coordinator.breaker_check(origin).allowed

    # The third failure opens it: nobody may send for the cool-down.
    assert coordinator.breaker_failure(origin) is True
    decision = coordinator.breaker_check(origin)
    assert decision.allowed is False
    assert 0 < decision.wait_seconds <= 2
    assert coordinator.breaker_opens(origin) == 1

    # After the cool-down exactly one worker gets the probe.
    coordinator.redis.delete(f"breaker:open:{origin}")  # the cool-down is over
    first = coordinator.breaker_check(origin)
    second = coordinator.breaker_check(origin)
    assert (first.allowed, first.probe) == (True, True)
    assert second.allowed is False

    # The probe fails: open again, and the count of openings in a row grows.
    assert coordinator.breaker_failure(origin) is True
    assert coordinator.breaker_opens(origin) == 2

    # The next probe succeeds: closed, and the count is forgotten.
    coordinator.redis.delete(f"breaker:open:{origin}")
    assert coordinator.breaker_check(origin).probe is True
    coordinator.breaker_success(origin)
    assert coordinator.breaker_opens(origin) == 0
    assert coordinator.breaker_check(origin) == coordinator.breaker_check(origin)
    assert coordinator.breaker_check(origin).allowed


def test_a_host_pause_is_never_shortened():
    coordinator = Coordinator()
    origin = "http://pause.scenario:8000"
    coordinator.redis.delete(f"pause:{origin}")

    coordinator.pause_host(origin, 5)
    coordinator.pause_host(origin, 1)

    assert 4 < coordinator.host_pause_remaining(origin) <= 5
    coordinator.redis.delete(f"pause:{origin}")


def test_fetch_records_keep_what_was_asked_and_answered(system):
    summary = system.crawl("testsite_loop")

    with session_scope() as session:
        fetch = session.scalars(
            select(m.Fetch)
            .where(m.Fetch.crawl_id == summary["id"], m.Fetch.purpose == "page")
            .limit(1)
        ).one()
        body = session.get(m.RawBody, fetch.body_hash)

    assert fetch.status_code == 200
    assert fetch.request_headers["User-Agent"] == get_settings().user_agent
    assert "content-type" in fetch.response_headers
    assert fetch.fetched_at is not None
    assert fetch.duration_ms >= 0
    assert body is not None
    assert body.size > 0
