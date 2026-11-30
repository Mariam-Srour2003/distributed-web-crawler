# Round 1 screening: T1 housing and T6 cars

Date of all fetches: 2026-11-30, 20:57 to 21:13 UTC. Every request used the User-Agent
`distributed-web-crawler-research/0.1 (+https://github.com/Mariam-Srour2003/distributed-web-crawler)`
through `curl -sS -L --max-time 30`. Nothing was bypassed; blocked requests are recorded as blocked.
No site received more than 9 requests (limit 20). The complete fetch log is Appendix A.

Colour rules: GREEN = every hard rule checked by a fetch and the slot confirmed. YELLOW = plausible but
something is unverified or borderline. RED = fails a hard rule.

Personal data: no phone number or e-mail of any seller is copied here.

---

## T1 housing

### Summary per slot

| Slot | Best candidate | Colour | Why |
|---|---|---|---|
| A (static HTML) | The DAG Properties, `www.thedag.co` | GREEN | Static WordPress, price in raw HTML, robots open, terms page is placeholder text only. Runner-up: RAMCO (GREEN, but only 49 items). |
| B (JavaScript) | none found | (RED only) | The only JS-heavy housing site found, `realestate.com.lb`, forbids scraping in its terms. No usable Slot B candidate was found for housing. |
| C (500+ pages) | JSK Real Estate, `www.jskre.com` | YELLOW | 1,919 rent results on 192 list pages, static, robots allows list and item paths; one unclear confidentiality sentence in the terms. Alternative: OLX (YELLOW, terms unreadable). |

Housing weakness: no clean Slot B site. Housing can only fill A and C.

### Candidates

#### H1. The DAG Properties (Slot A)
- URL: https://www.thedag.co/ ; English titles with Arabic text in the same title (bilingual titles), interface in English.
- Colour: GREEN. Static, robots open, no restrictive terms. Size is under 500 items, so it is not a Slot C site.
- Static or JS: static (WordPress, Houzez-style theme). `https://www.thedag.co/city/hazmieh/` returned 200, 195,253 bytes; prices such as `$1,700/mo` and `$500/mo` are in the raw HTML. Item page (final URL under `/properties/...`) returned 200, 203,994 bytes; the value `55,000` (`$55,000/Yearly`) appears 6 times in the raw HTML.
- Size and pagination: `https://www.thedag.co/sitemap.xml` (200, 288,147 bytes) lists 666 URLs, of which 447 are under `/properties/` (item pages), 86 `/city/`, 49 `/area/`, 16 `/type/`. List pagination is `/city/<name>/page/N/` (page 2 seen for Hazmieh, which has 10 properties). List pages plus item pages together are about 600, but that count comes from the sitemap, not from walking pages. Rent and sale are mixed; the number of rent-only items was not measured.
- robots.txt (`https://www.thedag.co/robots.txt`, 200): `User-agent: *` / `Disallow: /wp-admin/` / `Allow: /wp-admin/admin-ajax.php` / `Sitemap: https://www.thedag.co/sitemap.xml`. No Crawl-delay.
- Terms: https://www.thedag.co/terms-and-conditions/ (200). The page body is placeholder text: "Lorem ipsum dolor sit amet, consectetur adipiscing elit." There are no real terms, so nothing forbids crawling.
- Blockers: none seen. Has Login/Register links but listings are public. Shows the agency's own WhatsApp contact; private seller phone numbers: no.
- Fields on an item page: ID (e.g. ED20118), price with period (monthly or yearly), status (for rent / for sale), type, size m², land area, beds, baths, condition, ownership, location (area, district), description.
- Changes over time: yes. Sitemap `lastmod` values run from 2024-06-20 to 2026-11-25; labels such as "Hot Offer"; sort by date exists.
- Requests used: 5 (robots, list, terms, sitemap, item).

#### H2. RAMCO Real Estate Advisers (Slot A)
- URL: https://www.ramcolb.com/ ; English only.
- Colour: GREEN for Slot A, but very small (49 properties).
- Static or JS: built with Next.js but server-rendered; the data is in the plain response. `https://www.ramcolb.com/listings` returned 200, 392,988 bytes, text "49 properties found", with `USD 1,100 / mo` present. Item `https://www.ramcolb.com/listings/19935` returned 200, 94,298 bytes; `2,083` (`USD 2,083 / mo`) found twice. No `__NEXT_DATA__` tag; the page uses `self.__next_f` streaming, and the visible HTML already holds the values.
- Size and pagination: 49 items, all linked from the single `/listings` page as `/listings/<id>`. No pagination seen. `/sitemap.xml` returned 404.
- robots.txt (`https://www.ramcolb.com/robots.txt`, 200, Cloudflare managed): `User-agent: *` / `Content-Signal: search=yes,ai-train=no,use=reference` / `Allow: /`. Named AI crawlers (ClaudeBot, GPTBot, CCBot and others) get `Disallow: /`; our agent is not named. No Crawl-delay. Note the `ai-train=no` signal: data must not be used to train models.
- Terms: https://www.ramcolb.com/terms (200). Most relevant quote: "You may not reproduce, distribute or use any content for commercial purposes". Nothing about automated access.
- Blockers: none. Behind Cloudflare but no challenge for our client. Only the agency's phone is shown.
- Fields: purpose (rent/sale), type, area and city, bedrooms, bathrooms, size sqm, price (USD per month or total), furnishing, parking, features, reference.
- Changes over time: presumably (listings come and go); no dates on items were seen. Unverified.
- Requests used: 6 (robots, home, terms, sitemap 404, list, item).

#### H3. JSK Real Estate (Slots A and C)
- URL: https://www.jskre.com/ ; English, with French via `?lang=fr` (the `?lang=` URLs are disallowed in robots.txt).
- Colour: YELLOW. Everything technical is confirmed; the terms contain one unclear confidentiality sentence (below).
- Static or JS: static (Laravel, server-rendered). `https://www.jskre.com/listings/apartment-for-rent-in-lebanon` returned 200, 206,116 bytes, "799 Results"; the value `16,800` (`$16,800 /Year`) is in the raw HTML. Item `https://www.jskre.com/properties/beautiful-2-bedroom-apartment-for-rent-in-achrafieh-adlieh-l23633` returned 200, 85,341 bytes with `16,800` present.
- Size and pagination: `?page=N`, 10 items per page. `https://www.jskre.com/listings/for-rent?page=162` returned 200 with "1,919 Results" and page links up to 192. So about 192 list pages plus about 1,919 item pages for rent alone (apartments for rent: 799 results, 80 pages). Sale listings were not counted. The sitemap (`/sitemap-main.xml`, 189 URLs) has no property URLs, so discovery must go through list pages.
- robots.txt (`https://www.jskre.com/robots.txt`, 200): `User-agent: *` / `Disallow: /property/` / `Disallow: /property-id/` / `Disallow: /feed` / `Disallow: /*?lang=en` / `Disallow: /*?lang=fr` / `Disallow: /*?type=*` / `Disallow: /*?sort=*` / `Allow: /properties$`. Item pages live under `/properties/<slug>` and list pages under `/listings/...?page=N`; neither matches a Disallow line (`/property/` is a different prefix from `/properties/`). No Crawl-delay.
- Terms: https://www.jskre.com/terms (200). Nothing about crawling or automated access. The sentence that matters: "prices are highly confidential and cannot be disclosed to any third party". It reads as a rule for clients of the agency, but it is unclear, hence yellow.
- Blockers: none. Behind Cloudflare, no challenge. Sets session cookies but does not need them. Shows agency contact buttons only (no private sellers).
- Fields: title, price per year, type, bedrooms, bathrooms, size m², area / district / governorate, reference (e.g. L23633), description, photo count.
- Changes over time: yes; default sort is "Most Recent", reference numbers increase. No explicit date on items.
- Requests used: 8 (robots, home, terms, list, item, sitemap index, deep page 162, sitemap-main).

#### H4. OLX Lebanon / dubizzle Lebanon (Slots A and C)
- URL: https://www.olx.com.lb/ (`www.dubizzle.com.lb` redirects to it); English and Arabic (`/ar/`).
- Colour: YELLOW, leaning red. The terms of use could not be read: the terms link points to `help.olx.com.lb`, which answered 403 with a Cloudflare challenge. The main site itself is not challenged.
- Static or JS: Next.js with server rendering; data is in the plain response and a `__NEXT_DATA__` script is also present. `https://www.olx.com.lb/properties/apartments-villas-for-rent/` returned 200, 1,052,801 bytes, "9,288 ads", 45 ad links (`/ad/<slug>-ID<number>.html`).
- Size and pagination: `?page=N`, 45 ads per page. `...?page=199` returned 200 with 45 ads and page links 197 to 199, so 199 looks like the last reachable page (about 8,955 ads reachable of 9,288). About 199 list pages plus about 9,000 item pages.
- robots.txt (`https://www.olx.com.lb/robots.txt`, 200): `User-agent: *` ... `Disallow: /api/`, `Disallow: /profile/`, `Disallow: *filter=*`, `Disallow: *sorting=*`, `Disallow: */model-*/q-*`, `Allow: /`. Category lists, `?page=` and `/ad/` pages are not disallowed. `Crawl-delay: 10` is set only for ClaudeBot, GPTBot, Meta-ExternalAgent, OAI-SearchBot and Amazonbot; none for `*`.
- Terms: link on the home page is `https://help.olx.com.lb/hc/en-us/articles/45944827460113-What-are-the-terms-of-use`. Fetch result: 403, `Cf-Mitigated: challenge`, page title "Just a moment...". Terms NOT read. No terms page was found on `www.olx.com.lb` itself.
- Blockers: terms unreadable (bot challenge on the help host). Ads are posted by private people and agencies; ad descriptions contain seller phone numbers: yes. Contact buttons need the app or login.
- Fields (property ads; seen on the list page filters): price, property type, bedrooms, bathrooms, size m², furnished, floor, rental duration, ownership, location, posting age, description. An item page for a property was not fetched (the car item page was; see C4).
- Changes over time: yes, heavily (items show "42 minutes ago", "6 days ago").
- Requests used: 6 on `www.olx.com.lb` (shared with theme T6) plus 1 on `help.olx.com.lb` and 1 on `www.dubizzle.com.lb` (redirect to the same robots.txt).

#### H5. Arkan Real Estate (Slot A)
- URL: https://arkanestate.com/ ; English.
- Colour: YELLOW. Static and robots open, but no terms page was found.
- Static or JS: static (WordPress, WpResidence theme). `https://arkanestate.com/properties-for-rent/` returned 200, 249,800 bytes with "1000/month" and "650/month" items in the raw HTML. Item `https://arkanestate.com/properties/ain-saadeh-furnished-apartment/` returned 200, 206,966 bytes; `800,000` found 4 times.
- Size and pagination: `https://arkanestate.com/estate_property-sitemap.xml` lists 228 URLs (227 items plus the index). List pagination `/properties-for-rent/page/N/` (pages 2 to 4 linked from page 1).
- robots.txt (`https://arkanestate.com/robots.txt`, 200): `User-agent: *` / `Disallow: /wp-includes/` / `Sitemap: https://arkanestate.com/sitemap_index.xml`. No Crawl-delay.
- Terms: no terms page found; looked at the links of the rent list page and of one item page (the register box says "I agree with terms & conditions" without a link) and at the sitemap index.
- Blockers: none seen. Agency phone only.
- Fields: price, bedrooms, bathrooms, size m², city, area, property id, status ("Ready to move in"), features and amenities, description.
- Changes over time: yes; sitemap `lastmod` from 2025-09-11 to 2026-11-24.
- Requests used: 5 (robots, list, sitemap index, property sitemap, item).

#### H6. CENTURY 21 Lebanon (Slot A)
- URL: https://www.century21.com.lb/ ; English.
- Colour: YELLOW. Static item pages, but no robots.txt, no terms page found, and list pagination works only through form posts.
- Static or JS: static ASP.NET. `https://www.century21.com.lb/rent-apartment-office-beirut-lebanon` returned 200, 90,241 bytes with `36,000 USD/Year` in raw HTML. Item `https://www.century21.com.lb/113723-Furnished%20Apartment-Rent-Koraytem-Beirut` returned 200, 114,653 bytes; `36,000` found 6 times.
- Size and pagination: tag counts printed on the page: Residential For Sale (111), Residential For Rent (241), Commercial For Sale (4), Commercial For Rent (20), Land (4), Chalet (2), Others (261). Pagination links are `javascript:__doPostBack(...)`, so page 2 and later need an ASP.NET form POST with view state, not a plain GET. Deep pages were not fetched.
- robots.txt: `https://www.century21.com.lb/robots.txt` returned 404 (no robots.txt, so nothing is disallowed).
- Terms: no terms page found; looked at the home page, the rent list page and one item page.
- Blockers: POST-only pagination. Agency phones only.
- Fields: price (USD/year or total), type, purpose, district / city / area, bedrooms, bathrooms, SQM, garage, features.
- Changes over time: presumably; no dates seen. Unverified.
- Requests used: 4 (robots 404, home, list, item).

#### H7. realestate.com.lb (would be Slot B)
- URL: https://www.realestate.com.lb/ ; English and Arabic.
- Colour: RED. The terms forbid scraping.
- Static or JS: Next.js; home page 200, 612,384 bytes, with a `__NEXT_DATA__` script. Listing pages were not fetched after the terms were read.
- robots.txt: `https://www.realestate.com.lb/robots.txt` returned 404.
- Terms: https://www.realestate.com.lb/en/terms-conditions-real-estate-lebanon (200). Quote: "use any automated device, software process or means to access, retrieve, scrape".
- Requests used: 3.

#### H8. Mourjan (would be Slot C)
- URL: https://www.mourjan.com/lb/ ; Arabic and English.
- Colour: RED. The terms forbid robots and scrapers; robots.txt also blocks item pages.
- Static or JS: static PHP; `https://www.mourjan.com/lb/apartments/rental/en/` returned 200, 42,760 bytes.
- robots.txt (`User-agent: *`): `Disallow: /api/`, `Allow: /*/*/2/$` ... `Allow: /*/*/100/$`, then `Disallow: /*/0*/$` ... `Disallow: /*/9*/$`, `Disallow: /detail/`, `Disallow: /search/`. Only list pages 2 to 100 are allowed; URLs ending in a numeric segment are disallowed.
- Terms: https://www.mourjan.com/terms/en/ (200). Quote: "Use any robot, spider, scraper, or other automated means to access Mourjan".
- Requests used: 3.

---

## T6 cars

### Summary per slot

| Slot | Best candidate | Colour | Why |
|---|---|---|---|
| A (static HTML) | AutoLebanon, `autolebanon.com` | YELLOW | Car data is in the plain response (pre-rendered), robots allows `*`, but the terms page needs JavaScript and the site says listings are "not licensed for reuse". Alternative: Fares Motors (YELLOW: static, only 24 cars, no price, no terms page). |
| B (JavaScript) | Kassem Motors, `kassemmotors.com` | YELLOW | Raw HTML has no car data at all (empty SPA shell with a page list); robots open; no terms page; inventory size unknown without a browser. Same pattern: Tohme Motors, Auto Francis. |
| C (500+ pages) | OLX Lebanon, `www.olx.com.lb` | YELLOW | 8,223 car ads, 183 list pages, static; terms unreadable (challenge on the help host). AutoLebanon reaches about 650 pages (YELLOW). Autotrader Lebanon has 3,731 item pages but is RED. |

Cars weakness: no GREEN site in any slot. The two large independent marketplaces (Autotrader Lebanon, Wheelers) forbid robots in their terms.

### Candidates

#### C1. AutoLebanon (Slots A and C, borderline)
- URL: https://autolebanon.com/ ; English and Arabic (`?lang=ar`).
- Colour: YELLOW. Terms could not be read without JavaScript, and the operator states that listings are not licensed for reuse or model training.
- Static or JS: a React single-page app (`/assets/index-CP8FtzQW.js`) whose server sends a pre-rendered text copy inside `<div id="root">`. `https://autolebanon.com/browse` returned 200, 201,682 bytes, "569 listings found", with lines such as "2012 BMW X6 ... $13,500 · 2012 · 135,000 km" (`13,500` found in raw HTML). Item `https://autolebanon.com/listing/41eb4719-bafb-44dd-aed2-53a2bc1cd4f1` returned 200, 12,873 bytes with make, model, year, mileage (`138,404` found 4 times). So the data is available without a browser, although the real site is JS.
- Size and pagination: `https://autolebanon.com/sitemap.xml` (200) has 654 URLs: 616 `/listing/<uuid>`, 10 guides, 8 `/cars/<city>`, 8 `/dealer/...`. The single `/browse` response links all 569 vehicle listings (no pagination in the pre-rendered copy). `/llms.txt` says: 616 listings, 569 of them vehicles, 8 dealers, launched 25 July 2026. Total about 650 pages, nearly all item pages.
- robots.txt (`https://autolebanon.com/robots.txt`, 200): `User-agent: *` / `Allow: /` / `Disallow: /admin` / `Disallow: /dashboard` / `Disallow: /wallet` / `Disallow: /profile` / `Disallow: /my/` / `Disallow: /payment/` / `Disallow: /notifications` / `Disallow: /messages`. Named model-training crawlers get `Disallow: /` (GPTBot, ClaudeBot and others only `/`, `/guides`, `/fuel`, `/vin`); `Scrapy` is named with `Disallow: /`. A comment says: "They may NOT read the listings, the dealer pages or the photographs" (about model builders). No Crawl-delay.
- Terms: https://autolebanon.com/terms returned 200 but only an empty `<div id="root"></div>` (7,283 bytes); the text needs JavaScript. NOT read. `/llms.txt` says listings "are not licensed for reuse".
- Blockers: terms unverified; reuse statement above; a crawler built on Scrapy with the default name would be disallowed by name. Item page shows the dealer name; seller phone numbers on the item page fetched: no (only the site's support contact in the footer).
- Fields: title, price or "Call for price", make, model, year, mileage km, transmission, fuel, condition, city, description, dealer name.
- Changes over time: yes; `/llms.txt` gives daily counts ("accurate as of 2026-11-30"), new listings are reviewed daily. Many dealer items say "Call for price".
- Requests used: 8 logged (9 with the redirect hop): 7 on `autolebanon.com` (home, terms, sitemap, llms.txt, browse, item, main JS bundle) and robots.txt requested on `www.autolebanon.com`, which redirected to `autolebanon.com/robots.txt`. See Appendix A for the exact list.

#### C2. Fares Motors (Slot A)
- URL: https://faresmotors.com/ ; English.
- Colour: YELLOW. Static and robots open, but tiny (24 cars), no price on the item page, no terms page found.
- Static or JS: static WordPress + WooCommerce. Item `https://faresmotors.com/produkt/2019-mercedes-benz-gle400-4matic/` returned 200, 190,767 bytes with title and description in raw HTML ("Only 70,000 km"); no price value was found.
- Size and pagination: `https://faresmotors.com/wp-sitemap-posts-product-1.xml` lists 24 products. No pagination needed.
- robots.txt (`https://faresmotors.com/robots.txt`, 200): `User-agent: *` / `Disallow: /wp-content/uploads/wc-logs/` / `Disallow: /*?add-to-cart=` / `Disallow: /wp-admin/` / `Allow: /wp-admin/admin-ajax.php`. No Crawl-delay.
- Terms: no terms page found; looked at home page links and the WordPress sitemap index (pages, products, categories, tags, users).
- Blockers: none. Dealer's own WhatsApp link only.
- Fields: title (year, make, model), free-text description (colour, engine, km), category, tags. No structured price.
- Changes over time: yes; product `lastmod` from 2026-07-18 to 2026-11-30.
- Requests used: 5 (home, robots, sitemap index, product sitemap, item).

#### C3. Kassem Motors (Slot B)
- URL: https://kassemmotors.com/ ; English.
- Colour: YELLOW. JS rendering confirmed and robots open, but no terms page and the inventory size cannot be measured without a browser.
- Static or JS: JavaScript. `https://kassemmotors.com/CarListing` returned 200, 14,091 bytes: `<div id="root">` holding only a hidden "seo-snapshot" list of page names, one script `/assets/index-yRVPMRRy.js`. Searched the raw HTML for "Mercedes" and "BMW": 0 matches each; no car, no price. The HTML references `https://qtrypzzcjebvfcihiynt.supabase.co` and `https://media.base44.com`, so the data most likely comes from a hosted backend that needs a key (not called).
- Size and pagination: unknown. `https://kassemmotors.com/sitemap.xml` has 7 URLs, including one generic `/CarDetail` (item pages probably use a query parameter). Likely a single dealer's stock (tens of cars): unverified.
- robots.txt (`https://kassemmotors.com/robots.txt`, 200): `User-agent: *` / `Allow: /` / `Sitemap: https://kassemmotors.com/sitemap.xml`. No Crawl-delay.
- Terms: no terms page found; looked at the home page, `/CarListing` and the sitemap.
- Blockers: none seen in plain HTTP. What the rendered page shows (phones, prices) is unverified.
- Fields: unverified (needs a browser). Page descriptions promise "specifications, features, photos, and pricing".
- Changes over time: unverified.
- Requests used: 4 (home, robots, list, sitemap).

#### C4. OLX Lebanon / dubizzle Lebanon (Slots A and C)
- URL: https://www.olx.com.lb/vehicles/cars-for-sale/ ; English and Arabic.
- Colour: YELLOW, leaning red (same reason as H4: terms unreadable behind a Cloudflare challenge on `help.olx.com.lb`).
- Static or JS: server-rendered Next.js. The list page returned 200, 1,394,587 bytes, "8,223 ads"; "Mazda CX-9 2019" appears 12 times in the raw HTML. Item `https://www.olx.com.lb/ad/mazda-cx-9-2019-grand-touring-ID117206123.html` returned 200, 700,651 bytes; `USD 26,000` is present.
- Size and pagination: `?page=N`, 45 ads per page, last page link seen: 183. About 183 list pages plus about 8,200 item pages.
- robots.txt and terms: see H4.
- Blockers: terms unreadable; seller phone numbers appear inside ad descriptions: yes.
- Fields: price (USD), title, location, posting age, kilometers, condition, year, fuel type, transmission, brand, model, version, car type, colour, seller type, description, ad id.
- Changes over time: yes ("42 minutes ago", "2 hours ago", "6 days ago").
- Requests used: shared with H4 (6 on `www.olx.com.lb` in total).

#### C5. Tohme Motors (Slot B)
- URL: https://tohmemotors.com/ ; English.
- Colour: YELLOW. Same pattern as Kassem Motors.
- Static or JS: JavaScript. `https://tohmemotors.com/showroom` returned 200, 14,264 bytes: `<div id="root">` with a hidden page list only; "Mercedes" 0 matches, "BMW" 0 matches. References `https://media.base44.com`.
- Size: unknown; sitemap has 8 URLs (`/showroom`, `/about`, `/contact`, `/dashboard`, `/distribution`, ...).
- robots.txt (200): `User-agent: *` / `Allow: /` / `Sitemap: https://tohmemotors.com/sitemap.xml`.
- Terms: no terms page found; looked at home, `/showroom` and the sitemap.
- Requests used: 4 (robots, home, sitemap, list).

#### C6. Auto Francis (Slot B)
- URL: https://autofrancis.com/ ; English.
- Colour: YELLOW. Same pattern again.
- Static or JS: JavaScript. `https://autofrancis.com/Vehicles` returned 200, 12,689 bytes: `<div id="root">` with a hidden page list only; "Mercedes" 0, "BMW" 0. References `https://qtrypzzcjebvfcihiynt.supabase.co`.
- Size: unknown; sitemap has 8 URLs (`/Vehicles`, `/VehicleDetail`, `/ManageVehicles`, ...).
- robots.txt (200): `User-agent: *` / `Allow: /` / `Sitemap: https://autofrancis.com/sitemap.xml`.
- Terms: no terms page found; looked at home, `/Vehicles` and the sitemap.
- Requests used: 4 (robots, home, sitemap, list).

#### C7. G. Mouawad Motors (borderline between A and B)
- URL: https://www.gmouawadmotors.com/ ; English.
- Colour: YELLOW. Borderline: a JS app whose plain response already contains car names and descriptions but no price.
- Static or JS: SPA with a pre-rendered text copy. `https://www.gmouawadmotors.com/CarListing` returned 200, 14,888 bytes; "Mercedes" appears 66 times (car names), no `$` price. Item `https://www.gmouawadmotors.com/cars/2019-bmw-x5-xdrive40i-4eb39b` returned 200, 11,422 bytes with "73,000 mi, 335 HP" and a description; no price.
- Size: `https://www.gmouawadmotors.com/sitemap.xml` has 72 URLs, 67 of them `/cars/<slug>`.
- robots.txt (200): `User-agent: *` / `Allow: /` / `Disallow: /FontManager` / `Disallow: /HeroFontManager` / `Disallow: /HeroVideoManager` / `Disallow: /Manage360Views` / `Disallow: /ManageCarImages`.
- Terms: no terms page found; looked at home, `/CarListing` and the sitemap.
- Fields in plain HTML: title (year, make, model), mileage, horsepower, body type, description. Price: not present.
- Requests used: 5 (home, robots, list, sitemap, item).

#### C8. Autotrader Lebanon (would be Slots A and C)
- URL: https://www.autotrader.com.lb/ ; English and Arabic.
- Colour: RED. The terms forbid robots and scrapers.
- Static or JS: static PHP. `https://www.autotrader.com.lb/cars/` returned 200, 305,934 bytes; `$18,200` item present. Pagination `/cars/page-N/`. Item sitemap `https://cdn.autotrader.com.lb/cat/uploads/sitemap/sitemap_item_detail.xml.gz` lists 3,731 item URLs.
- robots.txt (200): `User-agent: *` / `Disallow: /build` / `Disallow: /bundles` / `Disallow: /index.php*` / `disallow: *show_per_page` / `disallow: *sort_field=item_price`.
- Terms: https://www.autotrader.com.lb/terms-condition/ (200). Quote: "use any robot spider, scraper or other automated means to access autotrader.com.lb".
- Blockers: terms. List pages also show seller names.
- Requests used: 5 on `www.autotrader.com.lb`, 1 on `cdn.autotrader.com.lb`.

#### C9. Wheelers (new cars)
- URL: https://www.wheelers.me/en/lebanon/cars/ ; English and Arabic.
- Colour: RED. The terms forbid robots.
- robots.txt (200): `User-Agent: *` / `Disallow:` / `Allow: /` / `Disallow: /en/admin/` / `Disallow: /ar/admin/`.
- Terms: https://wheelers.me/en/lebanon/pages/terms-and-conditions/ (200). Quote: "using any robot, spider or other automatic device, or a manual process".
- Requests used: 3.

---

## Could not verify

- OLX terms of use: the only terms link goes to `help.olx.com.lb`, which returned 403 with a Cloudflare challenge ("Just a moment..."). Not bypassed. Whether OLX forbids scraping is unknown.
- AutoLebanon terms: `https://autolebanon.com/terms` is rendered by JavaScript; the plain response has an empty root. A keyword search of the main JS bundle found no terms text. Not read.
- Inventory size, data fields and personal data on Kassem Motors, Tohme Motors and Auto Francis: all need a headless browser.
- Number of rent-only items on The DAG and Arkan; number of sale listings on JSK.
- CENTURY 21 Lebanon deep pagination (form POST only) and total list page count.
- OpenSooq Lebanon (`lb.opensooq.com`): robots.txt read (200); the home page download timed out at 30 seconds after 342,718 bytes; the guessed terms URL returned 404. Terms not found, site not assessed further.
- Whether item data changes over time on RAMCO and CENTURY 21 (no dates on pages).
- Seller phone numbers on OLX property ads (only a car ad was fetched; it had phone numbers in the description).

## Rejected quickly

Housing:
- `www.sakanlb.com` (SakanLB): open robots and no anti-crawling terms, but the rent search shows "No properties match" and the sitemap has 30 URLs with no property pages. Empty.
- `www.ffarealestate.com`: investment company, 48 sitemap URLs, no rental listings.
- `www.hayekgroup.com`: construction group; home page also carries injected pharmacy spam links.
- `verticarealty.com`: a Florida (US) company.
- `www.karamrealestate.com`: Michigan (US) agent. `www.brikrealestate.com`: Georgia (US).
- `www.mena.rent`: Wix site covering many countries; a city page with price ranges, few listings.
- `propertiesnavigator.com`: the Jounieh rent page returned "no advertisment found".
- `www.realestatelebanon.com`: developer directory, not rental listings; robots.txt blocks several bots.
- `www.expat.com`: international, not Lebanese (robots.txt only was read).
- `lb.waseet.net`: robots.txt has `Disallow: /*?page=*` (pagination disallowed).
- `www.zaarour.com`: robots.txt `User-agent: *` / `Disallow: /`.
- `www.remax.com.lb`, `www.kwlebanon.com`: TLS handshake failed. `sodeco-gestion.com`, `www.propertyfinder.com.lb`: certificate name mismatch. `www.bsre.com`, `www.beirutrentals.com`: untrusted certificate.
- `www.lebanon-realestate.com`, `www.barakatrealestate.com`, `www.beiruthomes.com`, `www.lebanonproperties.com`, `www.propertiesinlebanon.com`: parked domains (JavaScript redirect to `/lander`). `www.lebanonrealestate.com`: domain for sale. `www.lebanon-property.com`: "Launching soon". `pluspropertieslebanon.com`: 403.
- Did not resolve (DNS): `www.sakan.com.lb`, `www.homeslebanon.com`, `www.property.com.lb`, `www.kensingtonlebanon.com`, `www.coldwellbanker.com.lb`, `www.estate.com.lb`, `www.capstonelb.com`, `www.cbl.com.lb`, `www.platinumrealestatelb.com`, `www.lre.com.lb`, `www.aqar.com.lb` and other guesses listed in Appendix A.

Cars:
- `www.lebanoncars.net`: robots.txt `User-agent: *` / `Disallow: /`.
- `www.autobeeb.com`: 403 on robots.txt for our client.
- `www.impexlb.com`: non-standard status 702 with a firewall block page.
- `www.carsemsar.com`: covers Qatar, Bahrain, Egypt, Saudi Arabia, Kuwait and UAE, not Lebanon.
- `www.oneownermotors.com`: 5 listings, mileage in miles, not clearly Lebanese.
- `www.rymco.com`: new-car dealer brochure site (129 sitemap URLs, PDFs), no used-car listing data checked.
- `www.dealsonwheelslb.com`: auction and shipping service, empty SPA shell.
- `www.yallamotor.com`: regional (Gulf) site; only robots.txt read.
- `www.selectiveautomotive.com`, `www.elegantmotors.com`: parked domains. `www.carsinmotion.com`: connection timed out.
- Did not resolve (DNS): `www.oto.com.lb`, `www.cars.com.lb`, `www.motors.com.lb`, `www.lebcars.com`, `www.autotraderlb.com`, `www.carxlb.com`, `www.carx.com.lb`, `www.sportslineexpo.com`, `www.achkarcars.com`, `www.karoutcars.com`.

Both themes: `www.mourjan.com` (RED, see H8) also has a cars section; `lb.opensooq.com` not assessed (see above).

---

## Appendix A: every fetch (grouped by host, most requests first)

Status "-" means no HTTP response (DNS, TLS or connection error; the curl error is in the note).

### www.jskre.com (8 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:57:36Z | `https://www.jskre.com/robots.txt` | 200 | 220 |  |
| 2026-11-30T20:58:27Z | `https://www.jskre.com/` | 200 | 186967 |  |
| 2026-11-30T20:59:09Z | `https://www.jskre.com/terms` | 200 | 56700 |  |
| 2026-11-30T21:04:15Z | `https://www.jskre.com/listings/apartment-for-rent-in-lebanon` | 200 | 206116 |  |
| 2026-11-30T21:05:58Z | `https://www.jskre.com/properties/beautiful-2-bedroom-apartment-for-rent-in-achrafieh-adlieh-l23633` | 200 | 85341 |  |
| 2026-11-30T21:06:08Z | `https://www.jskre.com/sitemap.xml` | 200 | 298 |  |
| 2026-11-30T21:08:35Z | `https://www.jskre.com/listings/for-rent?page=162` | 200 | 207518 |  |
| 2026-11-30T21:11:21Z | `https://www.jskre.com/sitemap-main.xml` | 200 | 45278 |  |

### autolebanon.com (7 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:02:12Z | `https://autolebanon.com/` | 200 | 15659 |  |
| 2026-11-30T21:02:40Z | `https://autolebanon.com/terms` | 200 | 7283 |  |
| 2026-11-30T21:02:42Z | `https://autolebanon.com/sitemap.xml` | 200 | 118115 |  |
| 2026-11-30T21:03:06Z | `https://autolebanon.com/llms.txt` | 200 | 7774 |  |
| 2026-11-30T21:03:18Z | `https://autolebanon.com/browse` | 200 | 201682 |  |
| 2026-11-30T21:03:43Z | `https://autolebanon.com/listing/41eb4719-bafb-44dd-aed2-53a2bc1cd4f1` | 200 | 12873 |  |
| 2026-11-30T21:11:41Z | `https://autolebanon.com/assets/index-CP8FtzQW.js` | 200 | 1823582 |  |

### www.olx.com.lb (6 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:57:32Z | `https://www.olx.com.lb/robots.txt` | 200 | 1399 |  |
| 2026-11-30T20:58:22Z | `https://www.olx.com.lb/` | 200 | 448902 |  |
| 2026-11-30T21:04:10Z | `https://www.olx.com.lb/vehicles/cars-for-sale/` | 200 | 1394587 |  |
| 2026-11-30T21:06:01Z | `https://www.olx.com.lb/properties/apartments-villas-for-rent/` | 200 | 1052801 |  |
| 2026-11-30T21:08:49Z | `https://www.olx.com.lb/ad/mazda-cx-9-2019-grand-touring-ID117206123.html` | 200 | 700651 |  |
| 2026-11-30T21:09:53Z | `https://www.olx.com.lb/properties/apartments-villas-for-rent/?page=199` | 200 | 1050367 |  |

### www.ramcolb.com (6 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:57:38Z | `https://www.ramcolb.com/robots.txt` | 200 | 2676 |  |
| 2026-11-30T20:58:29Z | `https://www.ramcolb.com/` | 200 | 127364 |  |
| 2026-11-30T20:59:11Z | `https://www.ramcolb.com/terms` | 200 | 46662 |  |
| 2026-11-30T21:04:16Z | `https://www.ramcolb.com/sitemap.xml` | 404 | 13132 |  |
| 2026-11-30T21:05:59Z | `https://www.ramcolb.com/listings` | 200 | 392988 |  |
| 2026-11-30T21:06:09Z | `https://www.ramcolb.com/listings/19935` | 200 | 94298 |  |

### www.autotrader.com.lb (5 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:04:06Z | `https://www.autotrader.com.lb/robots.txt` | 200 | 358 |  |
| 2026-11-30T21:04:55Z | `https://www.autotrader.com.lb/` | 200 | 143919 |  |
| 2026-11-30T21:04:58Z | `https://www.autotrader.com.lb/sitemap.xml` | 200 | 1114 |  |
| 2026-11-30T21:05:09Z | `https://www.autotrader.com.lb/terms-condition/` | 200 | 124161 |  |
| 2026-11-30T21:05:16Z | `https://www.autotrader.com.lb/cars` | 200 | 305934 | final URL https://www.autotrader.com.lb/cars/ |

### www.gmouawadmotors.com (5 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:44Z | `https://www.gmouawadmotors.com/` | 200 | 8290 |  |
| 2026-11-30T21:07:40Z | `https://www.gmouawadmotors.com/robots.txt` | 200 | 207 |  |
| 2026-11-30T21:07:57Z | `https://www.gmouawadmotors.com/CarListing` | 200 | 14888 |  |
| 2026-11-30T21:08:29Z | `https://www.gmouawadmotors.com/sitemap.xml` | 200 | 77898 |  |
| 2026-11-30T21:09:16Z | `https://www.gmouawadmotors.com/cars/2019-bmw-x5-xdrive40i-4eb39b` | 200 | 11422 |  |

### arkanestate.com (5 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:07:35Z | `https://arkanestate.com/robots.txt` | 200 | 94 |  |
| 2026-11-30T21:07:46Z | `https://arkanestate.com/properties-for-rent/` | 200 | 249800 |  |
| 2026-11-30T21:08:33Z | `https://arkanestate.com/sitemap_index.xml` | 200 | 2217 |  |
| 2026-11-30T21:09:11Z | `https://arkanestate.com/estate_property-sitemap.xml` | 200 | 69689 |  |
| 2026-11-30T21:09:45Z | `https://arkanestate.com/properties/ain-saadeh-furnished-apartment/` | 200 | 206966 |  |

### www.thedag.co (5 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:07:36Z | `https://www.thedag.co/robots.txt` | 200 | 115 |  |
| 2026-11-30T21:07:52Z | `https://www.thedag.co/city/hazmieh/` | 200 | 195253 |  |
| 2026-11-30T21:08:32Z | `https://www.thedag.co/terms-and-conditions/` | 200 | 157749 |  |
| 2026-11-30T21:08:37Z | `https://www.thedag.co/sitemap.xml` | 200 | 288147 |  |
| 2026-11-30T21:09:42Z | `https://www.thedag.co/property/prime-coffee-shop-or-restaurant-for-rent-in-badaro-street-250-sqm-200-terrace-corner-----/` | 200 | 203994 | final URL https://www.thedag.co/properties/prime-coffee-shop-or-restaurant-for-rent-in-badaro-street-250-sqm-200-terrace-corner-%d9%85%d8%b7%d8%b9%d9%85-%d8%a3%d9%88-%d9%85%d9%82%d9%87%d9%89-%d8%b1%d8%a7%d9%82%d9%8d-%d9%84%d9%84%d8%a5/ |

### www.sakanlb.com (5 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:43Z | `https://www.sakanlb.com/` | 200 | 75754 | final URL https://www.sakanlb.com/en |
| 2026-11-30T21:11:06Z | `https://www.sakanlb.com/robots.txt` | 200 | 233 |  |
| 2026-11-30T21:11:08Z | `https://www.sakanlb.com/en/terms` | 200 | 67609 |  |
| 2026-11-30T21:11:11Z | `https://www.sakanlb.com/en/search?purpose=RENT` | 200 | 73804 |  |
| 2026-11-30T21:11:20Z | `https://www.sakanlb.com/sitemap.xml` | 200 | 10599 |  |

### www.century21.com.lb (4 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:57:41Z | `https://www.century21.com.lb/robots.txt` | 404 | 1245 |  |
| 2026-11-30T20:58:40Z | `https://www.century21.com.lb/` | 200 | 114012 |  |
| 2026-11-30T21:06:00Z | `https://www.century21.com.lb/rent-apartment-office-beirut-lebanon` | 200 | 90241 |  |
| 2026-11-30T21:09:51Z | `https://www.century21.com.lb/113723-Furnished%20Apartment-Rent-Koraytem-Beirut` | 200 | 114653 |  |

### faresmotors.com (4 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:07:39Z | `https://faresmotors.com/robots.txt` | 200 | 318 |  |
| 2026-11-30T21:08:31Z | `https://faresmotors.com/wp-sitemap.xml` | 200 | 636 |  |
| 2026-11-30T21:08:43Z | `https://faresmotors.com/produkt/2019-mercedes-benz-gle400-4matic/` | 200 | 190767 |  |
| 2026-11-30T21:09:17Z | `https://faresmotors.com/wp-sitemap-posts-product-1.xml` | 200 | 3240 |  |

### www.mourjan.com (3 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:57:35Z | `https://www.mourjan.com/robots.txt` | 200 | 9242 |  |
| 2026-11-30T20:58:42Z | `https://www.mourjan.com/lb/apartments/rental/en/` | 200 | 42760 |  |
| 2026-11-30T20:59:17Z | `https://www.mourjan.com/terms/en/` | 200 | 23960 |  |

### www.realestate.com.lb (3 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:57:36Z | `https://www.realestate.com.lb/robots.txt` | 404 | 37986 |  |
| 2026-11-30T20:58:32Z | `https://www.realestate.com.lb/` | 200 | 612384 |  |
| 2026-11-30T20:59:12Z | `https://www.realestate.com.lb/terms-conditions-real-estate-lebanon` | 200 | 103825 | final URL https://www.realestate.com.lb/en/terms-conditions-real-estate-lebanon |

### lb.opensooq.com (3 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:57:39Z | `https://lb.opensooq.com/robots.txt` | 200 | 9018 |  |
| 2026-11-30T20:59:27Z | `https://lb.opensooq.com/en` | 200 | 342718 | partial: curl: (28) Operation timed out after 30007 milliseconds with |
| 2026-11-30T21:09:57Z | `https://lb.opensooq.com/en/site/page?view=termsOfUse` | 404 | 290753 |  |

### www.ffarealestate.com (3 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:00:48Z | `https://www.ffarealestate.com/robots.txt` | 200 | 170 |  |
| 2026-11-30T21:02:19Z | `https://www.ffarealestate.com/` | 200 | 258385 |  |
| 2026-11-30T21:04:17Z | `https://www.ffarealestate.com/sitemap.xml` | 200 | 5841 |  |

### www.rymco.com (3 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:01:33Z | `https://www.rymco.com/robots.txt` | 200 | 57 | final URL https://rymco.com/robots.txt |
| 2026-11-30T21:02:17Z | `https://www.rymco.com/` | 200 | 258102 | final URL https://rymco.com/ |
| 2026-11-30T21:04:21Z | `https://www.rymco.com/sitemap.xml` | 200 | 23437 | final URL https://rymco.com/sitemap.xml |

### autofrancis.com (3 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:02:14Z | `https://autofrancis.com/` | 200 | 13064 |  |
| 2026-11-30T21:02:45Z | `https://autofrancis.com/sitemap.xml` | 200 | 1294 |  |
| 2026-11-30T21:04:09Z | `https://autofrancis.com/Vehicles` | 200 | 12689 |  |

### tohmemotors.com (3 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:02:14Z | `https://tohmemotors.com/` | 200 | 13893 |  |
| 2026-11-30T21:02:45Z | `https://tohmemotors.com/sitemap.xml` | 200 | 1288 |  |
| 2026-11-30T21:04:08Z | `https://tohmemotors.com/showroom` | 200 | 14264 |  |

### kassemmotors.com (3 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:07:43Z | `https://kassemmotors.com/robots.txt` | 200 | 69 |  |
| 2026-11-30T21:07:57Z | `https://kassemmotors.com/CarListing` | 200 | 14091 |  |
| 2026-11-30T21:08:28Z | `https://kassemmotors.com/sitemap.xml` | 200 | 1139 |  |

### www.realestatelebanon.com (3 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:00Z | `https://www.realestatelebanon.com/` | 200 | 34412 |  |
| 2026-11-30T21:11:56Z | `https://www.realestatelebanon.com/robots.txt` | 200 | 442 |  |
| 2026-11-30T21:12:00Z | `https://www.realestatelebanon.com/grid-listings-filterscol.html` | 200 | 13690 |  |

### www.carsemsar.com (2 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:57:41Z | `https://www.carsemsar.com/robots.txt` | 200 | 174 |  |
| 2026-11-30T20:58:40Z | `https://www.carsemsar.com/` | 200 | 16265 |  |

### www.wheelers.me (2 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:58:44Z | `https://www.wheelers.me/robots.txt` | 200 | 135 |  |
| 2026-11-30T20:59:19Z | `https://www.wheelers.me/` | 200 | 92544 | final URL https://www.wheelers.me/en/lebanon/cars/ |

### www.lebanon-realestate.com (2 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:58:46Z | `https://www.lebanon-realestate.com/robots.txt` | 200 | 66 |  |
| 2026-11-30T20:59:24Z | `https://www.lebanon-realestate.com/` | 200 | 114 |  |

### www.hayekgroup.com (2 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:00:47Z | `https://www.hayekgroup.com/robots.txt` | 200 | 0 |  |
| 2026-11-30T21:02:26Z | `https://www.hayekgroup.com/` | 200 | 31566 |  |

### www.oneownermotors.com (2 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:01:32Z | `https://www.oneownermotors.com/robots.txt` | 200 | 24 |  |
| 2026-11-30T21:02:15Z | `https://www.oneownermotors.com/` | 200 | 197961 | final URL https://oneownermotors.com/ |

### www.barakatrealestate.com (2 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:01:51Z | `https://www.barakatrealestate.com/robots.txt` | 200 | 66 |  |
| 2026-11-30T21:02:26Z | `https://www.barakatrealestate.com/` | 200 | 114 |  |

### verticarealty.com (2 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:02:21Z | `https://verticarealty.com/` | 200 | 126771 |  |
| 2026-11-30T21:04:18Z | `https://verticarealty.com/wp-sitemap.xml` | 200 | 294 |  |

### oneownermotors.com (2 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:04:19Z | `https://oneownermotors.com/wp-sitemap.xml` | 200 | 2279 | final URL https://oneownermotors.com/sitemap_index.xml |
| 2026-11-30T21:06:07Z | `https://oneownermotors.com/listings-sitemap.xml` | 200 | 2008 |  |

### propertiesnavigator.com (2 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:07:34Z | `https://propertiesnavigator.com/robots.txt` | 200 | 85 |  |
| 2026-11-30T21:07:43Z | `https://propertiesnavigator.com/en/real-estate/for-rent/Lebanon/Kesrouane/Jounieh/apartments/` | 200 | 655412 |  |

### www.mena.rent (2 requests)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:07:38Z | `https://www.mena.rent/robots.txt` | 200 | 487 |  |
| 2026-11-30T21:07:53Z | `https://www.mena.rent/cities/jounieh` | 200 | 751567 |  |

### www.expat.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:57:40Z | `https://www.expat.com/robots.txt` | 200 | 1731 |  |

### www.remax.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:57:40Z | `https://www.remax.com.lb/robots.txt` | - | 0 | no HTTP response: curl error 35 schannel: next InitializeSecurityContext failed: SEC_E_ILLEG |

### www.autobeeb.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:57:42Z | `https://www.autobeeb.com/robots.txt` | 403 | 1233 |  |

### www.lebanoncars.net (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:57:43Z | `https://www.lebanoncars.net/robots.txt` | 200 | 596 |  |

### www.oto.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:58:44Z | `https://www.oto.com.lb/robots.txt` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.sakan.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:58:46Z | `https://www.sakan.com.lb/robots.txt` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.homeslebanon.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:58:48Z | `https://www.homeslebanon.com/robots.txt` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.sodeco-gestion.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:58:48Z | `https://www.sodeco-gestion.com/robots.txt` | - | 0 | no HTTP response: curl error 60 schannel: SNI or certificate check failed: SEC_E_WRONG_PRINC |

### www.property.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:58:50Z | `https://www.property.com.lb/robots.txt` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.cars.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:58:51Z | `https://www.cars.com.lb/robots.txt` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.motors.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:58:51Z | `https://www.motors.com.lb/robots.txt` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### help.olx.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:59:08Z | `https://help.olx.com.lb/hc/en-us/articles/45944827460113-What-are-the-terms-of-use` | 403 | 5803 |  |

### www.sakrrealestate.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:00:28Z | `https://www.sakrrealestate.com/robots.txt` | 200 | 258450 | final URL https://sakrpower.com/ |

### www.verticarealty.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:00:49Z | `https://www.verticarealty.com/robots.txt` | 200 | 118 | final URL https://verticarealty.com/robots.txt |

### www.kensingtonlebanon.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:00:54Z | `https://www.kensingtonlebanon.com/robots.txt` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.coldwellbanker.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:00:54Z | `https://www.coldwellbanker.com.lb/robots.txt` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### lb.waseet.net (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:00:55Z | `https://lb.waseet.net/robots.txt` | 200 | 4510 |  |

### www.dubizzle.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:01:06Z | `https://www.dubizzle.com.lb/robots.txt` | 200 | 1399 | final URL https://www.olx.com.lb/robots.txt |

### www.autofrancis.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:01:06Z | `https://www.autofrancis.com/robots.txt` | 200 | 68 | final URL https://autofrancis.com/robots.txt |

### www.tohmemotors.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:01:08Z | `https://www.tohmemotors.com/robots.txt` | 200 | 68 | final URL https://tohmemotors.com/robots.txt |

### www.carsinmotion.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:01:11Z | `https://www.carsinmotion.com/robots.txt` | - | 0 | no HTTP response: curl error 28 Failed to connect to www |

### www.impexlb.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:01:37Z | `https://www.impexlb.com/robots.txt` | 702 | 635 |  |

### www.autolebanon.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:01:39Z | `https://www.autolebanon.com/robots.txt` | 200 | 5489 | final URL https://autolebanon.com/robots.txt |

### www.lebcars.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:01:42Z | `https://www.lebcars.com/robots.txt` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.yallamotor.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:01:42Z | `https://www.yallamotor.com/robots.txt` | 200 | 2737 |  |

### www.zaarour.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:01:43Z | `https://www.zaarour.com/robots.txt` | 200 | 292 |  |

### www.primeconsult.net (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:01:47Z | `https://www.primeconsult.net/robots.txt` | 404 | 4511 |  |

### wheelers.me (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:02:47Z | `https://wheelers.me/en/lebanon/pages/terms-and-conditions/` | 200 | 83946 |  |

### www.autotraderlb.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:04:06Z | `https://www.autotraderlb.com/robots.txt` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### autotraderlebanon.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:04:07Z | `https://autotraderlebanon.com/robots.txt` | - | 0 | no HTTP response: curl error 6 Could not resolve host: autotraderlebanon |

### www.carxlb.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:04:07Z | `https://www.carxlb.com/robots.txt` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.carx.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:04:08Z | `https://www.carx.com.lb/robots.txt` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### cdn.autotrader.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:05:23Z | `https://cdn.autotrader.com.lb/cat/uploads/sitemap/sitemap_item_detail.xml.gz` | 200 | 67464 |  |

### sodeco-gestion.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:35Z | `https://sodeco-gestion.com/` | - | 0 | no HTTP response: curl error 60 schannel: SNI or certificate check failed: SEC_E_WRONG_PRINC |

### www.propertyfinder.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:36Z | `https://www.propertyfinder.com.lb/` | - | 0 | no HTTP response: curl error 60 schannel: SNI or certificate check failed: SEC_E_WRONG_PRINC |

### www.lebanon-property.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:37Z | `https://www.lebanon-property.com/` | 200 | 92761 | final URL https://lebanon-property.com/ |

### www.estate.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:38Z | `https://www.estate.com.lb/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.capstonelb.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:38Z | `https://www.capstonelb.com/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.brikrealestate.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:39Z | `https://www.brikrealestate.com/` | 200 | 5540 |  |

### www.beiruthomes.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:40Z | `https://www.beiruthomes.com/` | 200 | 114 |  |

### www.cbl.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:41Z | `https://www.cbl.com.lb/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.karamrealestate.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:41Z | `https://www.karamrealestate.com/` | 200 | 47808 | final URL https://karamrealestate.com/ |

### www.platinumrealestatelb.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:43Z | `https://www.platinumrealestatelb.com/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.sportslineexpo.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:44Z | `https://www.sportslineexpo.com/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.achkarcars.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:49Z | `https://www.achkarcars.com/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.selectiveautomotive.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:49Z | `https://www.selectiveautomotive.com/` | 200 | 114 |  |

### www.kassemmotors.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:50Z | `https://www.kassemmotors.com/` | 200 | 13891 | final URL https://kassemmotors.com/ |

### www.karoutcars.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:52Z | `https://www.karoutcars.com/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.faresmotors.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:53Z | `https://www.faresmotors.com/` | 200 | 259127 | final URL https://faresmotors.com/ |

### www.elegantmotors.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:06:58Z | `https://www.elegantmotors.com/` | 200 | 114 |  |

### www.sakrrealestate.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:07:03Z | `https://www.sakrrealestate.com.lb/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.lre.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:07:03Z | `https://www.lre.com.lb/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.aqar.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:07:03Z | `https://www.aqar.com.lb/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.dealsonwheelslb.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:07:04Z | `https://www.dealsonwheelslb.com/` | 200 | 8712 |  |

### www.kwlebanon.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:09:59Z | `https://www.kwlebanon.com/` | - | 0 | no HTTP response: curl error 35 schannel: next InitializeSecurityContext failed: SEC_E_ILLEG |

### www.lebanonrealestate.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:15Z | `https://www.lebanonrealestate.com/` | 200 | 17059 |  |

### www.aqaratlebanon.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:16Z | `https://www.aqaratlebanon.com/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.rentlb.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:16Z | `https://www.rentlb.com/` | - | 0 | no HTTP response: curl error 28 Failed to connect to www |

### www.semsar.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:38Z | `https://www.semsar.com.lb/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.bayt.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:38Z | `https://www.bayt.com.lb/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.akarat.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:38Z | `https://www.akarat.com.lb/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.homelb.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:39Z | `https://www.homelb.com/` | 403 | 5698 | final URL https://www.hugedomains.com/domain_profile.cfm?d=homelb.com |

### www.propertylb.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:39Z | `https://www.propertylb.com/` | 200 | 3343 | final URL https://www.qtr.com/ |

### www.lebanonproperties.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:42Z | `https://www.lebanonproperties.com/` | 200 | 114 |  |

### www.beytna.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:43Z | `https://www.beytna.com/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.re-max.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:45Z | `https://www.re-max.com.lb/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### remax.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:45Z | `https://remax.com.lb/` | - | 0 | no HTTP response: curl error 35 schannel: next InitializeSecurityContext failed: SEC_E_ILLEG |

### www.c21lebanon.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:10:46Z | `https://www.c21lebanon.com/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### pluspropertieslebanon.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:12:26Z | `https://pluspropertieslebanon.com/` | 403 | 52 |  |

### www.estatelebanon.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:12:28Z | `https://www.estatelebanon.com/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.propertiesinlebanon.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:12:29Z | `https://www.propertiesinlebanon.com/` | 200 | 114 |  |

### www.immobilier.com.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:12:31Z | `https://www.immobilier.com.lb/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.lebanon.realestate (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:12:32Z | `https://www.lebanon.realestate/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.aqarilb.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:12:32Z | `https://www.aqarilb.com/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.rentinlebanon.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:12:33Z | `https://www.rentinlebanon.com/` | 404 | 355 | final URL https://www.rentinlebanon.com/404.html |

### www.beirutrentals.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:12:35Z | `https://www.beirutrentals.com/` | - | 0 | no HTTP response: curl error 60 schannel: SEC_E_UNTRUSTED_ROOT (0x80090325) - The certificat |

### www.baytlb.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:12:35Z | `https://www.baytlb.com/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.dorms.lb (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:12:36Z | `https://www.dorms.lb/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |

### www.bsre.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:12:36Z | `https://www.bsre.com/` | - | 0 | no HTTP response: curl error 60 schannel: SEC_E_UNTRUSTED_ROOT (0x80090325) - The certificat |

### www.maskanlb.com (1 request)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T21:12:37Z | `https://www.maskanlb.com/` | - | 0 | no HTTP response: curl error 6 Could not resolve host: www |
