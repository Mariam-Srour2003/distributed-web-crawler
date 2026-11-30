from crawler.core.settings import REPOSITORY_URL, Settings


def test_defaults_work_without_any_environment(monkeypatch):
    for name in ("DATABASE_URL", "REDIS_URL", "BROKER_URL", "JWT_SECRET"):
        monkeypatch.delenv(name, raising=False)

    settings = Settings()

    assert settings.database_url.startswith("postgresql+psycopg://")
    assert settings.redis_url == "redis://redis:6379/0"
    assert settings.broker_url.startswith("amqp://")
    assert settings.sites_file == "config/sites.yaml"


def test_values_come_from_environment_variables(monkeypatch):
    monkeypatch.setenv("REDIS_URL", "redis://example:6380/2")
    monkeypatch.setenv("ADMIN_USERNAME", "root")

    settings = Settings()

    assert settings.redis_url == "redis://example:6380/2"
    assert settings.admin_username == "root"


def test_development_defaults_are_reported_by_name():
    assert Settings().dev_only_values == [
        "admin_password",
        "broker_url",
        "database_url",
        "jwt_secret",
        "viewer_password",
    ]


def test_replaced_values_are_no_longer_reported(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "a-real-secret")
    monkeypatch.setenv("ADMIN_PASSWORD", "a-real-password")

    reported = Settings().dev_only_values

    assert "jwt_secret" not in reported
    assert "admin_password" not in reported
    assert "viewer_password" in reported


def test_user_agent_names_the_crawler_and_a_contact(monkeypatch):
    monkeypatch.delenv("CRAWLER_CONTACT", raising=False)
    assert Settings().user_agent == f"lebanon-rentals-crawler/0.1 (+{REPOSITORY_URL})"

    monkeypatch.setenv("CRAWLER_CONTACT", "https://example.org/contact")
    assert Settings().user_agent == "lebanon-rentals-crawler/0.1 (+https://example.org/contact)"
