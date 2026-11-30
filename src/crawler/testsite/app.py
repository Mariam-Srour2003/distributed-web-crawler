"""The local test site.

A small website that the crawler can fetch without touching a real one.
In this phase it has a home page and a robots.txt. Saved listing pages,
a page with a real HTML table, the failure endpoints and the benchmark
catalogue are added in later phases (architecture, section 13).
"""

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, PlainTextResponse

app = FastAPI(title="Local test site", docs_url=None, redoc_url=None, openapi_url=None)

HOME_PAGE = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <title>Local test site</title>
  </head>
  <body>
    <h1>Local test site</h1>
    <p>This site exists only inside docker compose. The crawler is tested against it.</p>
  </body>
</html>
"""

ROBOTS_TXT = """User-agent: *
Disallow: /private/
"""


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return HOME_PAGE


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots() -> str:
    return ROBOTS_TXT


@app.get("/healthz", response_class=PlainTextResponse)
def healthz() -> str:
    return "ok"
