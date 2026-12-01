# One image for every backend service: api, worker, scheduler, migrate
# and testsite. The service is chosen by the command in docker-compose.yml.
#
# Targets:
#   runtime  what the services run (no test tools)
#   browser  runtime plus Playwright and Chromium, for the browser worker
#   test     runtime plus the linter and the tests; used when the checks
#            cannot run on the developer's own computer
#
# In every target the dependencies are installed before the code is
# copied, so that a code change does not download them again. For the
# browser target that includes Chromium.

FROM python:3.12-slim AS deps

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:$PATH"

COPY --from=ghcr.io/astral-sh/uv:0.8.17 /uv /bin/uv

WORKDIR /app

COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project


FROM deps AS base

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


# The browser worker: the same code, plus a headless Chromium. It is a
# separate image because Chromium and its libraries add about 1 GB that
# no other service needs.
FROM deps AS browser-deps

ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN uv sync --frozen --no-dev --no-install-project --extra browser
# Playwright's installer runs on Node, which needs libatomic; the slim
# base image does not have it.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libatomic1 \
    && playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*


FROM browser-deps AS browser

COPY alembic.ini ./
COPY migrations ./migrations
COPY config ./config
COPY src ./src
RUN uv sync --frozen --no-dev --extra browser

RUN useradd --create-home --uid 1000 app
USER app

CMD ["python", "-m", "crawler.worker"]
