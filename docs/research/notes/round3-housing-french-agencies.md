# Round 3 – Housing rentals in Lebanon – French-language discovery and agency directories

Date of fetches: 2026-11-30, 21:51–22:07 UTC (all times below are UTC).
Client: `curl` with User-Agent `distributed-web-crawler-research/0.1 (+https://github.com/Mariam-Srour2003/distributed-web-crawler)` for every request to a candidate site. No User-Agent change, no cookies, no proxy, no API calls.
Discovery: WebSearch with French and English queries ("appartement à louer Beyrouth", "immobilier Liban location", "agence immobilière Liban", agency names, hosting-builder domains). 56 hostnames probed, 151 requests in total.

Method reminders
- "Visible chars" = length of the text left after removing `<script>`, `<style>`, `<noscript>`, `<svg>` and all tags from the raw HTTP body.
- "Requests used" counts every HTTP request including redirect hops.
- No browser was used. Every slot B statement is only the "missing from plain HTTP" half.

Two politeness slips, disclosed
- www.isoldrealestate.com: two requests were 1 second apart (22:06:06 and 22:06:07) instead of at least 2 seconds.
- www.reverarealty.com: one accidental duplicate request for `/sitemap.xml` at 21:58:58 (a scripting mistake; curl aborted while writing, body discarded). It is counted in the site's total.

---

## 1. Summary

| Slot | Best new candidate | Colour | Why |
|---|---|---|---|
| B (JavaScript) | **Confidence Real Estate / MEA Real Estate** – https://confidencerealestate.com/ (same app also at https://mearealestate.com/) | **GREEN pending render** | Create-React-App single-page app. Every route returns the same 1,864-byte shell with `<div id="root"></div>` and 22 visible characters. robots.txt explicitly allows `/all-properties` and `/property/`. No challenge. Caveats: no terms page exists as a route (only `/privacy-policy`, itself rendered by JavaScript, so its text is unread); number of listings is unknown until rendered. |
| B (fallback) | Propria – https://propria.app/ | YELLOW | Lovable/Vite SPA, empty root div, but each item page carries price, area and bedrooms in `<meta description>` and JSON-LD; only 9 item URLs in the sitemap and they look like samples. |
| C (500+ pages) | **PBM Real Estate** – https://pbm-leb.com/en/rent (French: `/fr/`) | **GREEN** | Static HTML. Rent pager goes to `?page=105` (fetched: 200, 9 items); page 1 has 30 items, so about 104 × 30 + 9 = 3,129 rental item pages and 105 list pages. robots only disallows `/app_dev.php`. Legal notice has no clause on crawling. |
| C (second) | **iSOLD Real Estate** – https://www.isoldrealestate.com/real-estate/lebanon/for-rent | **GREEN** | Static HTML. Page text says "776 listings"; pager last page `?page=33` fetched (200, 8 items; 32 × 24 + 8 = 776). Sitemap has 4,376 English item URLs. robots: `Allow: /`, `Disallow: /Backend/`. No terms page, only a privacy page. |

Technically excellent but RED on terms of use: DoorEast (Angular, server-rendered, 1,196 rentals in Achrafieh alone, 60 pages), Vivadoo (22,770 properties), Baitiq (5,000+ item URLs per sitemap file), Reflb, Zlivv, Lebstate (true SPA), Beytona (Flutter web).

Slot B remains thin: after 56 hostnames only one real client-rendered site with clean rules was found. Most modern Lebanese portals are Next.js or Angular with server-side rendering, so the data is in the plain HTML.

---

## 2. Site blocks

### 2.1 Confidence Real Estate / MEA Real Estate – slot B
- URLs: https://confidencerealestate.com/ and https://mearealestate.com/ (byte-identical shell; the shell's `og:url` is `https://mearealestate.com/`). Language: English UI strings seen in the bundle. Vendor named in bundle: "Powered by CLOUD SYSTEMS" (cloudsystems.tech).
- Colour: **GREEN pending render** – plain-HTTP half verified; hard rules pass as far as plain HTTP can show.
- Static-or-JS evidence
  - `https://confidencerealestate.com/` → 200, 1,864 bytes, visible text 22 chars ("Confidence Real Estate"), body is `<div id="root"></div>`.
  - `https://confidencerealestate.com/all-properties` → 200, 1,864 bytes, same shell.
  - `https://confidencerealestate.com/property/1` → 200, 1,864 bytes, same shell (the server returns the shell for any path, so HTTP status cannot tell whether an item exists).
  - `https://confidencerealestate.com/sitemap.xml` → 200, 1,864 bytes, the HTML shell again (there is no real sitemap).
  - Searched the shell for `$`, `USD`, `m²`, `sqm`, `bedroom`, `Bed`: none found.
  - Scripts: `/static/js/main.f5b0a356.js` (1,038,200 bytes, fetched once) and `/static/js/main.js?v=${new Date().getTime()}` (literal, unexpanded template string in the HTML).
  - Route table inside the bundle: `/`, `/home`, `/privacy-policy`, `/contact-us`, `/download`, `all-properties`, `property/:id`, `/login`, `/register`, `add-property`, …
  - Data host named in the bundle: `https://api.mearealestate.com/api` (not called).
  - Field labels in the bundle: "Price (USD)", "Area (m²)", "Number of Rooms", "Number of Bedrooms", "Number of Bathrooms", "Floor", "Furnished", "Condition", "Listed", "Similar Properties", "Loading".
- Pagination and volume: unknown without rendering. List route `/all-properties`, item route `/property/:id`.
- robots.txt (identical on both hostnames):
  ```
  User-agent: *
  Disallow: /login
  Disallow: /register
  Disallow: /forget-password
  Disallow: /reset-password
  Disallow: /profile
  Disallow: /verify-your-account
  Disallow: /verify-new-data/
  Disallow: /add-property
  Disallow: /my-ads
  Disallow: /confirmation-code
  Disallow: /download
  Allow: /home
  Allow: /privacy-policy
  Allow: /contact-us
  Allow: /all-properties
  Allow: /property/
  ```
  No Crawl-delay.
- Terms: no terms page found. Looked at the bundle's route table (only `/privacy-policy`) and the footer component in the bundle (only a "Privacy Policy" link). `/privacy-policy` → 200 but is the same shell, so its text was not read. The bundle contains no occurrence of "scrap" or "crawl".
- Blockers: none seen (no login wall on list/item routes in robots, no challenge page, no 403). The site has a "Post an Ad / Add a Property" feature, so some listings may be from private owners.
- Item fields: from bundle labels only (see above); not confirmed on a rendered page.
- Phone numbers: bundle has "Call" and "Whatsapp" buttons; whether private owners' numbers are shown: unknown until rendered.
- Data change over time: label "Listed" exists in the bundle; not confirmed.
- Requests used: confidencerealestate.com 7; mearealestate.com 2.

### 2.2 PBM Real Estate (Property Brokerage and Management) – slot C, also slot A
- URL: https://pbm-leb.com/ (redirects to `/en/`). Languages: English and French (`/fr/…`, e.g. `/fr/mentions-legales`, `/fr/appartement-location-beyrouth` seen in search results).
- Colour: **GREEN** for slot C and slot A.
- Static evidence: `https://pbm-leb.com/en/rent` → 200, 115,490 bytes, visible text 5,084 chars; in visible text: `$` 32 times, `m²` 10, "bedroom" 5; sample "Apartment For Rent in Beit Mery … 3 bedrooms 2 bathrooms 180 m² … US$12,000 / Yearly".
- Pagination: `/en/rent?page=N`. Page 1 has 30 distinct `/en/property/<id>` links and pager links 2, 3, 4, 5, 105. `https://pbm-leb.com/en/rent?page=105` → 200, 100,979 bytes, 9 item links, pager 101–105. Estimate: 105 list pages and about 3,129 rental item pages (all rental types: apartments, offices, shops, land). Sub-lists exist for apartments only (`/en/apartement-rent`, `/en/apartment-rent-beirut`, `/en/apartment-rent-achrafieh`, …); their page counts were not measured.
- robots.txt:
  ```
  User-agent: *
  Disallow: /app_dev.php
  Sitemap: https://pbm-leb.com/sitemap.xml
  ```
  No Crawl-delay. Sitemap not fetched.
- Terms: https://pbm-leb.com/en/legal-notice (200, 36,925 bytes, 11,059 visible chars). It is a publisher/privacy/cookies notice. Searched for scrap, crawl, spider, robot, automat, data mining, harvest, extract, reproduc, copyright, prohibit, permission: no clause about crawling, scraping, automated access or reuse of content. The only "automat" hit is about cookies: "Cookies that are strictly necessary for the operation of the Site are placed automatically".
- Blockers: none. The page loads a consent banner script (consentframework.com) and a reCAPTCHA script for the contact form only; content is served without them.
- Item fields (https://pbm-leb.com/en/property/87265023, 200, 139,212 bytes): price (US$21,000), period (Yearly), type (Apartment), bedrooms (4), bathrooms (3), area (215 m²), property ID, room breakdown, parking, district (Beirut, Badaro), services (air-conditioning, generator, lift). No floor, no posting date seen.
- Phone numbers: private owners no; agency yes (one office number repeated on every card).
- Data change over time: no date on the item; not verified.
- Requests used: 7 (home with 1 redirect = 2, robots, rent list, legal notice, page 105, item).

### 2.3 iSOLD Real Estate – slot C, also slot A
- URL: https://www.isoldrealestate.com/real-estate/ (the old name www.isold-realestate.com redirects here). Languages: English, Arabic (`/real-estate/ar/…`).
- Colour: **GREEN** for slot C (by item pages) and slot A.
- Static evidence: `https://www.isoldrealestate.com/real-estate/lebanon/for-rent` → 200, 33,963 bytes, visible 5,862 chars; visible `$` 27, `m²` 26, "bedroom" 21.
- Pagination: `?page=N`, 24 items per page, text "776 listings · prices from $200", pager 2, 3, 33. `…/for-rent?page=33` → 200, 24,999 bytes, 8 item links (32 × 24 + 8 = 776). So 33 list pages and 776 rental item pages for all Lebanon; plus area/type list pages such as `/real-estate/lebanon/beirut/apartments-for-rent`.
- Sitemap `https://www.isoldrealestate.com/real-estate/sitemap.xml` → 200, 8,784,427 bytes, 10,665 `<loc>`: 4,376 under `/real-estate/property/`, 878 under `/real-estate/lebanon/`, 5,331 under `/real-estate/ar/`, a few for France, Cyprus, Greece, UAE.
- robots.txt:
  ```
  User-agent: *
  Allow: /
  Disallow: /Backend/
  Sitemap: https://www.isoldrealestate.com/real-estate/sitemap.xml
  ```
  No Crawl-delay.
- Terms: no terms page found. Looked at homepage and list-page links (only `/real-estate/privacy`) and fetched it (200, 15,042 bytes): it is about personal data of people who send messages; nothing about crawling or reuse.
- Blockers: none.
- Item fields (https://www.isoldrealestate.com/real-estate/property/53578-apartment-for-rent-aamchit, 200, 27,967 bytes): price ($500), period (month), reference, updated date ("updated 11 Nov 2026"), size (120 m²), bedrooms, bathrooms, floor, parking, type, furnished (in title and features), town and district (Aamchit, Jbeil), free-text description.
- Phone numbers: private owners no; agency yes.
- Data change over time: yes, an "updated" date on each item; list can be sorted "Newest first".
- Requests used: 12 across both hostnames (www.isold-realestate.com 2 requests + 3 redirect hops; www.isoldrealestate.com 7). At the 12-request budget.

### 2.4 Propria – slot B borderline
- URL: https://propria.app/ . Language: English. Built with Lovable (paths `/lovable-uploads/…`), Vite bundle `/assets/index-DNs8rd_j.js`.
- Colour: **YELLOW** – borderline for slot B and probably sample data.
- Evidence: `/` → 200, 5,811 bytes, visible 62 chars, `<div id="root"></div>`. `/properties/` → 200, 3,803 bytes, visible 61 chars, no `$`, `USD`, `m²`, `sqm`, "bedroom". `/rent/achrafieh/modern-2br-apartment/` → 200, 4,469 bytes, visible 62 chars, empty root div, BUT the `<head>` holds `<meta name="description" content="… 120 m², 2 bedrooms, 2 bathrooms, $1,200/month …">` and a JSON-LD `Residence` block (numberOfRooms 2, floorSize 120). So price, area and rooms are extractable from plain HTTP on item pages; the list page has nothing.
- Volume: sitemap (22 URLs) has 9 `/rent/<area>/<slug>/` items with generic names ("modern-2br-apartment", "cozy-studio-central"); they look like demo listings. The site's own text says the app is "coming soon" (seen in search snippet, not verified by fetch).
- robots.txt (Cloudflare managed): `User-agent: *` / `Content-Signal: search=yes,ai-train=no,use=reference` / `Allow: /`; many AI training bots `Disallow: /`; `Crawl-delay: 1` only for Googlebot and Bingbot. Our agent falls under `*`.
- Terms: no terms page found; looked at the sitemap (only pricing, about, faq, blog, waitlist).
- Requests used: 5.

### 2.5 REVERA Realty – slot A, partly C
- URL: https://www.reverarealty.com/ . Languages: English, French (`/fr/`), Arabic (`/ar/`). Next.js with server-side rendering. Based in Tripoli (North Lebanon).
- Colour: **YELLOW** – static and rich, but the terms have a copy clause and rental volume is under 500.
- Static evidence: `/for-rent/` → 200, 388,850 bytes, visible 5,058 chars, "REVERA currently lists 199 properties for rent in Lebanon … apartments (66), offices (33) … Most are in Tripoli (140)". `/properties/?offer=for-rent` → 200, 549,257 bytes, "Showing 1–24 of 199"; no pager links in the HTML (next pages probably load by JavaScript: not verified).
- Volume: sitemap 5,495,601 bytes, 8,222 `<loc>`; 6,409 under `/property/` in three languages, so about 2,136 distinct properties (sale + rent); 199 for rent.
- robots.txt: `User-Agent: *` / `Allow: /` / `Disallow: /saved/` / `Disallow: /ar/saved/` / `Disallow: /fr/saved/` / `Disallow: /api/` / `Disallow: /*view=list`. No Crawl-delay.
- Terms: https://www.reverarealty.com/terms-and-conditions/ – users agree not to "Copy or commercially exploit website content without permission." Nothing explicit on crawling or automated access.
- Item fields (rent item R9-4135): price ($24,000), period (/year), reference, listed date ("Listed 23 November 2026"), type, built area m², land area, bedrooms, bathrooms, garages, floor, district.
- Phone numbers: agency yes (WhatsApp/Enquire buttons); private owners no.
- Requests used: 8 (includes the accidental duplicate).

### 2.6 DoorEast – slot C technically, RED on terms
- URL: https://www.dooreast.com/ . English, Arabic. Angular (`ng-version`, `main-IHALWPGB.js`) but server-rendered: `/rent/residential/achrafieh` → 200, 563,484 bytes, visible 8,845 chars with `m²` 25 times and prices.
- Colour: **RED (terms)** – "Users must not attempt to hack, extract, or misuse platform data." (https://www.dooreast.com/terms-and-conditions). The lead may judge this wording; I treat "extract … platform data" as forbidding scraping.
- Volume: "1,196 Apartments & Houses for Rent in Achrafieh", 20 items per page, pager shows page 57 from page 1; `?page=57` fetched → 200, 577,110 bytes, 20 item links, pager 54–56. App store text claims 45,000+ properties (not verified). Sitemap index lists `sitemap-listings-1.xml` and `-2.xml` (not fetched).
- robots.txt: `User-agent: *` / `Allow: /`, and the same for about 40 named bots; `Sitemap: https://www.dooreast.com/sitemap.xml`.
- Phone numbers: agencies yes (Call/WhatsApp buttons); private owners unknown.
- Requests used: 8 (dooreast.com 2 + 2 redirect hops, www.dooreast.com 4).

### 2.7 Vivadoo – slot C technically, RED on terms
- URL: https://www.vivadoo.com/ . English, French, Arabic. Next.js, server-rendered (rent list 927,875 bytes, `m²` 70 times visible).
- Colour: **RED (terms)** – "You may not copy, scrape or reuse them without our written permission." (https://www.vivadoo.com/en/terms-conditions).
- Volume: "285 results" for apartments to rent in Achrafieh, 35 per page ("Showing 35 of 285", "Show 35 more results", link `?page=2`); `?page=9` → 200 with 5 items. Text "22,770 properties" site-wide.
- robots.txt for `*`: many `Disallow` lines for filter parameters (`/*?*sort=`, `/*?furnished=`, `/*?bedrooms=`, …) and `/apifront/`; `?page=` is not disallowed for `*`. A separate `User-Agent: ClaudeBot` group ends with `Disallow: /*?`.
- Requests used: 6.

### 2.8 Baitiq – RED on terms
- URL: https://www.baitiq.app/ . English, French, Arabic. Next.js server-rendered (Supabase named in HTML). Rent list for Achrafieh has 24 items in HTML with `USD` and `m²` visible, link `?page=2`.
- Colour: **RED (terms)** – "Use bots, scraping tools, crawlers, or automated systems without permission" is listed as prohibited (https://legal.baitiq.app/terms).
- Volume: sitemap index with 7 English property files; `en-properties-0.xml` has 5,000 `<loc>`.
- Requests used: www.baitiq.app 5, legal.baitiq.app 1.

### 2.9 Real Estate Finder Lebanon (Reflb) – RED on terms
- URL: https://reflb.com/en . English, Arabic. Next.js; despite the robots.txt comment about "client-rendered pages", the rent list (405,278 bytes) and item page contain price, beds and area in plain HTML.
- Colour: **RED (terms)** – prohibited: "Extract data via scrapping or any other method for personal or commercial use" (https://reflb.com/en/terms).
- Volume: `properties-sitemap.xml` has 940 `<loc>` (English + Arabic, so about 470 properties).
- Requests used: 9.

### 2.10 Zlivv (formerly Z Rent Lebanon, zrentlb.com redirects) – RED on terms
- URL: https://zlivv.com/ . English, Arabic. Next.js server-rendered (rent list has prices, m², "2 days ago").
- Colour: **RED (terms)** – "you will not access the Services through automated or non-human means" (https://zlivv.com/terms-and-conditions).
- Volume: sitemap 1,218 `<loc>`, 1,192 under `/property/` (two languages).
- Requests used: zlivv.com 3 + zrentlb.com 2 requests and 2 redirect hops.

### 2.11 Lebstate – true SPA, RED on terms
- URL: https://lebstate.com/ (canonical in HTML points to `https://lebanon-vista.lovable.app/`). Lovable/Vite SPA: `/`, `/search?type=rent`, `/terms` all → 200, 5,950 bytes, visible 47 chars, `<div id="root"></div>`; bundle `/assets/index-DATj_6bg.js` (1,276,447 bytes) names a Supabase host.
- Colour: **RED (terms)** – the terms text inside the bundle says: "You may not scrape, copy, or redistribute content from the Platform without permission."
- Also: the bundle contains a generator of random `test-N` map listings, so part of the content may be synthetic (not verified by rendering).
- Requests used: 6.

### 2.12 Beytona – Flutter web app, RED on terms
- URL: https://www.beytona.com/ . Flutter web (`flutter_bootstrap.js`), 7,832 bytes, visible 112 chars. A Flutter app usually paints to a canvas, so even a headless browser may find no DOM text (not verified).
- Colour: **RED (terms)** – "You may not engage in data harvesting, scraping, or the use of automated bots" (https://www.beytona.com/terms-of-service/).
- Requests used: beytona.com 2, www.beytona.com 2.

### 2.13 Static agency sites seen only on the homepage (slot A possibilities, not deep-checked → YELLOW)
All returned 200 with listing data in plain HTML on the homepage; terms and pagination were NOT checked, so none is GREEN.

| Site | Platform | robots.txt for `*` | Note |
|---|---|---|---|
| https://salibare.com/en/rent | Apimo (same platform as PBM) | `Disallow: /app_dev.php` | Rent pager last page 9; legal notice at `/en/legal-notice` not fetched. 4 requests. |
| https://www.s-gestion.realestate/ | ASP.NET | `Disallow: /en/Admin/`, `/en/my-search-properties`, `/fr/Admin/`, `/fr/my-search-properties` | English and French. Rent list has USD and m² in HTML; no pager links in HTML. Probably the same company as the already-screened sodeco-gestion.com (not verified). 3 requests. |
| https://www.badibeit.com/browse/rent | Laravel + Alpine.js | `Allow: /`, `Allow: /browse`, `Allow: /listing`, `Disallow: /admin`, `/dashboard`, `/profile`, `/login`, `/register`, `/contact` … | English, French, Arabic. Only 84 `/listing/` URLs in sitemap; "12 results" for rent. 4 requests. |
| https://cedarkeysestates.com/listings/ | custom static | `Allow: /`, `Disallow: /thank-you/` | Item URLs `/listings/<id>-apartment-for-rent-hamra-beirut/`; ids up to about 1234. 2 requests. |
| https://www.whiterealestategroup.com/listings | Next.js (server-rendered) | `Allow: /`, `Disallow: /admin`, `/login`, `/style-guide` | "Showing 12 of 12", mostly for sale. 3 requests. |
| https://chaar-realestate.com/ | WordPress (WP Residence) | `User-agent: *` / `Crawl-Delay: 20` | Crawl-delay 20 s. 2 requests. |
| https://www.raywhite.com.lb/ | WordPress (Real Estate 7) | `Disallow:` (empty), `Crawl-delay: 120`, `/wp-admin/`, `/wp-includes/` | Crawl-delay 120 s makes it impractical. 2 requests. |
| https://realtylebanon.com/ | WordPress (Houzez) | `Disallow:` (empty) | 2 requests. |
| https://dealers-group.com/ | WordPress | `Disallow:` (empty) | English, Arabic. 2 requests. |
| https://proplusinvest.com/ | WordPress (RealHomes) | `Disallow: /wp-admin/` | 2 requests. |
| https://terracasarealestate.com/ | WordPress | `Disallow: /*?`, `/wp-content/uploads/`, `/owner/`, `/feed/` … | Query strings disallowed; pagination uses `/page/2/` paths. 2 requests. |
| https://pcx-lb.com/ | WordPress (Houzez) | `Disallow: /wp-admin/` | 2 requests. |
| https://chidiac-realestate.com/ | WordPress (WP Residence) | `Disallow: /wp-content/uploads/wpo/wpo-plugins-tables-list.json` | 2 requests. |
| https://icarwakim.com/ | WordPress | `Disallow: /wp-admin/` | Loads a "prevent-content-theft-pro" plugin script: the owner signals that copying is unwelcome. 2 requests. |
| https://badak3ikar.com/ | WordPress (Houzez) | `Disallow: /wp-admin/` | Marketplace. 2 requests. |
| https://happyhomelebanon.com/ | custom PHP | robots.txt returns 200 with 0 bytes (no rules) | 2 requests. |
| https://trustlebanonagency.com/ | custom | Cloudflare managed: `*` → `Content-Signal: search=yes,ai-train=no,use=reference`, `Allow: /` | 2 requests. |
| https://foyerinbeirut.com/find/ | WordPress | `Disallow: /find/wp-admin/` | Student rooms and foyers; loads a CleanTalk bot-detector script. 2 requests + 2 redirect hops. |
| https://www.greenyardproperties.com/ | old custom PHP | robots.txt 404 (no rules) | 2 requests. |

---

## 3. Could not verify, and why
- Confidence / MEA Real Estate: whether listings appear after rendering, how many, how pagination works, the text of the privacy policy, whether private owners' phone numbers are shown. Reason: all of it is rendered by JavaScript from `api.mearealestate.com`, which I did not call.
- Propria: whether the 9 listings are real; whether a terms page exists inside the app.
- PBM: exact rental count (estimated from 30 items on page 1 and 9 on page 105); how many of the 105 pages are apartments/houses; whether item pages carry a date.
- REVERA: how pages 2+ of the 199 rentals are loaded.
- DoorEast: total site volume (45,000+ is the app-store claim).
- All sites in table 2.13: terms of use, pagination depth, item fields.
- The REAL syndicate member list was not found by search; the directory lebanesebusinesses.com seen in search results does not resolve (DNS).

## 4. Sites rejected quickly
- agentherolebanon.com – DNS does not resolve.
- montelibano-sal.com – DNS does not resolve; montelibano.lovable.app is a pre-rendered Lovable brochure (few listings, robots.txt 404).
- www.plusbrokers.net – DNS does not resolve.
- coldwellbanker.com.lb – DNS does not resolve.
- elmazad.com – connection timeout on port 443 (twice).
- www.agencyandco.com – HTTP 520 on homepage and on /robots.txt (5xx on robots = RED).
- residencerealestate.co – HTTP 403 for our client on homepage and /robots.txt (RED, not bypassed).
- unrealestatelb.com – listings are loaded by JavaScript (`assets/js/app.js`, placeholder "…" in HTML) but the footer says "Sample listings and placeholder images for preview"; 8 listings; not real data.
- elvito-property.netlify.app – Next.js personal demo project, 27 items, robots.txt 404.
- dandanrealestate.com – shows the default Laravel welcome page.
- adhunters.com – Qatar-based classifieds (foreign).
- vision-constructors.com – blog/publishing site, not listings.
- naggiar.net – metals company, not real estate.
- sakrrealestate.com – redirects to sakrpower.com (generators).
- beieliteresideence.com → beieliteresidence.com – short-stay serviced apartments of one operator, not a rental market.
- www.lebanonfurnishedapartment.com – brochure for a few furnished buildings.
- Seen in search only, not fetched: rentberry.com, flatio.com, longtermlettings.com, 4321property.com, holprop.fr (foreign aggregators); stayinn.com, airbnb (short stays); olxliban.com (looks like OLX).

---

## 5. Fetch log (every request, UTC)

Format: time | requested URL | status | bytes | redirect hops. Status 000 = no HTTP response (DNS failure, timeout or aborted).

- 2026-11-30T21:51:47Z | https://agentherolebanon.com/ | 000 | 0 | 0
- 2026-11-30T21:51:49Z | https://www.s-gestion.realestate/ | 200 | 153312 | 0
- 2026-11-30T21:51:50Z | https://www.vivadoo.com/ | 200 | 1231490 | 0
- 2026-11-30T21:51:53Z | https://icarwakim.com/ | 200 | 84530 | 0
- 2026-11-30T21:51:54Z | https://chidiac-realestate.com/ | 200 | 245343 | 0
- 2026-11-30T21:51:59Z | https://pcx-lb.com/ | 200 | 312211 | 0
- 2026-11-30T21:52:00Z | https://pbm-leb.com/ | 200 | 119873 | 1
- 2026-11-30T21:52:02Z | https://adhunters.com/ | 200 | 458309 | 0
- 2026-11-30T21:52:26Z | https://www.isold-realestate.com/ | 200 | 47822 | 2
- 2026-11-30T21:52:29Z | https://salibare.com/ | 200 | 50571 | 1
- 2026-11-30T21:52:30Z | https://confidencerealestate.com/ | 200 | 1864 | 0
- 2026-11-30T21:52:32Z | https://happyhomelebanon.com/ | 200 | 229623 | 0
- 2026-11-30T21:52:35Z | https://beytona.com/ | 200 | 7832 | 0
- 2026-11-30T21:52:36Z | https://propria.app/ | 200 | 5811 | 0
- 2026-11-30T21:52:36Z | https://reflb.com/ | 200 | 152049 | 1
- 2026-11-30T21:52:37Z | https://zrentlb.com/ | 200 | 194132 | 1
- 2026-11-30T21:52:40Z | https://dooreast.com/ | 200 | 228703 | 1
- 2026-11-30T21:52:43Z | https://agentherolebanon.com/robots.txt | 000 | 0 | 0
- 2026-11-30T21:52:44Z | https://www.s-gestion.realestate/robots.txt | 200 | 184 | 0
- 2026-11-30T21:52:44Z | https://www.vivadoo.com/robots.txt | 200 | 3209 | 0
- 2026-11-30T21:52:45Z | https://icarwakim.com/robots.txt | 200 | 67 | 0
- 2026-11-30T21:52:45Z | https://chidiac-realestate.com/robots.txt | 200 | 258 | 0
- 2026-11-30T21:52:47Z | https://pcx-lb.com/robots.txt | 200 | 153 | 0
- 2026-11-30T21:52:47Z | https://pbm-leb.com/robots.txt | 200 | 78 | 0
- 2026-11-30T21:52:48Z | https://adhunters.com/robots.txt | 200 | 124 | 0
- 2026-11-30T21:52:48Z | https://www.isold-realestate.com/robots.txt | 200 | 108 | 1
- 2026-11-30T21:52:50Z | https://salibare.com/robots.txt | 200 | 79 | 0
- 2026-11-30T21:52:50Z | https://confidencerealestate.com/robots.txt | 200 | 434 | 0
- 2026-11-30T21:52:52Z | https://happyhomelebanon.com/robots.txt | 200 | 0 | 0
- 2026-11-30T21:52:52Z | https://beytona.com/robots.txt | 200 | 2745 | 0
- 2026-11-30T21:52:53Z | https://propria.app/robots.txt | 200 | 3367 | 0
- 2026-11-30T21:52:53Z | https://reflb.com/robots.txt | 200 | 1310 | 0
- 2026-11-30T21:52:54Z | https://zrentlb.com/robots.txt | 200 | 3977 | 1
- 2026-11-30T21:52:54Z | https://dooreast.com/robots.txt | 200 | 1715 | 1
- 2026-11-30T21:53:39Z | https://www.baitiq.app/ | 200 | 248820 | 0
- 2026-11-30T21:53:40Z | https://www.agencyandco.com/ | 520 | 16 | 0
- 2026-11-30T21:53:42Z | https://trustlebanonagency.com/ | 200 | 87746 | 0
- 2026-11-30T21:53:43Z | https://badak3ikar.com/ | 200 | 590984 | 0
- 2026-11-30T21:53:53Z | https://terracasarealestate.com/ | 200 | 489122 | 0
- 2026-11-30T21:53:55Z | https://www.reverarealty.com/ | 200 | 451154 | 0
- 2026-11-30T21:53:56Z | https://dandanrealestate.com/ | 200 | 593689 | 0
- 2026-11-30T21:53:59Z | https://vision-constructors.com/ | 200 | 63530 | 0
- 2026-11-30T21:54:00Z | https://elmazad.com/ | 000 | 0 | 0
- 2026-11-30T21:54:24Z | https://www.baitiq.app/robots.txt | 200 | 2929 | 0
- 2026-11-30T21:54:24Z | https://www.agencyandco.com/robots.txt | 520 | 16 | 0
- 2026-11-30T21:54:25Z | https://trustlebanonagency.com/robots.txt | 200 | 2676 | 0
- 2026-11-30T21:54:26Z | https://badak3ikar.com/robots.txt | 200 | 118 | 0
- 2026-11-30T21:54:27Z | https://terracasarealestate.com/robots.txt | 200 | 755 | 0
- 2026-11-30T21:54:28Z | https://www.reverarealty.com/robots.txt | 200 | 315 | 0
- 2026-11-30T21:54:28Z | https://dandanrealestate.com/robots.txt | 200 | 24 | 0
- 2026-11-30T21:54:29Z | https://vision-constructors.com/robots.txt | 200 | 316 | 0
- 2026-11-30T21:54:29Z | https://elmazad.com/robots.txt | 000 | 0 | 0
- 2026-11-30T21:57:10Z | https://confidencerealestate.com/sitemap.xml | 200 | 1864 | 0
- 2026-11-30T21:57:12Z | https://propria.app/sitemap.xml | 200 | 4128 | 0
- 2026-11-30T21:57:12Z | https://www.beytona.com/sitemap.xml | 200 | 998 | 0
- 2026-11-30T21:57:13Z | https://reflb.com/sitemap.xml | 200 | 451 | 0
- 2026-11-30T21:57:13Z | https://www.baitiq.app/sitemap.xml | 200 | 1932 | 0
- 2026-11-30T21:57:15Z | https://zlivv.com/sitemap.xml | 200 | 781952 | 0
- 2026-11-30T21:57:18Z | https://www.dooreast.com/sitemap.xml | 200 | 841 | 0
- 2026-11-30T21:57:18Z | https://www.reverarealty.com/sitemap.xml | 200 | 5495601 | 0
- 2026-11-30T21:57:31Z | https://www.vivadoo.com/sitemap.xml | 200 | 1719 | 0
- 2026-11-30T21:57:33Z | https://confidencerealestate.com/all-properties | 200 | 1864 | 0
- 2026-11-30T21:57:34Z | https://www.dooreast.com/rent/residential/achrafieh | 200 | 563484 | 0
- 2026-11-30T21:57:36Z | https://www.baitiq.app/lebanon/apartments-for-rent-achrafieh | 200 | 170541 | 0
- 2026-11-30T21:57:39Z | https://www.reverarealty.com/for-rent/ | 200 | 388850 | 0
- 2026-11-30T21:57:40Z | https://www.vivadoo.com/en/property/to-rent-apartment/beirut-achrafieh | 200 | 927875 | 0
- 2026-11-30T21:58:11Z | https://confidencerealestate.com/static/js/main.f5b0a356.js | 200 | 1038200 | 0
- 2026-11-30T21:58:27Z | https://propria.app/properties/ | 200 | 3803 | 0
- 2026-11-30T21:58:27Z | https://www.beytona.com/terms-of-service/ | 200 | 3931 | 0
- 2026-11-30T21:58:28Z | https://reflb.com/properties-sitemap.xml | 200 | 736649 | 0
- 2026-11-30T21:58:31Z | https://propria.app/rent/achrafieh/modern-2br-apartment/ | 200 | 4469 | 0
- 2026-11-30T21:58:32Z | https://reflb.com/sitemap-pages.xml | 200 | 9745 | 0
- 2026-11-30T21:58:56Z | https://reflb.com/en/apartment-for-rent-lebanon | 200 | 405278 | 0
- 2026-11-30T21:58:58Z | https://www.reverarealty.com/sitemap.xml | 000 | 0 | 0
- 2026-11-30T21:59:41Z | https://mearealestate.com/ | 200 | 1864 | 0
- 2026-11-30T21:59:45Z | https://realtylebanon.com/ | 200 | 263410 | 0
- 2026-11-30T21:59:48Z | https://www.raywhite.com.lb/ | 200 | 244506 | 0
- 2026-11-30T21:59:49Z | https://beieliteresideence.com/ | 200 | 36871 | 1
- 2026-11-30T21:59:51Z | https://www.badibeit.com/ | 200 | 263832 | 0
- 2026-11-30T21:59:53Z | https://dealers-group.com/ | 200 | 985386 | 0
- 2026-11-30T21:59:56Z | https://foyerinbeirut.com/ | 200 | 336590 | 2
- 2026-11-30T21:59:59Z | https://coldwellbanker.com.lb/ | 000 | 0 | 0
- 2026-11-30T21:59:59Z | https://naggiar.net/ | 200 | 33614 | 0
- 2026-11-30T22:00:01Z | https://sakrrealestate.com/ | 200 | 258450 | 2
- 2026-11-30T22:00:08Z | https://mearealestate.com/robots.txt | 200 | 434 | 0
- 2026-11-30T22:00:09Z | https://realtylebanon.com/robots.txt | 200 | 175 | 0
- 2026-11-30T22:00:11Z | https://www.raywhite.com.lb/robots.txt | 200 | 412 | 0
- 2026-11-30T22:00:12Z | https://beieliteresideence.com/robots.txt | 404 | 0 | 0
- 2026-11-30T22:00:13Z | https://www.badibeit.com/robots.txt | 200 | 620 | 0
- 2026-11-30T22:00:13Z | https://dealers-group.com/robots.txt | 200 | 175 | 0
- 2026-11-30T22:00:14Z | https://foyerinbeirut.com/robots.txt | 200 | 1138 | 0
- 2026-11-30T22:00:14Z | https://naggiar.net/robots.txt | 200 | 2189 | 0
- 2026-11-30T22:00:16Z | https://sakrrealestate.com/robots.txt | 200 | 258450 | 2
- 2026-11-30T22:01:06Z | https://confidencerealestate.com/property/1 | 200 | 1864 | 0
- 2026-11-30T22:01:07Z | https://reflb.com/en/terms | 200 | 97117 | 0
- 2026-11-30T22:01:08Z | https://www.reverarealty.com/terms-and-conditions/ | 200 | 137168 | 0
- 2026-11-30T22:01:09Z | https://www.vivadoo.com/en/terms-conditions | 200 | 245831 | 0
- 2026-11-30T22:01:10Z | https://www.dooreast.com/terms-and-conditions | 200 | 98300 | 0
- 2026-11-30T22:01:10Z | https://legal.baitiq.app/terms | 200 | 37513 | 0
- 2026-11-30T22:01:13Z | https://zlivv.com/rent/beirut | 200 | 202673 | 0
- 2026-11-30T22:01:17Z | https://confidencerealestate.com/privacy-policy | 200 | 1864 | 0
- 2026-11-30T22:01:19Z | https://reflb.com/en/properties/lebanon/beirut/jeitaoui/furnished-2-bedroom-apartment-for-rent-in-achrafieh-geitawi-5mp2k4 | 200 | 303104 | 0
- 2026-11-30T22:01:23Z | https://www.reverarealty.com/property/r9-4135-180m2-apartment-120m2-terrace-for-rent-in-dam-w-farez-street-32-tripoli-4-bedrooms/ | 200 | 275988 | 0
- 2026-11-30T22:01:27Z | https://www.vivadoo.com/en/property/to-rent-apartment/beirut-achrafieh?page=9 | 200 | 525491 | 0
- 2026-11-30T22:01:28Z | https://www.dooreast.com/rent/residential/achrafieh?page=57 | 200 | 577110 | 0
- 2026-11-30T22:01:32Z | https://www.baitiq.app/sitemaps/sitemap/en-properties-0.xml | 200 | 3717036 | 0
- 2026-11-30T22:02:38Z | https://montelibano-sal.com/ | 000 | 0 | 0
- 2026-11-30T22:02:39Z | https://montelibano.lovable.app/ | 200 | 50981 | 0
- 2026-11-30T22:02:41Z | https://cedarkeysestates.com/ | 200 | 52714 | 0
- 2026-11-30T22:02:42Z | https://www.whiterealestategroup.com/ | 200 | 254768 | 0
- 2026-11-30T22:02:46Z | https://proplusinvest.com/ | 200 | 315682 | 0
- 2026-11-30T22:02:50Z | https://unrealestatelb.com/ | 200 | 13300 | 0
- 2026-11-30T22:02:51Z | https://lebstate.com/ | 200 | 5950 | 0
- 2026-11-30T22:02:53Z | https://www.greenyardproperties.com/ | 200 | 31987 | 0
- 2026-11-30T22:03:05Z | https://chaar-realestate.com/ | 200 | 216975 | 0
- 2026-11-30T22:03:06Z | https://www.plusbrokers.net/ | 000 | 0 | 0
- 2026-11-30T22:03:07Z | https://www.lebanonfurnishedapartment.com/ | 200 | 15010 | 0
- 2026-11-30T22:03:10Z | https://montelibano.lovable.app/robots.txt | 404 | 13438 | 0
- 2026-11-30T22:03:12Z | https://cedarkeysestates.com/robots.txt | 200 | 146 | 0
- 2026-11-30T22:03:14Z | https://www.whiterealestategroup.com/robots.txt | 200 | 139 | 0
- 2026-11-30T22:03:14Z | https://proplusinvest.com/robots.txt | 200 | 167 | 0
- 2026-11-30T22:03:15Z | https://unrealestatelb.com/robots.txt | 200 | 71 | 0
- 2026-11-30T22:03:16Z | https://lebstate.com/robots.txt | 200 | 259 | 0
- 2026-11-30T22:03:17Z | https://www.greenyardproperties.com/robots.txt | 404 | 11816 | 0
- 2026-11-30T22:03:18Z | https://chaar-realestate.com/robots.txt | 200 | 31 | 0
- 2026-11-30T22:03:19Z | https://www.lebanonfurnishedapartment.com/robots.txt | 200 | 0 | 0
- 2026-11-30T22:03:32Z | https://lebstate.com/sitemap.xml | 200 | 2073 | 0
- 2026-11-30T22:03:44Z | https://lebstate.com/search?type=rent | 200 | 5950 | 0
- 2026-11-30T22:03:46Z | https://lebstate.com/terms | 200 | 5950 | 0
- 2026-11-30T22:03:49Z | https://lebstate.com/assets/index-DATj_6bg.js | 200 | 1276447 | 0
- 2026-11-30T22:04:24Z | https://elvito-property.netlify.app/ | 200 | 175552 | 0
- 2026-11-30T22:04:27Z | https://residencerealestate.co/ | 403 | 1901 | 0
- 2026-11-30T22:04:29Z | https://elvito-property.netlify.app/robots.txt | 404 | 28835 | 0
- 2026-11-30T22:04:34Z | https://residencerealestate.co/robots.txt | 403 | 787 | 0
- 2026-11-30T22:04:34Z | https://elvito-property.netlify.app/real-estate-and-homes/properties | 200 | 265581 | 0
- 2026-11-30T22:05:08Z | https://www.isoldrealestate.com/real-estate/lebanon/for-rent | 200 | 33963 | 0
- 2026-11-30T22:05:09Z | https://pbm-leb.com/en/rent | 200 | 115490 | 0
- 2026-11-30T22:05:10Z | https://salibare.com/en/rent | 200 | 55311 | 0
- 2026-11-30T22:05:11Z | https://www.badibeit.com/browse/rent | 200 | 261696 | 0
- 2026-11-30T22:05:12Z | https://www.s-gestion.realestate/en/apartments-for-rent-in-lebanon | 200 | 151746 | 0
- 2026-11-30T22:05:14Z | https://www.whiterealestategroup.com/listings | 200 | 181306 | 0
- 2026-11-30T22:05:15Z | https://www.reverarealty.com/properties/?offer=for-rent | 200 | 549257 | 0
- 2026-11-30T22:05:17Z | https://zlivv.com/terms-and-conditions | 200 | 142157 | 0
- 2026-11-30T22:05:20Z | https://www.isoldrealestate.com/real-estate/sitemap.xml | 200 | 8784427 | 0
- 2026-11-30T22:05:48Z | https://www.badibeit.com/sitemap.xml | 200 | 85871 | 0
- 2026-11-30T22:05:49Z | https://pbm-leb.com/en/legal-notice | 200 | 36925 | 0
- 2026-11-30T22:06:05Z | https://pbm-leb.com/en/rent?page=105 | 200 | 100979 | 0
- 2026-11-30T22:06:06Z | https://www.isoldrealestate.com/real-estate/lebanon/for-rent?page=33 | 200 | 24999 | 0
- 2026-11-30T22:06:07Z | https://www.isoldrealestate.com/real-estate/privacy | 200 | 15042 | 0
- 2026-11-30T22:06:35Z | https://pbm-leb.com/en/property/87265023 | 200 | 139212 | 0
- 2026-11-30T22:06:36Z | https://www.isoldrealestate.com/real-estate/property/53578-apartment-for-rent-aamchit | 200 | 27967 | 0
