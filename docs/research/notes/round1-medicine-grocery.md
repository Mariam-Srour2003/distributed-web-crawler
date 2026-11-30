# Round 1 screening: T2 "medicine" and T5 "grocery"

Date of all fetches: 2026-11-30, 20:57 to 21:10 UTC. Research only, no crawler code.

Method: candidates found with web search, then checked with `curl` using only this User-Agent:
`distributed-web-crawler-research/0.1 (+https://github.com/Mariam-Srour2003/distributed-web-crawler)`.
At most 20 requests per site, 3 seconds between requests to the same host. A redirect hop is counted as a request.
"Static" means the item value was found in the raw HTTP response body, outside `<script>` tags, unless stated.

How terms pages were read: the full text was read for Remederm, WenAwfar, Spinneys (sections 1 to 7) and Medica RCP.
For the other sites the terms text was searched for the words crawl, scrap, robot, automated, spider, harvest, bot, and the hits were read in context. That is a keyword scan, not a line-by-line legal read.

Colour rule used here: a site with no terms page found is YELLOW at best (not red).

---

## Theme T2 "medicine"

### Summary per slot

| Slot | Best candidate | Colour |
|---|---|---|
| A (static) | MOPH Lebanon National Drugs Database, `https://www.moph.gov.lb/en/Drugs/index/3/4848` | YELLOW (crawl paths work and robots allows them; no terms page found; site homepage answered HTTP 403) |
| B (JavaScript) | none found | no candidate. Every medicine or parapharmacy site screened serves its data in the raw HTML |
| C (500+ pages) | MOPH (200 list pages plus about 5,990 item pages) | YELLOW (same caveats as slot A) |

Theme-level warning (important): the "same kind of things" rule is hard to meet for T2.
- Only MOPH has registered medicines with official prices and allows crawling.
- Medica RCP has the same kind of data but its terms forbid crawling (RED).
- SoukCompare `/medicines` republishes the MOPH list, so it is not an independent source.
- The Lebanese online "pharmacies" are parapharmacies (skincare, supplements, baby care). Remederm's terms say: "We do not sell prescription medicines through this website." Their products barely overlap with the MOPH drug list.
- No JavaScript-rendered medicine site was found, so slot B is empty.

A "parapharmacy products" theme would have several static sites (Remederm, Paraline, Claline, Nicolas Care, Zeina Care, SohatiCare) but still no slot B site.

### Candidates

#### MOPH, Lebanon National Drugs Database
- Slots: A and C. URL: `https://www.moph.gov.lb/en/Drugs/index/3/4848`. Languages: English, Arabic (`/ar/`), French (`/fr/`) interface; drug names are in Latin script in all of them.
- Colour: YELLOW. Crawl paths return 200 with static data and robots allows them, but no terms page was found and the homepage `/en/` returned HTTP 403.
- Static evidence: `https://www.moph.gov.lb/en/Drugs/index/3/4848`, HTTP 200, 297,113 bytes. Looked for "0.45% SODIUM CHLORIDE INJECTION USP" and "184,336 L.L": both found in a plain `<table class="table">`.
- Size and pagination: URL pattern `/en/Drugs/index/3/4848/page:N/sort:Drug.brand_name/direction:ASC`. Page 1 has 30 rows. The pager links to page 200. Page 200 was fetched (HTTP 200, 287,294 bytes) and has 22 rows ending with ZYLORIC, ZYMPASS. Estimate: 199 x 30 + 22 = 5,992 drugs. Item page pattern `/en/Drugs/view/<id>` (fetched `/en/Drugs/view/1234`, HTTP 200, 131,646 bytes). So about 200 list pages and about 5,990 item pages.
- robots.txt (`https://www.moph.gov.lb/robots.txt`, 200): 
  ```
  User-agent: *
  Content-Signal: search=yes,ai-train=no,use=reference
  Allow: /
  ...
  User-agent: *
  Disallow:/files/*
  ```
  No Crawl-delay. Named AI training bots (GPTBot, ClaudeBot, CCBot and others) are disallowed; our agent is not named. The file's comment block says content signals are a condition of access: "ai-train=no" means the data must not be used to train AI models.
- Terms: no terms page found. Looked at the links of the drug list page and of the homepage body (no terms or privacy link), and tried `https://www.moph.gov.lb/en/Sections/terms_conditions` (HTTP 404). Footer text only: "Copyrights reserved to Ministry of Public Health 2026".
- Blockers: none on `/Drugs/` pages (no login, no CAPTCHA, no challenge). Anomaly: `https://www.moph.gov.lb/en` redirected (301) to `/en/` which answered HTTP 403 with a full 205,964-byte homepage body (title "Home Page", no "Just a moment", no `cf-mitigated` header). The site is behind Cloudflare.
- Fields on an item page: ATC code, B/G (brand or generic), ingredients, code, registration number, name, dosage, presentation (pack size), form, route, agent, laboratory, country, price in L.L, pharmacist margin, stratum, responsible party name and country, Exch_date, %subsidy. Also a "Drugs With Same Ingredients" table.
- Changes over time: yes. Prices are in Lebanese pounds and follow the Ministry's price lists; the item page shows an Exch_date column (value seen: "11/11/20"). SoukCompare states the Ministry publishes a new list about once a month (latest it cites: 19 November 2026).
- Requests used: 8 (7 URLs plus 1 redirect hop).

#### SoukCompare, medicines section
- Slots: A and C. URL: `https://soukcompare.com/medicines`. Languages: English and Arabic (`/ar/...`).
- Colour: YELLOW. All fetched rules pass, but no terms page was found, and the medicine data is a copy of the MOPH list (not an independent source).
- Static evidence: `https://soukcompare.com/medicines/pain-and-fever`, HTTP 200, 60,403 bytes. Looked for "PROCEMOL 500mg" and "1,903,137 LBP": found. Item page `https://soukcompare.com/p/486861-procemol-500mg`, HTTP 200, 45,780 bytes, same values found.
- Size and pagination: page says "5,534 medicines". Pattern `/medicines?page=N` and `/medicines/<category>?page=N`, 48 item links per page. The pager on `/medicines` links to page 60 at most, so one listing exposes about 2,880 items; the 16 category listings (for example pain and fever: 369 medicines, pager to page 8) reach the rest. Item pages `/p/<id>-<slug>`.
- robots.txt (`https://soukcompare.com/robots.txt`, 200):
  ```
  User-agent: *
  Allow: /
  Disallow: /admin/
  Disallow: /?
  Disallow: /ar/?
  Disallow: /api/collect.php
  ...
  Disallow: /compare
  Disallow: /ar/compare
  Sitemap: https://soukcompare.com/sitemap.xml
  ```
  No Crawl-delay. `Disallow: /?` only matches the root URL with a query string, so `/medicines?page=2` is allowed (my reading of the pattern; please re-check).
- Terms: no terms page found. Looked at the homepage links, the item page links and `https://soukcompare.com/methodology` (found only `/contact.html` and `/methodology`). The methodology page says of its own collection: "We never get past a login, a CAPTCHA or a site's bot protection."
- Blockers: none seen.
- Fields on an item page: name, strength, active ingredient, pack size, form, brand or generic, manufacturer and country, official price in LBP and USD, price per unit, date of the Ministry list, list of equivalent brands with prices.
- Changes over time: yes, follows each new Ministry list ("Ministry list of 19 November 2026").
- Requests used: 11 in total for the host (shared with the grocery section below).

#### Remederm (parapharmacy)
- Slots: A and C. URL: `https://remederm.store/`. Languages: English and Arabic (`/ar/...`).
- Colour: GREEN for the hard rules and for slots A and C. But it is a parapharmacy, not a medicine seller (see theme warning).
- Static evidence: `https://remederm.store/products/zori-vitamin-c`, HTTP 200, 271,468 bytes. Looked for "Zori Vitamin C" and "$0.50": found in the HTML and in a JSON-LD Product block (`"price":"0.50"`, `"priceCurrency":"USD"`). Category page `https://remederm.store/categories/first-aid`, HTTP 200, 486,469 bytes: 24 product links present outside `<script>` tags. The site is Next.js (App Router, `self.__next_f`), rendered on the server.
- Size and pagination: `https://remederm.store/sitemap.xml` (200, 2,679,470 bytes) has 6,634 URLs: 2,493 English product URLs, 2,494 Arabic product URLs, 128 category URLs, 682 brand URLs (English). Pagination `/categories/<slug>?page=N`, 24 per page; "First aid" shows "128 products" and a pager up to page 6.
- robots.txt (`https://remederm.store/robots.txt`, 200):
  ```
  User-Agent: *
  Allow: /
  Disallow: /admin
  Disallow: /api
  Disallow: /account
  Disallow: /checkout
  Disallow: /cart
  Disallow: /order
  ```
  (same list again under `/ar/`). No Crawl-delay. Note: product images are served under `/api/uploads/`, which is disallowed, so images must not be fetched.
- Terms: `https://remederm.store/pages/terms` ("Updated September 8, 2026"), read in full. Nothing about crawling, scraping or automated access. Quote: "Prices, offers and stock levels may change without notice."
- Blockers: none seen.
- Fields on an item page: name, brand, short and long description, price in USD and approximate L.L, stock status ("In stock", "Only 3 left"), SKU, category, how to use, ingredients.
- Changes over time: yes (prices, L.L conversion from the store's exchange rate, stock, new arrivals).
- Requests used: 6.

#### Paraline Care (parapharmacy)
- Slots: A. URL: `https://paralinecare.com/en`. Language: English seen (`/en/` prefix); other languages unverified.
- Colour: YELLOW. Static and robots allows everything, but no terms page found (only a privacy policy link).
- Static evidence: `https://paralinecare.com/en/product/avene-cleanance-cleansing-gel`, HTTP 200, 240,315 bytes. Looked for "Avène Cleanance Cleansing Gel" and "12.00 USD": found.
- Size and pagination: `/en/category/<slug>?page=N`; category "acne" has a pager up to page 8. Total number of products not measured (no sitemap listed in robots.txt). Unverified whether 500 pages are reachable.
- robots.txt (`https://paralinecare.com/robots.txt`, 200): `User-agent: *` / `Disallow:` (empty, everything allowed). No Crawl-delay.
- Terms: no terms page found; looked at the links of the homepage and of the category page (only `/en/pages/privacy-policy`, `/en/pages/about-paraline-care`).
- Blockers: none seen. The first homepage download timed out at 30 s after 203,608 of 980,185 bytes (slow, large page).
- Fields: name, brand, SKU, price and old price in USD, size or shade variants with their own prices, stock status, description, key components.
- Changes over time: yes (discount percentages, stock).
- Requests used: 5 (4 URLs plus 1 redirect hop).

#### Claline, Nicolas Care, Zeina Care, SohatiCare (parapharmacies, lightly screened)
- Slot: A (expected). All unverified for item pages: only homepage, robots.txt and terms were fetched.
- Colour: YELLOW for all four (static not confirmed on an item page; product counts not measured).
- Claline `https://claline.com/`: WordPress with WooCommerce. robots: `User-agent: *` / `Content-Signal: search=yes,ai-train=no,use=reference` / `Allow: /`; sitemap index lists 6 product sitemaps. Terms `https://claline.com/terms-conditions/`: no hit for the crawl keywords. Requests: 4.
- Nicolas Care `https://nicolas-care.com/`: Shopify. robots: `User-agent: *` / `Allow: /` with the usual Shopify disallows (`/cart`, `/checkout`, `/account`, `/collections/*sort_by*`, ...). Sitemap index lists 9 product sitemaps. Terms `https://nicolas-care.com/policies/terms-of-service`: no hit for the crawl keywords. Requests: 4.
- Zeina Care `https://zeinacare.com/`: Shopify, same robots pattern. Terms `https://zeinacare.com/policies/terms-of-service`: no hit for the crawl keywords. Requests: 3.
- SohatiCare `https://sohaticare.com/`: Shopify, same robots pattern. Terms page exists (`/pages/terms-conditions`, `/policies/terms-of-service`) but was not fetched: unverified. Requests: 2.

#### Medica RCP
- Slots: would be A and C. URL: `https://medicarcp.com/en/products/details/Panadol%20Night`. Languages: English, French, Arabic (three product sitemaps).
- Colour: RED. The terms forbid crawling.
- Static evidence: HTTP 200, 271,089 bytes. Looked for "315802" (public price of Panadol Night): found.
- robots.txt: `User-agent: *` / `Disallow:` (empty) / `Sitemap: https://medicarcp.com/website/sitemap/sitemapIndex.xml`.
- Terms: `https://medicarcp.com/en/privacypolicy` ("Legal & Privacy Policy", last updated 2026-10-05). Quote: "including spidering or crawling of our website" (in the list of strictly prohibited uses without written consent; "framing or scraping" is listed too).
- Fields seen: type, agent, distributor, laboratory, origin, ATC, composition, form, pack size, public price in LBP, price per unit, registration number, same-ingredient alternatives with prices.
- Requests used: 5.

#### Mazen Online (parapharmacy)
- Colour: RED. Terms `https://mazenonline.com/policies/terms-of-service`, clause 19.1. Quote: "scrape, crawl, harvest or copy the Site, its catalogue, prices or Content". Shopify. Requests: 4.

#### Vita Heal (parapharmacy)
- Colour: RED. Terms `https://www.govitaheal.com/policies/terms-of-service`. Quote: "use any robot, spider, scraping, data gathering and extraction tools". Shopify. Requests: 3.

#### Alam Pharmacy online store
- Colour: RED (login wall). `https://alam.online/` redirected to `https://alam.online/password` (password-protected Shopify store). `https://alampharmacy.com/` is a brochure site with no products. Note: the robots.txt of alam.online contains text addressed to automated agents (asking them to install a "skill"); it was ignored. Requests: 3 (alam.online) and 2 (alampharmacy.com).

### Could not verify (T2)
- Whether any Lebanese site renders medicine data with JavaScript only: none found in this session.
- MOPH terms of use: no page found. The reason for the 403 status on `/en/` is unknown.
- MOPH total of 5,992 drugs is an estimate from page 1 and page 200 only.
- Item pages and product counts of Claline, Nicolas Care, Zeina Care, SohatiCare: not fetched.
- Whether MOPH also publishes downloadable price lists outside `/files/` (robots disallows `/files/*`): not checked.

### Rejected quickly (T2)
- `wasilonline.com`: every URL (including `/robots.txt`) returns an "Upgrade in progress" maintenance page.
- `www.opl.org.lb` (Order of Pharmacists): no drug database of its own; links to MOPH and Medica RCP.
- `ubuy.com.lb`, `lebanon.desertcart.com`: foreign cross-border marketplaces, not Lebanese shops; not fetched.
- `pharmagen-med.com`: specialty medicine supplier, no price catalogue according to the search snippet; not fetched.

---

## Theme T5 "grocery"

### Summary per slot

| Slot | Best candidate | Colour |
|---|---|---|
| A (static) | Clickomart `https://clickomart.com/` (or Spinneys Lebanon) | YELLOW (Clickomart: no terms page found. Spinneys: terms wording is restrictive) |
| B (JavaScript) | Le Charcutier `https://lecharcutier.com/shop/baby-food` | GREEN (products are missing from the raw HTML and loaded by an AJAX POST) |
| C (500+ pages) | Spinneys Lebanon (sitemap, at least 11,098 URLs) or Clickomart (sitemap, 2,995 product pages) | YELLOW (same reasons as slot A) |

All three describe the same kind of things: supermarket products with a name, a pack size and a price.

### Candidates

#### Le Charcutier
- Slots: B (and C possible, unverified). URL: `https://lecharcutier.com/` (redirects to `/Home`). Language: English interface seen; prices in L.L. or USD (currency switch).
- Colour: GREEN for slot B.
- JavaScript evidence: `https://lecharcutier.com/shop/baby-food`, HTTP 200, 275,846 bytes. The raw HTML contains the menu, the brand filter counts ("Little Melly (7)", "Natura Spoon (24)", "TUMMY TIME (13)") and an empty result area ("Showing of Results", empty `#total_products_count`), but no product name and no product price. The page script loads products with jQuery: `$.ajax({ type: 'POST', url: url+'/shop_filter', headers: {'X-CSRF-TOKEN': ...}, data: {category, brands, ..., offset} })` and appends `data.shop_filter` to `.filter_data`. This endpoint needs a session CSRF token; it was not called. A headless browser is needed.
- Size and pagination: infinite scroll ("show more" with an `offset`, triggered on scroll). Total products unknown without JavaScript. The homepage links to 500+ URLs, most of them `/shop/<category>` pages. Item page URL pattern not seen in the raw HTML: unverified.
- robots.txt (`https://lecharcutier.com/robots.txt`, 200): `User-agent: *` / `Disallow: ` / `Disallow: /cgi-bin/`. No Crawl-delay.
- Terms: `https://lecharcutier.com/Terms-and-Conditions` (HTTP 200). The text is mostly a privacy text; no hit for crawl, scrape, robot or spider. Quote: "investigating suspicious activity (e.g., violations of our Terms of Service)".
- Blockers: none for browsing. Login is only for ordering (phone number registration).
- Fields (from the filters in the raw HTML): department, category, brand, unit or pack size, price, promotion. Exact item fields unverified (rendered by JavaScript).
- Changes over time: yes (prices in two currencies, promotions, seasonal departments).
- Requests used: 5 (4 URLs plus 1 redirect hop).

#### Spinneys Lebanon
- Slots: A and C. URL: `https://www.spinneyslebanon.com/`. Language: English (`/default/` store); Arabic not seen.
- Colour: YELLOW. Static and robots allows product pages, but the terms only license "personal, non-commercial transitory viewing" and say you may not "modify or copy the materials"; and robots forbids every URL with a query string, so `?p=N` pagination cannot be used.
- Static evidence: `https://www.spinneyslebanon.com/default/desiam-yellow-curry-sauce-200g.html`, HTTP 200, 520,730 bytes. Looked for "DESIAM YELLOW CURRY SAUCE" and price 3.65: found (`itemprop="price" content="3.65"`, `data-price-amount="3.65"`). Category page `https://www.spinneyslebanon.com/default/beverages/coffee-creamers.html`, HTTP 200, 1,066,430 bytes: 60 product links and prices in the HTML. Platform: Magento.
- Size and pagination: category page shows items 1 to 60 of 179 and links to `...coffee-creamers.html?p=2`. Sitemap index `https://www.spinneyslebanon.com/media/sitemap.xml` lists 2 files of about 10.5 MB and 9.5 MB; both downloads hit the 30 s limit, and the partial files already contain 8,447 + 2,651 = 11,098 URLs, of which 10,274 are top-level `.html` URLs (mostly products). The true total is higher: unverified.
- robots.txt (`https://www.spinneyslebanon.com/robots.txt`, 200):
  ```
  User-agent: *
  Disallow: /index.php/
  Disallow: /*?*
  Disallow: /checkout/
  Disallow: /catalog/
  Disallow: /customer/
  Disallow: /review/
  Sitemap: https://www.spinneyslebanon.com/media/sitemap.xml
  ```
  (plus `/app/`, `/lib/`, `/*.php$`, `/pkginfo/`, `/report/`, `/var/`, `/sendfriend/`, `/*SID=`). No Crawl-delay. Consequence: reach product pages through the sitemap and category first pages, never through `?p=`.
- Terms: `https://www.spinneyslebanon.com/default/terms-of-use`. No word about crawling or robots. Quote: "for personal, non-commercial transitory viewing only".
- Blockers: none seen. Pages are heavy (0.5 to 1 MB each).
- Fields: name, pack size, brand, price in USD, category path, description, "about the brand", stock or delivery slot.
- Changes over time: yes (sitemap lastmod 2026-11-29, promotions, stock).
- Requests used: 8.

#### Clickomart
- Slots: A and C. URL: `https://clickomart.com/`. Language: English (`/en/`); Arabic not seen.
- Colour: YELLOW. Static, robots allows everything, sitemap gives 2,995 product pages, but no terms page found.
- Static evidence: `https://clickomart.com/en/p/albeni-chocolate-bar-pack-of-24-x-31-g`, HTTP 200, 687,795 bytes. Looked for "Albeni Chocolate Bar Pack of 24 x 31 g" and "LBP 684,900": found in the HTML outside scripts, and in JSON-LD (`"price":684900`, `"priceCurrency":"LBP"`). Borderline note: it is a Next.js site and the same data is also embedded in `__NEXT_DATA__` (about 0.7 MB per page).
- Size and pagination: `https://clickomart.com/sitemap.xml` (200, 413,931 bytes) has 3,172 URLs: 2,995 `/en/p/...` product pages and 174 `/en/s/...` category pages. Category page `https://clickomart.com/en/s/air-care` returned 6 products; its embedded data says `limit: 52`, `page: 1`, `total: 6`. The pagination URL pattern for bigger categories was not seen: unverified.
- robots.txt (`https://clickomart.com/robots.txt`, 200): `User-Agent : *` / `Allow : /`. No Crawl-delay, no sitemap line (the sitemap was found at `/sitemap.xml`).
- Terms: no terms page found; looked at the homepage links (only `/en/c/about_us`) and the sitemap.
- Blockers: none seen.
- Fields: name, pack size (in the name and description), price and old price in LBP, category, brand, availability.
- Changes over time: yes (hot deals, old and new price).
- Requests used: 5.

#### SoukCompare, groceries section (price comparison site)
- Slots: A and C. URL: `https://soukcompare.com/groceries`. Languages: English and Arabic.
- Colour: YELLOW. Rules pass on fetch, but no terms page found, and it is an aggregator that republishes other shops' prices rather than a shop.
- Static evidence: `https://soukcompare.com/p/39883-cadbury-dairy-milk-bubbly-oreo-27g`, HTTP 200, 54,224 bytes. Looked for "Cadbury Dairy Milk Bubbly Oreo 27G" and "$0.27": found, with the price at 7 shops. Listing `https://soukcompare.com/groceries/dairy`, HTTP 200, 73,601 bytes: 48 item links.
- Size and pagination: `/groceries/dairy?page=N`, 48 per page. The page says "6,244 dairy products at 21 Lebanese supermarkets"; the pager stops at page 60, and page 60 was fetched (HTTP 200, 48 items). Sitemap index lists 5 product sitemaps; the first one timed out at 30 s with 3,459 URLs already received (English and Arabic). Homepage claims "191 shops", "627,120 prices".
- robots.txt, terms, blockers: see the SoukCompare block under T2.
- Fields: product name, brand, category, price per shop in USD and LBP, unit price per kg, date checked, old price, 30-day lowest price.
- Changes over time: yes, strongly. "updated 30 Nov at 06:59", every price carries its check date.
- Requests used: 11 for the whole host (T2 and T5 together).

#### Storiom
- Slots: B. URL: `https://storiom.com/`.
- Colour: YELLOW. Clearly JavaScript-rendered, robots allows everything, but no terms page could be found and the catalogue size is unknown.
- JavaScript evidence: `https://storiom.com/`, HTTP 200, 26,115 bytes. The body is only `<app-root><div class="app-loading">...</div></app-root>` plus `runtime.*.js`, `polyfills.*.js`, `main.*.js` (Angular). No product name or price. `https://storiom.com/sitemap.xml` and `https://storiom.com/terms` return the same 26,115-byte shell with HTTP 200.
- robots.txt (`https://storiom.com/robots.txt`, 200): `User-agent: *` / `Allow: /` and `Sitemap: https://storiom.com/sitemap.xml` (which is not a real sitemap, see above). No Crawl-delay.
- Terms: no terms page found; the raw HTML has no links, and `/terms` returns the application shell.
- Blockers: none seen at HTTP level. Data source URL not visible in the shell.
- Fields, size, changes: unverified (need a headless browser). SoukCompare lists Storiom among the supermarkets it compares.
- Requests used: 4.

#### Promarché online shop
- Slots: B. URL: `https://shop.promarche.com.lb/` (the marketing site is `https://promarche.com.lb/`).
- Colour: YELLOW. JavaScript-rendered, robots allows it, but terms and size are unverified.
- JavaScript evidence: `https://shop.promarche.com.lb/`, HTTP 200, 53,205 bytes. The body is AngularJS templates with unrendered placeholders such as `{{metas.metaDescription}}` and "ADD TO BAG"; scripts `angular-all.min.js`, `cordova.js`, `config/config.js`. No product name or price.
- robots.txt (`https://shop.promarche.com.lb/robots.txt`, 200): Cloudflare managed block (`User-agent: *` / `Content-Signal: search=yes,ai-train=no,use=reference` / `Allow: /`, named AI bots disallowed) then `User-agent: *` / `Allow: /` / `Disallow: /myaccount`. No Crawl-delay.
- Terms: no terms page found in the raw HTML of either host.
- Blockers: none seen at HTTP level.
- Requests used: 2 (shop) and 2 (marketing site).

#### WenAwfar (price comparison)
- Colour: YELLOW, low priority. `https://www.wenawfar.com/en` is mostly a marketing page for an app ("App coming soon"); whether a crawlable product catalogue exists under `/en/compare` is unverified.
- robots.txt (`https://www.wenawfar.com/robots.txt`, 200): `User-Agent: *` / `Allow: /` / `Disallow: /api/`.
- Terms: `https://www.wenawfar.com/en/terms` (November 16, 2026), read in full; nothing about crawling. Quote: "WenAwfar compares prices that shops publish or that we collect from their websites."
- Requests used: 5 (including one failed connection and one redirect hop).

#### Tawfeer online shop
- Colour: RED. `https://shop.tawfeer.market/` returned HTTP 403 with header `Cf-Mitigated: challenge` and body "Just a moment... Enable JavaScript and cookies to continue" (Cloudflare bot challenge). Not bypassed. Its robots.txt (200) says `Allow: /` with `/user`, `/orders`, `/support` disallowed. `https://tawfeer.market/` is a marketing site with a few "hot deals" only. Requests: 2 (shop) and 3 (marketing site, one of them a failed connection).

#### Carrefour Lebanon
- Colour: RED (unreachable for our honest client). `https://www.carrefourlebanon.com/robots.txt` (twice) and `https://www.carrefourlebanon.com/` each timed out after 30 s with 0 bytes received. Nothing could be verified. Requests: 3.

### Could not verify (T5)
- Le Charcutier: total number of products and the item page URL pattern (both need JavaScript).
- Spinneys: full sitemap count (downloads cut at 30 s); whether the terms sentence "modify or copy the materials" is meant to cover crawling.
- Clickomart: terms of use (no page found); pagination pattern for categories with more than 52 products.
- Storiom and Promarché shop: catalogue size, item fields, data source, terms.
- Carrefour Lebanon: everything (timeouts).

### Rejected quickly (T5)
- `shop.tawfeer.market`: Cloudflare challenge, HTTP 403 (RED, see above).
- `www.carrefourlebanon.com`: three timeouts, 0 bytes (RED, see above).
- `www.boukhalil.com`: connection reset on both requests.
- `wasilonline.com`: maintenance page on every URL.
- `lebanonsupermarkets.com`: single brochure page, no product data.
- `fattalonline.com`: redirects to `taminaonline.com`, a distributor's brand shop (Shopify), not a supermarket; not screened further.
- `addtocartlb.com`: homepage is electronics and travel, not grocery.
- `promarche.com.lb`: marketing site only (the shop is the separate host above).
- `noknok.co`, Toters, Spinneys app, Tawfeer app: mobile apps; not fetched.

---

## Fetch log (every request, UTC)

Format: time | URL | HTTP status, bytes, content type, final URL, redirect count (and curl error if any). Status 000 means no HTTP answer.

```
2026-11-30T20:57:52Z | https://medicarcp.com/robots.txt | 200 90 text/plain final=https://medicarcp.com/robots.txt redirects=0
2026-11-30T20:57:52Z | https://wasilonline.com/robots.txt | 200 9984 text/html; charset=utf-8 final=https://www.wasilonline.com/robots.txt redirects=1
2026-11-30T20:57:52Z | https://www.moph.gov.lb/robots.txt | 200 2708 text/plain; charset=utf-8 final=https://www.moph.gov.lb/robots.txt redirects=0
2026-11-30T20:57:58Z | https://medicarcp.com/en/products/details/Panadol%20Night | 200 271089 text/html; charset=UTF-8 final=https://medicarcp.com/en/products/details/Panadol%20Night redirects=0
2026-11-30T20:57:58Z | https://wasilonline.com/product-category/pharmacy | 200 11401 text/html; charset=utf-8 final=https://www.wasilonline.com/product-category/pharmacy redirects=1
2026-11-30T20:57:58Z | https://www.moph.gov.lb/en/Drugs/index/3/4848 | 200 297113 text/html; charset=UTF-8 final=https://www.moph.gov.lb/en/Drugs/index/3/4848 redirects=0
2026-11-30T20:58:38Z | https://medicarcp.com/website/sitemap/sitemapIndex.xml | 200 2678 application/xml final=https://medicarcp.com/website/sitemap/sitemapIndex.xml redirects=0
2026-11-30T20:58:38Z | https://www.moph.gov.lb/en/Drugs/view/1234 | 200 131646 text/html; charset=UTF-8 final=https://www.moph.gov.lb/en/Drugs/view/1234 redirects=0
2026-11-30T20:58:42Z | https://medicarcp.com/en/privacypolicy | 200 62384 text/html; charset=UTF-8 final=https://medicarcp.com/en/privacypolicy redirects=0
2026-11-30T20:58:42Z | https://www.moph.gov.lb/en/Drugs/index/3/4848/page:200/sort:Drug.brand_name/direction:ASC | 200 287294 text/html; charset=UTF-8 final=https://www.moph.gov.lb/en/Drugs/index/3/4848/page:200/sort:Drug.brand_name/direction:ASC redirects=0
2026-11-30T20:58:48Z | https://www.moph.gov.lb/en/Sections/terms_conditions | 404 117697 text/html; charset=UTF-8 final=https://www.moph.gov.lb/en/Sections/terms_conditions redirects=0
2026-11-30T20:58:49Z | https://medicarcp.com/en | 404 1324 text/html; charset=UTF-8 final=https://medicarcp.com/en redirects=0
2026-11-30T20:59:24Z | https://mazenonline.com/robots.txt | 200 3693 text/plain; charset=utf-8 final=https://mazenonline.com/robots.txt redirects=0
2026-11-30T20:59:24Z | https://nicolas-care.com/robots.txt | 200 3698 text/plain; charset=utf-8 final=https://nicolas-care.com/robots.txt redirects=0
2026-11-30T20:59:25Z | https://alampharmacy.com/robots.txt | 200 114 text/plain; charset=utf-8 final=https://alampharmacy.com/robots.txt redirects=0
2026-11-30T20:59:25Z | https://claline.com/robots.txt | 200 3115 text/plain; charset=utf-8 final=https://claline.com/robots.txt redirects=0
2026-11-30T20:59:25Z | https://lebanonsupermarkets.com/robots.txt | 200 76 text/plain final=https://lebanonsupermarkets.com/robots.txt redirects=0
2026-11-30T20:59:25Z | https://lecharcutier.com/robots.txt | 200 44 text/plain final=https://lecharcutier.com/robots.txt redirects=0
2026-11-30T20:59:25Z | https://paralinecare.com/robots.txt | 200 60 text/plain final=https://paralinecare.com/robots.txt redirects=0
2026-11-30T20:59:25Z | https://remederm.store/robots.txt | 200 294 text/plain final=https://remederm.store/robots.txt redirects=0
2026-11-30T20:59:25Z | https://soukcompare.com/robots.txt | 200 339 text/plain final=https://soukcompare.com/robots.txt redirects=0
2026-11-30T20:59:25Z | https://tawfeer.market/robots.txt | 000 0  final=https://tawfeer.market/robots.txt redirects=0curl: (56) schannel: server closed abruptly (missing close_notify)
2026-11-30T20:59:25Z | https://www.boukhalil.com/robots.txt | 000 0  final=https://www.boukhalil.com/robots.txt redirects=0curl: (35) Recv failure: Connection was reset
2026-11-30T20:59:25Z | https://www.carrefourlebanon.com/robots.txt | 000 0  final=https://www.carrefourlebanon.com/robots.txt redirects=0curl: (28) Operation timed out after 30008 milliseconds with 0 bytes received
2026-11-30T20:59:25Z | https://www.govitaheal.com/robots.txt | 200 3708 text/plain; charset=utf-8 final=https://www.govitaheal.com/robots.txt redirects=0
2026-11-30T20:59:25Z | https://www.spinneyslebanon.com/robots.txt | 200 365 text/plain;charset=UTF-8 final=https://www.spinneyslebanon.com/robots.txt redirects=0
2026-11-30T20:59:25Z | https://www.wenawfar.com/robots.txt | 000 0  final=https://www.wenawfar.com/robots.txt redirects=0curl: (56) schannel: server closed abruptly (missing close_notify)
2026-11-30T20:59:25Z | https://zeinacare.com/robots.txt | 200 3683 text/plain; charset=utf-8 final=https://zeinacare.com/robots.txt redirects=0
2026-11-30T20:59:29Z | https://www.boukhalil.com/ | 000 0  final=https://www.boukhalil.com/ redirects=0curl: (35) Recv failure: Connection was reset
2026-11-30T20:59:30Z | https://mazenonline.com/ | 200 1085186 text/html; charset=utf-8 final=https://mazenonline.com/ redirects=0
2026-11-30T20:59:30Z | https://zeinacare.com/ | 200 1126957 text/html; charset=utf-8 final=https://zeinacare.com/ redirects=0curl: (28) Operation timed out after 30010 milliseconds with 1126957 bytes received
2026-11-30T20:59:32Z | https://claline.com/ | 200 802197 text/html; charset=UTF-8 final=https://claline.com/ redirects=0
2026-11-30T20:59:32Z | https://lecharcutier.com/ | 200 270330 text/html; charset=UTF-8 final=https://lecharcutier.com/Home redirects=1curl: (28) Operation timed out after 30004 milliseconds with 270330 bytes received
2026-11-30T20:59:32Z | https://nicolas-care.com/ | 200 1184930 text/html; charset=utf-8 final=https://nicolas-care.com/ redirects=0
2026-11-30T20:59:32Z | https://paralinecare.com/ | 200 203608 text/html; charset=UTF-8 final=https://paralinecare.com/en redirects=1curl: (28) Operation timed out after 30005 milliseconds with 203608 out of 980185 bytes received
2026-11-30T20:59:32Z | https://remederm.store/ | 200 382467 text/html; charset=utf-8 final=https://remederm.store/ redirects=0
2026-11-30T20:59:32Z | https://www.govitaheal.com/ | 200 956047 text/html; charset=utf-8 final=https://www.govitaheal.com/ redirects=0
2026-11-30T20:59:33Z | https://www.spinneyslebanon.com/ | 200 462842 text/html; charset=UTF-8 final=https://www.spinneyslebanon.com/ redirects=0curl: (28) Operation timed out after 30014 milliseconds with 462842 bytes received
2026-11-30T20:59:34Z | https://soukcompare.com/ | 200 311756 text/html final=https://soukcompare.com/ redirects=0
2026-11-30T20:59:38Z | https://alampharmacy.com/ | 200 102733 text/html; charset=UTF-8 final=https://alampharmacy.com/ redirects=0
2026-11-30T20:59:38Z | https://lebanonsupermarkets.com/ | 200 66403 text/html final=https://lebanonsupermarkets.com/ redirects=0curl: (56) schannel: server closed abruptly (missing close_notify)
2026-11-30T20:59:39Z | https://tawfeer.market/ | 200 112784 text/html; charset=UTF-8 final=https://tawfeer.market/ redirects=0
2026-11-30T20:59:46Z | https://www.wenawfar.com/ | 200 302446 text/html; charset=utf-8 final=https://www.wenawfar.com/en redirects=1
2026-11-30T20:59:58Z | https://www.carrefourlebanon.com/ | 000 0  final=https://www.carrefourlebanon.com/ redirects=0curl: (28) Operation timed out after 30002 milliseconds with 0 bytes received
2026-11-30T21:01:16Z | https://www.spinneyslebanon.com/media/sitemap.xml | 200 377 text/xml final=https://www.spinneyslebanon.com/media/sitemap.xml redirects=0
2026-11-30T21:01:17Z | https://lecharcutier.com/Terms-and-Conditions | 200 264524 text/html; charset=UTF-8 final=https://lecharcutier.com/Terms-and-Conditions redirects=0
2026-11-30T21:01:17Z | https://remederm.store/pages/terms | 200 156487 text/html; charset=utf-8 final=https://remederm.store/pages/terms redirects=0
2026-11-30T21:01:17Z | https://www.moph.gov.lb/en | 403 205964 text/html; charset=UTF-8 final=https://www.moph.gov.lb/en/ redirects=1
2026-11-30T21:01:20Z | https://remederm.store/sitemap.xml | 200 2679470 application/xml final=https://remederm.store/sitemap.xml redirects=0
2026-11-30T21:01:29Z | https://lecharcutier.com/shop/baby-food | 200 275846 text/html; charset=UTF-8 final=https://lecharcutier.com/shop/baby-food redirects=0
2026-11-30T21:02:30Z | https://shop.tawfeer.market/robots.txt | 200 183 text/plain final=https://shop.tawfeer.market/robots.txt redirects=0
2026-11-30T21:02:30Z | https://tawfeer.market/robots.txt | 200 89 text/plain; charset=UTF-8 final=https://tawfeer.market/robots.txt redirects=0
2026-11-30T21:02:30Z | https://www.spinneyslebanon.com/media/sitemap-1-1.xml | 200 7335936 text/xml final=https://www.spinneyslebanon.com/media/sitemap-1-1.xml redirects=0curl: (28) Operation timed out after 30006 milliseconds with 7335936 out of 10497354 bytes received
2026-11-30T21:02:30Z | https://www.wenawfar.com/robots.txt | 200 117 text/plain final=https://www.wenawfar.com/robots.txt redirects=0
2026-11-30T21:02:34Z | https://shop.tawfeer.market/ | 403 5569 text/html; charset=UTF-8 final=https://shop.tawfeer.market/ redirects=0
2026-11-30T21:02:34Z | https://www.wenawfar.com/en/terms | 200 64055 text/html; charset=utf-8 final=https://www.wenawfar.com/en/terms redirects=0
2026-11-30T21:03:03Z | https://www.spinneyslebanon.com/media/sitemap-1-2.xml | 200 2188872 text/xml final=https://www.spinneyslebanon.com/media/sitemap-1-2.xml redirects=0curl: (28) Operation timed out after 30005 milliseconds with 2188872 out of 9518657 bytes received
2026-11-30T21:03:33Z | https://alam.online/robots.txt | 200 3631 text/plain; charset=utf-8 final=https://alam.online/robots.txt redirects=0
2026-11-30T21:03:33Z | https://mazenonline.com/policies/terms-of-service | 200 483674 text/html; charset=utf-8 final=https://mazenonline.com/policies/terms-of-service redirects=0
2026-11-30T21:03:33Z | https://soukcompare.com/sitemap.xml | 200 759 application/xml final=https://soukcompare.com/sitemap.xml redirects=0
2026-11-30T21:03:33Z | https://www.carrefourlebanon.com/robots.txt | 000 0  final=https://www.carrefourlebanon.com/robots.txt redirects=0curl: (28) Operation timed out after 30015 milliseconds with 0 bytes received
2026-11-30T21:03:38Z | https://alam.online/ | 200 82314 text/html; charset=utf-8 final=https://alam.online/password redirects=1
2026-11-30T21:03:41Z | https://mazenonline.com/sitemap.xml | 200 9747 application/xml; charset=utf-8 final=https://mazenonline.com/sitemap.xml redirects=0
2026-11-30T21:04:56Z | https://promarche.com.lb/robots.txt | 200 70 text/plain; charset=UTF-8 final=https://promarche.com.lb/robots.txt redirects=0
2026-11-30T21:04:56Z | https://soukcompare.com/groceries/dairy | 200 73601 text/html; charset=UTF-8 final=https://soukcompare.com/groceries/dairy redirects=0
2026-11-30T21:04:56Z | https://www.spinneyslebanon.com/default/terms-of-use | 200 452464 text/html; charset=UTF-8 final=https://www.spinneyslebanon.com/default/terms-of-use redirects=0
2026-11-30T21:05:01Z | https://promarche.com.lb/ | 200 383830 text/html; charset=UTF-8 final=https://promarche.com.lb/ redirects=0
2026-11-30T21:05:02Z | https://soukcompare.com/p/39883-cadbury-dairy-milk-bubbly-oreo-27g | 200 54224 text/html; charset=UTF-8 final=https://soukcompare.com/p/39883-cadbury-dairy-milk-bubbly-oreo-27g redirects=0
2026-11-30T21:05:03Z | https://www.spinneyslebanon.com/default/desiam-yellow-curry-sauce-200g.html | 200 520730 text/html; charset=UTF-8 final=https://www.spinneyslebanon.com/default/desiam-yellow-curry-sauce-200g.html redirects=0
2026-11-30T21:05:06Z | https://soukcompare.com/sitemaps/products-1.xml | 200 1667157 application/xml final=https://soukcompare.com/sitemaps/products-1.xml redirects=0curl: (28) Operation timed out after 30006 milliseconds with 1667157 bytes received
2026-11-30T21:05:11Z | https://www.spinneyslebanon.com/default/beverages/coffee-creamers.html | 200 1066430 text/html; charset=UTF-8 final=https://www.spinneyslebanon.com/default/beverages/coffee-creamers.html redirects=0
2026-11-30T21:05:39Z | https://soukcompare.com/medicines/pain-and-fever | 200 60403 text/html; charset=UTF-8 final=https://soukcompare.com/medicines/pain-and-fever redirects=0
2026-11-30T21:05:41Z | https://addtocartlb.com/robots.txt | 200 3165 text/plain; charset=utf-8 final=https://addtocartlb.com/robots.txt redirects=0
2026-11-30T21:05:41Z | https://clickomart.com/robots.txt | 200 24 text/plain; charset=UTF-8 final=https://clickomart.com/robots.txt redirects=0
2026-11-30T21:05:41Z | https://fattalonline.com/robots.txt | 200 3698 text/plain; charset=utf-8 final=https://taminaonline.com/robots.txt redirects=1
2026-11-30T21:05:41Z | https://storiom.com/robots.txt | 200 362 text/plain final=https://storiom.com/robots.txt redirects=0
2026-11-30T21:05:46Z | https://clickomart.com/ | 200 1212429 text/html; charset=utf-8 final=https://clickomart.com/ redirects=0
2026-11-30T21:05:46Z | https://fattalonline.com/ | 200 1522098 text/html; charset=utf-8 final=https://taminaonline.com/ redirects=1
2026-11-30T21:05:47Z | https://addtocartlb.com/ | 200 752135 text/html; charset=UTF-8 final=https://addtocartlb.com/ redirects=0
2026-11-30T21:05:47Z | https://storiom.com/ | 200 26115 text/html final=https://storiom.com/ redirects=0
2026-11-30T21:06:59Z | https://remederm.store/categories/first-aid | 200 486469 text/html; charset=utf-8 final=https://remederm.store/categories/first-aid redirects=0
2026-11-30T21:06:59Z | https://shop.promarche.com.lb/robots.txt | 200 2721 text/plain; charset=utf-8 final=https://shop.promarche.com.lb/robots.txt redirects=0
2026-11-30T21:06:59Z | https://soukcompare.com/methodology | 200 30616 text/html; charset=UTF-8 final=https://soukcompare.com/methodology redirects=0
2026-11-30T21:06:59Z | https://storiom.com/sitemap.xml | 200 26115 text/html final=https://storiom.com/sitemap.xml redirects=0
2026-11-30T21:07:02Z | https://shop.promarche.com.lb/ | 200 53205 text/html final=https://shop.promarche.com.lb/ redirects=0
2026-11-30T21:07:05Z | https://soukcompare.com/groceries/dairy?page=60 | 200 67572 text/html; charset=UTF-8 final=https://soukcompare.com/groceries/dairy?page=60 redirects=0
2026-11-30T21:07:06Z | https://remederm.store/products/zori-vitamin-c | 200 271468 text/html; charset=utf-8 final=https://remederm.store/products/zori-vitamin-c redirects=0
2026-11-30T21:07:16Z | https://claline.com/terms-conditions/ | 200 303725 text/html; charset=UTF-8 final=https://claline.com/terms-conditions/ redirects=0
2026-11-30T21:07:16Z | https://nicolas-care.com/policies/terms-of-service | 200 512172 text/html; charset=utf-8 final=https://nicolas-care.com/policies/terms-of-service redirects=0
2026-11-30T21:07:16Z | https://paralinecare.com/en/category/acne | 200 120787 text/html; charset=UTF-8 final=https://paralinecare.com/en/category/acne redirects=0
2026-11-30T21:07:16Z | https://www.govitaheal.com/policies/terms-of-service | 200 694278 text/html; charset=utf-8 final=https://www.govitaheal.com/policies/terms-of-service redirects=0
2026-11-30T21:08:12Z | https://clickomart.com/en/p/albeni-chocolate-bar-pack-of-24-x-31-g | 200 687795 text/html; charset=utf-8 final=https://clickomart.com/en/p/albeni-chocolate-bar-pack-of-24-x-31-g redirects=0
2026-11-30T21:08:12Z | https://soukcompare.com/p/486861-procemol-500mg | 200 45780 text/html; charset=UTF-8 final=https://soukcompare.com/p/486861-procemol-500mg redirects=0
2026-11-30T21:08:12Z | https://www.moph.gov.lb/ar/Drugs/index/3/4848 | 200 312529 text/html; charset=UTF-8 final=https://www.moph.gov.lb/ar/Drugs/index/3/4848 redirects=0
2026-11-30T21:08:12Z | https://www.opl.org.lb/robots.txt | 200 75 text/plain; charset=UTF-8 final=https://www.opl.org.lb/robots.txt redirects=0
2026-11-30T21:08:15Z | https://www.opl.org.lb/ | 200 69602 text/html; charset=UTF-8 final=https://www.opl.org.lb/ redirects=0
2026-11-30T21:08:18Z | https://soukcompare.com/medicines | 200 63124 text/html; charset=UTF-8 final=https://soukcompare.com/medicines redirects=0
2026-11-30T21:08:19Z | https://clickomart.com/en/s/air-care | 200 758018 text/html; charset=utf-8 final=https://clickomart.com/en/s/air-care redirects=0
2026-11-30T21:08:28Z | https://clickomart.com/sitemap.xml | 200 413931 application/xml final=https://clickomart.com/sitemap.xml redirects=0
2026-11-30T21:09:25Z | https://claline.com/sitemap_index.xml | 200 1664 text/xml; charset=UTF-8 final=https://claline.com/sitemap_index.xml redirects=0
2026-11-30T21:09:25Z | https://nicolas-care.com/sitemap.xml | 200 2124 application/xml; charset=utf-8 final=https://nicolas-care.com/sitemap.xml redirects=0
2026-11-30T21:09:25Z | https://sohaticare.com/robots.txt | 200 3682 text/plain; charset=utf-8 final=https://sohaticare.com/robots.txt redirects=0
2026-11-30T21:09:25Z | https://zeinacare.com/policies/terms-of-service | 200 1110727 text/html; charset=utf-8 final=https://zeinacare.com/policies/terms-of-service redirects=0
2026-11-30T21:09:31Z | https://sohaticare.com/ | 200 2506874 text/html; charset=utf-8 final=https://sohaticare.com/ redirects=0
2026-11-30T21:09:39Z | https://paralinecare.com/en/product/avene-cleanance-cleansing-gel | 200 240315 text/html; charset=UTF-8 final=https://paralinecare.com/en/product/avene-cleanance-cleansing-gel redirects=0
2026-11-30T21:09:39Z | https://storiom.com/terms | 200 26115 text/html final=https://storiom.com/terms redirects=0
```
