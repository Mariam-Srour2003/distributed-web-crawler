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
# browser target, Chromium is installed before the dependencies, so that
# a dependency change does not download it again either.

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
COPY prompts ./prompts
COPY graph ./graph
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
# separate image because Chromium and its libraries add several hundred
# MB that no other service needs.
#
# Chromium comes first, in a stage that does not read uv.lock: a new
# Python dependency does not download Chromium again (P13). Only the
# headless shell is installed (--only-shell): the browser worker launches
# Chromium headless, which is what the shell is for.
# PLAYWRIGHT_VERSION must be the version of playwright in uv.lock; a unit
# test checks it, because a different version expects a different
# Chromium build.
FROM python:3.12-slim AS chromium

ARG PLAYWRIGHT_VERSION=1.65.2
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
# Playwright's installer runs on Node, which needs libatomic; the slim
# base image does not have it. The installer is removed afterwards; the
# browser worker gets playwright from uv.lock below.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libatomic1 \
    && pip install --no-cache-dir "playwright==${PLAYWRIGHT_VERSION}" \
    && playwright install --with-deps --only-shell chromium \
    && pip uninstall -y playwright \
    && rm -rf /var/lib/apt/lists/*


FROM chromium AS browser-deps

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:$PATH"

COPY --from=ghcr.io/astral-sh/uv:0.8.17 /uv /bin/uv

WORKDIR /app

COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project --extra browser


FROM browser-deps AS browser

COPY alembic.ini ./
COPY migrations ./migrations
COPY config ./config
COPY prompts ./prompts
COPY graph ./graph
COPY src ./src
RUN uv sync --frozen --no-dev --extra browser

RUN useradd --create-home --uid 1000 app
USER app

CMD ["python", "-m", "crawler.worker"]
