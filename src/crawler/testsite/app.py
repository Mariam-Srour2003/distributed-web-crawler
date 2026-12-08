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
    edit.testsite    listings that can be changed, removed and restored
                     between two crawls; one has a real HTML table
    js.testsite      listings drawn in the browser by a script; over
                     plain HTTP every page is an empty shell

It also keeps a log of every request it receives. Tests read that log:
what a website saw is the proof of how the crawler behaved.
"""

import asyncio
import hashlib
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
                    "referer": request.headers.get("referer", ""),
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
        _reset_listings()
        _bench["delay"] = 0.0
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

# Seconds every bench page waits before it answers. 0 by default; the
# benchmark sets it, so that each page costs what a real website costs
# (scripts/benchmark.sh). /__reset puts it back to 0.
_bench = {"delay": 0.0}


@app.post("/__bench_delay")
def bench_delay(seconds: float) -> dict:
    with _lock:
        _bench["delay"] = max(0.0, min(seconds, 10.0))
    return {"delay": _bench["delay"]}


@app.get("/bench/list")
async def bench_list(page: int = 1) -> Response:
    await asyncio.sleep(_bench["delay"])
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
async def bench_item(number: int) -> Response:
    await asyncio.sleep(_bench["delay"])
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


# --- edit: listings that change, disappear and come back ------------------------
#
# Real sites may not change while the project is being built. These
# listings can be edited between two crawls, to show versions, 304
# answers, removed listings and listings that come back. One of them
# contains a real HTML table. All contact details below are invented.

_DEFAULT_LISTINGS = {
    1: {"rent": 900, "period": "month", "bedrooms": 2, "area": 120, "where": "Hadath, Baabda"},
    2: {"rent": 14400, "period": "year", "bedrooms": 3, "area": 180, "where": "Jounieh, Keserwan"},
    3: {"rent": 650, "period": None, "bedrooms": 1, "area": 70, "where": "Achrafieh, Beirut"},
    4: {"rent": 2500, "period": "month", "bedrooms": 4, "area": 260, "where": "Zahle"},
}
_listings: dict[int, dict] = {}
_removed: set[int] = set()


def _reset_listings() -> None:
    _listings.clear()
    _listings.update({number: dict(values) for number, values in _DEFAULT_LISTINGS.items()})
    _removed.clear()


_reset_listings()


def _rent_label(listing: dict) -> str:
    label = f"USD {listing['rent']:,}"
    return f"{label} / {listing['period']}" if listing["period"] else label


@app.post("/__edit")
def edit_listing(
    item: int,
    rent: int | None = None,
    bedrooms: int | None = None,
    notes: int | None = None,
    seed: str = "",
    around: str | None = None,
) -> dict:
    """Change a listing, as a website would between two crawls.

    `notes` adds that many long paragraphs under a "Notes" heading, made
    unique by `seed`: text no model has embedded yet, for the pipeline's
    scenarios (P13). `around` adds a paragraph under an "Around" heading:
    what is near the listing, for the graph's scenarios (P16).
    """
    with _lock:
        if rent is not None:
            _listings[item]["rent"] = rent
        if bedrooms is not None:
            _listings[item]["bedrooms"] = bedrooms
        if notes is not None:
            _listings[item]["notes"] = [_note(seed, number) for number in range(notes)]
        if around is not None:
            _listings[item]["around"] = around
        return {"item": item, **_listings[item]}


def _note(seed: str, number: int) -> str:
    sentence = (
        f"Note {number + 1} ({seed}): the building has a generator, a water tank and "
        "a shared garden; the street is quiet at night and close to a bakery."
    )
    return " ".join([sentence] * 3)


def _around_html(listing: dict) -> str:
    around = listing.get("around")
    return f"<h2>Around</h2><p>{escape(around)}</p>" if around else ""


@app.post("/__remove")
def remove_listing(item: int) -> dict:
    with _lock:
        _removed.add(item)
    return {"removed": sorted(_removed)}


@app.post("/__restore")
def restore_listing(item: int) -> dict:
    with _lock:
        _removed.discard(item)
    return {"removed": sorted(_removed)}


@app.get("/edit/list", response_class=HTMLResponse)
def edit_list() -> str:
    with _lock:
        shown = {
            number: dict(values) for number, values in _listings.items() if number not in _removed
        }
    cards = "".join(
        f'<li class="card"><a class="listing" href="/edit/item/{number}">Apartment {number}</a>'
        f' <span class="price">{_rent_label(listing)}</span>'
        f' <span class="meta">{listing["where"]} · {listing["area"]} m²'
        f" · {listing['bedrooms']} bedrooms</span>"
        # Contact links on the card, as real sites have them. Invented.
        '<a href="tel:+9611000000">Call</a> <a href="https://wa.me/9611000000">WhatsApp</a></li>'
        for number, listing in sorted(shown.items())
    )
    return _page("Apartments for rent", f'<ul class="cards">{cards}</ul>')


@app.get("/edit/item/{number}")
def edit_item(number: int, request: Request) -> Response:
    with _lock:
        listing = (
            dict(_listings[number]) if number in _listings and number not in _removed else None
        )
    if listing is None:
        # Status 200 with a "not found" message, as some sites answer.
        return HTMLResponse(
            _page(
                "Listing not found", '<p class="not-found">This listing is no longer available.</p>'
            )
        )

    costs = ""
    if number == 2:
        # A real HTML table: the extra content type of the brief.
        costs = (
            "<h2>Yearly costs</h2>"
            '<table class="costs"><caption>Costs in USD</caption>'
            "<thead><tr><th>Item</th><th>Amount</th><th>Paid</th></tr></thead>"
            "<tbody>"
            f"<tr><td>Rent</td><td>{listing['rent']:,}</td><td>Yearly</td></tr>"
            "<tr><td>Building services</td><td>1,200</td><td>Yearly</td></tr>"
            "<tr><td>Generator subscription</td><td>90</td><td>Monthly</td></tr>"
            "</tbody></table>"
        )
    body = (
        '<nav class="menu"><a href="/edit/list">All listings</a> '
        '<a href="/about">About us</a></nav>'
        '<main class="listing">'
        f"<h1>Apartment {number} for rent in {escape(listing['where'])}</h1>"
        f'<p class="price">{_rent_label(listing)}</p>'
        '<ul class="facts">'
        f"<li><span>Reference</span><b>EDIT-{number:03d}</b></li>"
        f"<li><span>Bedrooms</span><b>{listing['bedrooms']}</b></li>"
        f"<li><span>Size</span><b>{listing['area']} m²</b></li>"
        "<li><span>Type</span><b>Apartment</b></li>"
        "</ul>"
        "<h2>Description</h2>"
        "<p>A bright apartment close to schools and shops.<br>Parking and storage included.</p>"
        # Contact details in text and in links. All invented.
        "<p>For a visit call 70 000 000 or +961 1 000 000, or write to office@example.com.</p>"
        '<p><a href="tel:+9611000000">Call the office</a> '
        '<a href="mailto:office@example.com">Send an e-mail</a> '
        '<a href="https://wa.me/9611000000?text=Hello">WhatsApp</a> '
        '<a href="https://t.me/example_office">Telegram</a> '
        f'<a href="/edit/floorplan/{number}">Floor plan</a></p>'
        f"{costs}"
        f"{_around_html(listing)}"
        f"{_notes_html(listing)}"
        "</main>"
        '<aside class="ad">Advertisement: buy furniture today!</aside>'
        '<section class="similar"><h2>Similar properties</h2>'
        '<a href="/edit/item/1">Apartment 1</a></section>'
        "<footer>Example Agency, all rights reserved. Call 01 000 000.</footer>"
        "<script>window.tracking = 1;</script>"
    )
    html = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f"<title>Apartment {number}</title><style>.x{{color:red}}</style></head>"
        f"<body>{body}</body></html>"
    )
    etag = '"' + hashlib.sha256(html.encode("utf-8")).hexdigest()[:16] + '"'
    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers={"ETag": etag})
    return HTMLResponse(html, headers={"ETag": etag})


def _notes_html(listing: dict) -> str:
    notes = listing.get("notes") or []
    if not notes:
        return ""
    return "<h2>Notes</h2>" + "".join(f"<p>{escape(note)}</p>" for note in notes)


# --- js.testsite: listings drawn in the browser --------------------------------
#
# Over plain HTTP every page is the same empty shell. A script asks the
# site's own data service and draws the page. The crawler never calls
# /js/api/ itself: only a page loaded in a browser does.

JS_LISTINGS = 12
JS_PER_PAGE = 6
JS_SLOW_DATA = 10  # the frame of the page appears two seconds before its data
JS_NEVER_FILLED = 11  # the data never arrives: price, rooms and area stay empty
JS_THROTTLED = 12  # the data request answers 429 twice, then works
JS_REMOVED = 9  # the page says "not found", with status 200
JS_SLOW_DATA_SECONDS = 2.0
# Not the places of the editable catalogue: each test learns its own.
JS_PLACES = ["Broummana, Metn", "Amchit, Jbeil", "Tripoli", "Aley"]

_JS_SHELL = (
    '<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Rentals</title></head>'
    "<body><noscript>You need to enable JavaScript to run this app.</noscript>"
    '<div id="root"></div><script src="/js/app.js"></script></body></html>'
)

_JS_APP = r"""
const root = document.getElementById("root");
const path = location.pathname;

function el(html) {
  const holder = document.createElement("div");
  holder.innerHTML = html;
  return holder.firstElementChild;
}

if (path === "/js/list") {
  const page = new URLSearchParams(location.search).get("page") || "1";
  fetch("/js/api/list?page=" + page).then((r) => r.json()).then((data) => {
    const list = el('<ul class="cards"></ul>');
    for (const item of data.items) {
      list.appendChild(el(
        '<li class="card"><a class="listing" href="/js/item/' + item.number + '">' +
        'Apartment ' + item.number + '</a> <span class="offer">Rental</span> ' +
        '<span>USD ' + item.rent + '</span></li>'));
    }
    root.appendChild(el("<h1>Apartments for rent</h1>"));
    root.appendChild(list);
    if (data.next) {
      root.appendChild(el('<a class="next" href="/js/list?page=' + data.next + '">Next</a>'));
    }
  });
} else if (path.startsWith("/js/item/")) {
  const number = path.split("/").pop();
  // The frame first: headings, labels and empty values.
  root.appendChild(el(
    '<main class="listing"><h1 class="title">Apartment ' + number + ' for rent</h1>' +
    '<p class="price"></p>' +
    '<ul class="facts">' +
    '<li><span>Reference</span><b class="reference"></b></li>' +
    '<li><span>Bedrooms</span><b class="rooms"></b></li>' +
    '<li><span>Size</span><b class="area"></b></li>' +
    '<li><span>Type</span><b>Apartment</b></li></ul>' +
    '<h2>Description</h2><p class="description"></p></main>'));
  root.appendChild(el(
    '<section class="similar"><h2>Similar properties</h2>' +
    '<a href="/js/item/99">Apartment 99, for sale</a></section>'));
  // Then the data.
  fetch("/js/api/item/" + number).then((r) => {
    if (r.status === 404) {
      root.innerHTML = '<p class="not-found">This listing is no longer available.</p>';
      return null;
    }
    return r.ok ? r.json() : null;
  }).then((data) => {
    if (!data) return;
    document.querySelector("h1.title").textContent =
      "Apartment " + number + " for rent in " + data.where;
    document.querySelector(".price").textContent = data.price;
    document.querySelector(".reference").textContent = data.reference;
    document.querySelector(".rooms").textContent = data.bedrooms;
    document.querySelector(".area").textContent = data.area;
    document.querySelector(".description").textContent = data.description;
  });
}
"""


@app.get("/js/app.js")
def js_app() -> Response:
    return Response(_JS_APP, media_type="application/javascript")


@app.get("/js/list", response_class=HTMLResponse)
def js_list() -> str:
    return _JS_SHELL


@app.get("/js/item/{number}", response_class=HTMLResponse)
def js_item(number: int) -> str:
    return _JS_SHELL


@app.get("/js/api/list")
def js_api_list(page: int = 1) -> Response:
    pages = -(-JS_LISTINGS // JS_PER_PAGE)
    if page < 1 or page > pages:
        return JSONResponse({"items": [], "next": None}, status_code=404)
    first = (page - 1) * JS_PER_PAGE + 1
    numbers = range(first, min(first + JS_PER_PAGE, JS_LISTINGS + 1))
    return JSONResponse(
        {
            "items": [{"number": number, "rent": 500 + 50 * number} for number in numbers],
            "next": page + 1 if page < pages else None,
        }
    )


@app.get("/js/api/item/{number}")
async def js_api_item(number: int) -> Response:
    if number == JS_REMOVED or not 1 <= number <= JS_LISTINGS:
        return JSONResponse({"error": "not found"}, status_code=404)
    if number == JS_THROTTLED and _count("js-throttled") <= 2:
        return JSONResponse(
            {"error": "too many requests"},
            status_code=429,
            headers={"Retry-After": str(THROTTLE_RETRY_AFTER_SECONDS)},
        )
    if number == JS_SLOW_DATA:
        await asyncio.sleep(JS_SLOW_DATA_SECONDS)
    never = number == JS_NEVER_FILLED
    return JSONResponse(
        {
            "where": JS_PLACES[number % len(JS_PLACES)],
            "price": "" if never else f"USD {500 + 50 * number} / month",
            "reference": f"JS-{number:03d}",
            "bedrooms": "" if never else str(1 + number % 4),
            "area": "" if never else f"{60 + 10 * number} m²",
            # Invented contact details, to be removed by the cleaning.
            "description": "A bright apartment. Call 70 000 000 or write to office@example.com.",
        }
    )
