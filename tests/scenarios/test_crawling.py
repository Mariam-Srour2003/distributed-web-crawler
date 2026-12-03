"""Crawls of the test site, judged by the test site's own request log."""

from sqlalchemy import func, select

from crawler.core import models as m
from crawler.core.db import session_scope
from crawler.core.settings import get_settings


def test_every_page_of_a_large_catalogue_is_fetched_exactly_once(system):
    summary = system.crawl("testsite_bench")

    assert summary["status"] == "completed"
    assert summary["complete"] is True
    assert summary["by_kind"] == {"list": 24, "listing": 600}
    assert summary["by_state"] == {"done": 624}
    assert summary["by_outcome"] == {"stored": 624}

    # What the website saw: every page once, robots.txt once, nothing else.
    log = system.log("bench.testsite")
    paths = log.paths()
    assert paths.pop("/robots.txt") == 1
    assert len(paths) == 624
    assert set(paths.values()) == {1}, {p: n for p, n in paths.items() if n != 1}
    assert log.user_agents() == {get_settings().user_agent}

    # What was stored: one fetch per page, one page row per URL, and the
    # seen set holds exactly the URLs whose result was committed.
    with session_scope() as session:
        page_fetches = session.scalar(
            select(func.count())
            .select_from(m.Fetch)
            .where(m.Fetch.crawl_id == summary["id"], m.Fetch.purpose == "page")
        )
        robots_fetches = session.scalar(
            select(func.count())
            .select_from(m.Fetch)
            .where(m.Fetch.crawl_id == summary["id"], m.Fetch.purpose == "robots")
        )
    assert page_fetches == 624
    assert robots_fetches == 1
    assert system.coordinator.seen_count(summary["id"]) == 624


def test_pagination_ends_when_the_site_repeats_its_last_page(system):
    # This catalogue never returns a 404 and always links to a next page.
    summary = system.crawl("testsite_loop")

    assert summary["status"] == "completed"
    assert summary["by_kind"] == {"list": 7, "listing": 55}

    # Pages 1 to 6 exist. Page 7 is the last page again: it is fetched,
    # recognised, and nothing after it is asked for.
    paths = system.log("loop.testsite").paths()
    list_pages = sorted(path for path in paths if path.startswith("/loop/list"))
    assert list_pages == [f"/loop/list?page={number}" for number in range(1, 8)]
    assert "/loop/list?page=8" not in paths

    last = system.task_for(summary["id"], "/loop/list?page=7")
    assert "pagination ended" in last.detail
    assert "same listings as the page that linked to it" in last.detail


def test_the_page_limit_stops_a_crawl_and_marks_it_incomplete(system):
    summary = system.crawl("testsite_bench", max_pages=40)

    assert summary["status"] == "completed"
    assert summary["capped"] is True
    assert summary["complete"] is False
    assert summary["by_state"]["done"] == 40
    assert summary["by_state"]["skipped"] > 0

    paths = system.log("bench.testsite").paths()
    paths.pop("/robots.txt")
    assert sum(paths.values()) == 40


def test_the_depth_limit_keeps_a_crawl_to_its_list_pages(system):
    # The large catalogue with max_depth 0: list pages have depth 0,
    # listings depth 1, so no listing may be requested.
    summary = system.crawl("testsite_shallow")

    assert summary["status"] == "completed"
    assert summary["by_kind"] == {"list": 24, "listing": 600}
    assert summary["by_state"] == {"done": 24, "skipped": 600}
    assert summary["by_outcome"]["too_deep"] == 600

    paths = system.log("bench.testsite").paths()
    paths.pop("/robots.txt", None)
    assert sum(paths.values()) == 24
    assert all(path.startswith("/bench/list") for path in paths)

    with session_scope() as session:
        deep = session.scalars(
            select(m.CrawlTask).where(
                m.CrawlTask.crawl_id == summary["id"], m.CrawlTask.kind == "listing"
            )
        ).all()
    assert {(task.depth, task.state, task.outcome) for task in deep} == {(1, m.SKIPPED, "too_deep")}


def test_robots_txt_redirects_and_removed_pages(system):
    summary = system.crawl("testsite_static")
    crawl_id = summary["id"]

    assert summary["status"] == "completed"
    outcome = {
        task.url.split(":8000")[1]: (task.state, task.outcome, task.detail)
        for task in system.tasks(crawl_id)
    }

    # Ordinary pages are stored.
    for path in ("/static/list", "/static/item/1", "/static/item/2", "/static/item/3"):
        assert outcome[path][:2] == ("done", "stored"), path

    # A redirect is not followed by the fetcher. Its target becomes a
    # task of its own, and is fetched like any page.
    assert outcome["/static/moved"][:2] == ("done", "redirected")
    assert outcome["/static/item/4"][:2] == ("done", "stored")

    # A redirect into a disallowed path: the target is checked against
    # robots.txt before anything is requested.
    assert outcome["/static/moved-to-private"][:2] == ("done", "redirected")
    assert outcome["/private/after-redirect"][0] == "skipped"
    assert "robots.txt" in outcome["/private/after-redirect"][2]

    # A redirect to another website is recorded and not followed.
    assert "out of scope" in outcome["/static/moved-elsewhere"][2]

    # A link straight into the disallowed path is never requested.
    assert outcome["/private/owner-notes"][0] == "skipped"

    # A removed page is recorded as missing, not retried.
    assert outcome["/static/gone"][:2] == ("done", "missing")
    assert len(system.fetches(system.task_for(crawl_id, "/static/gone").id)) == 1

    # The proof is on the website's side.
    log = system.log("static.testsite")
    assert not any(path.startswith("/private/") for path in log.paths())
    assert system.log("bench.testsite").entries == []


def test_the_crawl_delay_of_robots_txt_is_respected(system):
    # The site entry allows 20 pages per second; robots.txt asks for one
    # request per second. The slower of the two must win.
    system.crawl("testsite_static")

    gaps = system.log("static.testsite").gaps()

    assert len(gaps) >= 8
    assert min(gaps) >= 1.0, f"smallest gap between two requests: {min(gaps):.3f} s"
