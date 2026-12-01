"""The local test site (architecture, section 13).

A small website that the crawler is tested against, so that no real site
is ever stressed. It answers under several host names; each is one site
entry in config/sites.yaml and has its own rate limit and robots.txt.

    bench.testsite   600 listings on 24 list pages; past the end is a 404
    loop.testsite    55 listings on 6 list pages; past the end repeats the
                     last page, and every page has a "next" link
    static.testsite  robots.txt with a disallowed path and a Crawl-delay;
                     redirects
    fail.testsite    pages that fail in different ways
    slow.testsite    a page that takes about 12 seconds

It also keeps a log of every request it receives. Tests read that log:
what a website saw is the proof of how the crawler behaved.
"""

import asyncio
import threading
import time
from collections import defaultdict
from html import escape

from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse

app = FastAPI(title="Local test site", docs_url=None, redoc_url=None, openapi_url=None)

BENCH_LISTINGS = 600
BENCH_PER_PAGE = 25
LOOP_LISTINGS = 55
LOOP_PER_PAGE = 10
SLOW_SECONDS = 12.0
TIMEOUT_SLEEP_SECONDS = 6.0  # longer than the 3 s timeout of the "fail" site entry
THROTTLE_RETRY_AFTER_SECONDS = 2

_lock = threading.Lock()
_request_log: list[dict] = []
_hits: dict[str, int] = defaultdict(int)


def _host(request: Request) -> str:
    return request.headers.get("host", "").split(":")[0].lower()


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Remember every request, with the time it arrived."""
    if not request.url.path.startswith("/__"):
        with _lock:
            _request_log.append(
                {
                    "at": time.time(),
                    "host": _host(request),
                    "path": request.url.path,
                    "query": request.url.query,
                    "user_agent": request.headers.get("user-agent", ""),
                }
            )
    return await call_next(request)


def _count(key: str) -> int:
    """How many times this endpoint has been asked, including now."""
    with _lock:
        _hits[key] += 1
        return _hits[key]


def _page(title: str, body: str) -> str:
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f"<title>{escape(title)}</title></head><body><h1>{escape(title)}</h1>{body}</body></html>"
    )


def _listing_page(section: str, number: int) -> str:
    rent = 400 + (number * 37) % 2600
    area = 60 + (number * 13) % 240
    return _page(
        f"Apartment {number} for rent",
        f"<p>A test listing in the {escape(section)} catalogue.</p>"
        "<ul>"
        f"<li>Reference: {section.upper()}-{number:04d}</li>"
        f"<li>Rent: USD {rent} / month</li>"
        f"<li>Area: {area} m²</li>"
        f"<li>Bedrooms: {1 + number % 4}</li>"
        "</ul>"
        f'<p><a href="/{section}/item/{1 + number % 7}">A similar property</a></p>',
    )


# --- control endpoints (not logged) -----------------------------------------


@app.get("/__log")
def request_log(host: str | None = None) -> JSONResponse:
    with _lock:
        entries = [entry for entry in _request_log if host is None or entry["host"] == host]
    return JSONResponse(entries)


@app.post("/__reset")
def reset() -> dict:
    with _lock:
        _request_log.clear()
        _hits.clear()
    return {"reset": True}


@app.get("/healthz", response_class=PlainTextResponse)
def healthz() -> str:
    return "ok"


# --- robots.txt, per host ---------------------------------------------------


@app.get("/robots.txt")
def robots(request: Request) -> Response:
    host = _host(request)
    if host == "static.testsite":
        return PlainTextResponse("User-agent: *\nDisallow: /private/\nCrawl-delay: 1\n")
    if host == "fail.testsite":
        # This host has no robots.txt at all: everything is allowed.
        return PlainTextResponse("not found", status_code=404)
    return PlainTextResponse("User-agent: *\nDisallow: /private/\n")


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return _page(
        "Local test site",
        "<p>This site exists only inside docker compose. The crawler is tested against it.</p>",
    )


# --- bench: a large catalogue with a proper end -------------------------------


@app.get("/bench/list")
def bench_list(page: int = 1) -> Response:
    pages = -(-BENCH_LISTINGS // BENCH_PER_PAGE)
    if page < 1 or page > pages:
        return HTMLResponse(_page("Not found", "<p>No such page.</p>"), status_code=404)
    first = (page - 1) * BENCH_PER_PAGE + 1
    last = min(page * BENCH_PER_PAGE, BENCH_LISTINGS)
    items = "".join(
        f'<li><a class="listing" href="/bench/item/{number}">Apartment {number}</a></li>'
        for number in range(first, last + 1)
    )
    pager = "".join(
        f'<a class="page" href="/bench/list?page={number}">{number}</a> '
        for number in range(1, pages + 1)
        if number != page
    )
    return HTMLResponse(
        _page(f"Listings, page {page} of {pages}", f"<ul>{items}</ul><nav>{pager}</nav>")
    )


@app.get("/bench/item/{number}")
def bench_item(number: int) -> Response:
    if number < 1 or number > BENCH_LISTINGS:
        return HTMLResponse(_page("Not found", "<p>No such listing.</p>"), status_code=404)
    return HTMLResponse(_listing_page("bench", number))


# --- loop: past the end, the last page comes again ----------------------------


@app.get("/loop/list", response_class=HTMLResponse)
def loop_list(page: int = 1) -> str:
    pages = -(-LOOP_LISTINGS // LOOP_PER_PAGE)
    shown = min(max(page, 1), pages)  # a page past the end shows the last page again
    first = (shown - 1) * LOOP_PER_PAGE + 1
    last = min(shown * LOOP_PER_PAGE, LOOP_LISTINGS)
    items = "".join(
        f'<li><a class="listing" href="/loop/item/{number}">Apartment {number}</a></li>'
        for number in range(first, last + 1)
    )
    # There is always a "next" link, even on the last page.
    return _page(
        f"Listings, page {shown}",
        f'<ul>{items}</ul><a class="next" href="/loop/list?page={page + 1}">Next</a>',
    )


@app.get("/loop/item/{number}")
def loop_item(number: int) -> Response:
    if number < 1 or number > LOOP_LISTINGS:
        return HTMLResponse(_page("Not found", "<p>No such listing.</p>"), status_code=404)
    return HTMLResponse(_listing_page("loop", number))


# --- static: robots.txt and redirects -----------------------------------------


@app.get("/static/list", response_class=HTMLResponse)
def static_list() -> str:
    links = [
        ("/static/item/1", "Apartment 1"),
        ("/static/item/2", "Apartment 2"),
        ("/static/item/3", "Apartment 3"),
        ("/static/moved", "Apartment 4, moved"),
        ("/static/moved-to-private", "Redirects to a disallowed path"),
        ("/static/moved-elsewhere", "Redirects to another website"),
        ("/private/owner-notes", "Disallowed by robots.txt"),
        ("/static/gone", "A listing that was removed"),
    ]
    items = "".join(
        f'<li><a class="listing" href="{href}">{escape(text)}</a></li>' for href, text in links
    )
    return _page("Listings", f"<ul>{items}</ul>")


@app.get("/static/item/{number}", response_class=HTMLResponse)
def static_item(number: int) -> str:
    return _listing_page("static", number)


@app.get("/static/moved")
def static_moved() -> Response:
    return RedirectResponse("/static/item/4", status_code=301)


@app.get("/static/moved-to-private")
def static_moved_to_private() -> Response:
    return RedirectResponse("/private/after-redirect", status_code=302)


@app.get("/static/moved-elsewhere")
def static_moved_elsewhere() -> Response:
    return RedirectResponse("http://bench.testsite:8000/bench/item/1", status_code=302)


@app.get("/static/gone")
def static_gone() -> Response:
    return HTMLResponse(_page("Gone", "<p>This listing was removed.</p>"), status_code=410)


@app.get("/private/{path:path}", response_class=HTMLResponse)
def private(path: str) -> str:
    # A polite crawler never gets here. If the request log shows this
    # path, robots.txt was not respected.
    return _page("Private", f"<p>{escape(path)}</p>")


# --- fail: pages that fail in different ways ----------------------------------


@app.get("/fail/list", response_class=HTMLResponse)
def fail_list() -> str:
    links = [
        ("/fail/ok", "Answers at once"),
        ("/fail/timeout-twice", "Times out twice, then answers"),
        ("/fail/throttle-twice", "429 with Retry-After twice, then 200"),
        ("/fail/unavailable-once", "503 once, then 200"),
        ("/fail/always", "Always fails"),
        ("/fail/forbidden", "403"),
    ]
    items = "".join(
        f'<li><a class="listing" href="{href}">{escape(text)}</a></li>' for href, text in links
    )
    return _page("Failures", f"<ul>{items}</ul>")


@app.get("/fail/ok", response_class=HTMLResponse)
def fail_ok() -> str:
    return _page("OK", "<p>This page always answers.</p>")


@app.get("/fail/timeout-twice")
async def fail_timeout_twice() -> Response:
    count = _count("timeout-twice")
    if count <= 2:
        await asyncio.sleep(TIMEOUT_SLEEP_SECONDS)
    return HTMLResponse(_page("Slow at first", f"<p>Answered on request {count}.</p>"))


@app.get("/fail/throttle-twice")
def fail_throttle_twice() -> Response:
    count = _count("throttle-twice")
    if count <= 2:
        return PlainTextResponse(
            "Too many requests",
            status_code=429,
            headers={"Retry-After": str(THROTTLE_RETRY_AFTER_SECONDS)},
        )
    return HTMLResponse(_page("Throttled at first", f"<p>Answered on request {count}.</p>"))


@app.get("/fail/unavailable-once")
def fail_unavailable_once() -> Response:
    count = _count("unavailable-once")
    if count <= 1:
        return PlainTextResponse("Service unavailable", status_code=503)
    return HTMLResponse(_page("Unavailable at first", f"<p>Answered on request {count}.</p>"))


@app.get("/fail/always")
def fail_always() -> Response:
    _count("always")
    return PlainTextResponse("Internal server error", status_code=500)


@app.get("/fail/forbidden")
def fail_forbidden() -> Response:
    _count("forbidden")
    return PlainTextResponse("Forbidden", status_code=403)


# --- slow: time to kill a worker ------------------------------------------------


@app.get("/slow/list", response_class=HTMLResponse)
def slow_list() -> str:
    return _page(
        "Slow listings", '<ul><li><a class="listing" href="/slow/item/1">Slow</a></li></ul>'
    )


@app.get("/slow/item/{number}")
async def slow_item(number: int) -> Response:
    await asyncio.sleep(SLOW_SECONDS)
    return HTMLResponse(_listing_page("slow", number))
