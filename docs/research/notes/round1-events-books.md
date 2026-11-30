# Round 1 screening: T9 "events" and T12 "books"

Date of all fetches: 2026-11-30, 20:57 to 21:15 UTC (times in the fetch table are UTC).
Client: `curl -sS -L --max-time 30` with User-Agent
`distributed-web-crawler-research/0.1 (+https://github.com/Mariam-Srour2003/distributed-web-crawler)` on every request.
No other User-Agent, no cookies, no browser, no API call. At least 2 s between two requests to the same host.
Maximum requests used on one site: 10 (limit was 20).

Conventions used below:

- "Static" means the value I looked for is in the raw HTTP response body.
- Terms pages are paraphrased, not quoted (to avoid copying site text); the place of the sentence is given so it can be re-read.
- robots.txt directives are quoted exactly.
- Colours follow the brief strictly. In particular "no terms page found" gives YELLOW even when every other check passed; those cases are marked "yellow (terms page missing only)".
- Terms pages were checked by reading the relevant section plus a keyword scan (scrap, crawl, robot, spider, automated, data mining, harvest, reproduce, copy, and the Arabic equivalents). A clause worded very differently could have been missed.

---

## T9 "events"

### Summary per slot

| Slot | Best candidate | Colour | Why |
|---|---|---|---|
| A (static) | ticketingboxoffice.com | GREEN | robots `Allow: /`, terms page read (ticket conditions only), event page static with prices, no challenge |
| A (static), runners-up | agendaculturel.com, metromadina.com, antoineticketing.com, ihjoz.com | YELLOW | static confirmed; yellow because of missing terms page (first three) or a "no copying" clause (ihjoz) |
| B (JavaScript) | lebtivity.com | YELLOW | raw HTML has an empty `<app-root></app-root>`; terms page and number of pages could not be verified without running JavaScript |
| B, borderline | beiruting.com `/events` listing | YELLOW | listing is a client-side template (`{{item.name}}`), but item pages are static |
| C (500+ pages) | beiruting.com | YELLOW | sitemap lists at least 21,463 `/events/...` URLs; no terms page (privacy page only); content is mostly photo coverage of past events |
| C, runner-up | ticketingboxoffice.com | YELLOW | 1,296 URLs in sitemap, but only 221 are event pages (454 artist pages, 200 media pages) and reach is by sitemap, not pagination |

Overall for T9: slot A is easy. Slot B has one real candidate with unverified size. Slot C is weak: the only site with 500+ event pages is beiruting.com, whose "events" are mainly nightlife coverage, not a calendar with prices.

### ticketingboxoffice.com (Virgin Ticketing Box Office)

- Slot(s): A; C by sitemap only. URL: https://www.ticketingboxoffice.com/ . Languages: English and Arabic (URL ends in `/en`; Arabic slugs such as `خيال-صحرا-tickets` are in the sitemap).
- Colour: GREEN for A; YELLOW for C (event pages alone are 221).
- Static: yes. https://www.ticketingboxoffice.com/kadim-al-shir-tickets/event/23388/en -> 200, 918,596 bytes. Looked for venue and prices: found in raw HTML ("Venue: Congress Arena ... Zouk Mosbeh", "VIP - 2 500.00 USD", "OPERA - 1 115.00 USD ... sold out"). ASP.NET WebForms; the homepage uses `__doPostBack` links, and only 1 event link is a plain `href` on the homepage, so discovery should use the sitemap.
- Size and pagination: https://www.ticketingboxoffice.com/sitemap.xml -> 1,296 `<loc>` entries: 221 contain `/event/`, 454 `artist/N`, 200 `media-details`, 36 `outlets`, others news/blogs. No list pagination verified. Measured by counting `<loc>` in the sitemap.
- robots.txt: `User-Agent: *` / `Disallow: /bin/` / `Disallow: /controls/` / `Allow: /` / `Sitemap: https://www.ticketingboxoffice.com/sitemap.xml`. No Crawl-delay.
- Terms: https://www.ticketingboxoffice.com/terms-conditions/en . Ticket purchase conditions (resale, recording at venues, prohibited items). Nothing about crawling, scraping or automated access found.
- Blockers: none seen. Served through Cloudflare without a challenge. The strings "captcha"/"recaptcha" appear in the page source (13 and 17 times), presumably for the checkout or login forms; no challenge was shown for reading.
- Item fields: title, category (Concerts), venue, city, door and start time, ticket categories with price in USD, sold-out flag, view count.
- Changes over time: yes (new events, prices per category, sold-out flags).
- Requests used: 5.

### agendaculturel.com (L'Agenda Culturel)

- Slot(s): A. URL: https://agendaculturel.com/ . Languages: French by default, English under `/en/...` (seen in sitemap; not fetched).
- Colour: YELLOW (terms page missing only).
- Static: yes. https://agendaculturel.com/events/allah-yestor -> 200, 154,488 bytes. Looked for title, dates, venue, price: all in raw HTML text ("ALLAH YESTOR", "Du 3 novembre 2026 au 29 décembre 2026, de 20:30 à 22:00", "Théâtre Le Tournesol", "de 20$ à 45$"). One JSON-LD block present.
- Size and pagination: `/events?page=N`, 20 events per page. The listing page embeds `totalDocs:182,limit:20,page:1,totalPages:10`; `/events?page=10` returns `page:10 ... hasNextPage:!1`. So about 182 current events, 10 list pages. `/events?page=40` still returns 200 (beyond the last page; content not analysed further). Event ids near 8,000 appear in the data, so past events exist, but I did not find a listing of past events. Articles section exists (`/articles`), not counted.
- robots.txt: `User-agent: *` / `Content-Signal: search=yes,ai-train=no,use=reference` / `Allow: /`. Named AI-training bots are disallowed (`ClaudeBot`, `GPTBot`, `CCBot`, ...). The header comment says restrictions via content signals are reservations of rights. Our crawler is not for AI training; no Crawl-delay.
- Terms: no terms page found; looked at homepage, footer links of `/about`, and `/sitemap.xml` (26 URLs, none legal).
- Blockers: none. Cloudflare in front, no challenge.
- Item fields: title, category (e.g. Scènes), start and end date, time, venue with address, price range, description, organiser links, recurrence data.
- Changes over time: yes (calendar of current events).
- Requests used: 8.

### antoineticketing.com (Antoine Ticketing)

- Slot(s): A (borderline: Next.js with `__NEXT_DATA__`, but server-rendered). URL: https://www.antoineticketing.com/ . Language: English (some French and Arabic titles).
- Colour: YELLOW (robots.txt is not a robots file; the "Terms of Use" document it refers to was not found).
- Static: yes. https://www.antoineticketing.com/events/7838/metel-el-aflem-the-musical-samer-hanna -> 200, 138,836 bytes. After removing the `__NEXT_DATA__` script, 69,978 bytes remain and still contain the title "Metel El Aflem", venue "Théâtre Le Monnot" and dates "Jan 07 - 17 2027". The same data is also in `__NEXT_DATA__` (`"minPrice":{"USD":{"amount":20},"LBP":{"amount":1790000}}`, `"gssp":true`).
- Size and pagination: https://www.antoineticketing.com/events embeds `"totalRows":65,"totalPages":6,"rowsPerPage":12`. Old ids are not served: `/events/3000/x` returns 200 with the homepage title (soft 404). So about 65 event pages plus venue pages (`/venues/N/slug`).
- robots.txt: https://www.antoineticketing.com/robots.txt returns 200 with the site's HTML page (5,514 bytes), not a robots file. `/sitemap.xml` does the same. So there are no robots rules at all.
- Terms: https://www.antoineticketing.com/terms is a ticket purchase policy. It refers to separate "Terms of Use" that I could not find. No sentence about automated access found in the page fetched.
- Blockers: none. Cloudflare in front, no challenge.
- Item fields: title, type (theater...), venue, performance dates and times, minimum price in USD and LBP, sold-out flag, description.
- Changes over time: yes.
- Requests used: 7.

### ihjoz.com

- Slot(s): A; possible C only by numeric id (not verified as linked). URL: https://ihjoz.com/ (www redirects). Languages: English interface; Arabic font loaded; some Arabic content.
- Colour: YELLOW (terms give a personal-use licence and forbid copying or downloading content).
- Static: yes. https://ihjoz.com/events/9465 -> 200, 69,428 bytes. Looked for title, date, venue, price: found ("ROOTED – A Christmas musical created by children", "Sat, December 19, 2026", "Metro Al Madina, Beirut", "$20.00"). Ruby on Rails style pages.
- Size and pagination: `/events/browse?page=N`, 10 events per page; page 2 shows page links 1 to 7, so about 70 listed events. `/events/browse?page=200` returns 200 with 0 events. Item URLs are `/events/<number>`; highest seen on the homepage is 9465, and an old one, https://ihjoz.com/events/3000 , still returns 200 with content. I did not find a list page linking to past events, so thousands of pages exist but would only be reachable by counting ids.
- robots.txt: only a comment line (`# See https://www.robotstxt.org/robotstxt.html ...`); no rules, no Crawl-delay.
- Terms: https://ihjoz.com/platform/terms-of-service-for-users-and-buyers . The licence paragraph allows personal use and excludes copying or downloading; another sentence does not permit copying or distribution for commercial or business use; linking needs written consent. No explicit word about robots or scraping.
- Blockers: none seen. A session cookie is set but not required.
- Item fields: title, date(s), time, venue and city, ticket types with price (USD), tags, description, organiser.
- Changes over time: yes.
- Requests used: 8.

### beiruting.com

- Slot(s): C; borderline B for the listing page. URL: https://www.beiruting.com/ . Language: English.
- Colour: YELLOW (no terms page; content type differs from ticketing sites).
- Static or JS: item pages static. https://www.beiruting.com/events/45055/grand-opening-of-lakkis-jounieh -> 200, 196,702 bytes; "Lakkis" found 303 times; text shows "Opening", "27 November 2026", description. Listing https://www.beiruting.com/events -> 200, 190,998 bytes, is a client-side template: raw HTML contains `{{item.type}} {{item.name}} {{item.date}}` and only one real event link.
- Size: https://www.beiruting.com/sitemap.xml timed out at 30 s after 4,235,257 bytes; the part received holds 23,874 `<loc>` entries of which 21,463 start with `/events`, 1,373 `/places`, 1,028 `/kids`. So this is a lower bound. No list pagination verified (listing is JavaScript).
- robots.txt: `User-agent: Googlebot` / `Disallow: /nogooglebot/` / `User-agent: *` / `Allow: /` / `Sitemap: https://www.beiruting.com/sitemap.xml`. No Crawl-delay.
- Terms: no terms page found; only https://www.beiruting.com/privacy (no sentence on automated access found). Looked at homepage links.
- Blockers: none seen. Cloudflare in front (Rocket Loader script types), no challenge.
- Item fields: title, type (Opening, Theater, ...), date, short description, photo gallery; upcoming events have a "book now" link. No price field seen.
- Changes over time: new events and coverage added (latest item dated 27 November 2026).
- Caveat: most `/events/` pages are photo coverage of past nightlife events, which is not the same kind of record as a ticketed event with price and venue.
- Requests used: 6.

### lebtivity.com

- Slot(s): B. URL: https://www.lebtivity.com/ . Language: English (from the HTML shell).
- Colour: YELLOW (JS confirmed; terms and size unverified).
- JS evidence: https://www.lebtivity.com/ -> 200, 48,832 bytes, body is `<app-root></app-root>` plus Angular bundles (`main.61deeed7e2872abdc958.js`, `runtime...`, `polyfills...`). Only 4 `href` values in the whole page, no event title. `/sitemap.xml` returns the same 48,832-byte shell (no real sitemap). The partially downloaded bundle contains the base URL `https://lebtivity.com/api/` and route strings such as `event/detail` and `event/categories` (seen in the script only; the API was NOT called).
- Size and pagination: unverified. Cannot be measured without executing JavaScript.
- robots.txt: `User-agent: *` / `Disallow: /assets/` / `Disallow: /environments/` / `Disallow: /app/` / several `Allow: /app/public/...html` lines. No rule on event paths, no Crawl-delay. Whether `/api/` is meant to be crawled is not stated.
- Terms: no terms page found; the shell HTML has no links, and a terms route was not visible in the part of the bundle downloaded.
- Blockers: none at HTTP level (200, Apache, no challenge).
- Item fields: unverified (rendered by JavaScript).
- Changes over time: unverified.
- Requests used: 5 (two were partial downloads of the 5.2 MB main bundle, cut by the 30 s limit).

### metromadina.com (Metro Al Madina theatre)

- Slot(s): A. URL: https://metromadina.com/ . Languages: Arabic and English titles.
- Colour: YELLOW (terms page missing only). Single venue.
- Static: yes. https://metromadina.com/event/el-hawa-jnoubi-3-2 -> 200, 143,381 bytes; found title "الهوى جنوبي El Hawa Jnoubi", "Mon, 30 Nov 2026", "Doors Open: 8:15 PM", "Zone C 15.00 USD / person", "Zone D ... Sold Out". WordPress with WooCommerce.
- Size: https://metromadina.com/wp-sitemap-posts-metro_event-1.xml -> 237 event URLs (lastmod from 2026-04-28 to 2026-11-30). List pagination not checked.
- robots.txt: `User-agent: *` / `Disallow: /wp-content/uploads/wc-logs/` / `Disallow: /*?add-to-cart=` / `Disallow: /wp-admin/` / `Allow: /wp-admin/admin-ajax.php` / `Sitemap: https://metromadina.com/wp-sitemap.xml`. No Crawl-delay.
- Terms: no terms page found; looked at homepage and one event page for links containing term, condition, policy, refund.
- Blockers: none.
- Item fields: title (Arabic and English), type, date, duration, doors and show time, zones with price and sold-out state, description.
- Changes over time: yes.
- Requests used: 5.

### institutfrancais-liban.com (Institut français du Liban)

- Slot(s): A. URL: https://institutfrancais-liban.com/ . Language: French.
- Colour: YELLOW (terms page missing only; many listed events are old). Single organiser.
- Static: yes. https://institutfrancais-liban.com/evenement-culturel/concert-dorgue-yves-lafargue/ -> 200, 72,963 bytes; title, date line ("Samedi 25 mars à Assembly Hall, AUB") and description in raw HTML; flagged "Événement passé". WordPress.
- Size: `evenement-culturel-sitemap.xml` 166 URLs (lastmod 2022-02-08 to 2025-11-03); `tribe_events-sitemap.xml` 119 URLs. Total 285 event pages. List pagination not checked.
- robots.txt: `User-agent: *` / `Disallow:` / `Sitemap: https://institutfrancais-liban.com/sitemap_index.xml`. No Crawl-delay.
- Terms: no terms page found; looked for links with mentions, légal, conditions, confidentialité on the homepage.
- Blockers: none.
- Item fields: title, date text, venue, category, description. No price seen on the page fetched.
- Changes over time: slow; newest sitemap date for the main type is one year old.
- Requests used: 6.

### T9: could not verify

- lebtivity.com: number of events, URL pattern of event pages, terms. Needs a headless browser.
- ihjoz.com: whether past events (ids below about 9,300) are linked from any page. Only id counting was tested (one id).
- antoineticketing.com: the "Terms of Use" document mentioned on `/terms`.
- beiruting.com: full sitemap size (download cut at 30 s) and how upcoming events differ from coverage pages.
- agendaculturel.com: English pages and any archive of past events.

### T9: rejected quickly

- beirut.platinumlist.net: RED. Request was redirected 31 times to `queue.platinumlist.net/?c=platinumlist&e=protectallsite...` (queue / bot protection). Also not a Lebanese company.
- ticketing.virginmegastore.me: 522 on homepage and robots.txt (origin down).
- presella.com and www.presella.com: TLS certificate does not match the host name (curl error 60). Not fetched further.
- beirut.com: WordPress news and lifestyle articles ("50 Christmas events ..."), not one page per event.
- lebanontraveler.com: magazine articles; agenda category showed only 2 pages.
- sursock.museum: one museum; `/calendar` has 30 content links and 2 pages. Too small. Drupal, static, robots fine.
- beirutartcenter.org, darelnimer.org: single venues, small; only homepage and robots.txt fetched (both 200). Not screened further.

---

## T12 "books"

### Summary per slot

| Slot | Best candidate | Colour | Why |
|---|---|---|---|
| A (static) | neelwafurat.com | GREEN | no robots.txt (404), policy page read, book page static with price, publisher, ISBN |
| A (static), also | dar-alfarabi.com | GREEN | robots empty `Disallow:`, "terms" page is about manuscripts only, product page static with price, ISBN, stock |
| A (static), runners-up | halabibookshop.com, daraladab.net | YELLOW | static confirmed; terms page missing only |
| B (JavaScript) | none found | - | every Lebanese bookshop that answered serves its catalogue as server-side HTML. kotobli.com (a likely JS site) returned 526 |
| C (500+ pages) | neelwafurat.com | GREEN | one subject alone (novels) has 1,171 list pages of 60 books; last page fetched |
| C, also | halabibookshop.com | YELLOW (terms page missing only) | `/shop/page/600` works, 20 products per page; sitemap lists 13,062 `/shop` URLs |

Overall for T12: slots A and C are strong and the data is homogeneous (title, author, publisher, ISBN, price in USD, availability). Slot B is the problem: no JavaScript-rendered Lebanese bookshop was found in this round.

### neelwafurat.com (Neel wa Furat, Beirut)

- Slot(s): A and C. URL: https://www.neelwafurat.com/ . Language: Arabic interface; Arabic and English books (`engallsubjects.aspx`).
- Colour: GREEN.
- Static: yes. https://www.neelwafurat.com/itempage.aspx?id=lbb440071-443370&search=books -> 200, 277,142 bytes. Found title "مصنع السحاب", author "حامد عبد الصمد", publisher "دار التنوير", publication date 15/05/2026, pages 256, ISBN 9786144723111, prices "10.00$", "8.50$". ASP.NET, server-rendered.
- Size and pagination: `browse1.aspx?search=books&ddmSubject=10&orderby=rdate&dir=desc&subcat=01&Page=N`, 60 books per page. Page 1 links to `Page=1171`; I fetched `Page=1171` -> 200 with 60 item links. So about 70,000 item pages in this one subcategory (subject 10, subcat 01, novels). Other subjects not counted.
- robots.txt: https://www.neelwafurat.com/robots.txt -> 404 (IIS error page). No rules, no Crawl-delay.
- Terms: https://www.neelwafurat.com/prequirements.aspx ("سياسة الشركة"). Contains terms and conditions (Lebanese law), payment and privacy policy. No sentence about automated access, robots or copying found.
- Blockers: none. A session cookie is set but not needed. The About page says the company is based in Beirut.
- Item fields: title, author, publisher, publication date, pages, volumes, ISBN, list price and discounted price in USD, description, format (paper / e-book).
- Changes over time: yes (new releases ordered by date, discounts).
- Note: crawl URLs carry query strings; item ids look like `lbb<digits>-<digits>` (Lebanon store) and `egb...` (Egypt store).
- Requests used: 10.

### halabibookshop.com (Halabi Bookshop, Beirut)

- Slot(s): A and C. URL: https://www.halabibookshop.com/ . Languages: English interface with `/ar`; Arabic, English and French books.
- Colour: YELLOW (terms page missing only; every other check passed).
- Static: yes. https://www.halabibookshop.com/shop/a-political-economy-of-lebanon-1948-2002-114508 -> 200, 55,869 bytes. Found "Author: Toufic K. Gaspard", "Publisher: Brill", "ISBN: 9789004132597", "Format: Hard Cover", "$ 254.00", "Not Available For Sale". Odoo e-commerce (generator meta tag "Odoo"), schema.org microdata.
- Size and pagination: `/shop/page/N`, 20 products per page. https://www.halabibookshop.com/shop/page/600 -> 200 with 20 products and pager links up to 602. Sitemap https://www.halabibookshop.com/sitemap.xml has 13,111 `<loc>`, 13,062 under `/shop` (products and categories).
- robots.txt: `User-agent: *` / `Sitemap: http://www.halabibookshop.com/sitemap.xml` / `User-agent: *` / `Allow: /social_instagram/`. No Disallow, no Crawl-delay.
- Terms: no terms page found; looked at homepage and footer of a product page (the "Exchange & Refund" footer link points to `#`).
- Blockers: none. `/web/login` exists but the shop is public.
- Item fields: title, author, publisher, ISBN, series, format, age range, price (USD), availability, description, category.
- Changes over time: yes (stock state, new arrivals on first pages).
- Note: product links in listings carry `?page=N`; strip it to get the canonical URL.
- Requests used: 6.

### dar-alfarabi.com (Dar Al-Farabi, publisher)

- Slot(s): A; C by sitemap. URL: https://dar-alfarabi.com/ . Language: Arabic.
- Colour: GREEN for A; YELLOW for C (count partly estimated, list pagination not fetched).
- Static: yes. https://dar-alfarabi.com/book/%d8%a7%d9%84%d9%88%d9%84%d8%a7%d9%8a%d8%a9-%d9%88%d8%a7%d9%84%d9%85%d8%ac%d8%aa%d9%85%d8%b9/ -> 200, 196,888 bytes. Title "الولاية والمجتمع"; JSON-LD has `"price":"20.00`, `"availability":"http:\/\/schema.org\/InStock`, `"sku":"978-9953-71-182-8`. WordPress with WooCommerce.
- Size: https://dar-alfarabi.com/sitemap_index.xml lists `product-sitemap.xml`, `product-sitemap2.xml`, `product-sitemap3.xml`. I fetched the third: 799 URLs. If the first two are full (usually 1,000 each) the total is about 2,800: this part is an estimate, unverified. `/shop/` returns 404; the listing URL was not identified.
- robots.txt: `User-agent: *` / `Disallow:` / `Sitemap: https://dar-alfarabi.com/sitemap_index.xml`. No Crawl-delay.
- Terms: https://dar-alfarabi.com/terms-conditions/ ("شروط التعامل") describes how authors submit manuscripts. Nothing about using the website.
- Blockers: none.
- Item fields: title, author, ISBN, price (USD), stock state, edition, cover type, pages, date, translator (attribute sitemaps `pa_isbn`, `pa_book-author`, `pa_الطبعة`, `pa_عدد-الصفحات` exist).
- Changes over time: yes (new titles, stock).
- Requests used: 7 (one extra call failed locally with an empty URL and reached no server).

### daralsaqi.com (Dar al Saqi, publisher)

- Slot(s): A and C. URL: https://daralsaqi.com/ . Language: Arabic (`/ar/`).
- Colour: YELLOW (terms forbid copying, reproducing or downloading site material).
- Static: yes. https://daralsaqi.com/book/9786140323797 -> 200, 78,763 bytes. Found title "رسائل الأمير عبد القادر الجزائري", "السعر : 15.00 $", category, number 9786140323797, year 2026, pages 280, size. PHP (CodeIgniter).
- Size and pagination: `https://daralsaqi.com/books?pagination=on&per_page=<offset>` in steps of 25. The first page links to offset 1100 as page 45; I fetched offset 1100 -> 200 (pager shows 43, 44). So about 45 list pages and about 1,100 to 1,125 book pages.
- robots.txt: https://daralsaqi.com/robots.txt -> 404. No rules.
- Terms: https://daralsaqi.com/policy/index/3 ("الأحكام والشروط"). The intellectual property clause says users may not copy, reproduce, download, publish or distribute any material from the site. No word about robots.
- Blockers: none.
- Item fields: title, author, price (USD), category, ISBN-like deposit number, format, year, pages, dimensions, description. Price lists also exist as PDF on `/catalogue`.
- Changes over time: yes but slow (publisher catalogue).
- Requests used: 10.

### daraladab.net (Dar Al Adab, publisher)

- Slot(s): A. URL: https://www.daraladab.net/ . Language: Arabic.
- Colour: YELLOW (terms page missing only; size not measured).
- Static: yes. https://daraladab.net/book.php?id=1071 -> 200, 55,540 bytes. Found cover type, pages 655, "السعر: 20.00$", size, weight, release date. The `<title>` is the generic site name, so the book title must be read from the body.
- Size and pagination: `category.php?id=3&page=N`, 34 book links on page 1, highest page link 10 for category 3 (about 300 books there). 16 category ids on the homepage. Total not measured.
- robots.txt: https://www.daraladab.net/robots.txt -> 200, 1,248 bytes, contains only comment lines (Cloudflare content-signal text); no directives.
- Terms: no terms page found; looked at homepage links.
- Blockers: none. Links on the site use `http://`, which redirects to `https://`.
- Item fields: title, author, category, cover type, pages, price (USD), size, weight, release date.
- Changes over time: slow.
- Requests used: 4.

### antoineonline.com (Librairie Antoine)

- Slot(s): would be A and C. URL: https://www.antoineonline.com/intr/en/ . Languages: English, French, Arabic (three sitemaps).
- Colour: RED.
- Reason: https://www.antoineonline.com/intr/en/books.html -> `HTTP/1.1 403 Maintenance` (Varnish, "Error 54113") for our client. In addition robots.txt has `Disallow: *?*=*`, which blocks every paginated or filtered listing URL, and the terms forbid reproducing, duplicating, copying or exploiting any portion of the service without written permission.
- What did work: homepage 200 (690,958 bytes); product page https://www.antoineonline.com/intr/en/p/Le%20Tarot%20de%20Thot-NC/9782382971482 -> 200, 231,886 bytes, static, with `itemprop="price" content="35.14"`, `priceCurrency USD`, `availability PreOrder`, EAN, publisher, language. Sitemap index https://www.antoineonline.com/media/sitemap/sitemap_intr_en.xml lists 11 files; file 11 is 8.1 MB (download cut at 30 s, 767 URLs in the first 212 KB), so the catalogue is very large.
- robots.txt (other lines): `Disallow: */catalogsearch/`, `Disallow: /media/`, `Allow: /media/sitemap/`, `Disallow: /*.php$`. No Crawl-delay.
- Terms: https://www.antoineonline.com/intr/en/termsandconditions/ .
- Requests used: 7.

### librairiestephan.com (Librairie Stephan)

- Slot(s): would be A and C. URL: https://librairiestephan.com/fr/ . Languages: French, Arabic (`/ar/`).
- Colour: RED.
- Reason: https://librairiestephan.com/fr/categories/ -> 403 with `Cf-Mitigated: challenge` and a "Just a moment..." page.
- What did work: homepage 200; book page https://librairiestephan.com/fr/livre/nouveau-livre-19437/ -> 200, 36,171 bytes, static title, EAN 9781399419437 and "45,00 $", but availability shows "Vérification de la disponibilité…" (filled later by htmx). Sitemap index lists `sitemap-livres.xml` pages 1 to at least 21; page 21 is 12.6 MB.
- robots.txt: `User-agent: *` / `Allow: /` / `Disallow: /*/recherche/` / `Disallow: /api/` ...; `Crawl-delay: 20` only for AhrefsBot, SemrushBot, MJ12bot, DotBot, DataForSeoBot.
- Requests used: 7.

### T12: could not verify

- Slot B: no JavaScript-rendered candidate. kotobli.com and www.kotobli.com both returned 526 (origin TLS error at Cloudflare) for homepage and robots.txt, so nothing is known about it.
- dar-alfarabi.com: exact product count (two of three product sitemaps not fetched) and the listing URL.
- daraladab.net: total number of books.
- neelwafurat.com: total catalogue size beyond one subcategory; whether English books use the same page template.
- halabibookshop.com: how many of the 13,062 `/shop` sitemap URLs are books rather than gifts or stationery (categories for both exist).

### T12: rejected quickly

- hachette-antoine.com: RED. Homepage -> 403 Forbidden for our client (robots.txt itself was 200 and allows `/`).
- alfurat.com: RED. Homepage and robots.txt -> 403, `Cf-Mitigated: challenge`, "Just a moment...".
- darelmachreq.com: RED. Homepage -> 403, `Cf-Mitigated: challenge`.
- maliks.com: Shopify, static, but mostly stationery and gifts; `collections/general-books` showed page links only up to 4. Terms page exists (`/policies/terms-of-service`), not read in depth.
- ishtari.com: general marketplace (Next.js with `__NEXT_DATA__`), not a bookshop; robots.txt has `Disallow: /*?*page=`; `/category/books` returned a page with an empty title.
- shop.wakilni.com: general marketplace (WooCommerce) with a books category; not screened further.
- arabicbookshop.net: static ASP catalogue, robots allows catalogue paths; only homepage and robots fetched. Could be a spare slot A/C candidate.
- samirediteur.com: school-book publisher; only homepage and robots fetched.
- al-ilmiyah.com: homepage 200, robots.txt 404; not screened further.
- rimalbooks.com: Shopify; only homepage fetched; not confirmed Lebanese.
- virginmegastore.com.lb: homepage 200 with 0 bytes; robots.txt 404.
- tamyras.com: domain now redirects to an unrelated gambling site.
- Did not resolve (DNS): malikslb.com, daraladab.com, librairieorientale.com.lb, librairieorientale.com, allprints.com.lb, daraljadeed.com, daronboz.com, darkalimat.com, barzakhbeirut.com, bookoutletlb.com, thelittlebookshoplb.com, dma-books.com, arabdiffusion.com (these host names were guesses).
- TLS or connection errors: asp.com.lb (connection reset), ldlp.com (certificate mismatch), tpbooksonline.com (certificate revoked), snoubarbayrout.com (TLS error), daraltanweer.com (526), aaliyasbooks.com (404).

---

## Every fetch made

Columns: site tag, URL requested, HTTP status (000 = no HTTP response), bytes received, time (UTC), curl error if any
(6 = DNS, 28 = 30 s timeout with partial body, 35 = TLS/connection, 60 = certificate).
Tags: `tbo` = ticketingboxoffice.com, `agenda` = agendaculturel.com, `antoinetix` = antoineticketing.com, `antoine` = antoineonline.com,
`neel` = neelwafurat.com, `saqi` = daralsaqi.com, `farabi` = dar-alfarabi.com, `adab2` = daraladab.net, `ifl` = institutfrancais-liban.com,
`metro` = metromadina.com, `maliks2` = maliks.com, `kotobli2` = www.kotobli.com.

| Site | URL | Status | Bytes | Time (UTC) | Note |
|---|---|---|---|---|---|
| aaliya | https://www.aaliyasbooks.com | 404 | 634 | 2026-11-30T21:12:30Z | |
| adab | https://daraladab.com | 000 | 0 | 2026-11-30T20:57:28Z | curl error 6 |
| adab | https://daraladab.com/robots.txt | 000 | 0 | 2026-11-30T20:57:30Z | curl error 6 |
| adab2 | https://www.daraladab.net | 200 | 196166 | 2026-11-30T21:07:05Z | |
| adab2 | https://www.daraladab.net/robots.txt | 200 | 1248 | 2026-11-30T21:07:12Z | |
| adab2 | http://daraladab.net/book.php?id=1071 | 200 | 55540 | 2026-11-30T21:08:21Z | |
| adab2 | http://daraladab.net/category.php?id=3 | 200 | 82238 | 2026-11-30T21:08:29Z | |
| agenda | https://www.agendaculturel.com | 200 | 741901 | 2026-11-30T20:57:27Z | |
| agenda | https://www.agendaculturel.com/robots.txt | 200 | 2676 | 2026-11-30T20:57:40Z | |
| agenda | https://agendaculturel.com/events | 200 | 839213 | 2026-11-30T20:59:01Z | |
| agenda | https://agendaculturel.com/events/allah-yestor | 200 | 154488 | 2026-11-30T20:59:13Z | |
| agenda | https://agendaculturel.com/sitemap.xml | 200 | 12451 | 2026-11-30T20:59:19Z | |
| agenda | https://agendaculturel.com/about | 200 | 32981 | 2026-11-30T20:59:21Z | |
| agenda | https://agendaculturel.com/events?page=10 | 200 | 671331 | 2026-11-30T21:01:24Z | |
| agenda | https://agendaculturel.com/events?page=40 | 200 | 658063 | 2026-11-30T21:01:34Z | |
| alfurat | https://www.alfurat.com | 403 | 5437 | 2026-11-30T21:05:07Z | |
| alfurat | https://www.alfurat.com/robots.txt | 403 | 5488 | 2026-11-30T21:05:14Z | |
| allprints | https://www.allprints.com.lb | 000 | 0 | 2026-11-30T21:05:07Z | curl error 6 |
| allprints | https://www.allprints.com.lb/robots.txt | 000 | 0 | 2026-11-30T21:05:10Z | curl error 6 |
| antoine | https://www.antoineonline.com | 200 | 690958 | 2026-11-30T20:57:28Z | |
| antoine | https://www.antoineonline.com/robots.txt | 200 | 1838 | 2026-11-30T20:57:47Z | |
| antoine | https://www.antoineonline.com/intr/en/termsandconditions/ | 200 | 234549 | 2026-11-30T21:01:24Z | |
| antoine | https://www.antoineonline.com/intr/en/books.html | 403 | 425 | 2026-11-30T21:01:36Z | |
| antoine | https://www.antoineonline.com/media/sitemap/sitemap_intr_en.xml | 200 | 1784 | 2026-11-30T21:06:03Z | |
| antoine | https://www.antoineonline.com/intr/en/media/sitemap/sitemap_intr_en-13-11.xml | 200 | 212233 | 2026-11-30T21:08:21Z | curl error 28 |
| antoine | https://www.antoineonline.com/intr/en/p/Le%20Tarot%20de%20Thot-NC/9782382971482 | 200 | 231886 | 2026-11-30T21:11:34Z | |
| antoinetix | https://www.antoineticketing.com | 200 | 668882 | 2026-11-30T20:57:27Z | |
| antoinetix | https://www.antoineticketing.com/robots.txt | 200 | 5514 | 2026-11-30T20:57:39Z | |
| antoinetix | https://www.antoineticketing.com/events/7838/metel-el-aflem-the-musical-samer-hanna | 200 | 138836 | 2026-11-30T20:59:01Z | |
| antoinetix | https://www.antoineticketing.com/sitemap.xml | 200 | 5515 | 2026-11-30T20:59:07Z | |
| antoinetix | https://www.antoineticketing.com/events/3000/x | 200 | 5404 | 2026-11-30T21:01:24Z | |
| antoinetix | https://www.antoineticketing.com/terms | 200 | 13135 | 2026-11-30T21:01:29Z | |
| antoinetix | https://www.antoineticketing.com/events | 200 | 284225 | 2026-11-30T21:01:32Z | |
| arabicbookshop | https://www.arabicbookshop.net | 200 | 193868 | 2026-11-30T21:07:05Z | |
| arabicbookshop | https://www.arabicbookshop.net/robots.txt | 200 | 790 | 2026-11-30T21:07:28Z | |
| asp | https://www.asp.com.lb | 000 | 0 | 2026-11-30T20:57:28Z | curl error 35 |
| asp | https://www.asp.com.lb/robots.txt | 000 | 0 | 2026-11-30T20:57:31Z | curl error 35 |
| aspbooks | https://www.aspbooks.com | 200 | 53091 | 2026-11-30T21:07:05Z | |
| aspbooks | https://www.aspbooks.com/robots.txt | 404 | 1245 | 2026-11-30T21:07:12Z | |
| bac | https://beirutartcenter.org | 200 | 157983 | 2026-11-30T21:05:07Z | |
| bac | https://beirutartcenter.org/robots.txt | 200 | 322 | 2026-11-30T21:05:18Z | |
| barzakh | https://www.barzakhbeirut.com | 000 | 0 | 2026-11-30T21:12:30Z | curl error 6 |
| beirutcom | https://www.beirut.com | 200 | 212756 | 2026-11-30T20:57:28Z | |
| beirutcom | https://www.beirut.com/robots.txt | 200 | 268 | 2026-11-30T20:57:34Z | |
| beiruting | https://www.beiruting.com | 200 | 620751 | 2026-11-30T21:07:05Z | |
| beiruting | https://www.beiruting.com/robots.txt | 200 | 123 | 2026-11-30T21:07:10Z | |
| beiruting | https://www.beiruting.com/events | 200 | 190998 | 2026-11-30T21:08:21Z | |
| beiruting | https://www.beiruting.com/events/45055/grand-opening-of-lakkis-jounieh | 200 | 196702 | 2026-11-30T21:08:28Z | |
| beiruting | https://www.beiruting.com/sitemap.xml | 200 | 4235257 | 2026-11-30T21:08:31Z | curl error 28 |
| beiruting | https://www.beiruting.com/privacy | 200 | 49227 | 2026-11-30T21:09:03Z | |
| bookoutlet | https://www.bookoutletlb.com | 000 | 0 | 2026-11-30T21:12:31Z | curl error 6 |
| bookpoint | https://www.tpbooksonline.com | 000 | 0 | 2026-11-30T21:07:05Z | curl error 35 |
| bookpoint | https://www.tpbooksonline.com/robots.txt | 000 | 0 | 2026-11-30T21:07:09Z | curl error 35 |
| dma | https://www.dma-books.com | 000 | 0 | 2026-11-30T21:12:31Z | curl error 6 |
| farabi | https://www.dar-alfarabi.com | 200 | 220885 | 2026-11-30T21:05:07Z | |
| farabi | https://www.dar-alfarabi.com/robots.txt | 200 | 174 | 2026-11-30T21:05:25Z | |
| farabi | https://dar-alfarabi.com/terms-conditions/ | 200 | 153356 | 2026-11-30T21:06:03Z | |
| farabi | https://dar-alfarabi.com/sitemap_index.xml | 200 | 2915 | 2026-11-30T21:06:11Z | |
| farabi | https://dar-alfarabi.com/shop/ | 404 | 149419 | 2026-11-30T21:06:15Z | |
| farabi | https://dar-alfarabi.com/product-sitemap3.xml | 200 | 269254 | 2026-11-30T21:08:21Z | |
| farabi | https://dar-alfarabi.com/book/%d8%a7%d9%84%d9%88%d9%84%d8%a7%d9%8a%d8%a9-%d9%88%d8%a7%d9%84%d9%85%d8%ac%d8%aa%d9%85%d8%b9/ | 200 | 196888 | 2026-11-30T21:12:31Z | |
| hachette | https://www.hachette-antoine.com | 403 | 103 | 2026-11-30T20:57:28Z | |
| hachette | https://www.hachette-antoine.com/robots.txt | 200 | 2865 | 2026-11-30T20:57:33Z | |
| halabi | https://www.halabibookshop.com | 200 | 60973 | 2026-11-30T21:05:07Z | |
| halabi | https://www.halabibookshop.com/robots.txt | 200 | 156 | 2026-11-30T21:05:16Z | |
| halabi | https://www.halabibookshop.com/sitemap.xml | 200 | 1312001 | 2026-11-30T21:06:03Z | |
| halabi | https://www.halabibookshop.com/shop/page/2 | 200 | 214343 | 2026-11-30T21:08:21Z | |
| halabi | https://www.halabibookshop.com/shop/a-political-economy-of-lebanon-1948-2002-114508 | 200 | 55869 | 2026-11-30T21:08:30Z | |
| halabi | https://www.halabibookshop.com/shop/page/600 | 200 | 214081 | 2026-11-30T21:11:34Z | |
| ifl | https://www.institutfrancais-liban.com | 200 | 560349 | 2026-11-30T21:05:07Z | |
| ifl | https://www.institutfrancais-liban.com/robots.txt | 200 | 184 | 2026-11-30T21:05:22Z | |
| ifl | https://institutfrancais-liban.com/sitemap_index.xml | 200 | 3704 | 2026-11-30T21:06:03Z | |
| ifl | https://institutfrancais-liban.com/tribe_events-sitemap.xml | 200 | 59241 | 2026-11-30T21:08:21Z | |
| ifl | https://institutfrancais-liban.com/evenement-culturel-sitemap.xml | 200 | 71946 | 2026-11-30T21:08:26Z | |
| ifl | https://institutfrancais-liban.com/evenement-culturel/concert-dorgue-yves-lafargue/ | 200 | 72963 | 2026-11-30T21:13:52Z | |
| ihjoz | https://www.ihjoz.com | 200 | 239870 | 2026-11-30T20:57:27Z | |
| ihjoz | https://www.ihjoz.com/robots.txt | 200 | 99 | 2026-11-30T20:57:32Z | |
| ihjoz | https://ihjoz.com/platform/terms-of-service-for-users-and-buyers | 200 | 80509 | 2026-11-30T20:59:01Z | |
| ihjoz | https://ihjoz.com/events/browse | 200 | 73476 | 2026-11-30T20:59:05Z | |
| ihjoz | https://ihjoz.com/events/9465 | 200 | 69428 | 2026-11-30T20:59:09Z | |
| ihjoz | https://ihjoz.com/events/3000 | 200 | 58373 | 2026-11-30T20:59:13Z | |
| ihjoz | https://ihjoz.com/events/browse?page=2 | 200 | 75911 | 2026-11-30T21:01:24Z | |
| ihjoz | https://ihjoz.com/events/browse?page=200 | 200 | 50574 | 2026-11-30T21:01:31Z | |
| ilmiyah | https://www.al-ilmiyah.com | 200 | 289380 | 2026-11-30T21:05:07Z | |
| ilmiyah | https://www.al-ilmiyah.com/robots.txt | 404 | 196 | 2026-11-30T21:05:34Z | |
| ishtari | https://www.ishtari.com | 200 | 200857 | 2026-11-30T21:07:05Z | |
| ishtari | https://www.ishtari.com/robots.txt | 200 | 922 | 2026-11-30T21:07:12Z | |
| ishtari | https://www.ishtari.com/category/books | 200 | 23138 | 2026-11-30T21:11:34Z | |
| jadeed | https://www.daraljadeed.com | 000 | 0 | 2026-11-30T21:07:06Z | curl error 6 |
| jadeed | https://www.daraljadeed.com/robots.txt | 000 | 0 | 2026-11-30T21:07:08Z | curl error 6 |
| kalimat | https://www.darkalimat.com | 000 | 0 | 2026-11-30T21:12:30Z | curl error 6 |
| kotobli | https://kotobli.com | 526 | 16 | 2026-11-30T20:57:28Z | |
| kotobli | https://kotobli.com/robots.txt | 526 | 16 | 2026-11-30T20:57:31Z | |
| kotobli2 | https://www.kotobli.com | 526 | 16 | 2026-11-30T21:05:08Z | |
| kotobli2 | https://www.kotobli.com/robots.txt | 526 | 16 | 2026-11-30T21:05:11Z | |
| ldlp | https://www.ldlp.com | 000 | 0 | 2026-11-30T21:05:07Z | curl error 60 |
| ldlp | https://www.ldlp.com/robots.txt | 000 | 0 | 2026-11-30T21:05:19Z | curl error 60 |
| lebtivity | https://www.lebtivity.com | 200 | 48832 | 2026-11-30T20:57:27Z | |
| lebtivity | https://www.lebtivity.com/robots.txt | 200 | 788 | 2026-11-30T20:57:32Z | |
| lebtivity | https://www.lebtivity.com/sitemap.xml | 200 | 48832 | 2026-11-30T20:59:01Z | |
| lebtivity | https://www.lebtivity.com/main.61deeed7e2872abdc958.js | 200 | 262144 | 2026-11-30T20:59:10Z | curl error 28 |
| lebtivity | https://www.lebtivity.com/main.61deeed7e2872abdc958.js | 200 | 1884160 | 2026-11-30T21:09:04Z | curl error 28 |
| lebtrav | https://www.lebanontraveler.com | 200 | 309554 | 2026-11-30T21:05:07Z | |
| lebtrav | https://www.lebanontraveler.com/robots.txt | 200 | 1835 | 2026-11-30T21:05:30Z | |
| lebtrav | https://www.lebanontraveler.com/en/magazine/category/agenda/ | 200 | 314609 | 2026-11-30T21:11:34Z | |
| littlebs | https://www.thelittlebookshoplb.com | 000 | 0 | 2026-11-30T21:12:30Z | curl error 6 |
| machreq | https://www.darelmachreq.com | 403 | 5570 | 2026-11-30T21:05:07Z | |
| machreq | https://www.darelmachreq.com/robots.txt | 404 | 355 | 2026-11-30T21:05:25Z | |
| maliks | https://www.malikslb.com | 000 | 0 | 2026-11-30T20:57:28Z | curl error 6 |
| maliks | https://www.malikslb.com/robots.txt | 000 | 0 | 2026-11-30T20:57:31Z | curl error 6 |
| maliks2 | https://www.maliks.com | 200 | 911758 | 2026-11-30T21:07:05Z | |
| maliks2 | https://www.maliks.com/robots.txt | 200 | 3668 | 2026-11-30T21:07:18Z | |
| maliks2 | https://maliks.com/collections/general-books | 200 | 388551 | 2026-11-30T21:12:53Z | |
| maliks2 | https://maliks.com/policies/terms-of-service | 200 | 379036 | 2026-11-30T21:12:57Z | |
| maliks2 | https://maliks.com/collections/general-books?page=50 | 200 | 368479 | 2026-11-30T21:13:03Z | |
| metro | https://www.metromadina.com | 200 | 189220 | 2026-11-30T21:05:07Z | |
| metro | https://www.metromadina.com/robots.txt | 200 | 318 | 2026-11-30T21:05:29Z | |
| metro | https://metromadina.com/wp-sitemap.xml | 200 | 821 | 2026-11-30T21:06:03Z | |
| metro | https://metromadina.com/wp-sitemap-posts-metro_event-1.xml | 200 | 38413 | 2026-11-30T21:08:21Z | |
| metro | https://metromadina.com/event/el-hawa-jnoubi-3-2 | 200 | 143381 | 2026-11-30T21:08:28Z | |
| nasher | https://www.arabdiffusion.com | 000 | 0 | 2026-11-30T21:12:31Z | curl error 6 |
| neel | https://www.neelwafurat.com | 200 | 172952 | 2026-11-30T20:57:28Z | |
| neel | https://www.neelwafurat.com/robots.txt | 404 | 1245 | 2026-11-30T20:57:38Z | |
| neel | https://www.neelwafurat.com/itempage.aspx?id=lbb440071-443370&search=books | 200 | 277142 | 2026-11-30T21:01:24Z | |
| neel | https://www.neelwafurat.com/help/help.aspx?search=books | 200 | 140770 | 2026-11-30T21:01:46Z | |
| neel | https://www.neelwafurat.com/products2.aspx?catcode=21&subcat=05 | 200 | 298651 | 2026-11-30T21:01:50Z | |
| neel | https://www.neelwafurat.com/publishers.aspx | 200 | 119317 | 2026-11-30T21:01:58Z | |
| neel | https://www.neelwafurat.com/browse1.aspx?ddmsubject=10&subcat=01&search=books | 200 | 177325 | 2026-11-30T21:06:03Z | |
| neel | https://www.neelwafurat.com/about.aspx?search= | 200 | 113253 | 2026-11-30T21:06:12Z | |
| neel | https://www.neelwafurat.com/prequirements.aspx | 200 | 119433 | 2026-11-30T21:11:34Z | |
| neel | https://www.neelwafurat.com/browse1.aspx?search=books&ddmSubject=10&orderby=rdate&dir=desc&subcat=01&Page=1171 | 200 | 178375 | 2026-11-30T21:11:39Z | |
| nimer | https://www.darelnimer.org | 200 | 151022 | 2026-11-30T21:05:07Z | |
| nimer | https://www.darelnimer.org/robots.txt | 200 | 1509 | 2026-11-30T21:05:26Z | |
| onboz | https://www.daronboz.com | 000 | 0 | 2026-11-30T21:12:30Z | curl error 6 |
| orientale | https://www.librairieorientale.com.lb | 000 | 0 | 2026-11-30T20:57:28Z | curl error 6 |
| orientale | https://www.librairieorientale.com.lb/robots.txt | 000 | 0 | 2026-11-30T20:57:30Z | curl error 6 |
| orientale2 | https://www.librairieorientale.com | 000 | 0 | 2026-11-30T21:07:05Z | curl error 6 |
| orientale2 | https://www.librairieorientale.com/robots.txt | 000 | 0 | 2026-11-30T21:07:08Z | curl error 6 |
| platinum | https://beirut.platinumlist.net | 200 | 38532 | 2026-11-30T21:07:05Z | |
| platinum | https://beirut.platinumlist.net/robots.txt | 200 | 1648 | 2026-11-30T21:07:16Z | |
| presella | https://www.presella.com | 000 | 0 | 2026-11-30T21:05:07Z | curl error 60 |
| presella | https://www.presella.com/robots.txt | 000 | 0 | 2026-11-30T21:05:15Z | curl error 60 |
| presella | https://presella.com/ | 000 | 0 | 2026-11-30T21:06:03Z | curl error 60 |
| presella | https://presella.com/robots.txt | 000 | 0 | 2026-11-30T21:06:08Z | curl error 60 |
| rimal | https://www.rimalbooks.com | 200 | 543742 | 2026-11-30T21:12:30Z | |
| samir | https://www.samirediteur.com | 200 | 15207 | 2026-11-30T21:05:07Z | |
| samir | https://www.samirediteur.com/robots.txt | 200 | 775 | 2026-11-30T21:05:24Z | |
| saqi | https://daralsaqi.com | 200 | 113683 | 2026-11-30T20:57:28Z | |
| saqi | https://daralsaqi.com/robots.txt | 404 | 2970 | 2026-11-30T20:57:37Z | |
| saqi | https://daralsaqi.com/book/9786140323797 | 200 | 78763 | 2026-11-30T21:01:24Z | |
| saqi | https://daralsaqi.com/policy/index/3 | 200 | 111874 | 2026-11-30T21:01:32Z | |
| saqi | https://daralsaqi.com/policy/index/5 | 200 | 84178 | 2026-11-30T21:01:36Z | |
| saqi | https://daralsaqi.com/policy/index/6 | 200 | 86926 | 2026-11-30T21:01:40Z | |
| saqi | https://daralsaqi.com/catalogue | 200 | 68554 | 2026-11-30T21:01:45Z | |
| saqi | https://daralsaqi.com/books/sections/1 | 200 | 100265 | 2026-11-30T21:01:48Z | |
| saqi | https://daralsaqi.com/books | 200 | 104095 | 2026-11-30T21:06:03Z | |
| saqi | https://daralsaqi.com/books?pagination=on&per_page=1100 | 200 | 99432 | 2026-11-30T21:08:21Z | |
| snoubar | https://www.snoubarbayrout.com | 000 | 0 | 2026-11-30T21:12:30Z | curl error 35 |
| stephan | https://www.librairiestephan.com | 301 | 0 | 2026-11-30T21:05:08Z | curl error 56 |
| stephan | https://www.librairiestephan.com/robots.txt | 200 | 761 | 2026-11-30T21:05:34Z | |
| stephan | https://librairiestephan.com/ | 200 | 164606 | 2026-11-30T21:06:03Z | |
| stephan | https://librairiestephan.com/sitemap.xml | 200 | 4522 | 2026-11-30T21:06:07Z | |
| stephan | https://librairiestephan.com/sitemap-livres.xml?p=21 | 200 | 2392080 | 2026-11-30T21:08:21Z | curl error 28 |
| stephan | https://librairiestephan.com/fr/livre/nouveau-livre-19437/ | 200 | 36171 | 2026-11-30T21:08:54Z | |
| stephan | https://librairiestephan.com/fr/categories/ | 403 | 5612 | 2026-11-30T21:11:34Z | |
| sursock | https://sursock.museum | 200 | 129434 | 2026-11-30T21:05:07Z | |
| sursock | https://sursock.museum/robots.txt | 200 | 2192 | 2026-11-30T21:05:12Z | |
| sursock | https://sursock.museum/calendar | 200 | 115669 | 2026-11-30T21:11:34Z | |
| tamyras | https://www.tamyras.com | 200 | 350655 | 2026-11-30T21:12:30Z | |
| tanweer | https://www.daraltanweer.com | 526 | 16 | 2026-11-30T21:12:30Z | |
| tbo | https://www.ticketingboxoffice.com | 200 | 268790 | 2026-11-30T20:57:27Z | |
| tbo | https://www.ticketingboxoffice.com/robots.txt | 200 | 226 | 2026-11-30T20:57:37Z | |
| tbo | https://www.ticketingboxoffice.com/sitemap.xml | 200 | 267733 | 2026-11-30T20:59:01Z | |
| tbo | https://www.ticketingboxoffice.com/terms-conditions/en | 200 | 89434 | 2026-11-30T20:59:07Z | |
| tbo | https://www.ticketingboxoffice.com/kadim-al-shir-tickets/event/23388/en | 200 | 918596 | 2026-11-30T20:59:10Z | |
| virginlb | https://www.virginmegastore.com.lb | 200 | 0 | 2026-11-30T21:05:07Z | |
| virginlb | https://www.virginmegastore.com.lb/robots.txt | 404 | 315 | 2026-11-30T21:05:22Z | |
| virgintix | https://ticketing.virginmegastore.me | 522 | 16 | 2026-11-30T20:57:28Z | |
| virgintix | https://ticketing.virginmegastore.me/robots.txt | 522 | 16 | 2026-11-30T20:57:51Z | |
| wakilni | https://shop.wakilni.com | 200 | 579421 | 2026-11-30T21:07:05Z | |
| wakilni | https://shop.wakilni.com/robots.txt | 200 | 894 | 2026-11-30T21:07:24Z | |
