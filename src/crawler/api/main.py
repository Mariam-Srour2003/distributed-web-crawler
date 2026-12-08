"""The HTTP API (architecture, section 10).

`GET /health` and `POST /auth/login` are public. Everything else needs a
token; the endpoints are in `routers/`.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from pydantic import BaseModel

from crawler import __version__
from crawler.api.auth import ensure_accounts
from crawler.api.routers import ROUTERS
from crawler.core import health
from crawler.core.settings import Settings, get_settings
from crawler.core.sites import load_sites

logger = logging.getLogger("crawler.api")


class DependencyStatus(BaseModel):
    ok: bool
    error: str | None = None


class ScalingState(BaseModel):
    """What the autoscaler last decided for one kind of worker."""

    enabled: bool
    current: int
    desired: int
    action: str
    decision: str
    capped_by_rate_limit: bool = False
    at: float


class HealthResponse(BaseModel):
    status: str
    version: str
    checks: dict[str, DependencyStatus]
    queue_length: int | None
    queues: dict[str, int]
    active_workers: int
    workers: list[str]
    autoscaler: dict[str, ScalingState]


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    if settings.dev_only_values:
        logger.warning(
            "Development-only defaults are in use for: %s. Replace them outside a local demo.",
            ", ".join(settings.dev_only_values),
        )
    try:
        ensure_accounts(settings)
    except Exception:
        # The API still starts; the accounts are created at the first sign-in.
        logger.exception("could not create the accounts at start-up")
    yield


app = FastAPI(
    title="Lebanon rentals crawler",
    version=__version__,
    description=(
        "Crawls rental listings from three Lebanese real-estate websites.\n\n"
        "Sign in with `POST /auth/login`, then press **Authorize** and paste the token. "
        "Two roles: `viewer` reads; `admin` also starts crawls and retries failed jobs."
    ),
    lifespan=lifespan,
)
for router in ROUTERS:
    app.include_router(router)


@app.get("/health", response_model=HealthResponse, tags=["health"])
def get_health(settings: Settings = Depends(get_settings)) -> HealthResponse:  # noqa: B008
    """Health of the system, queue length and active workers. Public."""
    queue_names = load_sites(settings.sites_file).queue_names

    postgres_ok, postgres_error = health.check_postgres(settings)
    redis_ok, redis_error = health.check_redis(settings)
    queues = health.check_queues(settings, queue_names)
    workers = health.active_workers(settings) if queues.ok and redis_ok else []

    checks = {
        "postgres": DependencyStatus(ok=postgres_ok, error=postgres_error),
        "redis": DependencyStatus(ok=redis_ok, error=redis_error),
        "rabbitmq": DependencyStatus(ok=queues.ok, error=queues.error),
    }
    return HealthResponse(
        status="ok" if all(check.ok for check in checks.values()) else "degraded",
        version=__version__,
        checks=checks,
        queue_length=queues.total,
        queues=queues.lengths,
        active_workers=len(workers),
        workers=workers,
        autoscaler=health.autoscaler_state(settings) if redis_ok else {},
    )
