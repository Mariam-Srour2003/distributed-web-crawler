"""A site that draws its listings in the browser.

The JavaScript catalogue of the test site is crawled once, by the
browser worker. The scenarios then read the database and the test
site's own request log.

    item 9   the page says "not found", with status 200
    item 10  the frame of the page appears two seconds before its data
    item 11  the data never arrives: price, rooms and area stay empty
    item 12  the data request answers 429 twice, then works
"""

import json

import httpx
import pytest
from sqlalchemy import select

from crawler.core import models as m
from crawler.core.contacts import find_contacts
from crawler.core.crawls import list_dead_letters
from crawler.core.db import session_scope
from crawler.core.settings import get_settings

SITE = "testsite_js"
HOST = "js.testsite"
SHELL_MARK = '<div id="root"></div>'


@pytest.fixture(scope="module")
def crawled(module_system):
    system = module_system
    system.forget(SITE)
    summary = system.crawl(SITE, timeout=420)
    return system, summary


def version_of(item: int) -> m.DocumentVersion | None:
    with session_scope() as session:
        return session.scalars(
            select(m.DocumentVersion)
            .join(m.Document, m.Document.id == m.DocumentVersion.document_id)
            .where(m.Document.url.like(f"%/js/item/{item}"))
        ).one_or_none()


def listing_of(item: int) -> m.Listing:
    with session_scope() as session:
        return session.scalars(
            select(m.Listing)
            .join(m.Document, m.Document.id == m.Listing.document_id)
            .where(m.Document.url.like(f"%/js/item/{item}"))
        ).one()


def test_plain_http_gets_an_empty_shell():
    # Why a browser is needed: the same address, without JavaScript.
    response = httpx.get(
        "http://testsite:8000/js/item/1", headers={"Host": "js.testsite:8000"}, timeout=10
    )

    assert response.status_code == 200
    assert SHELL_MARK in response.text
    for content in ("USD", "m²", "Bedrooms", "JS-001"):
        assert content not in response.text


def test_the_browser_worker_crawls_the_catalogue(crawled):
    _, summary = crawled

    assert summary["status"] == "completed"
    assert summary["by_kind"] == {"list": 2, "listing": 12}
    # The two list pages, eight ordinary listings, the slow one and the
    # throttled one are stored; one is missing; one is dead.
    assert summary["by_outcome"] == {"stored": 12, "missing": 1}
    assert summary["by_state"] == {"done": 13, "dead": 1}


def test_the_stored_document_is_the_rendered_page(crawled):
    version = version_of(1)
    fields = listing_of(1)

    assert version.title == "Apartment 1 for rent in Amchit, Jbeil"
    assert (fields.price_amount, fields.price_period, fields.price_monthly) == (550, "month", 550)
    assert (fields.bedrooms, fields.area_m2, fields.reference) == (2, 70, "JS-001")
    assert fields.location_text == "Amchit, Jbeil"
    # Cleaning is the same as for a static site.
    stored = json.dumps(version.blocks) + version.text
    assert find_contacts(stored) == []
    assert "Similar properties" not in stored


def test_every_page_is_loaded_exactly_once_when_nothing_fails(crawled):
    system, _ = crawled
    paths = system.log(HOST).paths()

    assert paths["/js/list?page=1"] == 1
    assert paths["/js/list?page=2"] == 1
    for item in range(1, 11):  # 11 and 12 are the ones that fail
        assert paths[f"/js/item/{item}"] == 1, item


def test_a_frame_without_its_data_is_not_taken_for_a_rendered_page(crawled):
    # Item 10 shows headings, labels and empty values at once, and its
    # data two seconds later. One load, and the stored page has the data.
    system, summary = crawled
    task = system.task_for(summary["id"], "/js/item/10")
    [fetch] = system.fetches(task.id)

    assert (task.state, task.outcome, task.attempts) == ("done", "stored", 0)
    assert fetch.duration_ms >= 2000
    fields = listing_of(10)
    assert (fields.price_amount, fields.bedrooms, fields.area_m2) == (1000, 3, 160)


def test_a_page_whose_values_stay_empty_is_retried_and_never_stored(crawled):
    system, summary = crawled
    settings = get_settings()
    task = system.task_for(summary["id"], "/js/item/11")
    fetches = system.fetches(task.id)

    assert task.state == "dead"
    assert task.attempts == settings.max_attempts
    assert len(fetches) == settings.max_attempts
    # The page itself answered 200 each time; it is the content that failed.
    assert {fetch.status_code for fetch in fetches} == {200}
    assert all("not rendered" in fetch.error for fetch in fetches)
    assert all("empty: p.price" in fetch.error for fetch in fetches)
    assert all(fetch.body_hash is None for fetch in fetches)
    assert version_of(11) is None

    letters = [letter for letter in list_dead_letters(summary["id"])]
    assert [letter["url"].split(":8000")[1] for letter in letters] == ["/js/item/11"]
    assert "not rendered" in letters[0]["last_error"]


def test_a_throttled_data_request_pauses_the_host_and_is_retried(crawled):
    system, summary = crawled
    task = system.task_for(summary["id"], "/js/item/12")
    fetches = system.fetches(task.id)

    assert (task.state, task.outcome, task.attempts) == ("done", "stored", 2)
    assert [bool(fetch.error) for fetch in fetches] == [True, True, False]
    assert all("data request" in fetch.error and "429" in fetch.error for fetch in fetches[:2])

    # The site asked for two seconds: nothing was sent to it during that
    # time, by any worker, page or data request.
    log = system.log(HOST)
    refused = log.times_of("/js/api/item/12")[:2]
    for moment in refused:
        during = [entry["path"] for entry in log.entries if moment < entry["at"] < moment + 2.0]
        assert during == [], during


def test_a_page_that_says_not_found_is_a_missing_listing(crawled):
    system, summary = crawled
    task = system.task_for(summary["id"], "/js/item/9")

    assert (task.state, task.outcome) == ("done", "missing")
    assert "does not exist" in task.detail
    assert version_of(9) is None


def test_links_on_a_listing_page_are_never_followed(crawled):
    # Every listing page links to "Apartment 99, for sale".
    system, summary = crawled

    assert "/js/item/99" not in system.log(HOST).paths()
    assert not [task for task in system.tasks(summary["id"]) if task.url.endswith("/js/item/99")]


def test_the_data_service_is_only_called_by_pages(crawled):
    system, _ = crawled
    calls = [entry for entry in system.log(HOST).entries if entry["path"].startswith("/js/api/")]

    assert calls
    for call in calls:
        # A request made by a loaded page names that page.
        assert "/js/list" in call["referer"] or "/js/item/" in call["referer"], call
    with session_scope() as session:
        asked = session.scalars(select(m.Fetch.url).where(m.Fetch.url.like("%/js/api/%"))).all()
    assert asked == []


def test_images_fonts_and_other_hosts_are_not_requested(crawled):
    system, _ = crawled
    kinds = {entry["path"].rsplit(".", 1)[-1] for entry in system.log(HOST).entries}

    assert not kinds & {"png", "jpg", "woff", "woff2", "mp4"}
    assert system.log(HOST).user_agents() == {get_settings().user_agent}
