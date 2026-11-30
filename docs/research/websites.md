# Theme and websites research

Work phase P1. Status: **comparison ready, no theme chosen yet.** Mariam
chooses the theme and the three websites; the choice will be recorded in
`docs/ai-log/DECISIONS.md`.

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
| T3 | Solar panels, batteries and backup power | ✅ Fakih Energy Plus | ✅ TechStore Lebanon | ⚠️ Active Tech Solutions | Households depend on solar and batteries because grid power is unreliable | Two green. C only just reaches 500 pages (547), about 200 of them solar |
| T11 | Consumer electronics and phones | ✅ EKT | ⚠️ Ayoub Computers (listings only) | ✅ Ayoub Computers | Phone and laptop prices differ a lot between shops | Two green. No shop found whose product data needs a browser |
| T9 | Events and cultural activities | ✅ Ticketing Box Office | ✅ Lebtivity | ⚠️ Beiruting | One place to see what is on, where, and for how much | Two green. The only 500+ site holds photo coverage of past events, not priced events |
| T12 | Books from Lebanese bookstores | ✅ʳ¹ Neel wa Furat | ❌ none found | ✅ʳ¹ Neel wa Furat | Compare book prices and availability across Lebanese shops | Two green, same site. No JavaScript bookshop found |
| T4 | Public tenders and procurement | ✅ʳ¹ Public Procurement Authority | ❌ none usable | ✅ʳ¹ Public Procurement Authority | Small firms miss tenders spread over many public sites | Two green, same site. The only JavaScript tender site forbids reuse in its terms |
| T7 | Jobs, grants and scholarships | ✅ʳ¹ HireLebanese | ⚠️ For9a (regional, borderline) | ✅ʳ¹ HireLebanese | Job seekers must check many boards | Two green, same site. Daleel Madani and Bayt are red |
| T8 | Universities, programs and courses | ✅ʳ¹ BAU | ⚠️ AUST | ⚠️ BAU | Compare programs, courses and credits across universities | One green. No pagination anywhere; LAU and NDU are red |
| T1 | Housing rentals by area | ✅ʳ¹ The DAG Properties | ❌ realestate.com.lb | ⚠️ JSK Real Estate | Rent levels by area are hard to know | One green. The only JavaScript site forbids scraping |
| T10 | Laws, decrees, official gazette | ⚠️ Council of Ministers (pcm.gov.lb) | ⚠️ Parliament (lp.gov.lb) | ❌ Lebanese University Legiliban | Free, searchable access to Lebanese law is limited | None green. Legiliban's robots.txt answers HTTP 500 |
| T2 | Medicine and pharmacy prices | ⚠️ Ministry of Public Health | ❌ none found | ⚠️ Ministry of Public Health | Patients cannot easily compare with official prices | None green. Only one independent source; online "pharmacies" sell cosmetics |
| T6 | Used and new car listings | ⚠️ AutoLebanon | ⚠️ Kassem Motors | ⚠️ OLX Lebanon | Car prices are opaque | None green. Big classifieds forbid scraping or hide their terms behind a challenge |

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
