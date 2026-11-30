# Round 1 screening: T4 "tenders" and T10 "laws"

- Date of all fetches: 2026-11-30, 20:57 to 21:10 UTC (times below are UTC, taken from the local clock).
- Client: `curl -sS -L --max-time 30` with User-Agent `distributed-web-crawler-research/0.1 (+https://github.com/Mariam-Srour2003/distributed-web-crawler)` on every request. No other User-Agent, no cookies, no proxy.
- "Requests used" counts curl invocations; redirect hops followed by `-L` are given in brackets.
- Colour rule applied strictly: a site with no terms page is YELLOW, never GREEN, even when everything else passed. Where that is the only open point it is written "YELLOW (terms only)".
- Politeness slip to disclose: two requests to pcm.gov.lb (`/documents/category/laws/` and `/page-sitemap.xml`) were sent in the same second at 21:04:25. All other same-host requests were at least 2 s apart.

---

## T4 "tenders"

### Summary per slot

| Slot | Best candidate | Colour |
|---|---|---|
| A (static HTML) | Public Procurement Authority, https://www.ppa.gov.lb | YELLOW (terms only; pages are very heavy) |
| B (JS-rendered) | **None usable found.** Only JS candidate is UNGM (https://www.ungm.org/Public/Notice) | RED (terms) |
| C (500+ pages) | Public Procurement Authority, https://www.ppa.gov.lb | YELLOW (terms only) |

Other Slot A candidates: Lebanese Red Cross tenders (YELLOW, terms only), ISF tenders (YELLOW), Ministry of Finance public tenders (YELLOW).
Daleel Madani and CDR are RED (Cloudflare challenge). **T4 has no non-red Slot B site.**

### Candidate: Public Procurement Authority (PPA)

- Slot(s): A and C. URL: https://www.ppa.gov.lb. Languages: Arabic (default `/ar`), English `/en`, French `/fr` (same item IDs in each language).
- Colour: YELLOW (terms only). robots, blockers, static content and size all verified; no terms page exists.
- Static or JS: **static**. `https://www.ppa.gov.lb/ar/tenders` -> 200; the value "PIU Financial Management Specialist" (notice 13742, reference `LB-OMSAR-580157-CS-INDV`) is in the raw HTML of both the listing and `https://www.ppa.gov.lb/ar/tenders/details/13742`. 50 distinct `tenders/details/<id>` links in the listing HTML.
- Size and pagination (pattern `?page=N`, highest page read from the pager in the raw HTML):
  - `/ar/tenders`: 26 pages, 50 per page; page 26 has 16 items, so about 1,266 notices listed.
  - `/ar/awards`: 395 pages. `/ar/contracts`: 40 pages. `/ar/annual-plans`: 21 pages.
  - Listing pages total: 482. Item pages: IDs run up to 13742; old ID 9165 (`/en/tenders/details/9165`) still answers 200, so items not in the default listing stay reachable by ID. Items per page for awards/contracts/plans not counted (unverified).
  - `/sitemap.xml` -> 404 (no sitemap).
- robots.txt (`https://www.ppa.gov.lb/robots.txt`, 200, 24 bytes), whole file:
  ```
  User-agent: *
  Disallow:
  ```
  No Crawl-delay.
- Terms: no terms page found; looked at every link on `/ar` and `/en` home pages, the listing page and the item page footer (searched for terms / privacy / policy / disclaimer / cookie / legal). Only a cookie-consent script is present.
- Blockers: none (no login, CAPTCHA or challenge on public pages; a login link exists for buyers only).
- **Practical warning:** every page is 1.6 to 4.4 MB of HTML (a `<select>` with thousands of buyer names is repeated in each page). Two fetches hit the 30 s limit and came back truncated: `/ar/tenders` (1,702,033 bytes received) and `/ar/tenders/details/13742` (948,479 bytes received); the data we needed was still inside the part received. A crawler needs a longer timeout and a generous delay.
- Item fields: title, buyer (procuring entity), purchase code/reference, procurement method, announcement date, bid deadline, bid-opening date, place of submission, price of tender document, lots (title, CPV category, award criteria), bid-guarantee value and currency, funding source, stage (planning / announcement / award / contract / execution), attached PDFs on `https://pe.ppa.gov.lb/storage/...` (a different host: its robots.txt was not fetched).
- Personal data: item pages show the name, phone and e-mail of the responsible officer. Must be excluded from stored data.
- Changes over time: yes. Newest notice was dated 30 Nov 2026 (the day of the fetch); deadlines, awards and contract stages are added later.
- Requests used: 11 (+1 redirect hop).
- Fetches:
  | Time (UTC) | URL | Status |
  |---|---|---|
  | 20:57:21 | https://www.ppa.gov.lb/robots.txt | 200 |
  | 20:57:31 | https://www.ppa.gov.lb/ (302 -> /ar) | 200, 1,793,792 B |
  | 20:58:38 | https://www.ppa.gov.lb/ar/tenders | 200, truncated at 30 s |
  | 20:59:11 | https://www.ppa.gov.lb/ar/tenders/details/13742 | 200, truncated at 30 s |
  | 21:00:09 | https://www.ppa.gov.lb/ar/tenders?page=26 | 200, 1,895,610 B |
  | 21:00:22 | https://www.ppa.gov.lb/en/tenders/details/9165 | 200, 4,456,111 B |
  | 21:00:54 | https://www.ppa.gov.lb/sitemap.xml | 404 |
  | 21:00:59 | https://www.ppa.gov.lb/ar/awards | 200 |
  | 21:01:18 | https://www.ppa.gov.lb/ar/contracts | 200 |
  | 21:01:45 | https://www.ppa.gov.lb/ar/annual-plans | 200 |
  | 21:09:16 | https://www.ppa.gov.lb/en | 200 |

### Candidate: Lebanese Red Cross tenders

- Slot(s): A. URL: https://www.redcross.org.lb/tenders/. Language: English (WordPress).
- Colour: YELLOW (terms only). Too small for Slot C.
- Static: `https://www.redcross.org.lb/tenders/` -> 200, 394,167 B; value "LAUNDRY & IRONING SERVICES" found in raw HTML; 315 `/tender/...` links on that single page. Item page `https://www.redcross.org.lb/tender/tender-to-laundry-ironing-services-deadline-december-21-2026/` -> 200, 53,153 B, body text and reference `ITB-2026-106` present.
- Size: `https://www.redcross.org.lb/tender-sitemap.xml` has 316 URLs (lastmod 2021-08-12 to 2026-11-28). No pagination: one listing page.
- robots.txt (200): `User-agent: *` / `Disallow:` plus `Sitemap: https://www.redcross.org.lb/sitemap_index.xml`. No Crawl-delay.
- Terms: no terms page found; looked at links on the tenders page and the item page only (the page sitemap was not opened).
- Blockers: none.
- Item fields: title, publication date, deadline (inside the title), reference (ITB number), description, links to tender documents (file type not checked).
- Changes over time: yes, several new tenders per month (latest 28 Nov 2026).
- Requests used: 6.
- Fetches: 21:09:13 `/` 200; 21:09:48 `/tenders/` 200; 21:09:50 `/robots.txt` 200; 21:10:06 `/sitemap_index.xml` 200; 21:10:08 item page 200; 21:10:21 `/tender-sitemap.xml` 200.

### Candidate: Internal Security Forces (ISF) tenders

- Slot(s): A. URL: https://isf.gov.lb/tenders/equipment-department/ (also `/tenders/buildings-department/`). Languages: English, Arabic (`/ar/...`), French (`/fr/...`).
- Colour: YELLOW (no terms page found; tender PDFs are disallowed by robots.txt).
- Static: 200, 131,862 B; value "Number: 2026-66" and its title found in raw HTML.
- Size: pagination `/tenders/equipment-department/page/N/`, highest page 19 (fetched, 200; oldest entry 2024-1), about 12 notices per page, so roughly 220 notices. No item pages: each notice is a block in the list with PDF links. Buildings department not fetched.
- robots.txt (200), relevant lines: `User-agent: *` / `Disallow: /wp-content/uploads/`. Listing pages are allowed; the PDFs (all under `/wp-content/uploads/`) are **not**. No Crawl-delay.
- Terms: no terms page found; looked at home page links.
- Blockers: none.
- Fields: title, number, submission deadline, closing date, method, links to notice / tender book / result PDFs.
- Changes over time: yes (deadlines in December 2026 visible, results added later).
- Requests used: 4 (+1 redirect hop).
- Fetches: 21:02:39 `https://www.isf.gov.lb/robots.txt` 200; 21:02:59 `https://www.isf.gov.lb/` 200; 21:05:20 listing 200; 21:09:26 `/page/19/` 200.

### Candidate: Ministry of Finance public tenders

- Slot(s): A. URL: https://finance.gov.lb/en-us/Finance/Publictender/Pages/default.aspx. Language: Arabic titles inside an English shell (SharePoint).
- Colour: YELLOW (robots.txt missing, terms not looked for, size unverified).
- Static: 200, 370,087 B; Arabic tender titles for 2026 are in raw HTML, links under `/en-us/Finance/Publictender/2026/...`.
- Size: unverified (only one page fetched).
- robots.txt: `https://www.finance.gov.lb/robots.txt` -> 404 with an HTML error body, so no robots rules exist.
- Terms: not looked for (unverified).
- Blockers: none seen.
- Requests used: 3 (+2 redirect hops). Fetches: 21:05:32 robots 404; 21:07:51 `https://www.finance.gov.lb/` 200; 21:09:11 tender page 200.

### Candidate: UNGM (United Nations Global Marketplace)

- Slot(s): would be B and C. URL: https://www.ungm.org/Public/Notice. Language: English. Not a Lebanese site; it carries UNDP/UNOPS notices for Lebanon.
- Colour: **RED (terms)**.
- JS evidence: `https://www.ungm.org/Public/Notice` -> 200, 149,297 B, zero `/Public/Notice/<id>` links in raw HTML (an empty `tblNotices` container is filled by script). Item pages are static: `https://www.ungm.org/Public/Notice/321587` -> 200, title "LBN/CO/RFP/230/26", reference, published and deadline dates in raw HTML.
- Size: item IDs above 321,000 (all countries; Lebanon share not measured).
- robots.txt (200): `/Public/Notice` is not disallowed for `User-Agent: *`; `Disallow: /Public/Notice/DownloadAllDocuments`.
- Terms: https://www.ungm.org/Public/Pages/Terms, clause 5.3: "included in any retrieval system or site without the prior written permission of UNGM".
- Requests used: 4. Fetches: 21:02:32 robots 200; 21:06:32 `/Public/Notice` 200; 21:06:55 Terms 200; 21:06:59 `/Public/Notice/321587` 200.

### Candidate: Daleel Madani

- Slot(s): none usable. URL: https://daleel-madani.org.
- Colour: **RED (bot challenge)**. `https://daleel-madani.org/` -> 403, header `Cf-Mitigated: challenge`, title "Just a moment...".
- robots.txt (200): `User-agent: *` / `Content-Signal: search=yes,ai-train=no,use=reference` / `Allow: /` (irrelevant since the site blocks our client).
- Requests used: 2. Fetches: 20:57:21 robots 200; 20:57:44 home 403.

### Candidate: CDR (Council for Development and Reconstruction)

- Colour: **RED (bot challenge)**. `https://cdr.gov.lb/en-us/Procurment.aspx` -> 403, `Cf-Mitigated: challenge`. robots.txt is 14 bytes: `user-agent:*`.
- Requests used: 2. Fetches: 20:57:21 robots 200; 20:57:44 procurement page 403.

### Smaller static sites seen (possible Slot A fillers, all YELLOW, all small)

- Ogero bids, https://ogero.gov.lb/bids.php: 200, 19,761 B, static table (Ref #, description, bid type, announcement date, end date, PDF); 9 rows on the "in process" tab. robots.txt disallows `/data/`, which is where the PDFs are. 3 requests.
- Port of Beirut tenders, https://portdebeyrouth.com/ar/Tenders: 200, static, item links `/Tenders/Details/<id>` up to 222. robots.txt -> 404. A privacy policy page exists (`/PrivacyPolicy`), not read. 3 requests.
- Litani River Authority, https://www.litani.gov.lb/ar-lb/announcements/procurements: static, only 2 tenders listed. Has a terms page (https://www.litani.gov.lb/ar-lb/termsandcondition) with nothing about automated access. 4 requests.
- Ministry of Labour, https://www.labor.gov.lb/TendersPage.aspx: static, 1 tender (2022). 3 requests (shared with the laws check).

### Could not verify (T4)

- A usable JS-rendered tender site: none found among about 25 sites probed.
- PPA items per page for awards, contracts and plans; robots.txt of the document host `pe.ppa.gov.lb`.
- Ministry of Finance tender count and terms page.
- Lebanese Red Cross terms page (page sitemap not opened).

### Rejected quickly (T4)

- procurement-notices.undp.org: robots.txt is `User-Agent: *` / `Disallow: /`.
- www.undp.org: robots.txt -> 403 "Access Denied" for our client.
- alfa.com.lb: robots.txt returns "Request Rejected" (firewall).
- omsar.gov.lb, economy.gov.lb, mea.com.lb, unescwa.org/procurement: 403 with Cloudflare challenge.
- lau.edu.lb/procurement: 403 Cloudflare "Attention Required".
- edl.gov.lb: TLS certificate name mismatch. rltt.com.lb: TLS handshake failure. ebml.gov.lb: 401. beirut.gov.lb: connection timeout.
- touch.com.lb: no tenders section found on the home page; robots.txt disallows `/ar` and `/*/corporate/`.
- mehe.gov.lb bids page: 200 but shows "no results". moe.gov.lb and agriculture.gov.lb tender pages: static, few items, not examined further.
- lebarmy.gov.lb: `Crawl-delay: 10`; no tender link found on the home page.

---

## T10 "laws"

### Summary per slot

| Slot | Best candidate | Colour |
|---|---|---|
| A (static HTML) | Presidency of the Council of Ministers, official gazette, https://pcm.gov.lb/official-gazette/issues/ | YELLOW (terms only) |
| B (JS-rendered) | Parliament, https://www.lp.gov.lb/ViewLawYears.aspx | YELLOW (no robots.txt, no terms page, size unverified) |
| C (500+ pages) | Lebanese University legal informatics centre, https://legiliban.ul.edu.lb (150,000+ texts) | YELLOW leaning RED (robots.txt returns HTTP 500; terms limit reuse) |
| C (fallback) | pcm.gov.lb: 301 gazette pages + 1,221 document pages in sitemaps | YELLOW (terms only) |

All three describe the same kind of thing: Lebanese laws and decrees with number, date and gazette reference.

### Candidate: Presidency of the Council of Ministers (official gazette)

- Slot(s): A, and C as a fallback. URL: https://pcm.gov.lb (WordPress). Language: Arabic.
- Colour: YELLOW (terms only).
- Static: `https://pcm.gov.lb/official-gazette/issues/2026-48/` -> 200, 188,499 B; the issue title "العدد 48 – 5 تشرين الثاني 2026", the section index (decrees, decisions, per ministry) and about 40 PDF links such as `https://pcm.gov.lb/wp-content/uploads/2026/11/gz2026-j48-m4137.pdf` are in the raw HTML. Law item `https://pcm.gov.lb/documents/455/` -> 200, 95,642 B; "قانون رقم 313", date and PDF link present.
- Size, measured from sitemaps listed in robots.txt:
  - `gazette-issue-sitemap.xml`: 301 URLs (`/official-gazette/issues/2022-1/` to `/2026-49/`), so gazette coverage is 2022 to 2026 only.
  - `document-sitemap.xml`: 1,000 URLs; `document-sitemap2.xml`: 221 URLs (`/documents/<id>/`, lastmod 2005 to 2026-11-30). Documents include laws, gazette annexes, memos and circulars, cabinet decisions and agendas, and job notices (not only laws).
  - Total HTML pages: about 1,522, plus several thousand PDFs. Listing pagination under `/documents/category/laws/` not examined.
- robots.txt (`https://pcm.gov.lb/robots.txt`, 200), whole rule block: `User-agent: *` / `Disallow:` / `Sitemap: https://pcm.gov.lb/sitemap_index.xml`. No Crawl-delay.
- Terms: no terms page found; looked at all 18 URLs of `page-sitemap.xml` and the footer links of the issue and document pages. Footer says only "جميع الحقوق محفوظة".
- Blockers: none.
- Fields: gazette issue number and date, section, issuing ministry, decree/decision/law number, title, date, PDF link. The legal text itself is in the PDFs, not in the HTML.
- Changes over time: yes, a new gazette issue about every week (issue 49 dated 12 Nov 2026) and new documents (sitemap lastmod 2026-11-30).
- Requests used: 10 (+1 redirect hop).
- Fetches:
  | Time (UTC) | URL | Status |
  |---|---|---|
  | 20:57:23 | http://www.pcm.gov.lb/robots.txt (301 -> https://pcm.gov.lb/ home page) | 200 |
  | 20:58:09 | https://pcm.gov.lb/robots.txt | 200 |
  | 21:02:30 | https://pcm.gov.lb/sitemap_index.xml | 200 |
  | 21:03:21 | https://pcm.gov.lb/gazette-issue-sitemap.xml | 200 |
  | 21:03:50 | https://pcm.gov.lb/official-gazette/issues/2026-48/ | 200 |
  | 21:04:00 | https://pcm.gov.lb/document-sitemap.xml | 200 |
  | 21:04:25 | https://pcm.gov.lb/documents/category/laws/ | 200 |
  | 21:04:25 | https://pcm.gov.lb/page-sitemap.xml | 200 |
  | 21:04:46 | https://pcm.gov.lb/document-sitemap2.xml | 200 |
  | 21:05:12 | https://pcm.gov.lb/documents/455/ | 200 |

### Candidate: Parliament (lp.gov.lb), laws passed

- Slot(s): B. URL: https://www.lp.gov.lb/ViewLawYears.aspx (redirects to `/ViewLawYears`). Language: Arabic.
- Colour: YELLOW (no robots.txt, no terms page, number of laws not measured).
- JS evidence: `https://www.lp.gov.lb/ViewLawYears.aspx` -> 200, 183,828 B, but only about 2,500 characters of visible text, all menu and footer; no year or law title in the raw HTML. An inline script fills the list with `$.ajax` calls to `./Webservice.asmx/GetLawYearNumber` (GET) and `./Webservice.asmx/GetLawsByYear` (POST, `pageNumber`), 10 per page. Same pattern on `https://www.lp.gov.lb/ViewLawSections.aspx?Year=2025` (200, 184,046 B, no law data; calls `GetLawSectionNumber` and `GetLawsBySection`) and on `/Follow-Up.aspx` (law follow-up, 5 per page).
- The endpoint is the page's own unauthenticated web service (no key, no login). One GET to `https://www.lp.gov.lb/Webservice.asmx/GetLawYearNumber` returned 200 with body `27` (27 years). No other endpoint was called.
- Size: 27 year entries; number of laws per year and whether item pages or PDFs exist: unverified.
- robots.txt: none. `https://www.lp.gov.lb/robots.txt` -> 302 `error.aspx` -> 301 `/error` -> 200 HTML error page ("The Page you're looking for isn't here").
- Terms: no terms page found; looked at home page links. Footer: "Copyright © 2026 | The Lebanese Parliament. All rights reserved."
- Blockers: none (ASP.NET session cookie is set but not required).
- Fields: unverified beyond "laws completed in year N" grouped by section.
- Changes over time: presumably each legislative session; unverified.
- Requests used: 7 (+5 redirect hops).
- Fetches: 20:57:22 `/robots.txt` 200 (error page); 20:57:45 `/` 200; 21:02:33 `/Follow-Up.aspx` 200; 21:03:38 `/ViewLawYears.aspx` 200; 21:03:59 `/js/AjaxScripts/FollowUpScript.js` 200; 21:04:43 `/ViewLawSections.aspx?Year=2025` 200; 21:05:15 `/Webservice.asmx/GetLawYearNumber` 200.

### Candidate: Lebanese University, Centre for Research and Studies in Legal Informatics

- Slot(s): A and C. URL: https://legiliban.ul.edu.lb (ASP.NET). Language: Arabic.
- Colour: **YELLOW leaning RED.** robots.txt answers HTTP 500 (a careful crawler treats a 5xx robots.txt as "do not crawl"), and the terms limit reuse to personal non-commercial use.
- Static: `https://legiliban.ul.edu.lb/Law.aspx?lawId=333977&language=ar` -> 200, 50,894 B; "قانون | رقم 23", date 14/08/2025, gazette issue 36, publication date 21/08/2025, pages 2449-2473 and the text of the explanatory memorandum are in the raw HTML; chapters link to `LawArticles.aspx?LawTreeSectionID=...&LawID=...`. The PDF button is a `__doPostBack` (not a plain link).
- Size: `https://legiliban.ul.edu.lb/LegisltaionSearch.aspx` -> 200, 203,387 B, lists plain GET links per year with counts, for example 2026 (362), 2025 (2,753), 2024 (2,100), 2012 (3,581), back to 1900. The yearly counts add up to well over 150,000 texts. `lawId` values reach 333,977. Pagination inside a year's result list was not fetched (unverified; the search form itself uses postback).
- robots.txt: `https://legiliban.ul.edu.lb/robots.txt` -> **500** "The page cannot be displayed because an internal server error has occurred." (fetched twice, 21:03:18 and 21:09:26).
- Terms: https://legiliban.ul.edu.lb/CustomPage.aspx?id=3&language=ar ("إتفاقية رفع المسؤولية"). Key quote: "لا يجوز لك نسخ المادة ... إلا لأغراض استعمالك الشخصي غير التجاري". Nothing about robots or automated access. It also says access is currently free but may become paid.
- Blockers: none (no login, CAPTCHA or challenge).
- Fields: text type (law, decree, decision, ...), number, date, title, status (in force / repealed), gazette issue, publication date, page range, articles by chapter, annexes.
- Other databases on the same site: court rulings, treaties (`AgreementPage.aspx`), parliament minutes, official gazette search.
- Changes over time: yes, 362 texts already dated 2026; statuses change when texts are amended or repealed.
- Requests used: 7 (+1 redirect hop from http).
- Fetches: 21:03:04 `http://legiliban.ul.edu.lb/` 200; 21:03:18 `/robots.txt` 500; 21:03:35 `/AgreementPage.aspx` 200; 21:03:54 `/Law.aspx?lawId=333977&language=ar` 200; 21:04:24 `/CustomPage.aspx?id=3&language=ar` 200; 21:04:28 `/LegisltaionSearch.aspx` 200; 21:09:26 `/robots.txt` 500.

### Smaller static sites seen (possible Slot A fillers, all YELLOW, robots.txt and terms not fetched unless stated)

- Ministry of Telecommunications, https://www.mpt.gov.lb/laws (200, 5 laws with number/year) and https://www.mpt.gov.lb/decrees (200, about a dozen decrees): static, very small.
- Ministry of Environment laws page (https://www.moe.gov.lb, "القوانين"): 200, 67,511 B, static list of laws with date and download link; size not measured.
- Ministry of Labour, https://www.labor.gov.lb/AllLegalText.aspx?type=9: 200, static, 4 laws; the site has a terms page (`ContentPages.aspx?CatID=1022`), not read.
- Ministry of Public Health, https://www.moph.gov.lb/ar/laws: 200, no challenge; robots.txt has Cloudflare content signals plus `User-agent: *` / `Disallow:/files/*`. Content not examined.
- Constitutional Council, https://www.cc.gov.lb: home 200, no challenge; publishes decisions on laws, not the laws themselves.

### Could not verify (T10)

- lp.gov.lb: number of laws, item-page or PDF structure (would need more calls to the page's web service or a headless browser).
- legiliban.ul.edu.lb: whether robots.txt 500 is permanent; how result lists paginate.
- pcm.gov.lb: pagination of `/documents/category/laws/`; whether gazette issues before 2022 exist anywhere on the site.
- Terms pages of the smaller ministry sites.

### Rejected quickly (T10)

- legallaw.ul.edu.lb (old address of the university database): `https://legallaw.ul.edu.lb/` -> 404, and `https://www.legallaw.ul.edu.lb/` fails TLS (certificate name mismatch). Replaced by legiliban.ul.edu.lb.
- justice.gov.lb: `/index.php/legislation/1` and `/index.php/laws/2` both redirect to an error page ("A 404 error occurred"). robots.txt: `Disallow: /cms_279_moj`.
- bdl.gov.lb (central bank laws and circulars): home -> 403, `Cf-Mitigated: challenge`. RED.
- customs.gov.lb: TLS certificate revoked. interior.gov.lb: host does not resolve.
- legal-agenda.com: NGO news and analysis, not a law database (only robots.txt fetched).
- Sader, Hamorabi and similar: commercial paid databases (from search results only, not fetched).
