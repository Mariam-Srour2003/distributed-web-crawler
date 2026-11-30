# Theme and websites research

Work phase P1. Status: **theme chosen: T1, housing rentals in Lebanon
by area** (decision D-013, which replaces D-012). The final conclusion
is in section 10 and the crawl scope in section 11. The document keeps
the whole path: sections 1 to 5
are the first comparison of 13 themes; sections 6 to 8 the earlier
choice of T13 and its verification; section 9 the wider round on
housing and T1 next to T13.

- All checks were made on 2026-11-30, between 22:57 and 23:40 Beirut
  time (20:57 to 21:40 UTC).
- Round 1 (screening) was done by six sub-agents, two themes each. Their
  raw notes, with every request they made, are in
  [`notes/`](notes/).
- Round 2 (verification) was done by the main session for the themes
  that could have all three slots green. Its request log is
  [`notes/round2-fetch-log.tsv`](notes/round2-fetch-log.tsv); four
  JavaScript sites were also opened in a real browser.
- Every request used the User-Agent
  `distributed-web-crawler-research/0.1 (+https://github.com/Mariam-Srour2003/distributed-web-crawler)`.
  No site received more than 20 requests in total. Nothing was bypassed:
  a challenge page, a 403 or a login ended the check for that site.

## How to read the colours

| Mark | Meaning |
|------|---------|
| ✅ | Verified by an actual fetch in this session: the slot requirement and every hard rule. |
| ✅ʳ¹ | Same, but verified only by the Round 1 sub-agent; not re-checked by the main session. |
| ⚠️ | Plausible but unverified, or borderline. |
| ❌ | Fails a hard rule, or no candidate was found. |

Two reading rules were applied. Mariam may overrule either one.

1. **No terms page.** Many Lebanese sites publish no terms of use at
   all. The hard rule is that the terms "do not forbid" automated
   access, so a site with no terms page is treated as passing, and the
   table says "none published". The sub-agents marked these yellow; they
   are shown green here, with that note.
2. **Mixed sites.** Several shops serve product pages as static HTML but
   load their category listings with JavaScript. Such a site is green
   for slot A (the item data is in the plain response) and only yellow
   for slot B (a browser is needed for the listings, not for the data).

## 1. Overview

Themes T1 to T10 are Mariam's list. T11 and T12 were added by Claude in
Round 1. T13 was added after Round 1, because the solar and electronics
shops overlap; it combines them.

| # | Theme | A · static | B · JavaScript | C · 500+ pages | Useful in Lebanon (why, one line) | Verdict |
|---|-------|-----------|----------------|----------------|-----------------------------------|---------|
| T5 | Supermarket and grocery prices | ✅ Clickomart | ✅ Le Charcutier | ✅ SoukCompare | Food prices move weekly with the exchange rate; comparing shops saves money | **All green.** But SoukCompare already does this comparison publicly |
| T13 | Electronics and backup-power equipment prices (T3 + T11 combined) | ✅ EKT | ✅ TechStore Lebanon | ✅ Ayoub Computers | Batteries, inverters, UPS and devices are large purchases priced in USD | **All green.** Catalogues overlap only partly |
| T1 | Housing rentals by area | ✅ iSOLD Real Estate | ✅ Confidence Real Estate | ✅ PBM Real Estate | Rent levels by area are hard to know, and no service compares them across agencies | **All green** after the wider round (section 9). Before it: A green, B red, C yellow |
| T3 | Solar panels, batteries and backup power | ✅ Fakih Energy Plus | ✅ TechStore Lebanon | ⚠️ Active Tech Solutions | Households depend on solar and batteries because grid power is unreliable | Two green. C only just reaches 500 pages (547), about 200 of them solar |
| T11 | Consumer electronics and phones | ✅ EKT | ⚠️ Ayoub Computers (listings only) | ✅ Ayoub Computers | Phone and laptop prices differ a lot between shops | Two green. No shop found whose product data needs a browser |
| T9 | Events and cultural activities | ✅ Ticketing Box Office | ✅ Lebtivity | ⚠️ Beiruting | One place to see what is on, where, and for how much | Two green. The only 500+ site holds photo coverage of past events, not priced events |
| T12 | Books from Lebanese bookstores | ✅ʳ¹ Neel wa Furat | ❌ none found | ✅ʳ¹ Neel wa Furat | Compare book prices and availability across Lebanese shops | Two green, same site. No JavaScript bookshop found |
| T4 | Public tenders and procurement | ✅ʳ¹ Public Procurement Authority | ❌ none usable | ✅ʳ¹ Public Procurement Authority | Small firms miss tenders spread over many public sites | Two green, same site. The only JavaScript tender site forbids reuse in its terms |
| T7 | Jobs, grants and scholarships | ✅ʳ¹ HireLebanese | ⚠️ For9a (regional, borderline) | ✅ʳ¹ HireLebanese | Job seekers must check many boards | Two green, same site. Daleel Madani and Bayt are red |
| T8 | Universities, programs and courses | ✅ʳ¹ BAU | ⚠️ AUST | ⚠️ BAU | Compare programs, courses and credits across universities | One green. No pagination anywhere; LAU and NDU are red |
| T10 | Laws, decrees, official gazette | ⚠️ Council of Ministers (pcm.gov.lb) | ⚠️ Parliament (lp.gov.lb) | ❌ Lebanese University Legiliban | Free, searchable access to Lebanese law is limited | None green. Legiliban's robots.txt answers HTTP 500 |
| T2 | Medicine and pharmacy prices | ⚠️ Ministry of Public Health | ❌ none found | ⚠️ Ministry of Public Health | Patients cannot easily compare with official prices | None green. Only one independent source; online "pharmacies" sell cosmetics |
| T6 | Used and new car listings | ⚠️ AutoLebanon | ⚠️ Kassem Motors | ⚠️ OLX Lebanon | Car prices are opaque | None green. Big classifieds forbid scraping or hide their terms behind a challenge |

**Update, 2026-12-01:** after the wider round of section 9, T1 also has
all three slots green. The paragraph below describes the state before
it.

**Result: two themes have all three slots green (T5 and T13).** That
meets the threshold of two, so no wider second round is proposed. Three
more themes (T3, T11, T9) are one slot short.

An important finding for ranking: **SoukCompare** (soukcompare.com) is an
existing public service that already compares prices across 191 Lebanese
shops, checked daily, for groceries, electronics, medicines, books,
sports and beauty. Themes T5, T11, T2 and T12 are therefore "already
done well" to a large degree. Solar and backup-power equipment was not
seen among its categories.

## 2. Detail tables

Only themes with at least two green slots. Terms quotes are kept under
15 words. "R1" in a cell means the fact comes from the sub-agent's fetch
and was not re-checked.

### T5 — Supermarket and grocery prices

| Slot | Site and URL | Static or JS (evidence) | Approx. item pages and pagination | robots.txt verdict | Terms verdict (quote under 15 words) | Blockers | Data fields | Changes over time? |
|------|--------------|-------------------------|-----------------------------------|--------------------|--------------------------------------|----------|-------------|--------------------|
| A ✅ | Clickomart, https://clickomart.com | Static item pages: `/en/p/albeni-chocolate-bar-pack-of-24-x-31-g` → 200, "LBP 684900" in raw HTML. Category pages have 0 product links in raw HTML (JavaScript) | 2,995 product URLs and 174 category URLs in `/sitemap.xml` (verified). Items are found through the sitemap, not through pagination | `User-Agent : *` / `Allow : /` | None published (homepage links checked: only "About us") | One sitemap product returned a page titled "undefined" with price 0, so the sitemap holds stale entries | Name, price in LBP, old price, pack size, category | Yes: prices in LBP; no `ETag` or `Last-Modified` header |
| B ✅ | Le Charcutier, https://lecharcutier.com | JavaScript: `/shop/baby-food` → 200, 275,846 B, no product name or price in raw HTML. In a browser the same page shows "Showing 30 of 44 Results" with products | Infinite scroll ("show more") per category; total not measured | `User-agent: *` / `Disallow:` (empty) / `Disallow: /cgi-bin/` | `/Terms-and-Conditions` scanned for 12 keywords: no clause on automated access or copying | None seen; no challenge in the browser | Name, brand, unit size, price in LBP or USD | Yes: prices and promotions |
| C ✅ | SoukCompare, https://soukcompare.com | Static: `/groceries/dairy?page=2` → 200 with 48 product links; item page static with prices from 9 shops | "6,244 dairy products", 48 per page, pager to page 60 in one category; 5 product sitemaps | `Allow: /`; disallows `/?`, `/compare`, some `/api/*.php`. Category pages with `?page=` are allowed | None published (homepage links checked: only "Contact") | It is an aggregator: its data is itself collected from the other shops | Name, size, price per shop, price history, last-checked date | Yes: "checked every day", price history shown |
| A/C ⚠️ | Spinneys Lebanon, https://www.spinneyslebanon.com | Static (Magento); price in raw HTML (R1) | At least 11,098 sitemap URLs (R1) | `Disallow: /*?*` forbids `?p=N` pagination; sitemap allowed | `/default/terms-of-use`: "personal, non-commercial transitory viewing only" and no copying | Terms restrict copying and any public display | Name, price in USD, category | Yes |
| B ⚠️ | Storiom, Promarché shop | Empty JavaScript shells (R1) | Unknown | Allow (R1) | Not readable without a browser | Not rendered in Round 2 | Unknown | Unknown |
| ❌ | Tawfeer shop, Carrefour Lebanon | — | — | — | — | Cloudflare challenge; timeouts (R1) | — | — |

### T13, T3, T11 — Electronics and backup-power equipment

The same shops serve three themes, so they share one table. T13 uses EKT
(A), TechStore (B) and Ayoub (C). T3 uses Fakih or Active Tech (A),
TechStore (B) and Active Tech (C). T11 uses EKT (A) and Ayoub (B, C).

| Slot | Site and URL | Static or JS (evidence) | Approx. item pages and pagination | robots.txt verdict | Terms verdict (quote under 15 words) | Blockers | Data fields | Changes over time? |
|------|--------------|-------------------------|-----------------------------------|--------------------|--------------------------------------|----------|-------------|--------------------|
| A ✅ (T13, T11) | EKT (Electronics Katrangi Trading), https://ekt1.com | Static item pages: `/en/item/338822` → 200, 136,972 B, title and "$" prices in raw HTML. Category grids load with JavaScript (R1) | At least 9,947 items (sitemap cut by timeout, R1). Includes 153 "renewable energy" items | `User-agent: *` / `Allow: /`; `Content-Signal: search=yes,ai-train=no,use=reference`; named AI bots disallowed | None published (only privacy and return policies linked) | `ai-train=no`: the data must not be used to train models | Name, price in USD, stock level, attributes; English and Arabic | Yes: stock and prices |
| B ✅ (T13, T3) | TechStore Lebanon, https://techstorelb.com | JavaScript: `/product/welion-acid-battery-200ah-c20` → 200, 31,420 B, title only in raw HTML. In a browser: "$175.00", "In Stock", SKU, category | 257 products, about 45 of them solar (R1) | `Allow: /`; `Disallow: /hcgi/` except the product list; cart and account paths disallowed | `/terms-conditions` read in full in the browser: asks users not to "interfere with its operation"; nothing on automated access | Small catalogue | Name, brand, SKU, category, price in USD, stock; English and Arabic | Yes: terms say prices "may be updated" |
| C ✅ (T13, T11) | Ayoub Computers, https://ayoubcomputers.com | Mixed. Listing `/laptops/` → 200, 0 product prices in raw HTML; in a browser 20 prices and a "Show more" button. Item pages are static (R1) | At least 11,891 products in 9 sitemap pages (R1); listings use "show more" | `User-agent: *` disallows only `/*?_bc_fsnf=1*`; `Crawl-delay: 10` applies to a named-bot group, not to `*` | `/terms-of-service/` scanned: purchase terms only, no clause on automated access | Pages are 2.5 MB each | Name, price in USD, brand, SKU, category | Yes |
| A ✅ (T3) | Fakih Energy Plus, https://www.fakihenergyplus.com | Static: `/product/astronergy-590w-solar-panel/` → 200, `"price":"110"` in raw HTML | 133 products (R1) | `Disallow:` (empty) plus WooCommerce cart and admin paths | None published (only "Return and warranty policy") | Small | Name, price in USD, SKU, wattage | Yes |
| A ✅, C ⚠️ (T3) | Active Tech Solutions, https://active-techs.com | Static: `/product-category/solar-products/page/11/` → 200, product titles in raw HTML | 547 products in the sitemap (R1); solar category has 11 pages of 20 (page 11 verified) | Disallows admin, cart, filter and sort parameters; category and product pages allowed | None published (only return and shipping policies) | Only just above 500; about 200 solar items; some prices empty | Name, price in USD, attributes | Yes |
| B/C ⚠️ (T11) | 961Souq, https://961souq.com | Items static, listings JavaScript (R1) | About 8,200 items (R1) | Disallows `/policies/` | Terms sit under a path robots.txt disallows, so they were not read | Terms unread | Name, price in USD | Yes |
| ❌ | Mobileleb, Mojitech, PC and Parts, Khoury Home, HiCart | — | — | — | Mobileleb terms forbid crawling; HiCart's robots.txt tells agents not to scrape | CAPTCHA, 403 or Cloudflare page on the others (R1) | — | — |

### T9 — Events and cultural activities

| Slot | Site and URL | Static or JS (evidence) | Approx. item pages and pagination | robots.txt verdict | Terms verdict (quote under 15 words) | Blockers | Data fields | Changes over time? |
|------|--------------|-------------------------|-----------------------------------|--------------------|--------------------------------------|----------|-------------|--------------------|
| A ✅ | Ticketing Box Office, https://www.ticketingboxoffice.com | Static: `/kadim-al-shir-tickets/event/23388/en` → 200; venue and ticket prices in USD in raw HTML | 1,296 sitemap URLs, 221 of them events (verified) | `Disallow: /bin/`, `/controls/`; `Allow: /` | `/terms-conditions/en` scanned: ticket purchase conditions only | None | Title, venue, dates, ticket categories and prices, sold-out state | Yes: `Last-Modified` header present |
| B ✅ | Lebtivity, https://www.lebtivity.com | JavaScript: raw HTML is `<app-root></app-root>`; in a browser "69 Events in Lebanon in November 2026" with titles, dates and venues | Unknown; one month shows 69 events | Disallows `/assets/`, `/app/` and source files; no event path disallowed | None published (no "terms" link in the rendered homepage) | Size unknown | Title, date range, times, venue, town | Yes: new events monthly |
| C ⚠️ | Beiruting, https://www.beiruting.com | Item pages static; the `/events` listing is a client-side template | At least 21,463 event URLs in the sitemap (R1); listing pagination not verified | `User-agent: *` / `Allow: /` | None published (only a privacy page) | Different kind of record: photo coverage of past events, no price | Title, date, venue, photos | Yes: new coverage |
| A ⚠️ | Agenda Culturel, Metro Al Madina, Antoine Ticketing, Ihjoz | Static (R1) | 182, 237, 65 and about 70 events (R1) | Allowed (R1) | Ihjoz: personal-use licence, no copying. Others: none found | Small | Title, dates, venue, price | Yes |
| ❌ | Platinumlist Beirut | — | — | — | — | Queue and bot protection (R1) | — | — |

### T12 — Books from Lebanese bookstores

| Slot | Site and URL | Static or JS (evidence) | Approx. item pages and pagination | robots.txt verdict | Terms verdict (quote under 15 words) | Blockers | Data fields | Changes over time? |
|------|--------------|-------------------------|-----------------------------------|--------------------|--------------------------------------|----------|-------------|--------------------|
| A ✅ʳ¹, C ✅ʳ¹ | Neel wa Furat, https://www.neelwafurat.com | Static: book page with title, author, ISBN and prices in raw HTML | One subcategory alone has 1,171 list pages of 60 books; last page fetched | No robots.txt (404) | Policy page read: nothing on automated access | None | Title, author, publisher, date, pages, ISBN, price, discount price | Yes |
| A ✅ʳ¹ | Dar Al Farabi, https://dar-alfarabi.com | Static WooCommerce with price, ISBN and stock | About 2,800 products (estimate) | `Disallow:` (empty) | Terms cover manuscript submission only | Listing URL not identified | Title, price, ISBN, stock | Yes |
| C ✅ʳ¹ | Halabi Bookshop, https://www.halabibookshop.com | Static (Odoo) | `/shop/page/600` works; 13,062 shop URLs | No Disallow | None published | Some items are gifts and stationery | Title, author, publisher, ISBN, price, availability | Yes |
| B ❌ | none | Every Lebanese bookshop that answered is server-rendered; kotobli.com returned 526 | — | — | — | — | — | — |
| ❌ | Antoine Online, Librairie Stephan, Hachette Antoine, Al Furat, Dar el Machreq | — | — | Antoine: `Disallow: *?*=*` | Antoine terms forbid copying | 403 or Cloudflare challenge | — | — |

### T4 — Public tenders and procurement

| Slot | Site and URL | Static or JS (evidence) | Approx. item pages and pagination | robots.txt verdict | Terms verdict (quote under 15 words) | Blockers | Data fields | Changes over time? |
|------|--------------|-------------------------|-----------------------------------|--------------------|--------------------------------------|----------|-------------|--------------------|
| A ✅ʳ¹, C ✅ʳ¹ | Public Procurement Authority, https://www.ppa.gov.lb | Static: tender titles in raw HTML of list and item pages | 482 list pages (`?page=N`); about 1,266 open notices; item IDs up to 13742 | `User-agent: *` / `Disallow:` (empty) | None published | Pages are 1.6 to 4.4 MB; item pages show an officer's name, phone and e-mail, which we must not store | Title, buyer, deadline, reference, attached PDFs | Yes: new notices and deadlines |
| A ⚠️ | Lebanese Red Cross tenders, ISF, Ministry of Finance | Static (R1) | 316, about 230 and unknown | Allowed; ISF disallows the folder holding its PDFs | Not fully checked | Small | Title, reference, date, PDF | Yes |
| B ❌ | UNGM, https://www.ungm.org | JavaScript list (R1) | Large | — | "without the prior written permission of UNGM" | Terms forbid inclusion in another system | — | — |
| ❌ | Daleel Madani, CDR, OMSAR, UNDP | — | — | UNDP: `Disallow: /` | — | Cloudflare challenge or 403 | — | — |

### T7 — Jobs, grants and scholarships

| Slot | Site and URL | Static or JS (evidence) | Approx. item pages and pagination | robots.txt verdict | Terms verdict (quote under 15 words) | Blockers | Data fields | Changes over time? |
|------|--------------|-------------------------|-----------------------------------|--------------------|--------------------------------------|----------|-------------|--------------------|
| A ✅ʳ¹, C ✅ʳ¹ | HireLebanese, https://www.hirelebanese.com | Static: job title, company, salary in raw HTML | 65 list pages and 3,209 job pages | No robots.txt (404) | Terms read: "Illegal use of this website is prohibited." | Posts may show contact details, which we must not store | Title, company, salary, description, date | Yes: daily posts |
| B ⚠️ | For9a, https://www.for9a.com | Server-rendered Next.js (borderline); regional, not Lebanese | 777 opportunity URLs | Disallows search paths only | Not read in full | Not Lebanese | Title, deadline, type | Yes |
| ❌ | Daleel Madani, Bayt, JobsForLebanon, Tanqeeb, Akhtaboot | — | — | Akhtaboot: `Disallow: /` | Bayt and JobsForLebanon forbid automated agents | Cloudflare or WAF challenge on Daleel Madani and Tanqeeb | — | — |

## 3. The best complete trios

### Trio 1 — Electronics and backup-power equipment prices (T13)

- **A:** EKT (ekt1.com), static item pages, about 10,000 items.
- **B:** TechStore Lebanon (techstorelb.com), true single-page app,
  257 items with price and stock.
- **C:** Ayoub Computers (ayoubcomputers.com), about 11,900 products,
  listings with "show more".

**Why it is useful in Lebanon.** Power cuts make batteries, inverters,
UPS units and power stations household purchases, and they are priced in
USD with large differences between shops. The same shops sell phones,
laptops and cameras.

**Risks.**
- The three catalogues overlap only partly, so cross-site questions work
  for some product types (batteries, UPS, cameras, accessories) and not
  for others.
- TechStore is small: only about 45 of its items are solar.
- EKT's robots.txt says `ai-train=no`. Phase 2 (embeddings and
  retrieval) is not training, but this must be respected.
- Ayoub's pages are 2.5 MB each, so the crawl is heavy on bandwidth.
- SoukCompare already compares electronics prices.

**Example questions.**
1. Which shop sells a 200 Ah battery cheapest, and is it in stock?
2. How did the price of a given inverter or UPS model change this month
   in each shop?
3. For a 1,000 USD budget, which combination of inverter and battery is
   available today, and from which shops?

### Trio 2 — Supermarket and grocery prices (T5)

- **A:** Clickomart (clickomart.com), 2,995 static product pages.
- **B:** Le Charcutier (lecharcutier.com), products load by JavaScript
  with infinite scroll.
- **C:** SoukCompare (soukcompare.com), thousands of paginated pages.

**Why it is useful in Lebanon.** Food prices change every week and
differ between chains; a basket comparison has direct value for
households.

**Risks.**
- **Already done well:** SoukCompare is exactly this service, with 21
  supermarkets and daily checks. Our project would repeat it.
- Site C is an aggregator of the other shops, so its data is not
  independent of sites A and B.
- Clickomart's sitemap holds stale products (one returned price 0).
- Matching the same product across shops needs name and size
  normalisation, which is hard without AI extraction (forbidden in
  Phase 1).

**Example questions.**
1. Where is a given basket of 20 staples cheapest this week?
2. Which products rose most in price in the last month, per shop?
3. Does SoukCompare's listed price for a product match the shop's own
   page today?

### Trio 3 — Solar panels, batteries and backup power (T3), one slot short

- **A:** Fakih Energy Plus (fakihenergyplus.com), 133 static products.
- **B:** TechStore Lebanon (techstorelb.com), as above.
- **C:** Active Tech Solutions (active-techs.com), 547 products with
  real pagination. **Yellow:** only just above 500 pages, about 200 of
  them solar, and the count was not re-checked.

**Why it is useful in Lebanon.** This is the theme closest to a real
unmet need: no public comparison of solar equipment prices was found,
and SoukCompare does not list this category.

**Risks.**
- Small shops: about 400 solar items in total across the three.
- Site C only just meets the 500-page rule, and only if non-solar
  products are counted.
- Some products show no price ("call for price").

**Example questions.**
1. What is the cheapest price per watt for a 550 W panel, and where?
2. Which lithium batteries of 5 kWh or more are in stock, by shop?
3. What would a 5 kW system (panels, inverter, battery) cost at each
   shop today?

A middle path is possible: keep Trio 1's sites and focus the questions on
backup power. That is the reason T13 was added.

## 4. What could not be verified, and why

- **Rate limits.** No site was tested beyond 20 requests, so the real
  tolerance of each site is unknown. Only Ayoub publishes a
  `Crawl-delay`, and only for named bots.
- **Sizes taken from Round 1 only.** Ayoub (11,891 products), EKT
  (9,947 items, a lower bound because the sitemap download was cut),
  Active Tech (547), Fakih (133), TechStore (257) and Beiruting (21,463,
  a lower bound) were counted by the sub-agents and not re-counted.
- **Lebtivity.** The number of events and the event URL pattern are
  unknown; only the homepage was rendered.
- **Le Charcutier.** The total number of products and the item URL
  pattern are unknown; one category was rendered.
- **Terms read by keyword scan, not in full:** Le Charcutier, Ayoub
  Computers, Ticketing Box Office. An unusually worded clause could have
  been missed.
- **Terms not readable:** 961Souq and Abed Tahan (robots.txt disallows
  the policy path), OLX (Cloudflare challenge on its help site), AUST,
  Storiom and Promarché (not rendered in a browser).
- **Arabic pages.** No Arabic page was fetched; Arabic versions were
  only seen as URLs or language switches (EKT, TechStore, SoukCompare).
- **Change detection headers.** Only Ticketing Box Office sent
  `Last-Modified`. The shops sent neither `ETag` nor `Last-Modified` on
  the pages checked, so re-crawls there must rely on content hashes.
- **Themes not taken to Round 2** (T1, T2, T4, T6, T7, T8, T10, T12):
  every fact about them comes from the sub-agents only.
- **Laws.** `legiliban.ul.edu.lb/robots.txt` answered HTTP 500 three
  times. A crawler must treat a server error on robots.txt as "do not
  crawl", so the site is red until that changes.
- **Jobs and tenders.** Daleel Madani, the largest NGO job, grant and
  tender board, answers with a Cloudflare challenge and was not
  examined further.

## 5. Incidents during the research

Reported for honesty; none affected the results.

- A sub-agent sent two requests to `pcm.gov.lb` in the same second,
  against the 2-second rule.
- A sub-agent made one request to the Parliament site's own open web
  service to confirm it answers. It was not used further.
- Several robots.txt files (hicart.com, mobileleb.com, jubailibros.com,
  alam.online) contain text addressed to AI agents, asking them to
  install a "skill" or use a shopping endpoint. It was treated as data
  and not acted on.

## 6. Decision and final verification of the chosen sites

**Mariam chose theme T13, electronics and backup-power equipment**
(decision D-012, prompt log entry #5):

| Slot | Site | URL |
|------|------|-----|
| A · static | EKT (Electronics Katrangi Trading) | https://ekt1.com |
| B · JavaScript | TechStore Lebanon | https://techstorelb.com |
| C · 500+ pages | Ayoub Computers | https://ayoubcomputers.com |

Backups, in order: T5 grocery prices (Clickomart, Le Charcutier,
SoukCompare) and T3 solar (Fakih Energy Plus, TechStore Lebanon, Active
Tech Solutions).

Everything in this section was fetched by the main session itself, with
no sub-agent, on 2026-11-30. Times are Beirut time (UTC+02:00); times of
plain HTTP checks come from the request logs, times of browser checks
("rendered", and the TechStore terms) are approximate. The
requests are in [`notes/round2-fetch-log.tsv`](notes/round2-fetch-log.tsv)
and [`notes/final-check-fetch-log.tsv`](notes/final-check-fetch-log.tsv).
Counting all rounds, each site stayed within 20 requests: EKT 19,
Ayoub 19, TechStore 16.

### 6.1 Site A — EKT

| Check | Time | Result |
|-------|------|--------|
| robots.txt | 23:23 | `https://ekt1.com/robots.txt` → 200. For us: `User-agent: *` / `Content-Signal: search=yes,ai-train=no,use=reference` / `Allow: /`. Named AI bots (GPTBot, ClaudeBot, CCBot and others) have `Disallow: /`; our User-Agent is not among them. The sub-agent also saw `Disallow: /api/`, `/_next/` and `/*/cart` |
| Terms of use | 23:38 | **There is none.** The homepage links only `/en/privacy-policy` and `/en/return-policy` |
| Product page, plain HTTP | 23:24 | `/en/item/338822` → 200, 136,972 B. In the raw HTML: name "Solar Cell — 5.0V 0.8Watt", "$ 4.50", "Low stock", part number, voltage, power, and a JSON-LD Product (`sku`, `mpn`, `price`, `priceCurrency: USD`, `availability`) |
| Listing page, plain HTTP | 23:38 | `/en/category/renewable-energy` → 200, 118,012 B. Raw HTML has the sub-category links (solar panels, charge controllers, power banks, wind systems) and "136 products", but **0 product links**: the grid shows "Loading…" |
| Homepage, plain HTTP | 23:38 | `/en` → 200; 12 top categories and 32 product links in raw HTML |

**Verdict: green for slot A, with a caveat.** The product data is in the
plain response. The category grids are filled by JavaScript, so products
must be discovered through the sitemap (allowed by robots.txt) or from
links on static pages. Size: at least 9,947 items, counted by the
sub-agent from a sitemap download that was cut off; not re-counted,
because the request budget for this site was used up.

### 6.2 Site B — TechStore Lebanon

| Check | Time | Result |
|-------|------|--------|
| robots.txt | 23:23 | `https://techstorelb.com/robots.txt` → 200. `User-agent: *` / `Allow: /` / `Allow: /hcgi/api/wc/products$` / `Allow: /hcgi/api/wc/product/` / `Disallow: /hcgi/`; also disallows `/wp-admin/`, `/cart`, `/checkout`, `/account`, `/compare` and the sign-in pages |
| Terms of use | 23:30 | `/terms-conditions`, read in full in the browser (it is empty in plain HTTP). Nothing forbids automated access. The closest sentence: users must not "misuse the website, interfere with its operation, attempt unauthorized access" |
| Product page, plain HTTP | 23:24 | `/product/welion-acid-battery-200ah-c20` → 200, 31,420 B. Visible text: the page title only. **No price, no SKU, no stock** |
| Same page, rendered | 23:32 | "WELION", "SKU: BAT-WEL 200A", "Category: Tubular Batteries", "$175.00", "In Stock" |
| Listing page, plain HTTP | 23:38 | `/shop` → 200, 82,286 B. Visible text: the page title only; **0 prices** |
| Same page, rendered | 23:41 | "Showing 24 of 257 products", 24 prices and 24 product links, each with SKU and stock state |
| Size | 23:38 | `/sitemap.xml` lists **257 product URLs** (plus 14 guides and 7 other pages), matching the rendered count |

**Verdict: green for slot B.** The data is missing from the plain
response and present after rendering; no challenge appeared. The site is
small (257 products) and its sitemap `lastmod` dates are all
2026-10-12.

### 6.3 Site C — Ayoub Computers

| Check | Time | Result |
|-------|------|--------|
| robots.txt | 23:23 | `https://ayoubcomputers.com/robots.txt` → 200. For us: `User-agent: *` / `Disallow: /*?_bc_fsnf=1*` / `Disallow: /*&_bc_fsnf=1*`. A separate group of 30+ named bots has `Crawl-delay: 10` and disallows `/account.php`, `/cart.php`, `/checkout`, `/admin/` |
| Terms of use | 23:24 | `/terms-of-service/` → 200. Keyword scan (robot, crawl, scrape, spider, automated, harvest, reproduce, prior written): the only hits are product names in the menu. **No sentence on automated access was found.** Not read in full |
| Product page, plain HTTP | 23:38 | `/tcl-premium-qled-43-uhd-60hz-smart-google-tv-43t6d/` → 200, 2,531,445 B. In the raw HTML: name, `"sku":"43T6D"`, `"mpn":"43T6D"`, price "$329.00" |
| Listing page, plain HTTP | 23:24 | `/laptops/` → 200, 2,506,816 B. **0 product cards**; the listing is filled by a search script |
| Same page, rendered | 23:33 | 20 prices and a **"Show more"** button (infinite-scroll style pagination) |
| List pages | 23:38 | The category sitemap lists **1,843 category pages** |
| Product pages | 23:39 | The sitemap index lists 9 product sitemap pages. Pages 1 to 4, fetched and counted: 9,866 + 10,000 + 10,000 + 9,999 = **39,865 product URLs, all distinct**. Page 9 holds 2,025 (sub-agent). Pages 5 to 8 were not fetched, to stay within the request budget |

**Verdict: green for slot C.** At least 39,865 product pages and 1,843
list pages are reachable, far above 500. The full catalogue is probably
near 80,000 products; the Round 1 figure of 11,891 was too low. Ayoub is
a general store: its largest brands in the counted pages include
kitchenware and toys as well as computers, so the crawl must be limited
to chosen categories.

### 6.4 Two facts that affect the stated reason for the choice

Mariam's reason is that comparing the same product across Lebanese shops
is a real need that nobody meets today. The final checks show two things
she should weigh:

1. **SoukCompare already compares electronics.** Its electronics page
   (fetched 23:38) states that it compares 105,608 electronics products
   across 54 Lebanese electronics shops every day, of which 13,278 are
   sold by two or more shops. Its categories include "Solar & backup
   power" (794 products), computers, phones and cameras. Whether Ayoub,
   EKT or TechStore are among its 54 shops was not checked.
2. **Exact-model overlap between the three shops looks small** (see
   section 7).

## 7. Matching the same product across the three shops

### 7.1 What each shop gives us to match on

| Field | EKT | TechStore Lebanon | Ayoub Computers |
|-------|-----|-------------------|-----------------|
| Brand | In the name and brand filter; no `brand` field seen in JSON-LD | Shown as its own line ("WELION") | In the name and URL; no `brand` field seen in JSON-LD |
| Manufacturer model number | JSON-LD `mpn` ("SKU" on the page) | "SKU", often the maker's code (for example `1841149B`), sometimes a shop code (`BAT-WEL 200A`) | JSON-LD `sku` and `mpn`, also at the end of the URL (`…-43t6d`) |
| Shop's own id | "Part no." `EKT_338822` | URL slug | URL slug |
| Specifications | Attribute list (voltage, power) | Category and a specification table, often empty | In the name and description |
| Price and currency | USD, excluding 11% VAT | USD | USD |
| Availability | "Low stock", stock level | "In Stock" | Not seen on the page checked |

### 7.2 A matching method without AI

Phase 1 forbids AI-based extraction, so matching must use rules:

1. **Normalise the brand:** lower case, remove punctuation, map known
   aliases (for example "tp link" and "tp-link").
2. **Normalise the model number:** upper case, remove spaces, hyphens
   and slashes.
3. **Exact match** on brand + model number. This is the only reliable
   match and should be labelled as such.
4. **Specification match** where no model number exists (batteries,
   panels, UPS): same category and same key figures extracted from the
   name with patterns, such as capacity (Ah), voltage (V), power (W, VA,
   kW) and chemistry (lithium, tubular, gel). This is a "comparable
   product", not the same product, and must be labelled differently.
5. **Category match** as the fallback: compare price ranges and price
   per unit (USD per Ah, per watt, per VA) within a category.

### 7.3 Where the three catalogues overlap

Measured from the product URLs actually downloaded (Ayoub: 39,865 of
about 80,000; TechStore: all 257; EKT: homepage and one category only).

| Category | EKT | TechStore | Ayoub | Overlap |
|----------|-----|-----------|-------|---------|
| Batteries (lead-acid, lithium) | Yes | Yes (Welion, Sofar) | Yes (52 "lithium", 46 GP) | All three, by specification |
| Inverters and UPS | Some | Yes (about 21 inverters) | Yes (253 UPS, 29 inverter) | All three, by specification |
| Solar panels and charge controllers | Yes (136 "renewable energy" items, mostly small) | A few | A few (5 "solar-panel") | All three, thin |
| Security cameras and recorders | Not checked | Yes (about 130 Uniview) | Yes (Hikvision 118, Dahua 133, 45 NVR) | TechStore and Ayoub, by specification |
| Smart home and networking | Yes (SonOff, Tuya) | Some (Somfy) | Yes (57 SonOff, 261 TP-Link) | EKT and Ayoub, some exact models |
| Computers, phones, accessories | Some | No | Yes (largest part) | Mostly Ayoub alone |

**Honest reading.** TechStore's four main brands (Uniview, Welion,
Sofar, Somfy) appear **zero** times in the 39,865 Ayoub URLs counted.
So "the same model at three shops" will be rare with these three sites.
What the data does support is comparison **by category and
specification**: price per Ah for batteries, per watt for panels, per VA
for UPS units, and price ranges for cameras by resolution. Exact-model
matches are most likely between EKT and Ayoub (SonOff, GP, Sony,
Raspberry Pi).

## 8. Conclusion (as of entry #5; reopened, see section 9)

- **Theme:** T13, electronics and backup-power equipment prices in
  Lebanon.
- **Sites:** EKT (A, static product pages), TechStore Lebanon (B,
  JavaScript), Ayoub Computers (C, at least 39,865 product pages and
  1,843 list pages). All three were re-verified by the main session on
  2026-11-30 and pass every hard rule.
- **Backups:** T5 grocery prices, then T3 solar.
- **Open points for the scope**, asked in prompt log entry #5: which
  categories to crawl, how many products per site, how to discover
  products on Ayoub and EKT, and whether the project is framed as
  same-model matching or as category-level comparison.
- **Known weaknesses to state in the report:** SoukCompare already
  compares electronics prices; exact-model overlap between the three
  shops is small; EKT's and Ayoub's listings need JavaScript while their
  product pages do not; EKT's robots.txt forbids use for AI training;
  no site's real rate limit is known.

## 9. Wider round on housing rentals (T1)

Requested by Mariam in prompt log entry #6, after the two findings of
section 6.4 weakened the reason for choosing T13. **The choice is open
again: T1 and T13 are compared in section 9.6, and Mariam decides.**
Decision D-012 stays as recorded until she replaces it.

- Round 3 screening: three sub-agents (English and portals; Arabic;
  French and agency directories), on 2026-11-30 from 23:51 to
  2026-12-01 00:09 Beirut time. Notes: `notes/round3-housing-*.md`.
- Re-verification by the main session: 2026-11-30 23:50 and 2026-12-01
  00:10 to 00:20 Beirut time. Log:
  [`notes/housing-check-fetch-log.tsv`](notes/housing-check-fetch-log.tsv),
  plus browser rendering of Confidence Real Estate.
- About 100 host names were probed in Round 3; 33 sites were examined
  in detail.

### 9.1 Why T1 was not green after Round 1

**Slot B was red.** The only candidate was realestate.com.lb. Its terms
page (`/en/terms-conditions-real-estate-lebanon`) forbids to "use any
automated device, software process or means to access, retrieve,
scrape" the site. A correction to the earlier wording: the site was
never shown to be JavaScript-rendered. The sub-agent saw a Next.js
homepage with embedded data and stopped once it had read the terms.

**Slot C was yellow.** JSK Real Estate (jskre.com) passes every
technical check: static pages, 192 rental list pages, about 1,919 rental
listings, and a robots.txt that does not disallow them. The main session
read its terms on 2026-11-30 at 23:50. They contain no clause on
automated access, but they say that availabilities and prices "are
highly confidential and cannot be disclosed to any third party" without
the agency's consent. Showing its prices in our UI and export could
breach that sentence, so JSK stays yellow, leaning red.

### 9.2 Updated T1 result

| Slot | Site | Colour |
|------|------|--------|
| A · static | iSOLD Real Estate, https://www.isoldrealestate.com | ✅ |
| B · JavaScript | Confidence Real Estate, https://confidencerealestate.com | ✅ |
| C · 500+ pages | PBM Real Estate, https://pbm-leb.com | ✅ |

All three slots are now green, each verified by the main session.

### 9.3 Detail table

| Slot | Site and URL | Static or JS (evidence) | Approx. item pages and pagination | robots.txt verdict | Terms verdict (quote under 15 words) | Blockers | Data fields | Changes over time? |
|------|--------------|-------------------------|-----------------------------------|--------------------|--------------------------------------|----------|-------------|--------------------|
| B ✅ | Confidence Real Estate, https://confidencerealestate.com (same app as mearealestate.com) | JavaScript. Plain HTTP: `/all-properties?page=1&sortValue=2` and `/property/52101` both return the same 1,864 B shell, `<div id="root"></div>`, with no "USD", no "m²", no reference. Rendered: "8625 Property found", 9 listings with price, bedrooms, bathrooms, m² and district | 8,625 listings, sale and rent mixed; 9 per page with First / Previous / Next / Last, so about 959 list pages. Rent-only count not measured (3 of the 9 on page 1 were rentals) | `Allow: /all-properties`, `Allow: /property/`; only account pages disallowed (`/login`, `/profile`, `/add-property`…) | No terms page. `/privacy-policy` read in the browser: nothing on automated access | Request budget reached (20). Descriptions can contain an agent's phone number, which must be removed. Has "Add a Property", so private ads are possible | Price in USD, sale or rental, type, bedrooms, bathrooms, m², town and district, listed date, condition, furnished, reference, description (English and Arabic) | Yes: "Listed" date on each item; sorted by newly listed |
| C ✅ | PBM Real Estate, https://pbm-leb.com (English, French, Arabic) | Static. `/en/rent` → 200, 115,490 B, with "US$12,000 / Yearly", bedrooms, bathrooms and m² in raw HTML | `/en/rent?page=N`, 10 per page. `?page=105` fetched: 3 listings. So **105 list pages and 1,043 rental listings**. The sitemap holds 3,691 property URLs per language (R3) | `User-agent: *` / `Disallow: /app_dev.php` | `/en/legal-notice` scanned: cookie and privacy text, nothing on automated access or reuse | Rentals include offices and shops; share of apartments not measured. Agency phone shown on each card | Price in USD per year, type, bedrooms, bathrooms, m², district, property ID, furnished, air conditioning | Yes: listings come and go; no date on items |
| A ✅ | iSOLD Real Estate, https://www.isoldrealestate.com | Static. `/real-estate/lebanon/for-rent?page=33` → 200, 24,999 B, 8 listings in raw HTML | "776 listings" for rent, 24 per page, page 33 is the last (32 × 24 + 8 = 776). Sitemap: 4,376 property URLs (R3) | `Allow: /` / `Disallow: /Backend/` | No terms page; only a privacy page (R3) | 14 of 20 requests used. Item page checked by the sub-agent only | Price per month, reference, "updated" date, m², bedrooms, bathrooms, floor, parking, furnished, town | Yes: "updated" date on each item |
| A ✅ʳ¹ | The DAG Properties, https://www.thedag.co | Static: `/city/hazmieh/` → 200, "$1,700/mo" in raw HTML (re-checked) | 447 property pages, rent and sale (R1) | `Disallow: /wp-admin/` only (re-checked) | Terms page is placeholder text | Under 500 pages | Price with period, m², beds, baths, area, district, ID | Yes: sitemap dates |
| A/C ✅ʳ³ | Terra Casa Real Estate, https://terracasarealestate.com | Static WordPress | 102 apartment list pages, about 1,625 apartments, sale and rent; some in Spain and Cyprus | `Disallow: /*?` (use `/page/N/` paths) | None published | Rent-only filter is disallowed by robots.txt | Price per year, m², bedrooms, bathrooms, age of listing | Yes |
| A ✅ʳ³ | REVERA Realty (Tripoli and the North), https://www.reverarealty.com | Server-rendered; data in raw HTML | About 200 rentals; 2,168 properties in the sitemap | `Allow: /`; disallows `/saved/`, `/api/`, `/*view=list` | Terms forbid "commercial distribution" of protected content; nothing on automated access | Only the first rentals are linked in plain HTML | Price, bedrooms, baths, m², floor, district, reference, posted date | Yes |
| A ✅ʳ³ | AtaBuild, Chaar Real Estate, S-Gestion, ICAR Wakim | Static | 423 rentals; 372 items; 164 rental apartments; 1,357 items (several countries) | Open; Chaar sets `Crawl-Delay: 20` | None found, or no clause on automated access | Small, or mixed with sales | Price, m², rooms, district | Yes |
| C ⚠️ | JSK Real Estate, https://www.jskre.com | Static | 192 list pages, about 1,919 rentals | Allowed | Prices "are highly confidential and cannot be disclosed to any third party" | Terms sentence | Price per year, rooms, m², district, reference | Yes |
| ❌ | DoorEast, Vivadoo, Reflb, BaitIQ, Zlivv, Lebstate, BeiTeck, Beytona, 3akarat.ai, realestate.com.lb, Mourjan | Mostly server-rendered; BeiTeck, Beytona and Lebstate are true JavaScript apps | DoorEast has 6,869 rentals; Vivadoo 2,282 | Mostly allowed | Each forbids scraping, extraction or automated access in its terms. DoorEast: "Users must not attempt to hack, extract, or misuse platform data." | Terms | — | — |
| ❌ | lilbai3, leb-ad, wseetk, shof3qar, tskeen, realtor.com.lb | — | — | 403, Cloudflare challenge, or `Disallow: /` | — | Blocked | — | — |

"R3" and ✅ʳ³ mean the fact comes from a Round 3 sub-agent and was not
re-checked by the main session.

### 9.4 Does a public service already compare rents across sites?

**No aggregator of rents across Lebanese listing sites was found.** What
exists is partial:

| Service | What it covers | Why it is not the same thing |
|---------|----------------|------------------------------|
| DoorEast Market Insights (dooreast.com/market-insights) | Price per m² and listing counts per neighbourhood | Built from DoorEast's own listings only; the view seen was for sales; a rent view was not verified |
| REAL syndicate indices (real.org.lb/indices) | Quarterly residential index per district | An index, not rent levels |
| City of Tenants (Beirut Urban Lab, AUB) | Tenant-reported rents on a map, about 1,800 points | Data from 2021 and 2022; its own page was not fetched |
| Public Works Studio report | A 2021 survey of the rental market | One report, not a service |
| Numbeo | City-wide crowd estimates | No neighbourhoods |

This was checked by one sub-agent's searches and single fetches, not by
the main session. A service that the searches did not surface could
still exist.

### 9.5 What could not be verified for T1

- **Confidence:** how many of its 8,625 listings are rentals (the filter
  did not respond in the browser pane); whether it carries private
  owners' ads. The site reached the 20-request limit, because two
  sub-agents both found it.
- **PBM:** how many of the 1,043 rentals are homes and not offices or
  shops; one listing page was checked by the sub-agents only.
- **iSOLD:** a listing page, and the absence of a terms page, were
  checked by the sub-agent only.
- **Duplicates:** whether the same apartment is listed by more than one
  of these agencies. It is likely, and was not measured.
- **Real rents.** All three sites show asking prices, not agreed rents.
- **Politeness slips in Round 3:** two requests to isoldrealestate.com
  were one second apart, and one duplicate request went to
  reverarealty.com.

### 9.6 T1 next to T13

| | T1 — Housing rentals by area | T13 — Electronics and backup-power equipment |
|---|---|---|
| Site A (static) | iSOLD Real Estate: 776 rentals, fully static including pagination | EKT: about 10,000 items; product pages static, category listings JavaScript |
| Site B (JavaScript) | Confidence Real Estate: true single-page app, 8,625 listings, about 959 list pages | TechStore Lebanon: true single-page app, 257 products |
| Site C (500+ pages) | PBM Real Estate: 105 list pages, 1,043 rentals, real `?page=N` pagination | Ayoub Computers: 1,843 list pages, at least 39,865 products, "show more" by JavaScript |
| All hard rules verified by the main session | Yes | Yes |
| Same kind of thing on all three sites | Yes: each listing has price, m², bedrooms, bathrooms and district | Partly: the catalogues share categories but rarely the same model |
| Cross-site questions | Direct: rent per m² by district, by size, by agency | By category and specification only |
| Already done by a public service | Not found (section 9.4) | Yes: SoukCompare compares 54 electronics shops |
| Changes over time | New and removed listings, price changes; listing dates on two sites | Prices and stock; no dates on pages |
| Languages | English, French and Arabic (PBM); Arabic in descriptions (Confidence) | English; Arabic on EKT and TechStore |
| Structured fields for the schema | Price, period, m², rooms, floor, district, reference, date | Price, SKU, brand, stock |
| Main risks | Agency phone numbers inside descriptions must be stripped; possible private ads on Confidence; duplicates across agencies; yearly and monthly prices must be normalised; asking rents only | Small overlap; existing competitor; EKT forbids AI training use; heavy pages on Ayoub; needs category limits |
| Size of a sensible crawl | About 800 + 1,000 + a chosen part of 8,625 | About 1,500 + 257 + 3,000 |

**Three example questions for T1**, each needing all three sites:

1. What is the median asking rent per m² for a two-bedroom apartment in
   Achrafieh, Hamra and Jounieh, and how does it differ by agency?
2. Which districts gained or lost the most rental listings this month,
   and did asking rents there move?
3. Is the same apartment (same district, size and rooms) offered by more
   than one agency, and at different prices?

No recommendation was made here; the choice was Mariam's. She chose T1
(section 10).

## 10. Final conclusion

**Mariam chose T1, housing rentals in Lebanon by area** (decision D-013,
prompt log entry #7, 2026-12-01). It replaces the earlier choice of T13
(D-012).

| Slot | Site | URL | Verified size |
|------|------|-----|---------------|
| A · static | iSOLD Real Estate (confirmed in D-014) | https://www.isoldrealestate.com | 776 rentals, 33 list pages |
| B · JavaScript | Confidence Real Estate | https://confidencerealestate.com | 8,625 listings (sale and rent), about 959 list pages |
| C · 500+ pages | PBM Real Estate | https://pbm-leb.com | 1,043 rentals, 105 list pages |

### Compliance summary of the chosen sites

Checked by the main session on 2026-12-01 between 00:10 and 00:20
Beirut time (details in section 9.3).

| Site | robots.txt (for `User-agent: *`) | Terms of use | Login, CAPTCHA, challenge | Crawl-delay |
|------|----------------------------------|--------------|---------------------------|-------------|
| iSOLD Real Estate | `Allow: /` / `Disallow: /Backend/` | None published; only a privacy page | None seen | None stated |
| Confidence Real Estate | `Allow: /all-properties` / `Allow: /property/`; account pages disallowed | None published; the privacy policy says nothing on automated access | None seen; listings are public without signing in | None stated |
| PBM Real Estate | `Disallow: /app_dev.php` | Legal notice: nothing on automated access or reuse | None seen | None stated |

No site states a rate limit. The crawler will apply its own conservative
limit per site; the value is a decision for the architecture phase.

### Why this theme

- The three sites describe the same kind of thing: each listing has a
  price, a size in m², bedrooms, bathrooms and a district. They can be
  compared directly, which was not true of the three electronics shops.
- No public service that compares rents across Lebanese listing sites
  was found.
- The data changes: listings appear and disappear, and two of the three
  sites show a date on each listing.

### What the report must say openly

- All three sites publish no terms of use. They pass under reading rule
  1 (section "How to read the colours"), confirmed by Mariam in D-016.
- Only one JavaScript site passed the hard rules. If Confidence Real
  Estate becomes unavailable, slot B has no backup.
- Prices are asking rents, not agreed rents.
- Agents' phone numbers appear inside listing descriptions; they must
  not reach the cleaned documents or the export.
- Confidence Real Estate has already received 20 research requests;
  its rental-only count is not known.

### Backups

- For slot A: The DAG Properties, Terra Casa, REVERA Realty.
- For slot C: iSOLD Real Estate, Terra Casa.
- Backup themes: T13 (EKT, TechStore Lebanon, Ayoub Computers), then T5
  grocery prices.

## 11. Crawl scope

Decided by Mariam on 2026-12-01 (decisions D-014, D-015 and D-016,
prompt log entry #8).

**Sites, final:** iSOLD Real Estate (A), Confidence Real Estate (B),
PBM Real Estate (C).

| Topic | Decision |
|-------|----------|
| Listings | Rentals only; all property types, with the type stored; no sales |
| Rent or sale on Confidence | Use the site's own rental filter if it has one; infer only when the page does not say; mark every inferred value as inferred |
| Volume | iSOLD: all 776 rentals. PBM: all 1,043 rentals. Confidence: up to 1,500 of the newest rentals |
| Regions | All of Lebanon |
| Languages | English on all three; also the Arabic pages of PBM |
| Contact details | Phone numbers and e-mails removed from cleaned documents and exports, in visible text and in links (`tel:`, `mailto:`, WhatsApp, Telegram). Raw HTML stays in the database and is never exported. No agent names stored. A test with real examples follows once the cleaning code exists |
| Prices | Yearly prices converted to monthly before comparing; original amount and period kept; currency kept (USD or LBP) |
| Sites without terms of use | They pass the terms rule; the report says so openly |

Expected size: about 3,300 listing pages and about 300 list pages, plus
the Arabic pages of PBM.

### Open technical points, for the architecture phase

These were not checked in P1 and must be verified before the crawler is
built:

- Whether Confidence Real Estate has a rental filter that can be reached
  by URL, and how its pagination URLs behave. The filter did not respond
  in the research browser, and the site has reached its research request
  limit.
- Whether any of the three sites shows prices in LBP. Only USD was seen
  on the pages checked.
- Which period each site uses: PBM showed yearly prices, iSOLD monthly;
  Confidence showed a price without a period on the pages checked.
- The exact form of contact links on each site. PBM cards showed call,
  e-mail and WhatsApp buttons; Confidence showed "Call" and "Whatsapp"
  buttons and phone numbers inside descriptions.
- A request rate per site. None of the three states a crawl delay.
