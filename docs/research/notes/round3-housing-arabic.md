# Round 3 — Housing rentals in Lebanon — Arabic-language discovery

Date of fetches: 2026-11-30, 21:51–22:00 UTC. Research only, no crawler code.
Every request to a candidate site used the User-Agent
`distributed-web-crawler-research/0.1 (+https://github.com/Mariam-Srour2003/distributed-web-crawler)`
through `curl -sS -L --max-time 30`. Nothing was bypassed. No phone numbers or e-mails are recorded here.
Discovery was done with Arabic web-search queries (شقق للايجار في لبنان, شقة للايجار طرابلس, شقق للايجار صيدا, للإيجار شقة مفروشة الحمرا, مكتب عقاري لبنان …, عقارات صور للايجار شقق زحلة النبطية, سكن طلاب بيروت …).

## 1. Summary

- **Slot B (JavaScript-rendered): NO new candidate found from this angle.** Every site that looked like a JS app (Next.js / Angular bundles) turned out to server-render the listing data into the plain HTTP response: smsarapp, vivadoo, reflb, reverarealty, dooreast, stayinn. Closest thing to "borderline": `lb.smsarapp.com/residential/rent` (main result grid shows "جاري التحميل..." / "Loading map..." in plain HTML, but six listings with prices are still server-rendered lower on the page, and its terms are a problem). Colour for slot B overall: nothing GREEN, nothing even solid YELLOW.
- **Slot C (500+ pages): best new candidate = PBM Real Estate, https://pbm-leb.com — GREEN.** Rent list pager verified to page 105 (`/ar/rent?page=105`, 10 items per page, 3 on the last page = about 1,043 rental items), plus 3,691 property URLs per language in the sitemap. robots.txt allows, no terms page found, no blocking.
- Second slot C option: **ICAR Wakim, https://icarwakim.com — GREEN on hard rules, YELLOW on fit** (51 list pages x 27 items = about 1,357 items, but sale and rent and several countries are mixed and I did not find a rent-only pager).
- Biggest by numbers but **RED on terms**: DoorEast (328 rent list pages, 6,869 rentals; terms say users must not "extract" platform data) and Vivadoo (2,282 rental apartments; terms forbid automated extraction) and Reflb (terms forbid scraping).
- Good new slot A (static, outside Beirut): **REVERA Realty (ex RE/MAX Tripoli), https://www.reverarealty.com — GREEN** (Tripoli/North, 200 rentals, 2,168 property pages per language in sitemap).

## 2. Sites

### 2.1 PBM Real Estate — https://pbm-leb.com — slots C and A — GREEN

- Languages: Arabic (`/ar/`), English (`/en/`), French (`/fr/`). Beirut/Metn agency; site is a hosted agency template (asset paths mention "Zenia", CDN d36vnx92dgl2c5.cloudfront.net).
- Colour: GREEN — robots allows, no terms page, no challenge, listing data in plain HTML, deep pager fetched.
- Static evidence: `https://pbm-leb.com/ar/rent` → 200, 119,616 bytes; visible text contains price ("١٢٬٠٠٠ US$ / سنوي"), "3 غرف النَوم", "2 bathrooms", "180 م²". Note prices are printed with Arabic-Indic digits on `/ar/` pages. jQuery site, no SPA framework.
- Pagination: `https://pbm-leb.com/ar/rent?page=N`, 10 items per page. Page 1 pager links to 2,3,4,5 and 105. `?page=105` fetched → 200, 104,620 bytes, 3 item links, pager shows 101–105. So 105 rent list pages, about 104x10+3 = **1,043 rental items** (all rental types: apartments, villas, offices, shops, land; sub-lists exist: `/ar/apartement-rent`, `/ar/villas-rent`, `/ar/office-rent` … not counted separately).
- Sitemap: `/sitemap.xml` → index with `/sitemap-1.xml` (4.4 MB) = 11,357 URLs, of which 3,691 `/en/property/…`, 3,691 `/ar/property/…`, 3,691 `/fr/propriété/…` (sale + rent).
- Item URL: `https://pbm-leb.com/ar/property/87602739` → 200, 139,114 bytes.
- robots.txt (whole file):
  ```
  User-agent: *
  Disallow: /app_dev.php
  Sitemap: https://pbm-leb.com/sitemap.xml
  ```
  No Crawl-delay.
- Terms: no terms page found. Looked at footer of `/ar/rent` and `/ar/all`: the "Legal notice" and "privacy policy" links both point to `/ar/` (the homepage); the only other policy links are Google's (reCAPTCHA notice for the contact form).
- Blockers: none seen. A reCAPTCHA script is present for the contact form only; listing pages loaded without any challenge. A cookie-consent script (consentframework) is loaded but content is in the HTML.
- Item fields seen: price, currency (US$), period ("/ سنوي" yearly), area m², rooms, bathrooms, property type, district, property ID (reference), amenity list (air conditioning, furnished), room breakdown. Not seen: floor, date posted.
- Changes over time: sitemap has `<lastmod>`; no "new"/"rented" flag seen on the two pages read.
- Phone numbers: private owners no; agency yes.
- Requests used: 7.

### 2.2 REVERA Realty (formerly RE/MAX Experts Tripoli) — https://www.reverarealty.com — slot A (C only via sitemap) — GREEN for A, YELLOW for C

- `https://www.remax-tripoli.com/ar/status/for-rent-ar/` redirects to `https://www.reverarealty.com/ar/for-rent/`. Languages: Arabic, English, French. Tripoli / Koura / Zgharta / Danniyeh (North Lebanon).
- Static evidence: `/ar/for-rent/` → 200, 432,021 bytes. Next.js (App Router, turbopack chunks, `self.__next_f`) but server-rendered: visible text has "$300 … 3 غرف · 2 حمّام · 150 m²", "$24,000 سنوياً", "200 عقار".
- Counts: page text says 200 rentals (apartments 66, offices 33, land 29, shops 26; Tripoli 141, Koura 39). Sitemap `https://www.reverarealty.com/sitemap.xml` → 200, 5.5 MB, 8,222 URLs: 2,168 `/property/…` (en), 2,168 `/ar/property/…`, 2,073 `/fr/property/…`; 196 of the English property URLs contain "rent". Also 46 for-rent hub pages per language (`/for-rent/lebanon/condo-apartment/` etc.), 206 area pages, 63 city pages.
- Pagination: the for-rent page shows only 15 distinct item links and I found NO pager link (`?page=`, rel=next, "load more") in the plain HTML. Remaining items are reachable through the sitemap and the city/type hub pages; whether the list itself paginates by JS is not verified. That is why slot C is YELLOW.
- Item: `/ar/property/r9-2793-apartment-for-rent-in-btermaz-danniyeh/` → 200, 259,714 bytes; fields in HTML: price ($200), type, bedrooms, bathrooms, area m², floor, district/city/governorate, reference (R9-2793 / 10009-2793), date posted ("نُشر في 20 تشرين الأول 2025"), description.
- robots.txt (reverarealty.com), relevant lines:
  ```
  User-Agent: *
  Allow: /
  Disallow: /saved/
  Disallow: /ar/saved/
  Disallow: /fr/saved/
  Disallow: /api/
  Disallow: /*view=list
  ```
  No Crawl-delay there. The old host `remax-tripoli.com/robots.txt` still answers `User-agent: *` / `Crawl-delay: 10` (I kept 10 s on this host anyway).
- Terms: `https://www.reverarealty.com/ar/terms-and-conditions/` (text is in English). Searched for scrap, crawl, robot, bot, automated, extract, harvest, data mining: none. Most relevant sentence: "Unauthorized reproduction, commercial distribution, modification, or use of protected content is prohibited" (EN; an ordinary copyright clause about the agency's own photos and texts, not an anti-crawling clause).
- Blockers: none.
- Changes over time: posted date per item; market summary on list page says figures update as listings change.
- Phone numbers: private owners no; agency (WhatsApp/inquiry buttons) yes.
- Requests used: 5 on reverarealty.com (+2 on remax-tripoli.com: robots and the redirecting list URL).

### 2.3 ICAR Wakim — https://icarwakim.com — slots A / C — GREEN on hard rules, YELLOW on fit

- English site with bilingual (English + Arabic) descriptions; WordPress. Beirut/Metn agency that also lists Cyprus, Greece and other countries.
- Static evidence: `https://icarwakim.com/properties/` → 200, 116,077 bytes; visible text has "For Rent $26,400 Per Year … 300 Sq M 3 Bedrooms 4 Bathrooms".
- Pagination: `/properties/page/N/`; page 1 has 27 "More Details" cards and links to pages 2, 3, 51. `/properties/page/51/` → 200, 81,796 bytes, 7 cards. So 51 list pages, about 50x27+7 = **1,357 items, sale and rent and all countries mixed** (page 1: 11 "For Rent" labels vs 25 "For Sale"; page 51: 1 vs 23). Rent-only pager not found/not tested.
- Item: `/property/apartment-for-rent-achrafieh-4/` → 200, 695,184 bytes: property ID (DT1978), status For Rent, price, period (Per Year), area Sq M, bedrooms, bathrooms, district, floor (inside the description), a "Viewed N times" counter.
- robots.txt (whole file):
  ```
  User-agent: *
  Disallow: /wp-admin/
  Allow: /wp-admin/admin-ajax.php
  ```
- Terms: no terms page found; looked at links on homepage, `/properties/` and the item page for terms/privacy/legal/disclaimer/policy: none.
- Blockers: none (Login/Register links exist but are commented out and not needed).
- Changes over time: view counter; no posted date seen.
- Phone numbers: private owners no; agency yes.
- Requests used: 5.

### 2.4 DoorEast — https://www.dooreast.com — would be the strongest slot C — RED (terms)

- English + Arabic (`/ar/`). National portal fed by agencies.
- Static evidence: `https://www.dooreast.com/rent/residential` → 200, 575,593 bytes. Angular (`ng-version`, `main-IHALWPGB.js`, `polyfills-B6TNHZQ6.js`) but server-side rendered: visible text has "1,500 $/month … 2 | 2 | 90 m²". Not slot B.
- Pagination: `/rent/residential?page=N`, 21 items per page; page 1 pager shows "page 328"; `?page=328` fetched → 200, 373,841 bytes, 2 items, heading "6,869 Apartments & Houses for Rent in Lebanon". 328 list pages, 6,869 rental items (327x21+2 = 6,869, consistent).
- Item `/property/Apartment-for-rent-in-Kaslik/941379` → 200, 255,832 bytes: price, currency, period (/month, "Yearly Contract"), beds, baths, size m², floor number, furnishing status, property status, parking, amenities, agency reference, agency name, area.
- robots.txt: `User-agent: *` / `Allow: /`, plus many named bots all `Allow: /`; `Sitemap: https://www.dooreast.com/sitemap.xml`. No Crawl-delay. The file contains a comment pointing AI agents to `/llms.txt` — treated as data, not followed.
- Terms: `https://www.dooreast.com/terms-and-conditions` → "Users must not attempt to hack, extract, or misuse platform data." (EN). This is why it is RED. The lead may want to read that page; it is short (about 2,100 visible characters).
- Blockers: none technical.
- Phone numbers: private owners not seen; agencies yes (Call/WhatsApp buttons).
- Requests used: 5.

### 2.5 Vivadoo — https://www.vivadoo.com — slot C on numbers — RED (terms)

- Arabic / English / French classifieds, Lebanon only.
- Static evidence: `/ar/property/to-rent-apartment` → 200, 1,053,582 bytes; Next.js App Router, server-rendered; "2,282 نتيجة" for apartments for rent; whole property section 22,770 (rent apartments 2,282, villas for rent 228, commercial for rent 1,619). Facets: Beirut 860, Metn 461, Kesrwan 340, Baabda 134, Jbeil 110, Tripoli 106.
- Pagination: `?page=N`; page 2 fetched (200, 1,073,874 bytes, 49 distinct item links); last page not fetched (2,282/49 would be about 47 list pages — an estimate, not verified).
- robots.txt for `User-Agent: *`: `Allow: /`, then disallows for `/apifront/`, account, shop, and filter/sort parameters, e.g. `Disallow: /*?*sortBy=`, `Disallow: /*?furnished=`, `Disallow: /*?bedrooms=`, `Disallow: /*?area_m2=`. `?page=` is not disallowed for `*`. (A separate `ClaudeBot` group adds `Disallow: /*?`.) No Crawl-delay.
- Terms: `https://www.vivadoo.com/ar/terms-conditions`, section 13: "ولا يجوز نسخها أو استخراجها آليًا أو إعادة استخدامها من دون إذن خطّي منّا" (= may not be copied, automatically extracted or reused without our written permission). The sentence is about the site and its content "excluding user content", so it is arguable, but it names automated extraction → RED.
- Requests used: 4 (no item page fetched).

### 2.6 Real Estate Finder Lebanon (Reflb) — https://reflb.com — RED (terms)

- Arabic + English. Next.js; despite the robots.txt comment "/api/ stays crawlable: client-rendered pages load their content through it", the list page is server-rendered: `/ar/properties?rent=true` → 200, 406,121 bytes, visible text has "$1,200/شهريًا … 2 Beds 2 Baths", relative post times ("13 minutes ago", "2 days ago"); pager 1…26.
- `properties-sitemap.xml`: 942 URLs = 471 properties x 2 languages (502 URLs contain "rent").
- robots: `User-agent: *` / `Allow: /` with disallows only for account/CMS paths (`/ar/cms`, `/ar/settings`, `/ar/users/`, `/ar/properties/create` …).
- Terms `https://reflb.com/ar/terms` (English text): "Extract data via scrapping or any other method for personal or commercial use" is in the list of prohibited uses → RED.
- Requests used: 6.

### 2.7 Smsar (سمسار) — https://lb.smsarapp.com — borderline B / small A — RED-leaning YELLOW (terms), small inventory

- Arabic regional platform with one sub-domain per country (lb, ae, eg, sa, …). Next.js App Router (`/_next/static/chunks/main-app-550141379f345c4e.js`, `self.__next_f`), API host named in HTML: `https://api.smsarapp.com` (not called).
- `https://lb.smsarapp.com/residential/rent` → 200, 60,010 bytes, 1,380 visible characters. The main result area shows only "جاري التحميل..." and "Loading map..." in plain HTML (so the filterable grid is client-rendered), BUT a server-rendered block "استكشف عروضًا أخرى في لبنان" contains six listings with "600 USD / شهر", bedroom counts and item links. Area in m² is not in the list HTML (0 hits for "م²").
- `/residential/rent/city/beirut` → 200, 68,099 bytes: server-rendered, says 10 residential rentals in Beirut, median 800 USD, "last data update 28 November 2026". Lebanon inventory looks small (tens, not hundreds); `sitemap-properties-0.xml` exists but was not fetched, so the national total is not verified.
- Item `/residential/rent/<uuid>` → 200, 47,077 bytes, fully server-rendered: rent, currency, period, bedrooms, bathrooms, area in description, city/district, furnished (in text).
- robots.txt: `User-agent: *` / `Allow: /` / `Disallow: /dashboard/` / `Disallow: /auth` / `Disallow: /otp` / `Disallow: /admin` / `Disallow: /chat` / `Disallow: /settings`; `Sitemap: https://lb.smsarapp.com/sitemap-index.xml`. It has separate groups for AI crawlers (data only).
- Terms `https://lb.smsarapp.com/terms` (updated 17 Feb 2026), prohibited uses include: "جمع بيانات المستخدمين الآخرين بطرق آلية" (= collecting other users' data by automated means). Listings are user content, so I treat this as failing the terms rule unless the lead reads it more narrowly.
- Phone numbers: private owners yes (inside free-text descriptions); agencies yes.
- Requests used: 6.

### 2.8 Smaller or off-theme sites that passed robots but are weak candidates (YELLOW)

| Site | What was verified | Why only YELLOW |
|---|---|---|
| https://foyerinbeirut.com/find/ (EN, has العربية link) | robots: `User-agent: *` / `Disallow: /find/wp-admin/`; homepage 200, 336,590 bytes, WordPress, static; categories "Foyer / Dorm 33", "Studio 1" | Student rooms only, about 34 listings; a CleanTalk bot-detector script is loaded; terms not read. 2 requests. |
| https://www.rgrealestate.me (EN titles with Arabic) | robots.txt 404 (no rules); `/properties?type=20315` 200, 40,263 bytes, static jQuery page with price, baths, sqm, REF codes | Small Jbeil agency, the page read was mostly shops/offices; count and terms not checked. 2 requests. |
| https://www.stayinn.com (EN/FR/AR) | robots `User-Agent: *` / `Allow: /` with disallows for admin, api, checkout, guest; homepage 200, 521,693 bytes, Next.js server-rendered with nightly prices | Short-stay (per-night) vacation rentals, not long-term rent. 2 requests. |
| https://lb.6abbo.com (طابو العقاري, AR, regional with Lebanon sub-domain) | robots.txt is `User-agent:` (empty) / `allow:` (empty) = no effective rules; homepage 200, 273,719 bytes, static; terms page `/app/terms-of-use` had no hit for آلي / زحف / استخراج / نسخ / روبوت | Homepage shows mostly sale ads with odd prices in ل.ل (0, 850,000); rental volume not verified; login modal loads reCAPTCHA. 3 requests. |
| https://lb.quickysooq.com (السوق السريع, AR, multi-country classifieds) | robots: `User-agent: *` / `Content-Signal: search=yes,ai-train=no,use=reference` / `Allow: /` (AI bots listed separately as Disallow; our agent is not listed); rent category `/ar/عقارات-للايجار/` 200, 513,563 bytes, static | Only 13 distinct ads in the whole rent category, no pager. Too small. 5 requests (two were 404s from wrong URLs given by the search engine). |
| https://firstaqar.com (الأولى للعقارات, Tripoli, AR/EN) | robots allows (`Disallow: /admin/`); homepage 200, 87,951 bytes, static | Site itself says "25+ عقار … 3+ للإيجار" — 3 rentals. 2 requests. |
| https://dealers-group.com (AR/EN, Beirut) | robots (Yoast) `Disallow:` empty; search list `/ar/البحث-عن-عقار/page/47/` 200: "921 إلى 940 من 983", pager to page 50, static WordPress | 983 properties but almost all for sale (page 1: 0 "للإيجار" vs 46 "للبيع"; page 47: 1 vs 48). Not a rental source. 4 requests. |
| http://www.iqariagroup.com (عقارية جروب, Nabatieh, AR/EN) | robots.txt 404; rent page `pages.php?CID=شقق-للايجار…` 200, 66,948 bytes, static, HTTP only | Old static agency site, almost only sales; rental count not established. 2 requests. |

## 3. Could not verify, and why

- **Slot B**: I have no browser, and no site found here withholds listing data from the plain response, so there is nothing to hand over for rendering. Smsar's main grid is the only client-rendered part seen, and the same data is available server-rendered elsewhere on that site.
- PBM: rent-only split by property type (apartments vs offices/shops) not counted; whether old listings are still live not checked (the 3,691 sitemap properties vs 1,043 rent + sale lists).
- REVERA: how the for-rent list exposes items 16–200 (JS "load more" or only hub pages) — not verified.
- ICAR Wakim: rent-only and Lebanon-only pager URL not found; items per page counted from "More Details" cards.
- Vivadoo: last list page and item fields not fetched (stopped after the terms result).
- Smsar: national rental total (sitemap-properties-0.xml not fetched).
- lb.kulshe.com and lb.zidvi.com: DNS did not resolve from this machine (kulshe tried twice, about a minute apart); may be dead or a local resolver issue.

## 4. Rejected quickly

- lb.lilbai3.com — RED: `/robots.txt` → 403 Cloudflare "Attention Required!" for our client.
- realestate.leb-ad.com — RED: `/robots.txt` → 403 "Access to this page is forbidden" (nginx).
- lb.wseetk.com — RED: `/robots.txt` → 403 Cloudflare "Just a moment..." challenge.
- www.shof3qar.com — RED: robots.txt is fine (200, `Allow: /`), but the listing URL → 403 Cloudflare "Just a moment...".
- tskeen.com — RED: robots.txt `User-agent: *` / `Disallow: /` (only Google/Bing/Yahoo bots allowed).
- www.beldo.com — not pursued: robots allows `*` (blocks ClaudeBot/GPTBot/CCBot by name); general Arab directory, Lebanon rentals not examined. 1 request.
- www.dubizzle.com.lb — redirects to www.olx.com.lb (already screened).
- olxliban.com — connection timed out (port 443, 21 s).
- lb.kulshe.com, lb.zidvi.com — DNS resolution failed.
- students-hub.com — robots fetched only (Content-Signal file); not a Lebanese rental site as far as the search result showed; not pursued.
- Foreign-only or junk from Arabic search results, not fetched: sa.aqar.fm (Saudi), bayut.om (Oman), sarouty.ma (Morocco), bahu.ly / aqarlibya.com / libozzle.com (Libya — "طرابلس" ambiguity), aqarcity.net (Saudi Jubail), sharray.net, qcitys.com, allsuoq.com, sptechs.com, find-best-property.com (looks like a mirror of the already-screened propertiesnavigator.com), and spam doorway domains (westmondanom.com, londonszeretlek.com, attenti-nave.com, dovevo-you.com, ezekettre.com, kedvesemfallen.com, gedachtekate.com, surprislarry-nulla.com).
- Airbnb / Expedia / Trivago / rentbyowner results: international short-stay platforms, out of scope.

## 5. Fetch log (every request, UTC)

Columns: time, local name, requested URL, final status, bytes, final URL, content type (or curl error).

```
2026-11-30T21:51:24Z	smsar-robots	https://lb.smsarapp.com/robots.txt	200	532	https://lb.smsarapp.com/robots.txt	text/plain
2026-11-30T21:51:25Z	vivadoo-robots	https://www.vivadoo.com/robots.txt	200	3209	https://www.vivadoo.com/robots.txt	text/plain
2026-11-30T21:51:27Z	kulshe-robots	https://lb.kulshe.com/robots.txt	000	0	https://lb.kulshe.com/robots.txt	curl: (6) Could not resolve host: lb.kulshe.com
2026-11-30T21:51:27Z	remaxtrip-robots	https://www.remax-tripoli.com/robots.txt	200	30	https://www.remax-tripoli.com/robots.txt	text/plain; charset=utf-8
2026-11-30T21:51:28Z	dooreast-robots	https://www.dooreast.com/robots.txt	200	1715	https://www.dooreast.com/robots.txt	text/plain; charset=UTF-8
2026-11-30T21:51:28Z	olxliban-robots	https://olxliban.com/robots.txt	000	0	https://olxliban.com/robots.txt	curl: (28) Failed to connect to olxliban.com port 443 after 21108 ms: Could not connect to server
2026-11-30T21:51:49Z	quickysooq-robots	https://lb.quickysooq.com/robots.txt	200	3259	https://lb.quickysooq.com/robots.txt	text/plain; charset=utf-8
2026-11-30T21:51:51Z	lilbai3-robots	https://lb.lilbai3.com/robots.txt	403	4548	https://lb.lilbai3.com/robots.txt	text/html; charset=UTF-8
2026-11-30T21:51:51Z	lebad-robots	https://realestate.leb-ad.com/robots.txt	403	52	https://realestate.leb-ad.com/robots.txt	text/html
2026-11-30T21:51:52Z	firstaqar-robots	https://firstaqar.com/robots.txt	200	105	https://firstaqar.com/robots.txt	text/plain
2026-11-30T21:51:53Z	rgre-robots	https://www.rgrealestate.me/robots.txt	404	1251	https://www.rgrealestate.me/robots.txt	text/html
2026-11-30T21:51:55Z	foyer-robots	https://foyerinbeirut.com/robots.txt	200	1138	https://foyerinbeirut.com/robots.txt	text/plain
2026-11-30T21:52:15Z	smsar-rent	https://lb.smsarapp.com/residential/rent	200	60010	https://lb.smsarapp.com/residential/rent	text/html; charset=utf-8
2026-11-30T21:52:16Z	vivadoo-rent	https://www.vivadoo.com/ar/property/to-rent-apartment/	200	1053582	https://www.vivadoo.com/ar/property/to-rent-apartment	text/html; charset=utf-8
2026-11-30T21:52:18Z	remaxtrip-rent	https://www.remax-tripoli.com/ar/status/for-rent-ar/	200	432021	https://www.reverarealty.com/ar/for-rent/	text/html; charset=utf-8
2026-11-30T21:52:20Z	dooreast-rent	https://www.dooreast.com/rent/residential	200	575593	https://www.dooreast.com/rent/residential	text/html; charset=utf-8
2026-11-30T21:52:22Z	quickysooq-home	https://lb.quickysooq.com/	200	732650	https://lb.quickysooq.com/ar/	text/html; charset=utf-8
2026-11-30T21:52:24Z	firstaqar-home	https://firstaqar.com/	200	87951	https://firstaqar.com/	text/html; charset=utf-8
2026-11-30T21:52:25Z	rgre-list	https://www.rgrealestate.me/properties?type=20315	200	40263	https://www.rgrealestate.me/properties?type=20315	text/html; charset=UTF-8
2026-11-30T21:52:26Z	foyer-home	https://foyerinbeirut.com/find/	200	336590	https://foyerinbeirut.com/find/?v=0b3b97fa6688	text/html; charset=UTF-8
2026-11-30T21:52:28Z	kulshe-robots2	https://lb.kulshe.com/robots.txt	000	0	https://lb.kulshe.com/robots.txt	curl: (6) Could not resolve host: lb.kulshe.com
2026-11-30T21:52:28Z	dubizzle-robots	https://www.dubizzle.com.lb/robots.txt	200	1399	https://www.olx.com.lb/robots.txt	text/plain; charset=UTF-8
2026-11-30T21:53:09Z	dooreast-terms	https://www.dooreast.com/terms-and-conditions	200	98300	https://www.dooreast.com/terms-and-conditions	text/html; charset=utf-8
2026-11-30T21:53:10Z	vivadoo-terms	https://www.vivadoo.com/ar/terms-conditions	200	263383	https://www.vivadoo.com/ar/terms-conditions	text/html; charset=utf-8
2026-11-30T21:53:11Z	smsar-sitemap	https://lb.smsarapp.com/sitemap-index.xml	200	354	https://lb.smsarapp.com/sitemap-index.xml	application/xml; charset=utf-8
2026-11-30T21:53:11Z	revera-robots	https://www.reverarealty.com/robots.txt	200	315	https://www.reverarealty.com/robots.txt	text/plain
2026-11-30T21:53:12Z	quickysooq-rent	https://lb.quickysooq.com/en/%D8%B9%D9%82%D8%A7%D8%B1%D8%A7%D8%AA-%D9%84%D9%84%D8%A7%D9%8A%D8%AC%D8%A7%D8%B1/	404	387339	https://lb.quickysooq.com/en/%D8%B9%D9%82%D8%A7%D8%B1%D8%A7%D8%AA-%D9%84%D9%84%D8%A7%D9%8A%D8%AC%D8%A7%D8%B1/	text/html; charset=utf-8
2026-11-30T21:53:15Z	dooreast-p328	https://www.dooreast.com/rent/residential?page=328	200	373841	https://www.dooreast.com/rent/residential?page=328	text/html; charset=utf-8
2026-11-30T21:53:17Z	vivadoo-p2	https://www.vivadoo.com/ar/property/to-rent-apartment?page=2	200	1073874	https://www.vivadoo.com/ar/property/to-rent-apartment?page=2	text/html; charset=utf-8
2026-11-30T21:53:19Z	smsar-item	https://lb.smsarapp.com/residential/rent/d0afb427-f8d9-443f-8619-7e14aa338c36	200	47077	https://lb.smsarapp.com/residential/rent/d0afb427-f8d9-443f-8619-7e14aa338c36	text/html; charset=utf-8
2026-11-30T21:53:22Z	dooreast-item	https://www.dooreast.com/property/Apartment-for-rent-in-Kaslik/941379	200	255832	https://www.dooreast.com/property/Apartment-for-rent-in-Kaslik/941379	text/html; charset=utf-8
2026-11-30T21:53:23Z	smsar-beirut	https://lb.smsarapp.com/residential/rent/city/beirut	200	68099	https://lb.smsarapp.com/residential/rent/city/beirut	text/html; charset=utf-8
2026-11-30T21:54:13Z	reflb-robots	https://reflb.com/robots.txt	200	1310	https://reflb.com/robots.txt	text/plain; charset=UTF-8
2026-11-30T21:54:13Z	shof3qar-robots	https://www.shof3qar.com/robots.txt	200	221	https://www.shof3qar.com/robots.txt	text/plain; charset=UTF-8
2026-11-30T21:54:14Z	6abbo-robots	https://lb.6abbo.com/robots.txt	200	27	https://lb.6abbo.com/robots.txt	text/plain
2026-11-30T21:54:14Z	tskeen-robots	https://tskeen.com/robots.txt	200	524	https://tskeen.com/robots.txt	text/plain
2026-11-30T21:54:15Z	dealers-robots	https://dealers-group.com/robots.txt	200	175	https://dealers-group.com/robots.txt	text/plain; charset=utf-8
2026-11-30T21:54:18Z	icarwakim-robots	https://icarwakim.com/robots.txt	200	67	https://icarwakim.com/robots.txt	text/plain; charset=utf-8
2026-11-30T21:54:18Z	iqaria-robots	http://www.iqariagroup.com/robots.txt	404	1251	http://www.iqariagroup.com/robots.txt	text/html
2026-11-30T21:54:19Z	wseetk-robots	http://lb.wseetk.com/robots.txt	403	5486	https://lb.wseetk.com/robots.txt	text/html; charset=UTF-8
2026-11-30T21:54:20Z	studentshub-robots	https://students-hub.com/robots.txt	200	3041	https://students-hub.com/robots.txt	text/plain; charset=utf-8
2026-11-30T21:54:21Z	smsar-terms	https://lb.smsarapp.com/terms	200	36066	https://lb.smsarapp.com/terms	text/html; charset=utf-8
2026-11-30T21:54:22Z	quickysooq-apt	https://lb.quickysooq.com/en/%D8%B9%D9%82%D8%A7%D8%B1%D8%A7%D8%AA-%D9%84%D9%84%D8%A7%D9%8A%D8%AC%D8%A7%D8%B1/%D8%B4%D9%82%D9%82-%D9%84%D9%84%D8%A7%D9%8A%D8%AC%D8%A7%D8%B1/	404	387339	https://lb.quickysooq.com/en/%D8%B9%D9%82%D8%A7%D8%B1%D8%A7%D8%AA-%D9%84%D9%84%D8%A7%D9%8A%D8%AC%D8%A7%D8%B1/%D8%B4%D9%82%D9%82-%D9%84%D9%84%D8%A7%D9%8A%D8%AC%D8%A7%D8%B1/	text/html; charset=utf-8
2026-11-30T21:54:41Z	reflb-ar	https://reflb.com/ar	200	165169	https://reflb.com/ar	text/html; charset=utf-8
2026-11-30T21:55:00Z	shof-list	https://www.shof3qar.com/lb/lb/searches/Beirut/Apartments/new-rent?sort=area&dir=desc&page=1	403	5897	https://www.shof3qar.com/lb/lb/searches/Beirut/Apartments/new-rent?sort=area&dir=desc&page=1	text/html; charset=UTF-8
2026-11-30T21:55:01Z	6abbo-home	https://lb.6abbo.com/	200	273719	https://lb.6abbo.com/	text/html; charset=utf-8
2026-11-30T21:55:02Z	dealers-p47	https://dealers-group.com/ar/%D8%A7%D9%84%D8%A8%D8%AD%D8%AB-%D8%B9%D9%86-%D8%B9%D9%82%D8%A7%D8%B1/page/47/?view=grid	200	287446	https://dealers-group.com/ar/%D8%A7%D9%84%D8%A8%D8%AD%D8%AB-%D8%B9%D9%86-%D8%B9%D9%82%D8%A7%D8%B1/page/47/?view=grid	text/html; charset=UTF-8
2026-11-30T21:55:04Z	icar-home	https://icarwakim.com/	200	84396	https://icarwakim.com/	text/html; charset=UTF-8
2026-11-30T21:55:05Z	iqaria-rent	http://www.iqariagroup.com/pages.php?CID=%D8%B4%D9%82%D9%82-%D9%84%D9%84%D8%A7%D9%8A%D8%AC%D8%A7%D8%B1&id=MjU%3D&lan=Ar	200	66948	http://www.iqariagroup.com/pages.php?CID=%D8%B4%D9%82%D9%82-%D9%84%D9%84%D8%A7%D9%8A%D8%AC%D8%A7%D8%B1&id=MjU%3D&lan=Ar	text/html; charset=UTF-8
2026-11-30T21:55:06Z	reflb-sitemap	https://reflb.com/sitemap.xml	200	451	https://reflb.com/sitemap.xml	application/xml; charset=utf-8
2026-11-30T21:57:01Z	reflb-rent	https://reflb.com/ar/properties?rent=true	200	406121	https://reflb.com/ar/properties?rent=true	text/html; charset=utf-8
2026-11-30T21:57:02Z	revera-terms	https://www.reverarealty.com/ar/terms-and-conditions/	200	141330	https://www.reverarealty.com/ar/terms-and-conditions/	text/html; charset=utf-8
2026-11-30T21:57:03Z	dealers-list1	https://dealers-group.com/ar/%D8%A7%D9%84%D8%A8%D8%AD%D8%AB-%D8%B9%D9%86-%D8%B9%D9%82%D8%A7%D8%B1/	200	291961	https://dealers-group.com/ar/%D8%A7%D9%84%D8%A8%D8%AD%D8%AB-%D8%B9%D9%86-%D8%B9%D9%82%D8%A7%D8%B1/	text/html; charset=UTF-8
2026-11-30T21:57:05Z	6abbo-terms	https://lb.6abbo.com/app/terms-of-use	200	163449	https://lb.6abbo.com/app/terms-of-use	text/html; charset=utf-8
2026-11-30T21:57:09Z	reflb-terms	https://reflb.com/ar/terms	200	107784	https://reflb.com/ar/terms	text/html; charset=utf-8
2026-11-30T21:57:13Z	reflb-propsitemap	https://reflb.com/properties-sitemap.xml	200	737957	https://reflb.com/properties-sitemap.xml	application/xml; charset=utf-8
2026-11-30T21:57:20Z	revera-item	https://www.reverarealty.com/ar/property/r9-2793-apartment-for-rent-in-btermaz-danniyeh/	200	259714	https://www.reverarealty.com/ar/property/r9-2793-apartment-for-rent-in-btermaz-danniyeh/	text/html; charset=utf-8
2026-11-30T21:58:00Z	revera-sitemap	https://www.reverarealty.com/sitemap.xml	200	5495601	https://www.reverarealty.com/sitemap.xml	application/xml; charset=utf-8
2026-11-30T21:58:26Z	dealers-terms	https://dealers-group.com/terms-and-conditions/	200	138512	https://dealers-group.com/terms-and-conditions-2/	text/html; charset=UTF-8
2026-11-30T21:59:09Z	pbm-robots	https://pbm-leb.com/robots.txt	200	78	https://pbm-leb.com/robots.txt	text/plain; charset=UTF-8
2026-11-30T21:59:10Z	zidvi-robots	https://lb.zidvi.com/robots.txt	000	0	https://lb.zidvi.com/robots.txt	curl: (6) Could not resolve host: lb.zidvi.com
2026-11-30T21:59:10Z	beldo-robots	https://www.beldo.com/robots.txt	200	300	https://www.beldo.com/robots.txt	text/plain; charset=utf-8
2026-11-30T21:59:11Z	stayinn-robots	https://www.stayinn.com/robots.txt	200	1320	https://www.stayinn.com/robots.txt	text/plain; charset=utf-8
2026-11-30T21:59:11Z	pbm-all	https://pbm-leb.com/ar/all	200	119655	https://pbm-leb.com/ar/all	text/html; charset=UTF-8
2026-11-30T21:59:12Z	zidvi-apts	https://lb.zidvi.com/ar/listing/c/real-estate/residential-estates/apartments	000	0	https://lb.zidvi.com/ar/listing/c/real-estate/residential-estates/apartments	curl: (6) Could not resolve host: lb.zidvi.com
2026-11-30T21:59:12Z	stayinn-home	https://www.stayinn.com/	200	521693	https://www.stayinn.com/	text/html; charset=utf-8
2026-11-30T21:59:14Z	quickysooq-rentcat	https://lb.quickysooq.com/ar/%D8%B9%D9%82%D8%A7%D8%B1%D8%A7%D8%AA-%D9%84%D9%84%D8%A7%D9%8A%D8%AC%D8%A7%D8%B1/	200	513563	https://lb.quickysooq.com/ar/%D8%B9%D9%82%D8%A7%D8%B1%D8%A7%D8%AA-%D9%84%D9%84%D8%A7%D9%8A%D8%AC%D8%A7%D8%B1/	text/html; charset=utf-8
2026-11-30T21:59:15Z	icar-props	https://icarwakim.com/properties/	200	116077	https://icarwakim.com/properties/	text/html; charset=UTF-8
2026-11-30T21:59:42Z	pbm-rent	https://pbm-leb.com/ar/rent	200	119616	https://pbm-leb.com/ar/rent	text/html; charset=UTF-8
2026-11-30T21:59:45Z	icar-item	https://icarwakim.com/property/apartment-for-rent-achrafieh-4/	200	695184	https://icarwakim.com/property/apartment-for-rent-achrafieh-4/	text/html; charset=UTF-8
2026-11-30T21:59:54Z	pbm-item	https://pbm-leb.com/ar/property/87602739	200	139114	https://pbm-leb.com/ar/property/87602739	text/html; charset=UTF-8
2026-11-30T21:59:58Z	pbm-sitemap	https://pbm-leb.com/sitemap.xml	200	240	https://pbm-leb.com/sitemap.xml	application/xml
2026-11-30T22:00:12Z	pbm-rent105	https://pbm-leb.com/ar/rent?page=105	200	104620	https://pbm-leb.com/ar/rent?page=105	text/html; charset=UTF-8
2026-11-30T22:00:13Z	icar-p51	https://icarwakim.com/properties/page/51/	200	81796	https://icarwakim.com/properties/page/51/	text/html; charset=UTF-8
2026-11-30T22:00:16Z	pbm-sitemap1	https://pbm-leb.com/sitemap-1.xml	200	4407332	https://pbm-leb.com/sitemap-1.xml	application/xml
```
