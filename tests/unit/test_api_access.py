"""Sign-in, tokens and roles, without a database.

A request without a valid token is refused before any endpoint touches
the database, so these tests need no container. That the endpoints
answer correctly with real data is checked by the scenarios
(`tests/scenarios/test_api.py`).
"""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from crawler.api import auth, queries
from crawler.api.main import app
from crawler.core.settings import Settings, get_settings
from crawler.core.sites import load_sites

REPO_ROOT = Path(__file__).resolve().parents[2]
SETTINGS = Settings(sites_file=str(REPO_ROOT / "config" / "sites.yaml"), jwt_secret="unit-secret")
PUBLIC = {("GET", "/health"), ("POST", "/auth/login")}


@pytest.fixture
def client():
    app.dependency_overrides[get_settings] = lambda: SETTINGS
    # No "with": the start-up code, which needs the database, does not run.
    yield TestClient(app)
    app.dependency_overrides.clear()


def token(role: str, **options) -> dict[str, str]:
    signed, _ = auth.create_token(auth.Identity(f"some-{role}", role), SETTINGS, **options)
    return {"Authorization": f"Bearer {signed}"}


def protected_routes() -> list[tuple[str, str]]:
    """Every documented endpoint that is not public, with its parameters filled."""
    found = []
    for path, methods in app.openapi()["paths"].items():
        for method in methods:
            if (method.upper(), path) not in PUBLIC:
                found.append((method.upper(), path.replace("{", "").replace("}", "")))
    return found


def test_a_password_is_stored_as_a_hash_that_only_it_matches():
    stored = auth.hash_password("correct horse")

    assert "correct horse" not in stored
    assert stored.startswith("$2")  # bcrypt
    assert auth.verify_password("correct horse", stored)
    assert not auth.verify_password("wrong horse", stored)
    assert auth.hash_password("correct horse") != stored  # a new salt each time


def test_a_password_too_long_for_bcrypt_is_refused_not_cut():
    with pytest.raises(ValueError):
        auth.hash_password("x" * 73)
    assert not auth.verify_password("x" * 73, auth.hash_password("x" * 72))
    assert not auth.verify_password("anything", "not a hash")


def test_a_token_carries_the_user_and_the_role_for_eight_hours():
    now = datetime.now(UTC)
    signed, expires = auth.create_token(auth.Identity("mariam", "admin"), SETTINGS, now=now)

    assert auth.read_token(signed, SETTINGS) == auth.Identity("mariam", "admin")
    assert expires - now == timedelta(hours=8)


def test_an_expired_a_forged_and_a_garbled_token_are_refused():
    long_ago = datetime.now(UTC) - timedelta(hours=9)
    expired, _ = auth.create_token(auth.Identity("mariam", "admin"), SETTINGS, now=long_ago)
    forged, _ = auth.create_token(
        auth.Identity("mariam", "admin"), Settings(jwt_secret="another-secret")
    )

    for bad in (expired, forged, "not.a.token", ""):
        with pytest.raises(auth.TokenError):
            auth.read_token(bad, SETTINGS)


def test_every_endpoint_except_health_and_login_needs_a_token(client):
    routes = protected_routes()
    assert len(routes) >= 14

    for method, path in routes:
        response = client.request(method, path)
        assert response.status_code == 401, (method, path, response.status_code)
        assert response.headers["www-authenticate"] == "Bearer"

    expired = token("admin", now=datetime.now(UTC) - timedelta(hours=9))
    assert client.get("/sites", headers=expired).status_code == 401
    assert client.get("/sites", headers={"Authorization": "Bearer nonsense"}).status_code == 401


def test_a_viewer_is_refused_on_the_admin_endpoints(client):
    viewer = token("viewer")
    attempts = [
        client.post("/crawls", json={"site": "isold"}, headers=viewer),
        client.get("/dlq", headers=viewer),
        client.post("/dlq/1/retry", headers=viewer),
    ]

    assert [response.status_code for response in attempts] == [403, 403, 403]


def test_the_api_cannot_raise_a_sites_request_rate(client):
    # The rate is the site's own, from the configuration (politeness).
    schema = client.get("/openapi.json").json()
    start = schema["components"]["schemas"]["CrawlStart"]["properties"]

    assert set(start) == {"site", "mode", "max_pages"}


def test_the_documentation_lists_the_endpoints_of_the_design(client):
    paths = client.get("/openapi.json").json()["paths"]

    for path in (
        "/auth/login",
        "/crawls",
        "/crawls/{crawl_id}",
        "/pages/{page_id}/raw",
        "/documents",
        "/documents/{document_id}",
        "/documents/{document_id}/versions",
        "/search",
        "/dlq",
        "/dlq/{dead_letter_id}/retry",
        "/stats/rents",
        "/stats/overview",
        "/health",
    ):
        assert path in paths, path
    assert client.get("/docs").status_code == 200


def test_the_changes_between_two_versions_are_listed_field_by_field():
    before = {"price_amount": 900.0, "bedrooms": 2, "furnished": True}
    after = {"price_amount": 950.0, "bedrooms": 2, "area_m2": 120.0}

    assert queries.changed_fields(before, after) == [
        {"field": "area_m2", "before": None, "after": 120.0},
        {"field": "furnished", "before": True, "after": None},
        {"field": "price_amount", "before": 900.0, "after": 950.0},
    ]
    assert queries.changed_fields(after, after) == []


def test_a_snippet_is_escaped_before_found_words_are_marked():
    found = f"<b>Call</b> {queries.MARK_START}apartment{queries.MARK_END} & <script>x</script>"

    assert queries.highlight(found) == (
        "&lt;b&gt;Call&lt;/b&gt; <mark>apartment</mark> &amp; &lt;script&gt;x&lt;/script&gt;"
    )
    assert queries.highlight(None) == ""


def test_only_the_catalogues_of_the_test_site_are_marked_as_test():
    sites = load_sites(REPO_ROOT / "config" / "sites.yaml").sites

    assert {key for key, site in sites.items() if not site.test} == {"isold", "confidence", "pbm"}
    assert all(key.startswith("testsite_") for key, site in sites.items() if site.test)


def test_the_overview_is_read_only_aggregate_and_for_the_real_sites(client, monkeypatch):
    from contextlib import contextmanager

    from crawler.api.routers import search as search_router

    asked = {}

    @contextmanager
    def no_database():
        yield None

    def counted(session, sites, names, setting):
        asked.update(sites=sites, setting=setting)
        return {
            "listings": 12,
            "sites": [{"key": key, "name": names[key], "listings": 4} for key in sites],
            "districts": [{"id": 7, "name_en": "Metn", "name_ar": "المتن", "listings": 5}],
            "passages": 30,
            "passage_setting": setting,
            "graph_nodes": 9,
            "graph_edges": 8,
            "graph_link_edges": 2,
            "landmarks": 1,
            "projects": 1,
            "featured_landmark": {"id": 3, "name": "LAU Beirut campus"},
            "last_crawl_at": None,
        }

    monkeypatch.setattr(search_router, "session_scope", no_database)
    monkeypatch.setattr(search_router.queries, "overview", counted)
    answer = client.get("/stats/overview", headers=token("viewer"))

    assert answer.status_code == 200
    body = answer.json()
    real = sorted(
        key for key, site in load_sites(SETTINGS.sites_file).sites.items() if not site.test
    )
    assert asked == {"sites": real, "setting": "large"}
    assert [site["key"] for site in body["sites"]] == real
    assert body["graph_edges"] == 8 and body["graph_link_edges"] == 2
    # Only counts and names: nothing that could hold a listing's text.
    assert set(body) == {
        "listings",
        "sites",
        "districts",
        "passages",
        "passage_setting",
        "graph_nodes",
        "graph_edges",
        "graph_link_edges",
        "landmarks",
        "projects",
        "featured_landmark",
        "last_crawl_at",
    }
    assert client.post("/stats/overview", headers=token("admin")).status_code == 405
