# Round 3 – housing rentals in Lebanon – English discovery / portals angle

Date of fetches: 2026-11-30, 21:51–22:09 UTC. Client: `curl` with User-Agent
`distributed-web-crawler-research/0.1 (+https://github.com/Mariam-Srour2003/distributed-web-crawler)`,
at least 2 s between requests to one host, at most 10 requests per site. No browser was used: every
"JS" statement below covers only the plain-HTTP half. No private or key-protected API was called.
No phone numbers or e-mails of listing contacts are recorded here.

## 1. Summary

- **Best new slot B (JavaScript) candidate: Confidence Real Estate, https://confidencerealestate.com/ – GREEN pending render.**
  Every URL (home, `/all-properties`, a location page, even `/sitemap.xml`) returns the same 1,864-byte
  React shell with `<div id="root"></div>` and no listing data. robots.txt explicitly allows
  `/all-properties` and `/property/`. No terms page exists in the app's route table (only `/privacy-policy`).
  Open points for the render check: number of listings, and the text of the privacy-policy page (it is rendered by JS too).
- **Best new slot C (500+ pages) candidate: Terra Casa Real Estate, https://terracasarealestate.com/ – GREEN.**
  Static WordPress. `/property-type/residential-apartment/page/N/` runs to page 102 (fetched, 200), the page
  states "Residential Apartment (1,625)" and "2,557 properties" for the whole agency. Sale and rent are mixed
  (the rent-only filter is a `?status=rent` query, which robots.txt disallows), and some listings are in Spain/Cyprus.
- Technically the strongest slot C site is **DoorEast** (2,136 Beirut apartment rentals, 102 list pages, 3,579+
  rental item URLs in one sitemap file, all server-rendered), but its terms say users "must not attempt to hack,
  extract, or misuse platform data" → classified **RED (terms)**; the lead may want to read that sentence and decide.
- Every **portal** found forbids scraping in its terms → RED: the two real JS apps (BeiTeck – React SPA, Beytona –
  Flutter web) and the server-rendered Zlivv, Vivadoo and 3akarat.ai. The only JS site that survives the hard
  rules is an agency site (Confidence).
- Other usable static sites (slot A): Chaar Real Estate (GREEN, Crawl-delay 20), ICAR Wakim (GREEN, 51 list pages),
  AtaBuild (GREEN, 36 rental list pages), S-Gestion (GREEN, but it is Sodeco Gestion on a second domain – likely the
  same firm as the already-screened sodeco-gestion.com).

| Site | Slot | Colour | Key evidence |
|---|---|---|---|
| confidencerealestate.com | B | GREEN pending render | 1,864-byte React shell on every URL; robots allows `/all-properties`, `/property/`; no terms route |
| terracasarealestate.com | C (A) | GREEN | static WP; apartments pager to page 102 (fetched); "1,625" apartments, "2,557 properties" |
| icarwakim.com | A / C borderline | GREEN | static WP; `/properties/page/51/` fetched; 27 items on page 1, 7 on page 51 (≈1,357 items, all countries, sale+rent) |
| atabuild.com | A / C borderline | GREEN | static (Apimo); `/en/rentals?page=36` fetched, 12 per page (≈423 rentals); no terms page |
| chaar-realestate.com | A | GREEN | static WP; 37 list pages (fetched page 37), ≈372 items; Crawl-delay 20 |
| s-gestion.realestate | A | GREEN (duplicate firm?) | static ASP.NET; 164 rental apartments by district counts; = Sodeco Gestion |
| raywhite.com.lb | A | YELLOW | static WP, data in HTML, but robots `Crawl-delay: 120` |
| dooreast.com | C (A) | RED (terms) | SSR Angular; 2,136 results / 102 pages verified; terms forbid extracting platform data |
| beiteck.com | B | RED (terms) | true React SPA (empty root); terms forbid "automated queries (including screen and database scraping…" |
| beytona.com | B | RED (terms) | Flutter web app; terms: "You may not engage in data harvesting, scraping…" |
| zlivv.com (ex zrentlb.com) | A | RED (terms) | Next.js SSR, 598 listings / 30 pages; terms forbid automated access |
| vivadoo.com | C | RED (terms) | Next.js SSR, 2,282 rental-apartment results; terms: "You may not copy, scrape or reuse them…" |
| 3akarat.ai | – | RED (terms) | Angular SSR; terms: "Scrape, crawl, or use any other automated means…" |

## 2. Site blocks

### 2.1 Confidence Real Estate — slot B — GREEN pending render
- URL: https://confidencerealestate.com/ . Language: English UI (the bundle has a translation function; Arabic not verified). Single agency (also lists on DoorEast). Footer says "Powered by" cloudsystems.tech.
- Static-or-JS evidence (plain HTTP):
  - `GET /` → 200, 1,864 bytes, `Server: Microsoft-IIS/10.0`, `Last-Modified: Fri, 27 Nov 2026 20:32:23 GMT`. Visible text after stripping tags: 24 characters ("Confidence Real Estate"). Body is `<div id="root"></div>` plus `<script defer src="/static/js/main.f5b0a356.js">` and a second script tag `/static/js/main.js?v=${new Date().getTime()}` (literal, unexpanded template string).
  - `GET /all-properties` → 200, 1,864 bytes, identical shell. Searched for `bedroom`, `USD`, `$<digits>`, `<digits> m²`, `sqm`: none found.
  - `GET /property-location/sahel-alma/` (URL taken from a search-engine result that showed a "$1,000.00 for rent" duplex) → 200, same 1,864-byte shell; `sahel alma`, prices, areas: none found.
  - `GET /sitemap.xml` → 200 but it is the same HTML shell (there is no sitemap).
  - Bundle `main.f5b0a356.js` (1,038,200 bytes) route table: `/`, `/home`, `/privacy-policy`, `/contact-us`, `/download`, `all-properties`, `property/:id`, plus account routes. Data host named in the bundle: `https://api.mearealestate.com/api` (NOT called). `https://api.mearealestate.com/robots.txt` → 404 (no rules). The og:url meta points at `https://mearealestate.com/`.
- Pages: unknown without rendering (list is `/all-properties`, items are `/property/:id`). The lead must count after render; pagination style (pager vs infinite scroll) unknown.
- robots.txt (200, 434 bytes), `User-agent: *`: `Disallow: /login`, `/register`, `/forget-password`, `/reset-password`, `/profile`, `/verify-your-account`, `/verify-new-data/`, `/add-property`, `/my-ads`, `/confirmation-code`, `/download`; then `Allow: /home`, `Allow: /privacy-policy`, `Allow: /contact-us`, `Allow: /all-properties`, `Allow: /property/`. No Crawl-delay.
- Terms: no terms page found. Looked at: the route table in the JS bundle (only `/privacy-policy`), a case-insensitive search of the bundle for "terms" (no hits) and for "scrap / crawl / automated means / harvest / spider" (no hits apart from an animation-library identifier). The privacy-policy text is rendered by JS and was not read.
- Blockers: none seen (no login wall on the shell, no challenge, 200 for our client).
- Data fields: not visible in plain HTTP. The search-engine snippet suggests price, rent/sale, area in m² and location exist; to be confirmed after render.
- Change over time: unknown; shell `Last-Modified` is 3 days old.
- Phone numbers: not visible in plain HTTP (agency site; private owners unlikely).
- Requests used: 6 on confidencerealestate.com + 1 robots.txt on api.mearealestate.com.

### 2.2 Terra Casa Real Estate — slot C (also A) — GREEN
- URL: https://terracasarealestate.com/ . English. Single agency (Lebanon, plus listings in Spain and Cyprus).
- Static evidence: `GET /property-type/residential-apartment/` → 200, 381,040 bytes, WordPress (`wp-content`). In the HTML text: "Rabweh Brand-New Furnished Rooftop Apartment … #7082 $36,000 / per year … 300 m 2 Size 2 Bedrooms 4 Bathrooms … 4 days ago". Price, period, area, bedrooms, bathrooms, location, status (Rent/Sale, "Available") and relative date are all in the plain response.
- Pages: "Residential Apartment (1,625)" in the page text; pager links `/property-type/residential-apartment/page/2/` … `/page/102/`; page 102 fetched → 200, 12 item links, pager shows 101, 102. Page 1 has 17 distinct item links (`/property/<slug>/`). So ≈102 list pages and ≈1,625 item pages for apartments alone; the sidebar says "Terra Casa manager 2,557 properties" for everything. Sale and rent mixed; rent-only counts are not separable without the `?status=rent` query (disallowed, see below). Neighbourhood lists exist at `/property-neighborhood/<name>/` (fetched Mansourieh, 200, 19 item links).
- robots.txt (200, 755 bytes; "Virtual Robots.txt" plugin), `User-agent: *`: `Disallow: /wp-admin/`, `Allow: /wp-admin/admin-ajax.php`, `Disallow: /wp-includes/`, `Disallow: /owner/`, `Disallow: /wp-content/plugins/`, `/wp-content/cache/`, `/wp-content/themes/`, `Disallow: /feed/`, `/comments/`, `/trackback/`, **`Disallow: /*?`**, **`Disallow: /wp-content/uploads/`** (images), `Sitemap: https://terracasarealestate.com/sitemap_index.xml`. No Crawl-delay. Consequence: crawl only path-style URLs (`/page/N/`), never query strings; do not fetch images.
- Terms: no terms page found; looked at the homepage and list-page links (only "Advanced Search", "Contact", login).
- Blockers: none (a reCAPTCHA script is loaded for forms; no challenge on pages).
- Fields: price, currency, period ("/ per year"), area m², bedrooms, bathrooms, neighbourhood/district, furnished (in text), reference (#7082), relative date posted, status label. Floor: only in free text.
- Change over time: yes ("4 days ago", "6 days ago", "Available" labels).
- Phones: agency yes; private owners no.
- Requests used: 5.

### 2.3 ICAR Wakim — slot A, borderline C — GREEN
- URL: https://icarwakim.com/ . English (descriptions often bilingual EN/AR). Agency; Lebanon plus Cyprus/Greece and other countries.
- Static evidence: `GET /properties/` → 200, 116,101 bytes, WordPress; text contains "Apartment for Rent in Gemayze For Rent $26,400 Per Year … 300 Sq M 3 Bedrooms 4 Bathrooms". Item `GET /property/apartment-for-rent-in-gemayze-2/` → 200, 420,257 bytes; text contains "300 sqm interior area … 1st floor … 3 bedrooms … 4 bathrooms … Rental Price: $2,200 per month" and a feature list.
- Pages: pager `/properties/page/2/` … `/properties/page/51/`; page 51 fetched → 200, 7 listings (count of "More Details"), page 1 has 27. Estimate 50×27+7 ≈ 1,357 item pages + 51 list pages, all countries and sale+rent together (rent-only not counted; taxonomy pages `/property-city/<name>/`, `/property-country/lebanon/` exist).
- robots.txt (200, 67 bytes): `User-agent: *` / `Disallow: /wp-admin/` / `Allow: /wp-admin/admin-ajax.php`. No Crawl-delay.
- Terms: no terms page found; looked at homepage links (no terms/privacy/disclaimer link). Note: the site loads a WordPress plugin named "prevent-content-theft-pro" (a copy/right-click blocker script); that is a technical measure against manual copying, not a written term, but the lead should know.
- Blockers: none; reCAPTCHA script only for forms.
- Fields: price, currency, period (Per Year / per month in text), area, bedrooms, bathrooms, city, features, status (For Rent / For Sale or Rent); floor and furnished in text; a Property ID search exists; no posted date seen.
- Change over time: not visible (no dates).
- Phones: agency yes; owners no.
- Requests used: 5.

### 2.4 AtaBuild Lebanon — slot A, borderline C — GREEN
- URL: https://atabuild.com/en/ (redirect from `/`). English (other languages not checked). Agency, site built on Apimo (apimo.net).
- Static evidence: `GET /en/rentals` → 200, 76,549 bytes; text: "Rental Apartment Beirut Saifi US$40,000 / Yearly 260 m²". Item `GET /en/property/6097219` → 200, 46,841 bytes: "Reference 6097219 Area 240 m² … Condition Excellent condition … 3 Principal bedrooms … US$780,000" (a sale item; rent items use the same template).
- Pages: `/en/rentals?page=N`, 12 items per page, last page 36 (fetched, 200, 3 items) → ≈35×12+3 = 423 rental items (apartments, shops, offices mixed). `/en/sales` exists but was not counted. Rentals alone: 36 list + ≈423 item pages ≈ 459, so 500+ only when sales are included (not measured).
- robots.txt (200, 79 bytes): `User-agent: *` / `Disallow: /app_dev.php` / `Sitemap: https://atabuild.com/sitemap.xml`. No Crawl-delay.
- Terms: no terms page found; looked at footer links on `/en/` and `/en/rentals` (About us, Contact, List your property, cookie-consent panel, Google policies for reCAPTCHA).
- Blockers: none; a cookie-consent script (consentframework) loads in browsers but does not gate the HTML.
- Fields: price, currency, period (Yearly), area m², bedrooms, rooms breakdown, district/neighbourhood, reference, condition, services; no floor/date seen on the fetched item.
- Change over time: not visible (no dates); "Hot Deal" labels in titles.
- Phones: agency yes; owners no.
- Requests used: 5.

### 2.5 Chaar Real Estate — slot A — GREEN
- URL: https://chaar-realestate.com/ . English. Agency (Ras Beirut, Achrafieh). WordPress, WPResidence theme.
- Static evidence: item `GET /properties/elegant-apartment-for-rent-in-hamra-r3099/` → 200, 223,939 bytes; text: "$ 1,100 Hamra, Ras Beirut … Updated On: March 30, 2026 1 Bedrooms 2 Bathrooms 90 m 2 … on the 5th floor".
- Pages: all listings at `/state/lebanon/`, pager `/state/lebanon/page/N/` to 37 (fetched, 200, 12 items; page 1 has 10) → ≈36×10+12 ≈ 372 items, sale+rent, residential+commercial. Below 500.
- robots.txt (200, 31 bytes): `User-agent: *` / **`Crawl-Delay: 20`**. Nothing disallowed.
- Terms: https://chaar-realestate.com/terms-conditions/ ("Terms & Conditions GDPR", 200). It is a privacy/GDPR template (placeholder "Company Name"); keyword search for scrap, crawl, automated, robot, spider, harvest, extract, copy, reproduc, prohibit found nothing. Most relevant sentence: "Company Name will retain your personal information only for as long as…" – i.e. no clause on automated access.
- Blockers: none.
- Fields: price (USD, monthly by context), bedrooms, bathrooms, area, neighbourhood, reference (#R3099), floor in text, updated date, type/status.
- Change over time: yes ("Updated On").
- Phones: agency yes; owners no.
- Requests used: 6.

### 2.6 S-Gestion Real Estate — slot A — GREEN (probably the same firm as sodeco-gestion.com, already screened)
- URL: https://www.s-gestion.realestate/ . English and French (`/en/`, `/fr/`). The contact domain is s-gestion.com = Sodeco Gestion; treat as a possible duplicate of the already-screened site on another host.
- Static evidence: `GET /en/OurProperties/rent/apartment/lebanon` → 200, 152,212 bytes; text: "Apartment For Rent Furnished Achrafieh 2 150 m² 22,000USD/Year". Item `GET /en/PropertyDetails/11046408/Apartment-Rent-Achrafieh-Beirut-Lebanon` → 200, 82,411 bytes: "Reference: 11046408 Added on 11/27/2026 3 Bedrooms 5 Bathrooms 250 m² 1 Parking 18,000USD/Year".
- Pages: district counts on the list page: Baabda (9), Beirut (96), Beirut 2 (12), Beirut Suburb (13), Keserouane (3), Metn (28), North Lebanon (3) = 164 rental apartments; 15–17 per page, pager visible up to "10 … »" (≈11 pages; last page not fetched; the pager is not plain hrefs – not analysed).
- robots.txt (200, 184 bytes): `User-agent: *` / `Disallow: /en/Admin/` / `Disallow: /en/my-search-properties` / `Disallow: /fr/Admin/` / `Disallow: /fr/my-search-properties` / `Sitemap: https://www.s-gestion.realestate/sitemap.xml`. No Crawl-delay.
- Terms: no terms page found; looked at links on home, list and item pages.
- Blockers: none (reCAPTCHA v3 script for forms only).
- Fields: price, currency, period (/Year), area, bedrooms, bathrooms, parking, district, furnished flag, reference, date added, feature list.
- Change over time: yes ("Added on").
- Phones: agency yes; owners no.
- Requests used: 4.

### 2.7 Ray White International Lebanon — slot A — YELLOW (Crawl-delay 120)
- URL: https://www.raywhite.com.lb/ . English. Agency franchise, WordPress (RealEstate-7 theme).
- Static evidence: `GET /listings/apartment-for-rent-in-mansourieh-4/` → 200, 232,724 bytes; text: "Mansourieh, 3 4 250 m² Residential For Rent 1,600 USD Apartment … PROPERTY ID # RWI-CB111".
- Pages: not counted (kept to 4 requests because of the delay rule).
- robots.txt (200, 412 bytes): several named bots `Disallow: /`; then `User-agent: *` / `Disallow:` / **`Crawl-delay: 120`** / `Disallow: /cgi-bin/` / `Disallow: /*.shtml$` / `Disallow: /wp-admin/` / `Disallow: /wp-includes/`.
- Terms: https://www.raywhite.com.lb/terms-and-conditions/ (200). Keyword search (scrap, crawl, automated, robot, spider, harvest, extract, reproduc, prohibit, "may not", copyright) found nothing; I did not isolate a quotable sentence, so treat the terms as "no clause found by keyword search", not fully read.
- Why YELLOW: 120 s between requests makes even a few hundred pages take many hours.
- Requests used: 4 (the last one more than 100 s after the previous).

### 2.8 DoorEast — slot C (and A) — RED (terms), strongest technically
- URL: https://www.dooreast.com/ . English and Arabic (`/ar/…`). Portal: agencies and owners; press coverage claims 43,000 listings / 120 agencies (company figures, not verified).
- Static evidence (Angular with server-side rendering, `ng-version`, `ng-state`): `GET /rent/residential/beirut?property_type_subCategory=1` → 200, 560,861 bytes; text: "2,136 Apartment for rent in Beirut … 2,500 $/month 3 | 3 | 320 m²". Item `GET /property/Apartment-for-rent-in-Barbir/896439` → 200, 253,928 bytes: "3 Beds 2.0 Baths 284 m² For Rent Residential 1,100 $/month … Furnishing Status: Unfurnished … Floor Number: 1 … Building Age … Agency Reference … Reference Number: 896439"; JSON-LD `RealEstateListing`/`Offer` present.
- Pages: pager `&page=N`, 21 items on page 1, last page 102 (fetched, 200, 15 items) → 101×21+15 = 2,136, matching the "2,136" text. Sitemap index lists `sitemap-listings-1.xml` and `-2.xml`; file 1 (download cut at 30 s after 8.8 MB) already held 17,078 URLs: 3,579 "for-rent", 13,031 "for-sale", 468 other.
- robots.txt (200, 1,715 bytes): `User-agent: *` / `Allow: /`; many named bots also `Allow: /`; comment "# LLMs context file # See https://www.dooreast.com/llms.txt" (text addressed to AI agents – not acted on, not fetched); `Sitemap: https://www.dooreast.com/sitemap.xml`. No Crawl-delay.
- Terms: https://www.dooreast.com/terms-and-conditions (200, effective Aug 20th, 2025). Quote: "Users must not attempt to hack, extract, or misuse platform data." → I read "extract … platform data" as forbidding scraping, hence RED. It is one short sentence in an otherwise open site (robots invites all bots); the lead should decide.
- Blockers: none. Fields: price, currency, period, area, beds, baths, floor, district, furnished, status, building age, references; no posted date seen. A "Newest Listing" sort exists.
- Phones: agency numbers appear (partly masked) in descriptions; owners can post too (not verified which listings).
- Also has `/market-insights` (see section 3).
- Requests used: 8.

### 2.9 BeiTeck — slot B — RED (terms)
- URL: https://www.beiteck.com/ . English. Portal (brokers and landlords).
- JS evidence: `GET /` → 200, 6,177 bytes, `<noscript>You need to enable JavaScript to run this app.</noscript><div id="root"></div>`, bundles `/static/js/lib-react.916f0512.js`, `lib-router.9cde652f.js`, `5846.5eaac250.js`, `index.f5f1f874.js`. `GET /rental` → 200, 5,745 bytes: only `<title>` and meta description differ. Item `GET /rental/04i2KBpNn2/2-bedrooms-modern-apartmentlprime-location` → 200, 5,413 bytes: title only; searched `USD`, `$<digits>`, `m2`, `sqm`, `bathroom`, `furnished`: none. `/config.js` names the data host `https://parseapi.back4app.com` (key-protected; not called; keys not copied here).
- Pages: `sitemap.xml` (2.6 MB) has 12,572 URLs: 4,043 `/rental/<id>/<slug>` items, 5,997 `/sale/…` items, 1,235 `/rental/area/…`, 26 `/rental/district/…` (same again for sale). All item `lastmod` values lie between 2025-10-20 and 2026-01-07 (the sitemap may be stale).
- robots.txt: `User-agent: *` / `Disallow: /bulk`, `/googleredirect`, `/landlord/`, `/tenant/`, `/invitedtenant`, `/fbPostLogin`, `/activate`, `/mobile/` / `Allow: /` / `Sitemap: https://www.beiteck.com/sitemap.xml`.
- Terms: https://www.beiteck.com/terms-conditions (JS-rendered; text read from the lazy chunk `/static/js/async/9177.f0a9bbcd.js`). Users agree not to "conduct automated queries (including screen and database scraping, spiders, robots, crawlers…". → RED.
- One request to an item URL timed out after 30 s (0 bytes); the next one worked.
- Requests used: 10.

### 2.10 Beytona — slot B — RED (terms)
- URL: https://beytona.com/ (canonical https://www.beytona.com/). English/Arabic. Portal with apps; its landing page claims "1,200+ Active Listings", "26 Districts".
- JS evidence: `GET /` → 200, 7,832 bytes, Flutter web app (`<script src="flutter_bootstrap.js" async>`, `<div id="flutter-loading">`, noscript "Please enable JavaScript to use Beytona."), visible text 202 characters, no listing data. `sitemap.xml` has 5 URLs (no listings). Flutter web usually paints to a canvas, so even a rendered page may expose no DOM text.
- robots.txt: `User-agent: *` / `Content-Signal: search=yes,ai-train=no,use=reference` / `Allow: /`; about 30 named AI/SEO bots `Disallow: /` (ours is not named).
- Terms: https://www.beytona.com/terms-of-service/ (200). "You may not engage in data harvesting, scraping, or the use of automated bots…" → RED.
- Requests used: 6 (beytona.com, www., legal. together).

### 2.11 Zlivv (formerly Z Rent LB; zrentlb.com redirects to zlivv.com) — RED (terms)
- Next.js, server-rendered: `GET https://zlivv.com/properties` → 200, 198,285 bytes; "598 results"; "$ 300 / Monthly … 2 Bed · 1 Bath · 160 m²"; 20 items per page; pager `?page=2 … 30`. Owners and agents post; relative dates ("2 hours ago").
- robots.txt: long allow/deny list for `*` (dashboard, account, `/*?sort=`, `/*?filter=`, `/*?view=`, `/*.json$` …); `Crawl-delay: 10` only in the AhrefsBot/SemrushBot group.
- Terms: https://zlivv.com/terms-and-conditions (200). "you will not access the Services through automated or non-human means" → RED.
- Requests used: 4.

### 2.12 Vivadoo — RED (terms)
- https://www.vivadoo.com/ – Lebanese general classifieds, EN/AR/FR, Next.js app router (server-rendered). `GET /en/property/to-rent-apartment/` → 200, 1,025,945 bytes; "2,282 results"; prices and m² in HTML; `?page=2` pager; 49 item links on page 1.
- robots.txt: `User-Agent: *` / `Allow: /` plus many filter-query disallows (`/*?*sort=`, `/*?furnished=`, `/*?bedrooms=`, `/*?area_m2=` …); a separate `User-Agent: ClaudeBot` group; no Crawl-delay.
- Terms: https://www.vivadoo.com/en/terms-conditions (200). "You may not copy, scrape or reuse them without our written permission." → RED.
- Requests used: 4.

### 2.13 3akarat.ai — RED (terms)
- https://3akarat.ai/ – Angular SSR; listings in the HTML; sitemap has 586 URLs: 357 sale, 206 "need" (wanted ads), only 16 rent.
- robots.txt: `User-agent: *` / `Disallow: /api` / `Sitemap: https://3akarat.ai/sitemap.xml`.
- Terms: https://3akarat.ai/terms-of-use – "Scrape, crawl, or use any other automated means to access the Service's data." (in the list of forbidden acts) → RED. Too few rentals anyway.
- Requests used: 4.

## 3. Existing comparison services (does anyone already compare rents?)

No public service was found that aggregates rental listings across several Lebanese sites and compares rent per area. What exists:

- **DoorEast Market Insights** – https://www.dooreast.com/market-insights (200, fetched). A ranked table per neighbourhood with listing count, "$/sqm" and "typical" price (e.g. "Achrafieh Sale Residential 1228 $3,018 /sqm"), 11 pages. The fetched default view is for **sale**; it is computed from DoorEast's own listings only. Whether a rent view exists was not verified.
- **REAL (Real Estate Syndicate of Lebanon) "Real Estate Indices"** – https://real.org.lb/indices (200, fetched). Quarterly index numbers with annual change per district (Beirut, Metn, Keserwen, Jbeil – Residential). An index, not rent levels, and not clearly rent vs sale. The site also has a small member-listings search (https://real.org.lb/search/filters).
- **City of Tenants (Beirut Urban Lab, AUB)** – crowdsourced tenant-reported rents on a GIS map (Esri case study: 1,800 data points collected Dec 2021–Dec 2022, collection ongoing). https://beiruturbanlab.com/ is live (200) and lists "City of Tenants" among its platforms; the platform's own URL was not fetched. Research tool, Beirut only, not listing-based.
- **Public Works Studio, "Rental Market Trends Amid Crisis"** – https://publicworksstudio.com/en/rental-market-trends-amid-crisis/ (200). A report on a March–April 2021 field survey of rents and conditions; a one-off report, not a live service. (The guessed domain housingmonitor.org now redirects to an unrelated gambling site – do not use.)
- **Numbeo** – https://www.numbeo.com/property-investment/in/Beirut (200). Crowd estimates for Beirut as a whole (price-to-rent ratio, rental yield, centre vs outside centre); no neighbourhoods. Rough crowd estimate only.
- Seen only in search results, not fetched: Expatistan (Beirut, based on very few data points), lifeindexed.com (city-wide price/m² and 1-/3-bedroom rents), Global Property Guide (Lebanon rents, old data, partly paywalled), 360nations (one-bedroom ranges for five Beirut districts, undated), RAMCO sale-price-per-neighbourhood studies (sale, not rent; ramcolb.com already screened).
- lebanon-rental.com has a "Lebanon Vacation Rental Prices (2026)" page (200) – nightly holiday-rental prices from its own stock; a different market.

Conclusion for the project: a cross-site rent-per-m² comparison by neighbourhood does not appear to exist publicly; the closest things are single-site statistics (DoorEast, sale side) and research datasets (City of Tenants).

## 4. Could not verify, and why

- Confidence Real Estate: number of listings, pagination style, item fields, and the privacy-policy wording – all need a browser. Whether `mearealestate.com` is a second front end of the same data was not checked.
- Terra Casa: rent-only page count (the filter is a disallowed query URL; a path-style status taxonomy was not found on the pages fetched); share of non-Lebanese listings; no single item page fetched (fields read from list pages).
- ICAR Wakim, AtaBuild: rent-only counts; AtaBuild sales count; neither sitemap fetched.
- Ray White: number of listings and list pagination (Crawl-delay 120 respected); terms only keyword-searched.
- DoorEast: total rentals nationwide (second sitemap file not fetched; the first was truncated by the 30 s limit); whether Market Insights has a rent view.
- S-Gestion: whether it is the same back end as sodeco-gestion.com (not fetched, already screened); last page of the pager.
- City of Tenants live URL and current data volume.
- BeiTeck: whether listings are current (sitemap lastmod stops at 2026-01-07).

## 5. Rejected quickly

- barbarestate.com – live, static, but only 5 rental listings and "Price on call"; robots.txt 404 (no rules). 3 requests.
- real.org.lb – syndicate site; small member listings search and indices; not a rental listing source of useful size. robots: `User-agent: *` / `Disallow:`. 4 requests.
- lebanon-rental.com – holiday/nightly rentals (Next.js), out of theme. 3 requests.
- niiar.com – robots 200 but homepage is "NIIAR - Under Construction"; an old listing URL returns 404. Dead. 3 requests.
- realtor.com.lb – 403 on /robots.txt for our client → RED (blocked).
- olxliban.com – connection timeout (twice).
- 961realestate.com – "UNDER CONSTRUCTION" page.
- fgrealty.com – redirects to a domain-for-sale page (403). beitak.com – domain for sale.
- verticarealty.com (Florida home buyer), c-properties.com (San Diego yachts), carealestate.com (US exam prep), trustlebanon.com (insurance), dirani-group.com (food), primeconsult.net (advisory, no listings), vision-constructors.com (homepage is an article/blog platform; its listing section was not examined), sakrrealestate.com (redirects to sakrpower.com) – not rental listing sites.
- lebanonapartments.com – TLS handshake failure. homes.com.lb, 3akar.com, rentlb.com – timeouts.
- Do not resolve (DNS): coldwellbanker.com.lb, lebanon-sothebysrealty.com, sothebysrealty.com.lb, isold.me, maqan.me, eralebanon.com, apartments.com.lb, aqar.com.lb, property.com.lb, rent.com.lb, semsar.lb, aqarleb.com, housinglebanon.com, zabbalrealty.com, mgrealestatelb.com, platinumre.com.lb, capstone.com.lb, estates.lb, deltarealestate-lb.com, hmslebanon.com, lebanonpostings.com, bayti.com.lb, lebprop.com, spotlb.com, cityhomeslb.com.
- Foreign platforms seen in search only, not fetched: flatio.com, nestpick.com, rentberry.com, luxuryestate.com, rentbyowner.com, houfy.com, stayinn.com, airbnb/booking/expedia.

## 6. Every fetch (UTC time | URL | status, bytes, final URL)

Main log:

```
2026-11-30T21:51:23Z | https://dooreast.com/robots.txt | 200 1715 https://www.dooreast.com/robots.txt
2026-11-30T21:51:27Z | https://dooreast.com/ | 200 228703 https://www.dooreast.com/
2026-11-30T21:51:30Z | https://beiteck.com/robots.txt | 200 237 https://www.beiteck.com/robots.txt
2026-11-30T21:51:34Z | https://beiteck.com/ | 200 6177 https://www.beiteck.com/
2026-11-30T21:51:37Z | https://3akarat.ai/robots.txt | 200 74 https://3akarat.ai/robots.txt
2026-11-30T21:51:40Z | https://3akarat.ai/ | 200 104036 https://3akarat.ai/
2026-11-30T21:52:08Z | https://www.beiteck.com/sitemap.xml | 200 2604722 https://www.beiteck.com/sitemap.xml
2026-11-30T21:52:15Z | https://www.dooreast.com/sitemap.xml | 200 841 https://www.dooreast.com/sitemap.xml
2026-11-30T21:52:17Z | https://3akarat.ai/sitemap.xml | 200 116187 https://3akarat.ai/sitemap.xml
2026-11-30T21:52:21Z | https://www.beiteck.com/config.js | 200 496 https://www.beiteck.com/config.js
2026-11-30T21:52:23Z | https://3akarat.ai/terms-of-use | 200 65047 https://3akarat.ai/terms-of-use
2026-11-30T21:52:53Z | https://www.beiteck.com/rental | 200 5745 https://www.beiteck.com/rental
2026-11-30T21:52:56Z | https://www.beiteck.com/rental/04nSi3LFnv/apartment-for-rent-in-ajaltoun-rb185 | 000 0 https://www.beiteck.com/rental/04nSi3LFnv/apartment-for-rent-in-ajaltoun-rb185 curl: (28) Operation timed out after 3000
2026-11-30T21:53:28Z | https://www.beiteck.com/terms-conditions | 200 6177 https://www.beiteck.com/terms-conditions
2026-11-30T21:53:31Z | https://www.beiteck.com/static/js/index.f5f1f874.js | 200 891467 https://www.beiteck.com/static/js/index.f5f1f874.js
2026-11-30T21:53:45Z | https://www.beiteck.com/rental/04i2KBpNn2/2-bedrooms-modern-apartmentlprime-location | 200 5413 https://www.beiteck.com/rental/04i2KBpNn2/2-bedrooms-modern-apartmentlprime-location
2026-11-30T21:54:16Z | https://www.beiteck.com/static/js/async/9177.f0a9bbcd.js | 200 51914 https://www.beiteck.com/static/js/async/9177.f0a9bbcd.js
2026-11-30T21:54:29Z | https://www.dooreast.com/terms-and-conditions | 200 98300 https://www.dooreast.com/terms-and-conditions
2026-11-30T21:54:32Z | https://www.dooreast.com/rent/residential/beirut?property_type_subCategory=1 | 200 560861 https://www.dooreast.com/rent/residential/beirut?property_type_subCategory=1
2026-11-30T21:54:37Z | https://www.dooreast.com/sitemap-listings-1.xml | 200 8838393 https://www.dooreast.com/sitemap-listings-1.xml (28) Operation timed out after 30000 milliseconds with 8838393 bytes received
2026-11-30T21:57:10Z | https://www.dooreast.com/rent/residential/beirut?property_type_subCategory=1&page=102 | 200 531073 https://www.dooreast.com/rent/residential/beirut?property_type_subCategory=1&page=102
2026-11-30T21:57:14Z | https://www.dooreast.com/property/Apartment-for-rent-in-Barbir/896439 | 200 253928 https://www.dooreast.com/property/Apartment-for-rent-in-Barbir/896439
2026-11-30T21:59:02Z | https://verticarealty.com/ | 200 126771 https://verticarealty.com/
2026-11-30T21:59:05Z | https://fgrealty.com/ | 403 5726 https://www.hugedomains.com/domain_profile.cfm?d=fgrealty.com
2026-11-30T21:59:08Z | https://www.trustlebanon.com/ | 200 229588 https://www.trustlebanon.com/
2026-11-30T21:59:11Z | https://c-properties.com/ | 200 557156 https://www.c-properties.com/
2026-11-30T21:59:18Z | https://primeconsult.net/ | 200 11416 https://primeconsult.net/
2026-11-30T21:59:21Z | https://961realestate.com/ | 200 801 https://961realestate.com/
2026-11-30T21:59:24Z | https://dirani-group.com/ | 200 129299 https://dirani-group.com/en
2026-11-30T21:59:27Z | https://carealestate.com/ | 200 467979 https://carealestate.com/
2026-11-30T21:59:58Z | https://www.niiar.com/robots.txt | 200 1248 https://www.niiar.com/robots.txt
2026-11-30T22:00:01Z | https://www.niiar.com/ | 200 7404 https://www.niiar.com/
2026-11-30T22:00:04Z | https://www.s-gestion.realestate/robots.txt | 200 184 https://www.s-gestion.realestate/robots.txt
2026-11-30T22:00:06Z | https://www.s-gestion.realestate/ | 200 153312 https://www.s-gestion.realestate/
2026-11-30T22:00:10Z | https://real.org.lb/become/member | 200 69842 https://real.org.lb/become/member
2026-11-30T22:00:26Z | https://www.niiar.com/apartment-achrafieh-beirut | 404 355 https://www.niiar.com/apartment-achrafieh-beirut
2026-11-30T22:00:29Z | https://www.s-gestion.realestate/en/OurProperties/rent/apartment/lebanon | 200 152212 https://www.s-gestion.realestate/en/OurProperties/rent/apartment/lebanon
2026-11-30T22:00:32Z | https://www.s-gestion.realestate/en/PropertyDetails/11046408/Apartment-Rent-Achrafieh-Beirut-Lebanon | 200 82411 https://www.s-gestion.realestate/en/PropertyDetails/11046408/Apartment-Rent-Achrafieh-Beirut-L
2026-11-30T22:00:57Z | https://icarwakim.com/robots.txt | 200 67 https://icarwakim.com/robots.txt
2026-11-30T22:00:59Z | https://terracasarealestate.com/robots.txt | 200 755 https://terracasarealestate.com/robots.txt
2026-11-30T22:01:02Z | https://barbarestate.com/robots.txt | 404 8399 https://barbarestate.com/robots.txt
2026-11-30T22:01:05Z | https://atabuild.com/robots.txt | 200 79 https://atabuild.com/robots.txt
2026-11-30T22:01:07Z | https://real.org.lb/robots.txt | 200 24 https://real.org.lb/robots.txt
2026-11-30T22:01:10Z | https://icarwakim.com/ | 200 84350 https://icarwakim.com/
2026-11-30T22:01:13Z | https://terracasarealestate.com/ | 200 489122 https://terracasarealestate.com/
2026-11-30T22:01:19Z | https://barbarestate.com/ | 200 59896 https://barbarestate.com/
2026-11-30T22:01:21Z | https://atabuild.com/ | 200 76690 https://atabuild.com/en/
2026-11-30T22:01:24Z | https://real.org.lb/search/filters | 200 54044 https://real.org.lb/search/filters
2026-11-30T22:01:27Z | https://real.org.lb/indices | 200 56096 https://real.org.lb/indices
2026-11-30T22:01:58Z | https://beytona.com/robots.txt | 200 2745 https://beytona.com/robots.txt
2026-11-30T22:02:01Z | https://beytona.com/ | 200 7832 https://beytona.com/
2026-11-30T22:02:03Z | https://www.raywhite.com.lb/robots.txt | 200 412 https://www.raywhite.com.lb/robots.txt
2026-11-30T22:02:06Z | https://www.raywhite.com.lb/ | 200 244506 https://www.raywhite.com.lb/
2026-11-30T22:02:09Z | https://www.vivadoo.com/robots.txt | 200 3209 https://www.vivadoo.com/robots.txt
2026-11-30T22:02:12Z | https://www.vivadoo.com/ | 200 1229526 https://www.vivadoo.com/
2026-11-30T22:02:17Z | https://vision-constructors.com/robots.txt | 200 316 https://vision-constructors.com/robots.txt
2026-11-30T22:02:20Z | https://vision-constructors.com/ | 200 63530 https://vision-constructors.com/
2026-11-30T22:02:45Z | https://www.beytona.com/sitemap.xml | 200 998 https://www.beytona.com/sitemap.xml
2026-11-30T22:02:48Z | https://legal.beytona.com/ | 200 19098 https://legal.beytona.com/
2026-11-30T22:02:50Z | https://www.beytona.com/about.html | 200 2909 https://www.beytona.com/about
2026-11-30T22:02:53Z | https://www.vivadoo.com/en/terms-conditions | 200 245831 https://www.vivadoo.com/en/terms-conditions
2026-11-30T22:02:56Z | https://www.vivadoo.com/en/property/to-rent-apartment/ | 200 1025945 https://www.vivadoo.com/en/property/to-rent-apartment
2026-11-30T22:03:08Z | https://www.beytona.com/terms-of-service/ | 200 3931 https://www.beytona.com/terms-of-service/
2026-11-30T22:03:31Z | https://zrentlb.com/robots.txt | 200 3977 https://zlivv.com/robots.txt
2026-11-30T22:03:33Z | https://zrentlb.com/ | 200 194132 https://zlivv.com/
2026-11-30T22:03:38Z | https://confidencerealestate.com/robots.txt | 200 434 https://confidencerealestate.com/robots.txt
2026-11-30T22:03:41Z | https://confidencerealestate.com/ | 200 1864 https://confidencerealestate.com/
2026-11-30T22:03:44Z | https://chaar-realestate.com/robots.txt | 200 31 https://chaar-realestate.com/robots.txt
2026-11-30T22:03:47Z | https://chaar-realestate.com/ | 200 216975 https://chaar-realestate.com/
2026-11-30T22:03:50Z | https://olxliban.com/robots.txt | 000 0 https://olxliban.com/robots.txt curl: (28) Failed to connect to olxliban.com port 443 after 21102 ms: Could not connect to server
2026-11-30T22:04:13Z | https://olxliban.com/ | 000 0 https://olxliban.com/ curl: (28) Failed to connect to olxliban.com port 443 after 21039 ms: Could not connect to server
2026-11-30T22:04:37Z | https://lebanon-rental.com/robots.txt | 200 236 https://lebanon-rental.com/robots.txt
2026-11-30T22:04:40Z | https://lebanon-rental.com/ | 200 509052 https://lebanon-rental.com/
2026-11-30T22:04:52Z | https://confidencerealestate.com/all-properties | 200 1864 https://confidencerealestate.com/all-properties
2026-11-30T22:04:55Z | https://confidencerealestate.com/property-location/sahel-alma/ | 200 1864 https://confidencerealestate.com/property-location/sahel-alma/
2026-11-30T22:04:58Z | https://confidencerealestate.com/sitemap.xml | 200 1864 https://confidencerealestate.com/sitemap.xml
2026-11-30T22:05:10Z | https://confidencerealestate.com/static/js/main.f5b0a356.js | 200 1038200 https://confidencerealestate.com/static/js/main.f5b0a356.js
2026-11-30T22:05:44Z | https://api.mearealestate.com/robots.txt | 404 0 https://api.mearealestate.com/robots.txt
2026-11-30T22:05:57Z | https://zlivv.com/terms-and-conditions | 200 142157 https://zlivv.com/terms-and-conditions
2026-11-30T22:06:00Z | https://zlivv.com/properties | 200 198285 https://zlivv.com/properties
2026-11-30T22:06:03Z | https://chaar-realestate.com/terms-conditions/ | 200 99794 https://chaar-realestate.com/terms-conditions/
2026-11-30T22:06:41Z | https://www.raywhite.com.lb/terms-and-conditions/ | 200 189525 https://www.raywhite.com.lb/terms-and-conditions/
2026-11-30T22:06:44Z | https://chaar-realestate.com/state/lebanon/ | 200 262239 https://chaar-realestate.com/state/lebanon/
2026-11-30T22:06:48Z | https://icarwakim.com/properties/ | 200 116101 https://icarwakim.com/properties/
2026-11-30T22:06:51Z | https://icarwakim.com/property/apartment-for-rent-in-gemayze-2/ | 200 420257 https://icarwakim.com/property/apartment-for-rent-in-gemayze-2/
2026-11-30T22:06:55Z | https://atabuild.com/en/rentals | 200 76549 https://atabuild.com/en/rentals
2026-11-30T22:06:58Z | https://barbarestate.com/properties?purpose=rent | 200 19475 https://barbarestate.com/properties?purpose=rent
2026-11-30T22:07:00Z | https://terracasarealestate.com/property-type/residential-apartment/ | 200 381040 https://terracasarealestate.com/property-type/residential-apartment/
2026-11-30T22:07:19Z | https://chaar-realestate.com/properties/elegant-apartment-for-rent-in-hamra-r3099/ | 200 223939 https://chaar-realestate.com/properties/elegant-apartment-for-rent-in-hamra-r3099/
2026-11-30T22:07:58Z | https://terracasarealestate.com/property-type/residential-apartment/page/102/ | 200 346212 https://terracasarealestate.com/property-type/residential-apartment/page/102/
2026-11-30T22:08:11Z | https://atabuild.com/en/rentals?page=36 | 200 58731 https://atabuild.com/en/rentals?page=36
2026-11-30T22:08:15Z | https://icarwakim.com/properties/page/51/ | 200 81768 https://icarwakim.com/properties/page/51/
2026-11-30T22:08:19Z | https://chaar-realestate.com/state/lebanon/page/37/ | 200 220670 https://chaar-realestate.com/state/lebanon/page/37/
2026-11-30T22:08:26Z | https://www.raywhite.com.lb/listings/apartment-for-rent-in-mansourieh-4/ | 200 232724 https://www.raywhite.com.lb/listings/apartment-for-rent-in-mansourieh-4/
2026-11-30T22:08:30Z | https://www.dooreast.com/market-insights | 200 175770 https://www.dooreast.com/market-insights
2026-11-30T22:08:33Z | https://terracasarealestate.com/property-neighborhood/mansourieh/ | 200 375262 https://terracasarealestate.com/property-neighborhood/mansourieh/
2026-11-30T22:08:43Z | https://atabuild.com/en/property/6097219 | 200 46841 https://atabuild.com/en/property/6097219
2026-11-30T22:08:55Z | https://housingmonitor.org/ | 404 355 https://seduniatotogroup.com/angkajitu/
2026-11-30T22:09:04Z | https://beiruturbanlab.com/ | 200 101531 https://beiruturbanlab.com/
2026-11-30T22:09:09Z | https://publicworksstudio.com/en/rental-market-trends-amid-crisis/ | 200 479754 https://publicworksstudio.com/en/rental-market-trends-amid-crisis/
2026-11-30T22:09:13Z | https://www.numbeo.com/property-investment/in/Beirut | 200 41935 https://www.numbeo.com/property-investment/in/Beirut
2026-11-30T22:09:18Z | https://lebanon-rental.com/lebanon-vacation-rental-prices | 200 154904 https://lebanon-rental.com/lebanon-vacation-rental-prices
```

Domain probes (GET /robots.txt only, 12 s timeout, 2026-11-30; `000` = no HTTP response):

```
21:57:45Z | verticarealty.com | 200 118 https://verticarealty.com/robots.txt
21:57:48Z | coldwellbanker.com.lb | 000 0 https://coldwellbanker.com.lb/robots.txtcurl: (6) Could not resolve host: coldwellbanker.com.lb
21:57:48Z | lebanon-sothebysrealty.com | 000 0 https://lebanon-sothebysrealty.com/robots.txtcurl: (6) Could not resolve host: lebanon-sothebysrealty.com
21:57:48Z | sothebysrealty.com.lb | 000 0 https://sothebysrealty.com.lb/robots.txtcurl: (6) Could not resolve host: sothebysrealty.com.lb
21:57:49Z | fgrealty.com | 200 26 https://fgrealty.com/robots.txt
21:57:51Z | trustlebanon.com | 200 164 https://www.trustlebanon.com/robots.txt
21:57:53Z | isold.me | 000 0 https://isold.me/robots.txtcurl: (6) Could not resolve host: isold.me
21:57:53Z | c-properties.com | 200 1511 https://c-properties.com/robots.txt
21:57:57Z | maqan.me | 000 0 https://maqan.me/robots.txtcurl: (6) Could not resolve host: maqan.me
21:57:57Z | eralebanon.com | 000 0 https://eralebanon.com/robots.txtcurl: (6) Could not resolve host: eralebanon.com
21:57:58Z | sakrrealestate.com | 200 258450 https://sakrpower.com/
21:58:07Z | apartments.com.lb | 000 0 https://apartments.com.lb/robots.txtcurl: (6) Could not resolve host: apartments.com.lb
21:58:07Z | homes.com.lb | 000 0 https://homes.com.lb/robots.txtcurl: (28) Operation timed out after 12012 milliseconds with 0 bytes received
21:58:19Z | aqar.com.lb | 000 0 https://aqar.com.lb/robots.txtcurl: (6) Could not resolve host: aqar.com.lb
21:58:20Z | property.com.lb | 000 0 https://property.com.lb/robots.txtcurl: (6) Could not resolve host: property.com.lb
21:58:20Z | rent.com.lb | 000 0 https://rent.com.lb/robots.txtcurl: (6) Could not resolve host: rent.com.lb
21:58:20Z | realtor.com.lb | 403 52 https://realtor.com.lb/robots.txt
21:58:22Z | semsar.lb | 000 0 https://semsar.lb/robots.txtcurl: (6) Could not resolve host: semsar.lb
21:58:22Z | 3akar.com | 000 0 https://3akar.com/robots.txtcurl: (28) Connection timed out after 12010 milliseconds
21:58:34Z | aqarleb.com | 000 0 https://aqarleb.com/robots.txtcurl: (6) Could not resolve host: aqarleb.com
21:58:35Z | rentlb.com | 000 0 https://rentlb.com/robots.txtcurl: (28) Connection timed out after 12014 milliseconds
21:58:47Z | housinglebanon.com | 000 0 https://housinglebanon.com/robots.txtcurl: (6) Could not resolve host: housinglebanon.com
21:58:47Z | lebanonapartments.com | 000 0 https://lebanonapartments.com/robots.txtcurl: (35) schannel: next InitializeSecurityContext failed: SEC_E_ILLEGAL_MESSAGE (0x80090326)
21:58:48Z | zabbalrealty.com | 000 0 https://zabbalrealty.com/robots.txtcurl: (6) Could not resolve host: zabbalrealty.com
21:58:48Z | mgrealestatelb.com | 000 0 https://mgrealestatelb.com/robots.txtcurl: (6) Could not resolve host: mgrealestatelb.com
21:58:48Z | platinumre.com.lb | 000 0 https://platinumre.com.lb/robots.txtcurl: (6) Could not resolve host: platinumre.com.lb
21:58:49Z | capstone.com.lb | 000 0 https://capstone.com.lb/robots.txtcurl: (6) Could not resolve host: capstone.com.lb
21:58:49Z | estates.lb | 000 0 https://estates.lb/robots.txtcurl: (6) Could not resolve host: estates.lb
21:58:49Z | primeconsult.net | 404 4511 https://primeconsult.net/robots.txt
21:58:50Z | deltarealestate-lb.com | 000 0 https://deltarealestate-lb.com/robots.txtcurl: (6) Could not resolve host: deltarealestate-lb.com
21:58:51Z | hmslebanon.com | 000 0 https://hmslebanon.com/robots.txtcurl: (6) Could not resolve host: hmslebanon.com
21:58:51Z | lebanonpostings.com | 000 0 https://lebanonpostings.com/robots.txtcurl: (6) Could not resolve host: lebanonpostings.com
21:58:51Z | 961realestate.com | 404 355 https://961realestate.com/robots.txt
21:58:52Z | beitak.com | 403 5671 https://forsale.dynadot.com/beitak.com?drefid=2071
21:58:54Z | bayti.com.lb | 000 0 https://bayti.com.lb/robots.txtcurl: (6) Could not resolve host: bayti.com.lb
21:58:54Z | dirani-group.com | 200 24 https://dirani-group.com/robots.txt
21:58:55Z | lebprop.com | 000 0 https://lebprop.com/robots.txtcurl: (6) Could not resolve host: lebprop.com
21:58:55Z | spotlb.com | 000 0 https://spotlb.com/robots.txtcurl: (6) Could not resolve host: spotlb.com
21:58:56Z | carealestate.com | 200 280 https://carealestate.com/robots.txt
21:58:56Z | cityhomeslb.com | 000 0 https://cityhomeslb.com/robots.txtcurl: (6) Could not resolve host: cityhomeslb.com
```
