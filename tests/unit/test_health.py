"""GET /health, with the dependencies replaced.

These tests run without PostgreSQL, Redis or RabbitMQ. That the endpoint
reports the real containers correctly is checked by starting the system
(see the pull request of this phase).
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from crawler.api.main import app
from crawler.core import health
from crawler.core.settings import Settings, get_settings

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def client():
    settings = Settings(sites_file=str(REPO_ROOT / "config" / "sites.yaml"))
    app.dependency_overrides[get_settings] = lambda: settings
    yield TestClient(app)
    app.dependency_overrides.clear()


def all_up(monkeypatch, workers):
    monkeypatch.setattr(health, "check_postgres", lambda _: (True, None))
    monkeypatch.setattr(health, "check_redis", lambda _: (True, None))
    monkeypatch.setattr(
        health,
        "check_queues",
        lambda _, names: health.QueueReport(ok=True, lengths={name: 0 for name in names}),
    )
    monkeypatch.setattr(health, "active_workers", lambda _: workers)


def test_health_is_public_and_ok_when_everything_is_up(client, monkeypatch):
    all_up(monkeypatch, ["celery@a", "celery@b"])

    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["active_workers"] == 2
    assert body["workers"] == ["celery@a", "celery@b"]
    assert body["queue_length"] == 0
    assert "site.isold" in body["queues"]
    assert all(name.startswith("site.") for name in body["queues"])


def test_queue_length_is_the_sum_over_all_site_queues(client, monkeypatch):
    all_up(monkeypatch, [])
    monkeypatch.setattr(
        health,
        "check_queues",
        lambda _, names: health.QueueReport(
            ok=True, lengths={name: (3 if index < 2 else 1) for index, name in enumerate(names)}
        ),
    )

    body = client.get("/health").json()

    assert body["queue_length"] == sum(body["queues"].values())
    assert body["queue_length"] == 3 + 3 + (len(body["queues"]) - 2)


def test_a_failing_dependency_is_reported_not_raised(client, monkeypatch):
    all_up(monkeypatch, ["celery@a"])
    monkeypatch.setattr(health, "check_postgres", lambda _: (False, "OperationalError"))

    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"]["postgres"] == {"ok": False, "error": "OperationalError"}
    assert body["checks"]["redis"]["ok"] is True


def test_without_rabbitmq_the_queue_length_is_unknown_and_no_worker_is_asked(client, monkeypatch):
    all_up(monkeypatch, ["celery@a"])
    monkeypatch.setattr(
        health,
        "check_queues",
        lambda _, names: health.QueueReport(ok=False, error="ConnectionRefusedError"),
    )

    def must_not_be_called(_):
        raise AssertionError("workers were asked although RabbitMQ is down")

    monkeypatch.setattr(health, "active_workers", must_not_be_called)

    body = client.get("/health").json()

    assert body["status"] == "degraded"
    assert body["queue_length"] is None
    assert body["active_workers"] == 0


def test_the_database_url_is_converted_for_the_driver():
    assert health._libpq_url("postgresql+psycopg://u:p@h:5432/d") == "postgresql://u:p@h:5432/d"


def test_the_openapi_document_describes_health(client):
    document = client.get("/openapi.json").json()

    assert "/health" in document["paths"]
