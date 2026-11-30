# One image for every backend service: api, worker, scheduler, migrate
# and testsite. The service is chosen by the command in docker-compose.yml.
#
# Targets:
#   runtime  what the services run (no test tools)
#   test     runtime plus the linter and the tests; used when the checks
#            cannot run on the developer's own computer

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:$PATH"

COPY --from=ghcr.io/astral-sh/uv:0.8.17 /uv /bin/uv

WORKDIR /app

# Dependencies first, so that a code change does not reinstall them.
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

COPY alembic.ini ./
COPY migrations ./migrations
COPY config ./config
COPY src ./src
RUN uv sync --frozen --no-dev


FROM base AS test

RUN uv sync --frozen
COPY tests ./tests
CMD ["sh", "-c", "ruff check . && ruff format --check . && pytest"]


FROM base AS runtime

RUN useradd --create-home --uid 1000 app
USER app

EXPOSE 8000
CMD ["uvicorn", "crawler.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
