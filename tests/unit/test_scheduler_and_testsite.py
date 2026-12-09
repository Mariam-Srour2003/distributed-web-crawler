import threading

import pytest
from fastapi.testclient import TestClient

from crawler.scheduler import engine, main
from crawler.testsite import app as testsite
from crawler.testsite.app import app as site_app


@pytest.fixture
def site():
    client = TestClient(site_app)
    client.post("/__reset")
    return client


# --- the scheduler loop (its steps are tested against a real database in
#     tests/scenarios) ---------------------------------------------------------


@pytest.fixture
def idle_scheduler(monkeypatch):
    calls = {"dispatch": 0, "retries": 0, "sweep": 0, "finish": 0}

    def count(name, value=0):
        def step(*_args, **_kwargs):
            calls[name] += 1
            return value

        return step

    monkeypatch.setattr(main, "Coordinator", lambda: object())
    monkeypatch.setattr(engine, "dispatch_pending", count("dispatch"))
    monkeypatch.setattr(engine, "release_due_retries", count("retries"))
    monkeypatch.setattr(engine, "sweep", count("sweep", {}))
    monkeypatch.setattr(engine, "fail_blocked_crawls", count("finish"))
    monkeypatch.setattr(engine, "finish_crawls", count("finish"))
    return calls


def test_the_scheduler_stops_when_asked(idle_scheduler):
    stop = threading.Event()
    stop.set()

    assert main.run(stop, publish=lambda *_: None) == 0
    assert idle_scheduler["dispatch"] == 0


def test_every_tick_publishes_and_releases_retries(idle_scheduler):
    ticks = main.run(threading.Event(), publish=lambda *_: None, max_ticks=1)

    assert ticks == 1
    assert idle_scheduler["dispatch"] == 1
    assert idle_scheduler["retries"] == 1
    assert idle_scheduler["sweep"] == 1


def test_a_failing_tick_does_not_stop_the_scheduler(idle_scheduler, monkeypatch):
    def broken(*_args, **_kwargs):
        raise RuntimeError("database is away")

    monkeypatch.setattr(engine, "dispatch_pending", broken)

    assert main.run(threading.Event(), publish=lambda *_: None, max_ticks=1) == 1


# --- the test site ------------------------------------------------------------


def test_the_large_catalogue_has_600_listings_on_24_pages(site):
    first = site.get("/bench/list?page=1", headers={"host": "bench.testsite"})
    last = site.get("/bench/list?page=24", headers={"host": "bench.testsite"})

    assert first.text.count('class="listing"') == 25
    assert last.text.count('class="listing"') == 25
    assert 'href="/bench/item/600"' in last.text
    assert first.text.count('class="page"') == 23


def test_the_large_catalogue_ends_with_a_404(site):
    assert site.get("/bench/list?page=25").status_code == 404
    assert site.get("/bench/item/601").status_code == 404


def test_the_looping_catalogue_repeats_its_last_page_and_always_links_on(site):
    last = site.get("/loop/list?page=6")
    past_the_end = site.get("/loop/list?page=9")

    assert last.text.count('class="listing"') == 5
    assert 'href="/loop/item/55"' in last.text
    assert past_the_end.status_code == 200
    assert past_the_end.text.count('class="listing"') == 5
    assert 'class="next" href="/loop/list?page=10"' in past_the_end.text


def test_each_host_has_its_own_robots_file(site):
    static = site.get("/robots.txt", headers={"host": "static.testsite:8000"})
    fail = site.get("/robots.txt", headers={"host": "fail.testsite:8000"})

    assert "Disallow: /private/" in static.text
    assert "Crawl-delay: 1" in static.text
    assert fail.status_code == 404


def test_redirects_are_not_followed_by_the_site_itself(site):
    moved = site.get("/static/moved", follow_redirects=False)
    private = site.get("/static/moved-to-private", follow_redirects=False)
    elsewhere = site.get("/static/moved-elsewhere", follow_redirects=False)

    assert (moved.status_code, moved.headers["location"]) == (301, "/static/item/4")
    assert private.headers["location"] == "/private/after-redirect"
    assert elsewhere.headers["location"].startswith("http://bench.testsite:8000/")
    assert site.get("/static/gone").status_code == 410


def test_throttling_stops_after_two_requests(site):
    answers = [site.get("/fail/throttle-twice") for _ in range(3)]

    assert [answer.status_code for answer in answers] == [429, 429, 200]
    assert answers[0].headers["retry-after"] == "2"


def test_the_unavailable_page_answers_the_second_time(site):
    assert [site.get("/fail/unavailable-once").status_code for _ in range(2)] == [503, 200]


def test_some_pages_never_work(site):
    assert [site.get("/fail/always").status_code for _ in range(3)] == [500, 500, 500]
    assert site.get("/fail/forbidden").status_code == 403


def test_the_first_two_requests_time_out(site, monkeypatch):
    slept = []

    async def no_sleep(seconds):
        slept.append(seconds)

    monkeypatch.setattr(testsite.asyncio, "sleep", no_sleep)

    for _ in range(3):
        assert site.get("/fail/timeout-twice").status_code == 200
    assert slept == [testsite.TIMEOUT_SLEEP_SECONDS, testsite.TIMEOUT_SLEEP_SECONDS]


def test_the_slow_page_takes_about_twelve_seconds(site, monkeypatch):
    slept = []

    async def no_sleep(seconds):
        slept.append(seconds)

    monkeypatch.setattr(testsite.asyncio, "sleep", no_sleep)

    assert site.get("/slow/item/1").status_code == 200
    assert slept == [12.0]


def test_the_site_logs_what_it_was_asked(site):
    site.get("/bench/item/1", headers={"host": "bench.testsite:8000", "user-agent": "tester"})
    site.get("/loop/item/1", headers={"host": "loop.testsite:8000"})

    everything = site.get("/__log").json()
    bench_only = site.get("/__log?host=bench.testsite").json()

    assert [entry["path"] for entry in everything] == ["/bench/item/1", "/loop/item/1"]
    assert len(bench_only) == 1
    assert bench_only[0]["user_agent"] == "tester"
    assert bench_only[0]["at"] > 0


def test_a_reset_clears_the_log_and_the_counters(site):
    site.get("/fail/unavailable-once")
    site.post("/__reset")

    assert site.get("/__log").json() == []
    assert site.get("/fail/unavailable-once").status_code == 503


def test_the_sweeper_gives_an_extract_job_its_own_longer_limit():
    """An extract job may run 480 s; a crawl task 120 s (plus the margin)."""
    from types import SimpleNamespace

    from crawler.core.settings import Settings
    from crawler.scheduler.engine import too_long

    settings = Settings()
    crawl = too_long(SimpleNamespace(), settings)
    answer = too_long(SimpleNamespace(kind="answer"), settings)
    extract = too_long(SimpleNamespace(kind="extract"), settings)
    assert crawl.total_seconds() == settings.task_hard_time_limit_seconds + 30
    # An answer is up to two model calls; the answer worker also runs the judge.
    assert answer.total_seconds() == settings.answer_hard_time_limit_seconds + 30
    assert too_long(SimpleNamespace(kind="judge"), settings) == answer
    assert too_long(SimpleNamespace(kind="index"), settings) == crawl
    assert extract.total_seconds() == settings.extract_hard_time_limit_seconds + 30
    assert extract > crawl
