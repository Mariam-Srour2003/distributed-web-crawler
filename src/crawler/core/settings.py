"""Settings, read from environment variables only.

Every setting has a default that works inside docker compose, so a clean
checkout starts with one command and no `.env` file. Defaults that would
be secrets in a real deployment start with ``dev-only-``; the API warns
at start-up while any of them is in use.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_ONLY_PREFIX = "dev-only-"
REPOSITORY_URL = "https://github.com/Mariam-Srour2003/distributed-web-crawler"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    environment: str = "development"

    database_url: str = "postgresql+psycopg://crawler:dev-only-postgres@postgres:5432/crawler"
    redis_url: str = "redis://redis:6379/0"
    broker_url: str = "amqp://crawler:dev-only-rabbitmq@rabbitmq:5672//"

    sites_file: str = "config/sites.yaml"

    # Shown to every website in the User-Agent. The repository is public.
    crawler_contact: str = REPOSITORY_URL

    jwt_secret: str = "dev-only-jwt-secret"  # noqa: S105
    admin_username: str = "admin"
    admin_password: str = "dev-only-admin"  # noqa: S105
    viewer_username: str = "viewer"
    viewer_password: str = "dev-only-viewer"  # noqa: S105

    health_timeout_seconds: float = Field(default=2.0, gt=0)

    @property
    def user_agent(self) -> str:
        return f"lebanon-rentals-crawler/0.1 (+{self.crawler_contact})"

    @property
    def dev_only_values(self) -> list[str]:
        """Names of settings that still hold a development-only default."""
        candidates = {
            "database_url": self.database_url,
            "broker_url": self.broker_url,
            "jwt_secret": self.jwt_secret,
            "admin_password": self.admin_password,
            "viewer_password": self.viewer_password,
        }
        return sorted(name for name, value in candidates.items() if DEV_ONLY_PREFIX in value)


@lru_cache
def get_settings() -> Settings:
    return Settings()
