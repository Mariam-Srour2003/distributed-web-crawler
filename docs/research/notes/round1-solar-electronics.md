# Round 1 screening: T3 "solar" and T11 "electronics"

Date of all fetches: 2026-11-30 (times below are UTC, taken from the fetch log).
Client used for every request to a candidate site: `curl -sS -L --max-time 30` with
User-Agent `distributed-web-crawler-research/0.1 (+https://github.com/Mariam-Srour2003/distributed-web-crawler)`.
At least 2 seconds between any two requests. No browser, no cookies, no other User-Agent.

How to read the colours here:

- GREEN: every hard rule checked by a real fetch, slot requirement confirmed.
- YELLOW: something is unverified or borderline. Following the brief, "no terms page found" and
  "terms page exists but could not be read" are YELLOW, even when everything else was verified.
- RED: fails a hard rule, with the evidence.

Note on terms quotes: I am limited to one short verbatim quote from site text in this report, so I used
it for the only clause that decides a colour (Mobileleb). All other terms verdicts are paraphrased, with
the URL so they can be re-read. robots.txt lines are quoted exactly.

Note on text aimed at agents: the robots.txt of jubailibros.com, hicart.com and mobileleb.com (Shopify)
contains comments addressed to AI agents (install a "SKILL.md" from shop.com, use a "UCP/MCP" endpoint).
I treated that as data and did not act on it.

---

## T11 "electronics": summary per slot

| Slot | Best candidate | Colour | Why |
|---|---|---|---|
| A (static) | Ayoub Computers item pages, https://ayoubcomputers.com | GREEN | price `$329.00` and JSON-LD Product in raw HTML of an item page; robots and terms read |
| B (JS) | Ayoub Computers category pages (same site) | GREEN, but borderline as a "site" | `/laptops/` raw HTML has 0 product names and 0 product prices; items load by JavaScript (Searchspring). Item pages are static, so the site is mixed |
| B (JS), other site | 961Souq collection pages, https://961souq.com | YELLOW | listing shows "Loading selection…" and no prices in raw HTML; terms page is blocked by robots.txt so it was not read |
| C (500+ pages) | Ayoub Computers | GREEN | product sitemap: page 1 has 9,866 URLs, page 9 has 2,025 URLs, 9 pages in the index |

Second and third sites for the theme: EKT (https://ekt1.com, YELLOW: no terms page) and 961Souq (YELLOW).
All three sell phones, laptops and accessories with USD prices, so the data can be combined.

### Ayoub Computers (slots A, B, C)

- URL: https://ayoubcomputers.com . Language: English (the terms page says an Arabic version of the terms also exists). Platform: BigCommerce.
- Colour: GREEN. All hard rules checked; item pages static, listing pages JS, more than 11,000 item URLs.
- Static or JS:
  - Item page https://ayoubcomputers.com/tcl-premium-qled-43-uhd-60hz-smart-google-tv-43t6d/ : HTTP 200, 2,531,445 bytes. Looked for the price: found `$329.00` in `<span data-product-price-without-tax ...>`, `"price": "329"` in a JSON-LD `Product` block, and `product:price:amount" content="329"`. Title found in `productView-title`. Static.
  - Listing page https://ayoubcomputers.com/laptops/ : HTTP 200, 2,506,816 bytes. Looked for product cards and prices: 0 product cards, the only `$` amount in the file is a `$9.00` inside a script, the visible text ends with "Home Laptops Laptops Laptops" and then the footer. The word `searchspring` is in the page. So listings are filled by JavaScript.
  - Warning: pages are very large (2.5 to 3.6 MB each) because of a huge menu.
- Size and pagination: sitemap index https://ayoubcomputers.com/xmlsitemap.php lists 9 product pages (`?type=products&page=1..9`), 1 categories page, 1 brands page. Measured: page 1 = 9,866 product URLs, page 9 = 2,025 product URLs. So at least 11,891 item pages verified; about 81,000 if pages 2 to 8 are as full as page 1 (unverified). Listing pagination: the raw listing contains one `?page=2` link; items per page not measurable without JavaScript. A web search result showed `?page=452` on a category URL (unverified by fetch).
- robots.txt (https://ayoubcomputers.com/robots.txt, 200):
  ```
  User-agent: *
  Disallow: /*?_bc_fsnf=1*
  Disallow: /*&_bc_fsnf=1*
  ```
  A second group names about 40 bots (GPTBot, ClaudeBot, CCBot, `Scrapy`, ...) with `Crawl-delay: 10` and `Disallow: /account.php`, `/cart.php`, `/checkout.php`, `/checkout`, `/admin/`. Our agent name is not in that list, but if the crawler is built on Scrapy it is polite to use 10 seconds here. `Sitemap: https://ayoubcomputers.com/xmlsitemap.php`.
- Terms: https://ayoubcomputers.com/terms-of-service/ (200). 12 sections, all about buying (genuine products, marketplace vendors, orders, pickup, payment and VAT, delivery, cancel, sourcing, verification, warranty, feedback). I scanned the terms body (about 13,700 characters) for automat, bot, scrap, crawl, copy, reproduc, misuse, access: no match. No clause about automated access. Last updated November 29, 2026.
- Blockers: none seen (no login, no CAPTCHA, no challenge) on 8 requests.
- Fields on an item page: title, price (USD, excl. VAT), brand, SKU, MPN, condition, JSON-LD Product, images, description. Availability not found in the raw HTML (unverified).
- Changes over time: yes. "Black Friday Deals" category, sale prices, marketplace vendors; terms updated the day before. The sitemap has no lastmod dates.
- Requests used: 8.

### EKT / Electronics Katrangi Trading (slots A and C; listings are partly JS)

- URL: https://ekt1.com (https://www.katranji.com redirects here). Languages: English and Arabic (every sitemap URL exists as `/en/...` and `/ar/...`). Platform: Next.js App Router (`self.__next_f`), behind Cloudflare, no challenge.
- Colour: YELLOW. Everything fetched is fine, but there is no terms page, and it is a components distributor (many resistors, cables) so only part of it is consumer electronics.
- Static or JS:
  - Item page https://ekt1.com/en/item/338822 : 200, 136,977 bytes. Looked for the price: found `$ 4.50`, "Low stock", "Voltage 5V", "Power 0.8W" in the visible HTML. Static.
  - Category page https://ekt1.com/en/category/mobile-and-tablet : 200, 124,704 bytes. Sub-category names and counts are in the HTML; the product grid position shows "Loading…".
  - Sub-category page https://ekt1.com/en/category/renewable-energy/solar-panels : 200, 112,768 bytes. A JSON-LD `ItemList` gives `numberOfItems: 61` and the first 24 item names and URLs; no prices in the raw listing. Requesting `?page=2` returned the same first item, so further items come by JavaScript.
- Size: sitemap index https://ekt1.com/sitemap.xml has `products-0.xml`, `products-1.xml`, services, courses, categories, pages. `products-0.xml` was cut by my 30 s timeout at 6,225,659 bytes and already held 19,895 URLs (en + ar), that is at least 9,947 items. `products-1.xml` not fetched. The homepage title says "50,000+ Parts". Mobile and Tablet category counts shown on the page: Smartphones 1,022, Wearables 549, Mobile Accessories 161, Repair Tools 116, Tablets 73, Bluetooth Speakers 61, Other 7.
- robots.txt (https://ekt1.com/robots.txt, 200; https://www.katranji.com/robots.txt is 404):
  ```
  User-agent: *
  Content-Signal: search=yes,ai-train=no,use=reference
  Allow: /
  ...
  User-Agent: *
  Allow: /
  Disallow: /api/
  Disallow: /*/api/
  Disallow: /_next/
  Disallow: /*/cart
  Disallow: /*/quotation/
  ```
  No Crawl-delay for `*` (a group of named AI bots has `Crawl-delay: 5`). The file header says access is conditional on the content signals: `ai-train=no` means the data must not be used to train AI models. A course crawler is fine with that, but it is worth stating in the report.
- Terms: no terms page found. Looked at the homepage footer links, https://ekt1.com/sitemap/pages.xml (only return-policy, privacy-policy, faq, customer-care) and read https://ekt1.com/en/privacy-policy (no word about crawling or automated access).
- Blockers: none on about 14 requests (10 direct, the rest are redirect hops from katranji.com).
- Fields on an item page: name, price (USD, excl. VAT), stock level (In stock / Low stock / Out of stock), category, internal code (EKT_...), attributes (voltage, power), description, PDF datasheet, related items.
- Changes over time: yes. Sitemap lastmod values cover 103 different dates (many in October and November 2026); "New arrivals", discounts and stock levels on the homepage.
- Requests used: about 14 (including redirect hops).

### 961Souq (slot A for item pages, slot B for collection pages, slot C)

- URL: https://961souq.com . Language: English. Platform: custom storefront on Shopify data (product ids are `gid://shopify/Product/...`).
- Colour: YELLOW. The terms page is at `/policies/terms-of-service`, but robots.txt has `Disallow: /policies/` for `*`, so I did not fetch it. Terms unverified.
- Static or JS:
  - Item page https://961souq.com/products/apple-iphone-18-pro-max : 200, 241,273 bytes. Looked for the price: found `"price":"1799.0` in a JSON-LD `Product` block (name, brand, sku also there); 25,876 characters of visible text. Static, but the price is in JSON-LD, I did not find a `$` amount in the visible HTML.
  - Collection page https://961souq.com/collections/apple (redirects to https://961souq.com/apple): 200, 181,568 bytes. Looked for prices: 0 `$` amounts; the product rails show "Loading selection…". 10 product links are present. Listing content is loaded by JavaScript (the page mentions `/api/typesensesearch`, not called).
- Size: https://961souq.com/sitemap.xml lists 82 product sitemap pages, 4 collection pages, 1 pages, 1 static. Page 1 of products has 101 URLs, so about 8,200 item pages (82 x about 100; only page 1 measured).
- robots.txt (https://961souq.com/robots.txt, 200), group `User-agent: *`:
  ```
  Disallow: /collections/*?page
  Disallow: /collections/*?*
  Disallow: /policies/
  Disallow: /cart
  ```
  So paginated collection URLs are forbidden; item pages `/products/...` and the sitemap are allowed. No Crawl-delay for `*`. `Sitemap: https://961souq.com/sitemap.xml`.
- Terms: page not fetched because robots.txt disallows `/policies/`. Unverified. (Risk: the standard Shopify terms template, as seen on Mobileleb, forbids crawling.)
- Blockers: none on 7 requests.
- Fields on an item page: name, brand, price, SKU/product id, variants (storage), long description, images.
- Changes over time: yes; product sitemap lastmod values are all in 2026-11.
- Requests used: 7 (6 plus 1 redirect hop).

### Ishtari (slot B, borderline)

- URL: https://www.ishtari.com . Language: English. Platform: Next.js pages router (`__NEXT_DATA__`).
- Colour: YELLOW. General marketplace (fashion, home, phone cases...), not an electronics shop; terms could not be read; data is partly embedded as JSON.
- Static or JS: item page https://www.ishtari.com/plated-pc-case-for-iphone/p=10908 : 200, 43,010 bytes. Visible text is 598 characters (title only, no price). `__NEXT_DATA__` contains `"price":26`, `"special":1`, `"sku"`, but `"data":null`. So: not in the HTML tags, partly in embedded JSON. Borderline, as the brief describes.
- Size: https://sitemap.ishtari.com/sitemap.xml lists 13 product sitemaps; `products1.xml` has 3,000 URLs, so up to about 39,000 items (only the first measured).
- robots.txt (https://www.ishtari.com/robots.txt, 200): `User-agent: *` then `Allow: /`, `Allow: /product/`, `Allow: /category/`, and `Disallow: /*?*page=`, `/*?*sort=`, `/*?*filter=`, `/checkout`, `/account`, `/cart`. So paginated listing URLs are forbidden. No Crawl-delay.
- Terms: not readable. The sitemap lists `/information/3`, `/10`, `/12`, `/13`; I fetched `/information/3` and `/information/10`: 200, 18,334 bytes each, empty shell (392 visible characters, no text). They need JavaScript. Unverified.
- Blockers: none seen. The shell contains a "complete your account information" dialog text, not a login wall.
- Requests used: 8 (5 on www, 3 on sitemap host).

### Rejected for T11

| Site | Colour | Reason (evidence) |
|---|---|---|
| Mobileleb, https://mobileleb.com | RED | Terms forbid it. https://mobileleb.com/policies/terms-of-service (200) lists as prohibited use: "to spam, phish, pharm, pretext, spider, crawl, or scrape". Otherwise static Shopify, 13 product sitemaps. 5 requests |
| Mojitech, https://mojitech.net | RED | Bot challenge: `/robots.txt` returned HTTP 202 with header `SG-Captcha: challenge` and a meta refresh to `/.well-known/sgcaptcha/`. 1 request |
| PC and Parts, https://pcandparts.com | RED | `/robots.txt` returned HTTP 403 "Access to this page is forbidden" for our client. 1 request |
| Khoury Home, https://khouryhome.com | RED | Homepage returned HTTP 403 with the Cloudflare "Attention Required!" page (robots.txt itself was 200). 3 requests with the redirect |
| Abed Tahan, https://abedtahan.com | YELLOW, not pursued | Static Shopify (homepage 200, more than 2.9 MB, my 30 s timeout cut it). robots.txt has `Disallow: /policies/` and `Disallow: /search`, so the terms page could not be fetched. Sells appliances more than phones. 2 requests |
| HiCart, https://www.hicart.com | YELLOW, not pursued | General marketplace (toys, cosmetics, ...), static Shopify. Terms page https://www.hicart.com/pages/terms-conditions fetched, keyword scan found no crawling clause, but I did not read it in full. 3 requests |

---

## T3 "solar": summary per slot

| Slot | Best candidate | Colour | Why |
|---|---|---|---|
| A (static) | Active Tech Solutions, https://active-techs.com | YELLOW (only because no terms page exists) | product names and `$` prices in raw WooCommerce HTML; robots read; no blockers |
| B (JS) | TechStore Lebanon, https://techstorelb.com | YELLOW (terms page needs JavaScript, not read) | true single-page app: item page raw HTML has 51 visible characters, no price |
| C (500+ pages) | Active Tech Solutions | YELLOW | 547 product URLs in the sitemap plus 11 listing pages in the solar category; but only about 200 to 220 of the products are solar |

No GREEN in this theme. The solar shops are small (130 to 550 products), and none of the static ones publishes a terms page.
All candidates sell the same kind of things (panels, inverters, lithium/tubular/gel batteries, with USD prices), so the data can be combined.

### Active Tech Solutions (slots A and C)

- URL: https://active-techs.com . Language: English, with some Arabic sentences inside product descriptions. Platform: WordPress + WooCommerce.
- Colour: YELLOW. Only reason: no terms page found. Everything else verified.
- Static or JS: listing https://active-techs.com/product-category/solar-products/ : 200, 427,629 bytes. Looked for "Jinko 470W Solar Panel": found in `woocommerce-loop-product__title`; 20 product titles and 21 `$` prices (for example `$170.00`, `$350.00`) in the raw HTML. Static.
  Item page https://active-techs.com/product/jinko-470w-monocrystalline/ : 200, 184,852 bytes; title, description, attributes "Panel Power 470W", "Panel Type Monofacial" present; but `<p class="price"></p>` is empty for this item (some items have no public price).
- Size and pagination: https://active-techs.com/product-sitemap.xml has 547 product URLs (whole shop: solar, electrical, networking, CCTV, home appliances). Solar category pagination: `/product-category/solar-products/page/N/`, 20 items per page, highest page 11 (fetched page 11: 200, 2 items), so about 202 solar products. Total reachable: 547 item pages + listing pages of all categories.
- robots.txt (https://active-techs.com/robots.txt, 200), group `User-agent: *`:
  ```
  Disallow: /wp-admin/
  Disallow: /wp-json/
  Disallow: /*?*orderby=
  Disallow: /*?*filter
  Disallow: /cart-2/
  Disallow: /checkout/
  Disallow: /my-account/
  ```
  No Crawl-delay for `*`. Named AI bots (GPTBot, ClaudeBot, ...) get `Crawl-delay: 10`. `Sitemap: https://active-techs.com/sitemap_index.xml`.
- Terms: no terms page found. Looked at the homepage links and https://active-techs.com/page-sitemap.xml (12 pages: shipping-policy, return-and-warranty-policy, faq, about-us, ...; nothing called terms or conditions). The two policy pages were not fetched.
- Blockers: none on 8 requests.
- Fields: name, price (USD), category, brand, attributes (panel power, panel type, battery type, capacity Ah, energy capacity, inverter type, voltage: these exist as attribute sitemaps), description.
- Changes over time: yes, all 547 sitemap lastmod values are in 2026-11.
- Requests used: 8.

### TechStore Lebanon (slot B)

- URL: https://techstorelb.com . Languages: English and Arabic (Arabic UI strings in the JavaScript bundle, guides in `-en.html` and `-ar.html`). Platform: Vite single-page app (`<div id="root">`, generator "Hostinger AI Builder") in front of a WooCommerce back end at store.techstorelb.com.
- Colour: YELLOW. Slot B is clearly confirmed, but the terms page is rendered by JavaScript and I could not read it.
- Static or JS:
  - Item page https://techstorelb.com/product/welion-acid-battery-200ah-c20 : 200, 31,420 bytes. Looked for the price (`$175.00`) and stock: not in the HTML. Only `<title>` and meta description carry the name; visible text is 51 characters.
  - Listing https://techstorelb.com/shop?banner=solar : 200, 82,264 bytes, 72 visible characters, no products.
  - Where the data comes from: https://techstorelb.com/hcgi/api/wc/products (200, 280,522 bytes, JSON, no key, no login). robots.txt explicitly allows it. It returns all 257 products with name, slug, sku, price, regularPrice, salePrice, onSale, categories, brands, inStock, stockText ("70 in stock"), image.
  - Old URLs of the form `/shop/<slug>` (still in search engines) now return HTTP 404 with the app shell.
- Size: https://techstorelb.com/sitemap.xml has 307 URLs, of which 257 are `/product/<slug>`. Categories in the JSON: Inverters 26, Lithium Batteries 14, Tubular Batteries 1, Lights 4; the rest is cameras, gate automation, fire extinguishers, networking. So only about 45 solar items. Too small for slot C.
- robots.txt (https://techstorelb.com/robots.txt, 200), complete:
  ```
  User-agent: *
  Allow: /
  Allow: /hcgi/api/wc/products$
  Allow: /hcgi/api/wc/product/
  Disallow: /hcgi/
  Disallow: /wp-admin/
  Disallow: /cart
  Disallow: /checkout
  Disallow: /account
  Disallow: /compare
  Disallow: /sign-in
  ...
  Sitemap: https://techstorelb.com/sitemap.xml
  ```
  No Crawl-delay.
- Terms: https://techstorelb.com/terms-conditions exists (200, 31,031 bytes) but the raw HTML has only the title; the text needs JavaScript. I also searched the main JS bundle (607,982 bytes) for scrap, crawl, robot, automated: nothing relevant, and the terms text is not in that bundle. Unverified; must be read with a headless browser in Round 2.
- Blockers: none on 9 requests.
- Fields: name, SKU, price, regular and sale price, brand, category, stock flag and stock count text, image.
- Changes over time: yes (stock counts, sale flags; image paths dated 2026/09 and 2026/11).
- Requests used: 9.

### Solar Store Lebanon (slot B, borderline)

- URL: https://solarappstore.com . Languages: English and Arabic (`"locales":["en","ar"]`). Platform: Next.js pages router.
- Colour: YELLOW. Mixed rendering and unknown size.
- Static or JS:
  - Listing https://solarappstore.com/products : 200, 39,540 bytes. `__NEXT_DATA__` is `{"props":{"pageProps":{}},"page":"/products",...,"nextExport":true}`: no products at all in the raw response. JS needed.
  - Item page https://solarappstore.com/products/6526a8d6e4837e27165b8fcc : 200, 48,882 bytes. Looked for the price: found `$ 2100` in the visible HTML and `"price":{"currencyCode":"USD","currencySymbol":"$","net":2100,"isLocked":false}` in `__NEXT_DATA__`. Server-rendered.
  - On the homepage some products have `"net":0,"isLocked":true` (price hidden; may need an account. Not tested).
- Size: unknown. No sitemap found (robots.txt is 404, so no sitemap hint). About 30 product links on the homepage. Product URLs use opaque ids `/products/<24 hex>`, listing uses `/products?categoryIds=<id>`.
- robots.txt: https://solarappstore.com/robots.txt returns HTTP 404 (no robots file, so nothing is disallowed).
- Terms: https://solarappstore.com/terms-conditions (200, 3,991 visible characters, read in full). About products, orders, payment, delivery, IP ownership, liability. No clause about crawling, scraping or automated access. It says an account is needed to place an order (not to browse). Last updated 01/10/2023.
- Blockers: none on 5 requests. Possible hidden prices for locked items (see above).
- Fields: title, product code, category and sub-category, brand, power, price (currency, net), description, image, featured/new flags.
- Changes over time: unverified (terms dated 2023; no dates on products).
- Requests used: 5.

### Fakih Energy Plus (slot A)

- URL: https://www.fakihenergyplus.com . Language: English. Platform: WooCommerce.
- Colour: YELLOW (no terms page found; small).
- Static or JS: listing https://www.fakihenergyplus.com/product-category/solar-panels/ : 200, 331,856 bytes; found "Astronergy ASTRO N5 590W Bifacial N-Type TOPCon Solar Panel" and prices in raw HTML. Item https://www.fakihenergyplus.com/product/astronergy-590w-solar-panel/ : 200, 326,670 bytes; found price `110 $`, JSON-LD Product with `"price":"110"`, SKU `HSM72N-DG-F-BH-590W`, categories. Static.
- Size: https://www.fakihenergyplus.com/product-sitemap.xml has 133 products. The solar-panels category fits on one page (9 items), no pagination there.
- robots.txt (200): `User-agent: *` with `Disallow: /wp-admin/`, `Disallow: /*?add-to-cart=`, and a Yoast block `Disallow:` (empty). No Crawl-delay. `Sitemap: https://www.fakihenergyplus.com/sitemap_index.xml`.
- Terms: no terms page found. Looked at homepage links and https://www.fakihenergyplus.com/page-sitemap.xml (8 pages; only return-and-warranty-policy).
- Blockers: none on 7 requests.
- Fields: name, price (USD), SKU, categories, brand, description.
- Changes over time: yes; sitemap lastmod spread from 2025-03 to 2026-11 (72 of 133 in 2026-11).
- Requests used: 7.

### LCC Solar Energy / LCC Electric (slot A; close to slot C)

- URL: https://lcc-electric.com . Language: English. Platform: WooCommerce.
- Colour: YELLOW (no terms page; mostly electrical parts; some placeholder prices).
- Static or JS: listing https://lcc-electric.com/shop/ : 200, 345,393 bytes; "Showing 1–12 of 447 results" and 12 `$` prices in raw HTML. Item https://lcc-electric.com/product/powerful-outdoor-solar-street-light-500w/ : 200, 373,077 bytes; price `$62.00`, JSON-LD Product, brand, product id, specs list. Static. On the homepage one product shows `$1.00`, which looks like a placeholder price.
- Size and pagination: `/shop/page/N/`, 12 per page, highest page 38, 447 products. Sitemaps: product-sitemap1 = 200 URLs, product-sitemap3 = 41, product-sitemap2 not fetched (probably 200). 447 item pages + 38 listing pages = 485, just under 500 unless category listing pages are counted.
- robots.txt (200), group `User-agent: *`: `Disallow: /wp-admin/`, `Disallow: /?s=`, `Disallow: /search/`, `Disallow: /tag/`, `Disallow: /page/`, `Disallow: /*?orderby=`, `Disallow: /*?add-to-cart=`. Note `Disallow: /page/` only matches paths that start with `/page/`, so `/shop/page/2/` stays allowed. No Crawl-delay. `Sitemap: https://lcc-electric.com/sitemap_index.xml`.
- Terms: no terms page found. Looked at homepage links and https://lcc-electric.com/page-sitemap.xml (9 pages: privacy-policy, returns-refunds, ...). Those two were not fetched.
- Blockers: none on 8 requests.
- Fields: name, price, categories, brand, product id, short spec list, colour attribute.
- Changes over time: yes; sitemap lastmod from 2026-01 to 2026-11.
- Requests used: 8.

### EKT for the solar theme (slot C only)

Same site and same verdicts as in T11 (YELLOW, no terms page). Category https://ekt1.com/en/category/renewable-energy (200, 118,012 bytes) shows: Power Banks 65, Solar Panels 61, Wind Systems 13, Solar Charger Controllers 8, Solar and Wind Tester 6. That is 153 items, and many are hobby-size cells (for example a 5 V 0.8 W cell at $4.50) and cleaning brushes. The site passes the 500-page count only as a whole (at least 9,947 items), not within the solar theme. I did not check whether inverters, UPS and large batteries sit under the "Electrical" category.

### Rejected for T3

| Site | Colour | Reason (evidence) |
|---|---|---|
| Jubaili Bros, https://jubailibros.com/en-lb/ | not usable | Shopify, static, robots allows, but no prices: the Lebanon solar collection has 4 products with `"price":0`. Quote-only catalogue. 5 requests |
| Solarcom Energy, https://solarcom-energy.com | not usable | WooCommerce catalogue with no prices in the homepage HTML (0 price elements). 2 requests |
| PowerX Sarl, https://powerxsarl.com | not usable | Same template and same product list as Solarcom, no prices. 2 requests |
| Nakhoul Solar, https://nakhoulsolar.net | not usable | Installer brochure site (about 20 internal links, no `$` prices). 2 requests |
| Mojitech, https://mojitech.net | RED | CAPTCHA challenge (see T11) |
| Mobileleb, https://mobileleb.com | RED | Has inverter and UPS categories, but terms forbid crawling (see T11) |
| OLX Lebanon | not fetched | Classified ads by private persons; personal data risk; not screened |

---

## Could not verify

- TechStore terms text (page needs JavaScript).
- 961Souq and Abed Tahan terms (robots.txt disallows `/policies/`, so I did not fetch them).
- Ishtari terms (`/information/N` pages are empty without JavaScript).
- HiCart terms: fetched, keyword scan only, not read in full.
- Ayoub Computers: product sitemap pages 2 to 8 (only 1 and 9 counted); listing page count and items per page (JS); stock status field on item pages.
- EKT: `products-1.xml` not fetched, `products-0.xml` cut at 6.2 MB by my timeout, so the item total is a lower bound; whether listing pages can be paged without JavaScript (the `?page=2` test says no).
- Solar Store Lebanon: catalogue size; whether "locked" prices need a login.
- LCC: `product-sitemap2.xml` not fetched.
- Arabic versions: only seen as URLs or locale flags (EKT `/ar/`, Solar Store `ar` locale, TechStore Arabic strings); no Arabic page was fetched.
- Whether any site rate-limits or challenges after more than about 10 requests. I stayed at or under 14 per site.

## Requests per host

| Host | Requests |
|---|---|
| ayoubcomputers.com | 8 |
| ekt1.com (with www.katranji.com redirect hops) | about 14 (10 direct + 2 to katranji + hops) |
| 961souq.com | 7 |
| www.ishtari.com + sitemap.ishtari.com | 5 + 3 |
| mobileleb.com | 5 |
| abedtahan.com | 2 |
| www.hicart.com | 3 |
| khouryhome.com | 3 |
| mojitech.net | 1 |
| pcandparts.com | 1 |
| active-techs.com | 8 |
| techstorelb.com | 9 |
| solarappstore.com | 5 |
| www.fakihenergyplus.com | 7 |
| lcc-electric.com | 8 |
| jubailibros.com | 5 |
| solarcom-energy.com | 2 |
| powerxsarl.com | 2 |
| nakhoulsolar.net | 2 |

## Every fetch (UTC time, URL, HTTP status, bytes)

| Time (UTC) | URL | Status | Bytes | Note |
|---|---|---|---|---|
| 2026-11-30T20:57:57Z | https://ayoubcomputers.com/robots.txt | 200 | 1345 |  |
| 2026-11-30T20:58:00Z | https://mojitech.net/robots.txt | 202 | 181 |  |
| 2026-11-30T20:58:03Z | https://pcandparts.com/robots.txt | 403 | 52 |  |
| 2026-11-30T20:58:05Z | https://961souq.com/robots.txt | 200 | 9123 |  |
| 2026-11-30T20:58:08Z | https://abedtahan.com/robots.txt | 200 | 4614 |  |
| 2026-11-30T20:58:11Z | https://www.ishtari.com/robots.txt | 200 | 922 |  |
| 2026-11-30T20:58:13Z | https://www.khouryhome.com/robots.txt | 200 | 115 | redirected to https://khouryhome.com/robots.txt |
| 2026-11-30T20:58:19Z | https://www.hicart.com/robots.txt | 200 | 3688 |  |
| 2026-11-30T20:58:22Z | https://www.katranji.com/robots.txt | 404 | 0 |  |
| 2026-11-30T20:58:25Z | https://techstorelb.com/robots.txt | 200 | 361 |  |
| 2026-11-30T20:58:30Z | https://jubailibros.com/robots.txt | 200 | 3693 |  |
| 2026-11-30T20:58:52Z | https://ayoubcomputers.com/ | 200 | 3628976 |  |
| 2026-11-30T20:59:14Z | https://961souq.com/ | 200 | 192623 |  |
| 2026-11-30T20:59:18Z | https://abedtahan.com/ | 200 | 2903662 | cut by 30 s timeout |
| 2026-11-30T20:59:51Z | https://www.ishtari.com/ | 200 | 200857 |  |
| 2026-11-30T20:59:55Z | https://khouryhome.com/ | 403 | 4547 |  |
| 2026-11-30T20:59:57Z | https://www.hicart.com/ | 200 | 1929796 |  |
| 2026-11-30T21:00:19Z | https://www.katranji.com/ | 200 | 327210 | redirected to https://ekt1.com/en |
| 2026-11-30T21:00:25Z | https://techstorelb.com/ | 200 | 111693 |  |
| 2026-11-30T21:00:29Z | https://jubailibros.com/ | 200 | 342579 | redirected to https://jubailibros.com/en-ae |
| 2026-11-30T21:01:41Z | https://ekt1.com/robots.txt | 200 | 3975 |  |
| 2026-11-30T21:01:44Z | https://techstorelb.com/shop?banner=solar | 200 | 82264 |  |
| 2026-11-30T21:01:50Z | https://jubailibros.com/en-lb/collections/solar-storage | 200 | 335849 |  |
| 2026-11-30T21:01:54Z | https://ekt1.com/en/category/renewable-energy | 200 | 118012 |  |
| 2026-11-30T21:01:56Z | https://techstorelb.com/shop/solar-inverter-deye-6kw-hybrid | 404 | 31081 |  |
| 2026-11-30T21:02:00Z | https://jubailibros.com/en-lb/pages/terms-and-conditions | 200 | 315953 |  |
| 2026-11-30T21:02:04Z | https://ekt1.com/sitemap.xml | 200 | 781 |  |
| 2026-11-30T21:02:06Z | https://techstorelb.com/sitemap.xml | 200 | 30201 |  |
| 2026-11-30T21:02:48Z | https://ekt1.com/en/category/renewable-energy/solar-panels | 200 | 112768 |  |
| 2026-11-30T21:02:52Z | https://techstorelb.com/product/welion-acid-battery-200ah-c20 | 200 | 31420 |  |
| 2026-11-30T21:02:56Z | https://ekt1.com/sitemap/pages.xml | 200 | 12716 |  |
| 2026-11-30T21:02:59Z | https://techstorelb.com/terms-conditions | 200 | 31031 |  |
| 2026-11-30T21:03:02Z | https://ekt1.com/sitemap/products-0.xml | 200 | 6225659 | cut by 30 s timeout |
| 2026-11-30T21:03:35Z | https://techstorelb.com/hcgi/api/wc/products | 200 | 280522 |  |
| 2026-11-30T21:06:53Z | https://ekt1.com/en/item/338822 | 200 | 136977 |  |
| 2026-11-30T21:06:57Z | https://techstorelb.com/assets/checkoutar15b-index-HRS5Rlcj.js | 200 | 607982 |  |
| 2026-11-30T21:07:34Z | https://lcc-electric.com/robots.txt | 200 | 908 |  |
| 2026-11-30T21:07:38Z | https://lcc-electric.com/ | 200 | 438841 |  |
| 2026-11-30T21:07:46Z | https://solarappstore.com/robots.txt | 404 | 2504 |  |
| 2026-11-30T21:07:49Z | https://solarappstore.com/ | 200 | 246464 |  |
| 2026-11-30T21:07:52Z | https://www.fakihenergyplus.com/robots.txt | 200 | 451 |  |
| 2026-11-30T21:07:59Z | https://www.fakihenergyplus.com/ | 200 | 315800 |  |
| 2026-11-30T21:08:11Z | https://nakhoulsolar.net/robots.txt | 200 | 414 |  |
| 2026-11-30T21:08:14Z | https://nakhoulsolar.net/ | 200 | 19137 |  |
| 2026-11-30T21:08:17Z | https://active-techs.com/robots.txt | 200 | 4376 |  |
| 2026-11-30T21:08:20Z | https://active-techs.com/ | 200 | 193980 |  |
| 2026-11-30T21:08:28Z | https://solarcom-energy.com/robots.txt | 200 | 454 |  |
| 2026-11-30T21:08:34Z | https://solarcom-energy.com/ | 200 | 239263 |  |
| 2026-11-30T21:08:51Z | https://powerxsarl.com/robots.txt | 200 | 444 |  |
| 2026-11-30T21:09:00Z | https://powerxsarl.com/ | 200 | 274346 |  |
| 2026-11-30T21:09:05Z | https://mobileleb.com/robots.txt | 200 | 3683 |  |
| 2026-11-30T21:09:08Z | https://mobileleb.com/ | 200 | 1110104 |  |
| 2026-11-30T21:09:50Z | https://active-techs.com/product-category/solar-products/ | 200 | 427629 |  |
| 2026-11-30T21:09:55Z | https://www.fakihenergyplus.com/sitemap_index.xml | 200 | 1516 |  |
| 2026-11-30T21:10:01Z | https://lcc-electric.com/sitemap_index.xml | 200 | 1318 |  |
| 2026-11-30T21:10:05Z | https://solarappstore.com/products | 200 | 39540 |  |
| 2026-11-30T21:10:08Z | https://active-techs.com/sitemap_index.xml | 200 | 1771 |  |
| 2026-11-30T21:10:11Z | https://www.fakihenergyplus.com/product-category/solar-panels/ | 200 | 331856 |  |
| 2026-11-30T21:10:20Z | https://lcc-electric.com/shop/ | 200 | 345393 |  |
| 2026-11-30T21:10:26Z | https://solarappstore.com/terms-conditions | 200 | 6814 |  |
| 2026-11-30T21:10:38Z | https://active-techs.com/product-sitemap.xml | 200 | 173850 |  |
| 2026-11-30T21:10:42Z | https://www.fakihenergyplus.com/product-sitemap.xml | 200 | 68705 |  |
| 2026-11-30T21:10:48Z | https://lcc-electric.com/product-sitemap1.xml | 200 | 56928 |  |
| 2026-11-30T21:10:52Z | https://active-techs.com/page-sitemap.xml | 200 | 7240 |  |
| 2026-11-30T21:10:55Z | https://www.fakihenergyplus.com/page-sitemap.xml | 200 | 3076 |  |
| 2026-11-30T21:11:01Z | https://lcc-electric.com/product-sitemap3.xml | 200 | 6467 |  |
| 2026-11-30T21:11:20Z | https://active-techs.com/product/jinko-470w-monocrystalline/ | 200 | 184852 |  |
| 2026-11-30T21:11:24Z | https://www.fakihenergyplus.com/product/astronergy-590w-solar-panel/ | 200 | 326670 |  |
| 2026-11-30T21:11:33Z | https://lcc-electric.com/page-sitemap.xml | 200 | 8694 |  |
| 2026-11-30T21:11:37Z | https://active-techs.com/product-category/solar-products/page/11/ | 200 | 206836 |  |
| 2026-11-30T21:11:42Z | https://solarappstore.com/products/6526a8d6e4837e27165b8fcc | 200 | 48882 |  |
| 2026-11-30T21:11:47Z | https://lcc-electric.com/product/powerful-outdoor-solar-street-light-500w/ | 200 | 373077 |  |
| 2026-11-30T21:12:41Z | https://ayoubcomputers.com/laptops/ | 200 | 2506816 |  |
| 2026-11-30T21:12:51Z | https://961souq.com/sitemap.xml | 200 | 9803 |  |
| 2026-11-30T21:12:54Z | https://mobileleb.com/collections/all-mobile-phones | 200 | 1747769 |  |
| 2026-11-30T21:13:02Z | https://sitemap.ishtari.com/sitemap.xml | 200 | 2837 |  |
| 2026-11-30T21:13:05Z | https://ayoubcomputers.com/terms-of-service/ | 200 | 2532088 |  |
| 2026-11-30T21:13:14Z | https://961souq.com/collections/apple | 200 | 181568 | redirected to https://961souq.com/apple |
| 2026-11-30T21:13:17Z | https://mobileleb.com/policies/terms-of-service | 200 | 556496 |  |
| 2026-11-30T21:13:21Z | https://ayoubcomputers.com/xmlsitemap.php | 200 | 1615 |  |
| 2026-11-30T21:13:25Z | https://mobileleb.com/sitemap.xml | 200 | 2501 |  |
| 2026-11-30T21:14:31Z | https://ayoubcomputers.com/xmlsitemap.php?type=products&page=1 | 200 | 1335086 |  |
| 2026-11-30T21:14:38Z | https://961souq.com/products/apple-iphone-18-pro-max | 200 | 241273 |  |
| 2026-11-30T21:14:42Z | https://sitemap.ishtari.com/sitemaps/products1.xml | 200 | 1327540 |  |
| 2026-11-30T21:14:53Z | https://961souq.com/sitemap.xml?section=products&page=1 | 200 | 35531 |  |
| 2026-11-30T21:14:56Z | https://ayoubcomputers.com/xmlsitemap.php?type=products&page=9 | 200 | 244178 |  |
| 2026-11-30T21:15:22Z | https://ayoubcomputers.com/tcl-premium-qled-43-uhd-60hz-smart-google-tv-43t6d/ | 200 | 2531445 |  |
| 2026-11-30T21:15:42Z | https://www.ishtari.com/plated-pc-case-for-iphone/p=10908 | 200 | 43010 |  |
| 2026-11-30T21:15:45Z | https://ekt1.com/en/category/mobile-and-tablet | 200 | 124704 |  |
| 2026-11-30T21:15:49Z | https://www.hicart.com/pages/terms-conditions | 200 | 780029 |  |
| 2026-11-30T21:15:55Z | https://sitemap.ishtari.com/sitemaps/information.xml | 200 | 1127 |  |
| 2026-11-30T21:15:58Z | https://ekt1.com/en/privacy-policy | 200 | 87534 |  |
| 2026-11-30T21:16:21Z | https://www.ishtari.com/information/3 | 200 | 18334 |  |
| 2026-11-30T21:16:23Z | https://ekt1.com/en/category/renewable-energy/solar-panels?page=2 | 200 | 112757 |  |
| 2026-11-30T21:16:26Z | https://www.ishtari.com/information/10 | 200 | 18334 |  |
