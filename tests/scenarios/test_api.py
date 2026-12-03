"""The API, asked over HTTP as the UI asks it, with real stored data.

The data comes from two crawls of the editable catalogue of the test
site, with one listing changed in between, and from a crawl of the
catalogue that fails.
"""

import zlib

import httpx
import pytest
from sqlalchemy import text

from crawler.cli import wait_for_crawl
from crawler.core import maintenance
from crawler.core.contacts import find_contacts
from crawler.core.db import session_scope
from crawler.core.settings import get_settings

API = "http://api:8000"
TESTSITE = "http://testsite:8000"
SITE = "testsite_edit"


def sign_in(username: str, password: str) -> httpx.Client:
    response = httpx.post(
        f"{API}/auth/login", json={"username": username, "password": password}, timeout=10
    )
    assert response.status_code == 200, response.text
    token = response.json()["access_token"]
    return httpx.Client(base_url=API, headers={"Authorization": f"Bearer {token}"}, timeout=30)


@pytest.fixture(scope="module")
def admin() -> httpx.Client:
    settings = get_settings()
    return sign_in(settings.admin_username, settings.admin_password)


@pytest.fixture(scope="module")
def viewer() -> httpx.Client:
    settings = get_settings()
    return sign_in(settings.viewer_username, settings.viewer_password)


@pytest.fixture(scope="module")
def stored(module_system):
    """Four listings, crawled twice; the rent of listing 1 changed in between."""
    module_system.forget(SITE)
    first = module_system.crawl(SITE)
    httpx.post(f"{TESTSITE}/__edit", params={"item": 1, "rent": 950}, timeout=10).raise_for_status()
    second = module_system.crawl(SITE)
    return {"first": first, "second": second}


def by_item(client: httpx.Client, item: int) -> dict:
    documents = client.get("/documents", params={"site": SITE, "limit": 100}).json()["items"]
    [found] = [document for document in documents if document["url"].endswith(f"/item/{item}")]
    return found


# --- sign-in and roles ----------------------------------------------------------


def test_the_accounts_of_the_environment_can_sign_in_and_others_cannot(admin, viewer):
    assert admin.get("/auth/me").json()["role"] == "admin"
    assert viewer.get("/auth/me").json()["role"] == "viewer"

    settings = get_settings()
    wrong = [
        {"username": settings.admin_username, "password": "not-the-password"},
        {"username": "nobody", "password": settings.admin_password},
    ]
    for body in wrong:
        response = httpx.post(f"{API}/auth/login", json=body, timeout=10)
        assert response.status_code == 401
        assert response.json()["detail"] == "wrong username or password"

    # Passwords are stored hashed.
    with session_scope() as session:
        hashes = session.execute(text("SELECT username, password_hash FROM users")).all()
    assert {name for name, _ in hashes} >= {settings.admin_username, settings.viewer_username}
    assert all(stored_hash.startswith("$2") for _, stored_hash in hashes)
    assert all(settings.admin_password not in stored_hash for _, stored_hash in hashes)


def test_without_a_token_only_health_answers():
    assert httpx.get(f"{API}/health", timeout=10).status_code == 200
    for path in ("/documents", "/search?q=apartment", "/crawls", "/dlq", "/pages/1/raw"):
        assert httpx.get(f"{API}{path}", timeout=10).status_code == 401, path


def test_a_viewer_reads_but_cannot_start_a_crawl_or_touch_dead_letters(viewer, stored):
    assert viewer.get("/crawls").status_code == 200
    assert viewer.get("/documents", params={"site": SITE}).status_code == 200

    assert viewer.post("/crawls", json={"site": SITE}).status_code == 403
    assert viewer.get("/dlq").status_code == 403
    assert viewer.post("/dlq/1/retry").status_code == 403


# --- crawls -------------------------------------------------------------------


def test_an_admin_starts_a_crawl_and_a_second_one_is_refused_while_it_runs(admin, viewer, system):
    # The slow catalogue takes long enough to still be running.
    started = admin.post("/crawls", json={"site": "testsite_slow", "max_pages": 3})
    assert started.status_code == 201, started.text
    crawl_id = started.json()["crawl_id"]

    again = admin.post("/crawls", json={"site": "testsite_slow"})
    assert again.status_code == 409
    assert "already has a crawl running" in again.json()["detail"]

    assert admin.post("/crawls", json={"site": "no_such_site"}).status_code == 404
    assert admin.post("/crawls", json={"site": SITE, "mode": "sideways"}).status_code == 422

    progress = viewer.get(f"/crawls/{crawl_id}").json()
    assert progress["site"] == "testsite_slow"
    assert progress["status"] in ("running", "completed")
    assert sum(progress["by_state"].values()) == progress["tasks"] >= 1
    assert viewer.get("/crawls/999999999").status_code == 404

    sites = {site["key"]: site for site in viewer.get("/sites").json()}
    if progress["status"] == "running":
        assert sites["testsite_slow"]["running_crawl_id"] == crawl_id

    assert wait_for_crawl(crawl_id, 120)["status"] != "running"
    listed = viewer.get("/crawls", params={"site": "testsite_slow", "limit": 1}).json()
    assert [crawl["id"] for crawl in listed] == [crawl_id]


# --- documents and versions -------------------------------------------------------


def test_documents_are_listed_filtered_and_paginated(viewer, stored):
    page = viewer.get("/documents", params={"site": SITE, "sort": "price_asc"}).json()
    assert page["total"] == 4
    # Listing 3 states no period, so it has an inferred monthly price of
    # 650; listing 2 states 14,400 a year, which is 1,200 a month.
    assert [item["price_monthly"] for item in page["items"]] == [650, 950, 1200, 2500]

    cheap = viewer.get("/documents", params={"site": SITE, "max_price": 1000}).json()
    assert cheap["total"] == 2
    two_rooms = viewer.get("/documents", params={"site": SITE, "bedrooms": 3}).json()
    assert [item["url"][-7:] for item in two_rooms["items"]] == ["/item/2"]

    first = viewer.get("/documents", params={"site": SITE, "limit": 3, "sort": "price_asc"})
    rest = viewer.get(
        "/documents", params={"site": SITE, "limit": 3, "offset": 3, "sort": "price_asc"}
    )
    assert len(first.json()["items"]) == 3
    assert [item["price_monthly"] for item in rest.json()["items"]] == [2500]

    # A place includes the places inside it: Hadath lies in Baabda.
    hadath = by_item(viewer, 1)["place"]
    assert (hadath["name_en"], hadath["district"]) == ("Hadath", "Baabda")
    places = {place["name_en"]: place for place in viewer.get("/places").json()}
    in_district = viewer.get(
        "/documents", params={"site": SITE, "place": places["Baabda"]["id"]}
    ).json()
    assert [item["id"] for item in in_district["items"]] == [by_item(viewer, 1)["id"]]

    assert viewer.get("/documents", params={"site": "no_such_site"}).status_code == 404
    assert viewer.get("/documents", params={"limit": 1000}).status_code == 422


def test_the_catalogues_of_the_test_site_stay_out_unless_asked_for(viewer, stored):
    everything = viewer.get("/documents", params={"limit": 100}).json()

    assert all(not item["site"].startswith("testsite_") for item in everything["items"])
    found = viewer.get("/search", params={"q": "apartment schools", "limit": 100}).json()
    assert all(not item["site"].startswith("testsite_") for item in found["items"])
    rents = viewer.get("/stats/rents", params={"min_listings": 1}).json()
    asked = viewer.get("/stats/rents", params={"min_listings": 1, "site": SITE}).json()
    assert asked and sum(row["listings"] for row in asked) == 4
    assert rents != asked


def test_a_document_shows_its_content_fields_and_where_each_field_comes_from(viewer, stored):
    summary = by_item(viewer, 2)
    document = viewer.get(f"/documents/{summary['id']}").json()

    assert document["title"] == "Apartment 2 for rent in Jounieh, Keserwan"
    assert document["url"].endswith("/edit/item/2")
    assert {block["type"] for block in document["blocks"]} >= {"heading", "paragraph", "table"}
    assert document["fields"]["price_amount"] == 14400
    assert document["field_sources"]["price_period"].startswith("stated")
    assert document["field_sources"]["price_monthly"].startswith("derived")
    assert len(document["content_hash"]) == 64
    # The period of listing 3 is not stated on the page: marked as inferred.
    assert by_item(viewer, 3)["price_period_source"].startswith("inferred")

    # Only text of the website is searched: a hash or a time can look like a number.
    assert find_contacts(" ".join(texts(document))) == []
    assert viewer.get("/documents/999999999").status_code == 404


def test_the_version_history_lists_what_changed(viewer, stored):
    changed = by_item(viewer, 1)
    history = viewer.get(f"/documents/{changed['id']}/versions").json()

    assert [version["version"] for version in history] == [2, 1]
    newest, oldest = history
    assert oldest["first"] and oldest["changed_fields"] == []
    assert newest["change_source"] == "content"
    assert newest["text_changed"]
    changes = {change["field"]: change for change in newest["changed_fields"]}
    assert (changes["price_amount"]["before"], changes["price_amount"]["after"]) == (900, 950)
    assert set(changes) == {"price_amount", "price_monthly"}
    assert newest["crawl_id"] == stored["second"]["id"]

    # Any version can be opened.
    old = viewer.get(f"/documents/{changed['id']}", params={"version": 1}).json()
    assert (old["shown_version"], old["is_current"]) == (1, False)
    assert old["fields"]["price_amount"] == 900
    assert viewer.get(f"/documents/{changed['id']}").json()["fields"]["price_amount"] == 950
    assert viewer.get(f"/documents/{changed['id']}", params={"version": 9}).status_code == 404

    # A listing that did not change still has one version.
    unchanged = viewer.get(f"/documents/{by_item(viewer, 4)['id']}/versions").json()
    assert [version["version"] for version in unchanged] == [1]


def test_the_raw_page_is_for_every_role_and_shows_no_contact_detail(admin, viewer, stored):
    summary = by_item(viewer, 2)
    path = f"/pages/{summary['page_id']}/raw"

    # The brief lists it as a viewer endpoint; its contact details are
    # masked (decision D-072). A viewer and an admin get the same answer.
    as_viewer = viewer.get(path)
    assert as_viewer.status_code == 200
    raw = admin.get(path).json()
    assert as_viewer.json() == raw

    assert raw["url"] == summary["url"]
    assert raw["fetch"]["status_code"] == 200
    assert raw["fetch"]["fetcher"] == "http"
    assert raw["html"].startswith("<!doctype html>")
    # Raw means raw: what cleaning removes from a document is still there.
    assert "Advertisement: buy furniture today!" in raw["html"]
    assert "<script>window.tracking = 1;</script>" in raw["html"]

    # The page says "call 70 000 000 or +961 1 000 000, or write to
    # office@example.com", repeats a number in the footer and has tel:,
    # mailto:, WhatsApp and Telegram links. None of it is returned.
    assert raw["contacts_masked"] == 8
    assert find_contacts(raw["html"]) == []
    for gone in ("example.com", "000 000", "9611000000", "wa.me", "t.me", "tel:", "mailto:"):
        assert gone not in raw["html"], gone
    assert raw["html"].count("[removed]") == 8

    # The stored page itself stays as it was fetched.
    with session_scope() as session:
        body = session.execute(
            text(
                "SELECT b.body, b.size FROM raw_bodies b JOIN pages p "
                "ON p.last_body_hash = b.hash WHERE p.id = :id"
            ),
            {"id": summary["page_id"]},
        ).one()
    fetched = zlib.decompress(body.body).decode()
    assert "office@example.com" in fetched and "tel:+9611000000" in fetched
    assert raw["size"] == body.size == len(fetched.encode())
    assert admin.get("/pages/999999999/raw").status_code == 404


# Values that are not text of a website: a hash or a time can look like a number.
NOT_TEXT = {"content_hash", "crawl_time", "updated_at", "url", "extractor_version"}


def texts(answer) -> list[str]:
    """Every string of an answer that comes from a website."""
    if isinstance(answer, str):
        return [answer]
    if isinstance(answer, list):
        return [found for item in answer for found in texts(item)]
    if isinstance(answer, dict):
        return [
            found for key, value in answer.items() if key not in NOT_TEXT for found in texts(value)
        ]
    return []


def test_no_answer_a_viewer_can_get_holds_a_contact_detail(viewer, stored):
    documents = viewer.get("/documents", params={"site": SITE, "limit": 100}).json()["items"]
    answers = [documents]
    for document in documents:
        history = viewer.get(f"/documents/{document['id']}/versions").json()
        answers.append(history)
        for version in history:
            answers.append(
                viewer.get(
                    f"/documents/{document['id']}", params={"version": version["version"]}
                ).json()
            )
    answers.append(viewer.get("/search", params={"q": "apartment visit", "site": SITE}).json())
    answers.append(viewer.get("/stats/rents", params={"site": SITE, "min_listings": 1}).json())

    found = [string for answer in answers for string in texts(answer)]
    assert len(found) > 200
    # The pages do say where a number was: the removal leaves a mark.
    assert any("[removed]" in string for string in found)
    for string in found:
        assert find_contacts(string) == [], string
        assert "example.com" not in string


def test_contact_details_are_removed_from_earlier_versions_in_place(viewer, stored):
    # As if version 1 had been stored before the rules knew this form.
    changed = by_item(viewer, 1)
    with session_scope() as session:
        session.execute(
            text(
                "UPDATE document_versions SET text = text || ' Or call 81/000000.', "
                "blocks = blocks || CAST(:block AS jsonb) "
                "WHERE document_id = :id AND version = 1"
            ),
            {
                "id": changed["id"],
                "block": '[{"type": "paragraph", "text": "Or call 81/000000."}]',
            },
        )
    before = viewer.get(f"/documents/{changed['id']}", params={"version": 1}).json()
    assert before["blocks"][-1]["text"] == "Or call 81/000000."

    report = maintenance.clean_stored_versions()

    assert report[SITE] == {"versions": 5, "changed": 1, "removed": 1}
    after = viewer.get(f"/documents/{changed['id']}", params={"version": 1}).json()
    assert after["blocks"][-1]["text"] == "Or call [removed]."
    assert find_contacts(" ".join(texts(after))) == []
    # Only the contact detail changed: the version is still the same version.
    for kept in ("content_hash", "crawl_time", "shown_version", "fields", "title"):
        assert after[kept] == before[kept], kept
    history = viewer.get(f"/documents/{changed['id']}/versions").json()
    assert [version["version"] for version in history] == [2, 1]
    # The search no longer finds the number either.
    assert viewer.get("/search", params={"q": "81/000000", "site": SITE}).json()["total"] == 0

    again = maintenance.clean_stored_versions()
    assert again[SITE] == {"versions": 5, "changed": 0, "removed": 0}


# --- search ---------------------------------------------------------------------


def test_search_stems_english_and_marks_the_found_words(viewer, stored):
    # The pages say "apartment" and "schools"; the query says it otherwise.
    found = viewer.get("/search", params={"q": "apartments school", "site": SITE}).json()

    assert found["total"] == 4
    for item in found["items"]:
        assert "<mark>apartment</mark>" in item["snippet_html"].lower()
        assert "<mark>schools</mark>" in item["snippet_html"]
        assert "<mark>Apartment</mark>" in item["title_html"]
        # The snippet comes from the listing's own words, not from the
        # table of its details ("Key facts: Reference, Bedrooms, ...").
        assert "Reference" not in item["snippet_html"]
        assert "EDIT-00" not in item["snippet_html"]
        assert item["rank"] > 0
        # A snippet comes from cleaned text: no contact details.
        assert find_contacts(item["snippet_html"]) == []
        assert "example.com" not in item["snippet_html"]


def test_search_finds_names_references_numbers_and_phrases(viewer, stored):
    def urls(query: str, **params) -> list[str]:
        response = viewer.get("/search", params={"q": query, "site": SITE, **params})
        assert response.status_code == 200, response.text
        return sorted(item["url"][-7:] for item in response.json()["items"])

    assert urls("Jounieh") == ["/item/2"]
    assert urls("EDIT-003") == ["/item/3"]
    # Found only in the table of details: the snippet falls back to the whole text.
    [by_reference] = viewer.get("/search", params={"q": "EDIT-003", "site": SITE}).json()["items"]
    assert "<mark>" in by_reference["snippet_html"]
    assert urls('"Building services"') == ["/item/2"]  # words of the table
    assert urls("apartment -Jounieh") == ["/item/1", "/item/3", "/item/4"]
    assert urls("apartment", max_price=1000) == ["/item/1", "/item/3"]
    assert urls("helicopter") == []
    assert urls("the") == []  # only a stop word: nothing to look for

    # Navigation, advertisements and the footer are not searchable.
    assert urls("furniture") == []
    assert urls("Advertisement") == []


def test_search_uses_the_index_and_normalizes_arabic():
    with session_scope() as session:
        indexes = dict(
            session.execute(
                text(
                    "SELECT indexname, indexdef FROM pg_indexes "
                    "WHERE tablename = 'document_versions' AND indexname LIKE '%search%'"
                )
            ).all()
        )
        assert len(indexes) == 2
        assert all("USING gin" in definition for definition in indexes.values())

        # Written with marks, hamza forms and taa marbuta on the page ...
        page = "شقّة مفروشة للإيجار في الأشرفيّة، ٣ غرف"
        # ... and typed plainly in the search box.
        for typed in ("شقه للايجار", "الاشرفيه", "3 غرف", "شقة للإيجار"):
            matches = session.execute(
                text(
                    "SELECT to_tsvector('simple', search_normalize(:page)) "
                    "@@ websearch_to_tsquery('simple', search_normalize(:typed))"
                ),
                {"page": page, "typed": typed},
            ).scalar_one()
            assert matches, typed
        # Without the normalization the same words do not match.
        assert not session.execute(
            text("SELECT to_tsvector('simple', :page) @@ websearch_to_tsquery('simple', :typed)"),
            {"page": page, "typed": "شقه للايجار"},
        ).scalar_one()


# --- rents ----------------------------------------------------------------------


def test_rents_are_compared_per_place_and_property_type(viewer, stored):
    rows = viewer.get(
        "/stats/rents", params={"site": SITE, "level": "governorate", "min_listings": 1}
    ).json()
    by_place = {row["place"]["name_en"]: row for row in rows}

    # Hadath (950) and Jounieh (1,200 a month) both lie in Mount Lebanon.
    assert by_place["Mount Lebanon"]["listings"] == 2
    assert by_place["Mount Lebanon"]["median_monthly"] == 1075
    assert by_place["Mount Lebanon"]["property_type"] == "apartment"
    assert by_place["Beirut"]["median_monthly"] == 650

    districts = viewer.get(
        "/stats/rents", params={"site": SITE, "level": "district", "min_listings": 1}
    ).json()
    assert {row["place"]["name_en"] for row in districts} >= {"Baabda", "Keserwan"}
    assert viewer.get("/stats/rents", params={"site": SITE, "min_listings": 5}).json() == []


# --- dead letters ---------------------------------------------------------------


def test_an_admin_lists_and_retries_dead_letters(admin, system):
    crawl = system.crawl("testsite_fail")
    letters = admin.get("/dlq", params={"crawl_id": crawl["id"]}).json()

    by_path = {letter["url"].split(":8000")[1]: letter for letter in letters}
    assert set(by_path) == {"/fail/always", "/fail/forbidden"}
    letter = by_path["/fail/always"]
    assert letter["site"] == "testsite_fail"
    assert "HTTP 500" in letter["last_error"]
    assert letter["attempts"] == get_settings().max_attempts
    assert letter["status"] == "open"

    # The crawl shows the failed requests too.
    errors = admin.get(f"/crawls/{crawl['id']}").json()["recent_errors"]
    assert {error["status_code"] for error in errors} >= {500, 403}

    retried = admin.post(f"/dlq/{letter['id']}/retry")
    assert retried.status_code == 200
    assert retried.json()["task_id"] == letter["task_id"]
    assert admin.post(f"/dlq/{letter['id']}/retry").status_code == 409
    assert admin.post("/dlq/999999999/retry").status_code == 404

    still_open = admin.get("/dlq", params={"crawl_id": crawl["id"]}).json()
    assert letter["id"] not in {entry["id"] for entry in still_open}
    everything = admin.get("/dlq", params={"crawl_id": crawl["id"], "status": "all"}).json()
    [again] = [entry for entry in everything if entry["id"] == letter["id"]]
    assert (again["status"], again["retried_by"]) == ("retried", get_settings().admin_username)

    wait_for_crawl(crawl["id"], 120)
