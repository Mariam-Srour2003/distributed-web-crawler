# Round 1 screening: T7 "jobs" and T8 "universities"

Date of all fetches: 2026-11-30 (times in UTC, see the fetch log at the end).
Client: `curl` with the User-Agent `distributed-web-crawler-research/0.1 (+https://github.com/Mariam-Srour2003/distributed-web-crawler)` on every request. No other User-Agent, no cookies, no headless browser, no API calls.
Request counts are per host as first requested (redirect hops are not counted separately). The highest count on any one site is 7.

Colour rules: GREEN = every hard rule checked by a fetch and the slot confirmed. YELLOW = borderline or partly unverified. RED = fails a hard rule.

---

## T7 "jobs" (jobs, grants, scholarships in Lebanon)

### Summary per slot

| Slot | Best candidate | Colour | Note |
|---|---|---|---|
| A (static HTML) | HireLebanese, https://www.hirelebanese.com | GREEN | Job title, company, salary, description are in the raw HTML |
| B (JavaScript) | none green. For9a (https://www.for9a.com) is YELLOW and borderline (Next.js, server-rendered, `__NEXT_DATA__`), and it is not a Lebanese site | YELLOW | The only real JS site found, JobsForLebanon, is RED because of its terms |
| C (500+ pages) | HireLebanese | GREEN | 65 list pages + 3209 item pages |

Theme verdict: weak. Only one green site. The two best-known Lebanese sources (Daleel Madani, Bayt) are RED. No Lebanese grants or scholarships listing site passed screening.

### HireLebanese

- Slots: A and C. https://www.hirelebanese.com. Language: English only.
- Colour: GREEN. Static HTML, no challenge, no anti-crawling clause in the terms, 3209 job posts.
- Static or JS: static (ASP.NET, no postback needed for paging).
  - `https://www.hirelebanese.com/jobdetails.aspx?id=289594` -> 200, 16,213 bytes. Looked for the title "Demand planner" and the company line: both found in the raw HTML.
  - `https://www.hirelebanese.com/searchresults.aspx?top=0` -> 200, 51,290 bytes, contains 50 `jobdetails.aspx?id=` links.
- Size and pagination: the list page says "Job Posts 1 - 50 of 3209 Results Found" and "Page: 1/65". 50 items per page. Next link pattern: `searchresults.aspx?order=date&keywords=&category=&type=&duration=&country=&state=&city=&emp=&pg=2`. Fetched `...&pg=65&s=-1` -> 200, shows "Job Posts 3201 - 3209 of 3209" and "Page: 65/65". So 65 list pages + 3209 item pages (measured, not estimated).
- robots.txt: `https://www.hirelebanese.com/robots.txt` -> 404 (no robots.txt exists). No Crawl-delay. Nothing is disallowed.
- Terms: https://www.hirelebanese.com/terms.aspx (read in full, about 3,500 characters of text). No sentence about robots, scraping, crawling or automated access. Most relevant quote: "Illegal use of this website is prohibited."
- Blockers: none seen. Login exists only for applying or posting. Google ads on pages. Shows contact e-mails/phones: not on the one item page sampled (it has an "Apply Now" button); unverified for other posts.
- Item fields: title, company, job type (category), location, date posted, salary, employee type, gender, description, company profile.
- Changes over time: yes. The sampled post was dated "Nov 30, 2026" (today). Ids run from about 285393 (last page) to 289594 (first page).
- Requests used: 6.

### Daleel el 3amal (private-sector spin-off of Daleel Madani)

- Slot: A only. https://daleel-el3amal.org. Languages: English and Arabic (`/ar/`).
- Colour: YELLOW. Static and reachable, but small (53 jobs), looks stale, and the terms have a strict copyright sentence.
- Static or JS: static (Drupal). `https://daleel-el3amal.org/jobs/grants-and-program-officer` -> 200, 31,552 bytes. Looked for "Grants and Program Officer" and "Contract type": found.
- Size and pagination: `https://daleel-el3amal.org/jobs` -> 200, says "Displaying 1 - 5 of 53". 5 items per page, pattern `/jobs?page=N` (links up to `?page=8` visible on page 1; 53 / 5 = 11 pages). About 11 list pages + 53 item pages. Far below 500.
- robots.txt: standard Drupal file. For `User-agent: *` it disallows only system paths, for example `Disallow: /admin/`, `Disallow: /search/`, `Disallow: /user/login`. `/jobs` is not disallowed. No Crawl-delay.
- Terms: https://daleel-el3amal.org/terms-and-conditions. Quote: "storage in a retrieval system or retransmission ... is strictly prohibited without prior written permission". Nothing about robots or crawling, but this sentence is about storing content, so it is unclear for us.
- Blockers: none for reading. Shows contact e-mails/phones: YES (contact name and e-mail on the item page).
- Item fields: title, status (expired), description, contract type, locality, salary range, period, experience, degree level, language levels, company, industry, city, country, application deadline.
- Changes over time: slowly. The sampled post was marked "Expired" with deadline 2024-04-30.
- Requests used: 5 (4 on daleel-el3amal.org + 1 robots.txt on www.daleel-el3amal.org, which redirects).

### JobsForLebanon

- Slot: B (really JS). https://www.jobsforlebanon.com. Language: English.
- Colour: RED. The terms forbid automated agents.
- Static or JS: JS. `https://www.jobsforlebanon.com/search/?latest=1` -> 200, 94,930 bytes, 0 job links in the raw HTML. `https://www.jobsforlebanon.com/job?id=b06e3ad3-b6b2-44d6-8aee-2ddf4aefb36a` -> 200, 52,713 bytes, title is only "Job — Jobs for Lebanon", no job text. WordPress with a `smartrecruiters-api-service` plugin (`ajax-job.js`, `admin-ajax.php`). The homepage does contain 15 `job?id=` links.
- Size: not measured.
- robots.txt: `User-agent: *` / `Disallow: /wp-admin/` / `Allow: /wp-admin/admin-ajax.php`. Sitemap listed. No Crawl-delay.
- Terms: https://www.jobsforlebanon.com/terms-and-conditions/. Quote: "introduce software or automated agents or scripts ... to strip or mine data from the Services".
- Blockers: terms (RED). Google reCAPTCHA script is loaded on the homepage.
- Requests used: 5.

### For9a (فرصة)

- Slots: B (borderline) and C. https://www.for9a.com. Languages: Arabic and English (`/en/`). NOT a Lebanese site (regional, all Arab countries); it lists scholarships, opportunities and jobs.
- Colour: YELLOW. Borderline JS, not Lebanese, terms not read in full.
- Static or JS: Next.js with server rendering. `https://www.for9a.com/` -> 200, 515,343 bytes, has a `__NEXT_DATA__` script (1 occurrence) and `data-next-head` tags; category links are in the HTML. So the data is in the plain response (as HTML and as embedded JSON). No item page was fetched.
- Size: `https://www.for9a.com/sitemap/opportunities` -> 200, 320,337 bytes, 777 `<loc>` entries (Arabic opportunities only; other sitemaps for English, jobs, courses not fetched). Pagination pattern not checked.
- robots.txt: for `User-agent: *` it disallows search paths such as `Disallow: /opportunity/s/` and `Disallow: /jobs/s/`. Item and category paths are allowed. Many sitemaps listed. No Crawl-delay.
- Terms: `https://www.for9a.com/en/terms` redirects to `https://www.for9a.com/en/privacy-policy` (200, title "Terms and Conditions"). A search of the page for robot, scrap, spider, automated, crawl, harvest found nothing in the legal text, but the page was not read in full. Verdict: unverified.
- Blockers: none seen on 5 requests. `https://www.for9a.com/en/opportunity/country/Lebanon` -> 404 (my guessed URL, not a block).
- Requests used: 5.

### Daleel Madani

- Slots wanted: A and C. https://daleel-madani.org. Colour: RED (bot challenge).
- Evidence: `https://daleel-madani.org/jobs` -> 403, 5,472 bytes, title "Just a moment...", header `Cf-Mitigated: challenge`.
- robots.txt (200) is a Cloudflare managed file: `User-agent: *` / `Content-Signal: search=yes,ai-train=no,use=reference` / `Allow: /`. So robots allows us, but the challenge blocks us.
- Terms: not reachable (challenge).
- Requests used: 2.

### Bayt (Lebanon section)

- Slots wanted: A and C. https://www.bayt.com/en/lebanon/jobs/. Colour: RED (terms).
- Evidence: the listing answered 200, 242,800 bytes, job titles are in the raw HTML ("Showroom Assistant"), "850 jobs found", page links up to `page=29`.
- robots.txt: `/en/lebanon/jobs/` is not disallowed for `User-agent: *` (it disallows `/en/jobs/?` and filter URLs).
- Terms: https://www.bayt.com/en/pages/terms/. Quote: "spiders, robots, avatars or intelligent agents) to navigate or search the Website". This is in the list of prohibited uses.
- Requests used: 3.

### Could not verify (T7)

- For9a terms in full, and whether a For9a item page is readable without JS.
- OLX Lebanon jobs (`https://www.olx.com.lb/en/jobs/` -> 200, 440,408 bytes, Next.js with `__NEXT_DATA__`): terms are on a separate help-centre host, not fetched. Classified ads, not the same kind of item.
- UN Lebanon jobs (`https://lebanon.un.org/en/jobs` -> 200, 49,670 bytes, static Drupal): the page shows one entry, "Compiled UN Job Vacancies in Lebanon", not a list of single jobs. Too small.
- No Lebanese scholarships or grants listing site was found by search. Search results were international aggregators only.

### Rejected quickly (T7)

- lebanon.tanqeeb.com: RED. Homepage -> 202, 0 bytes, header `x-amzn-waf-action: challenge`.
- akhtaboot.com: RED. robots.txt ends with `User-agent: *` / `Disallow: /`.
- unjobs.org: RED. robots.txt: `User-agent: *` / `Disallow: /`.
- expertiserecruitment.com: RED. robots.txt -> 403 for our client.
- edarabia.com/jobs/lebanon: only "25 Jobs in Lebanon"; not Lebanese; too small.
- mihnati.com, drjobpro.com, gulftalent.com, forasna.com, opportunitiesforyouth.org, marj3.com (redirects to emonovo.com), berytech.org: only robots.txt fetched; not Lebanese job boards or not the same kind of item. Not screened further.
- Did not resolve (DNS): daleel-el3amal.com, daleelel3amal.com, joblebanon.net, jobs.laimoon.com, neo.gov.lb. lebjobs.com answers 404 on `/`. naukrigulf.com timed out. labor.gov.lb robots.txt -> 404 (not screened further).

---

## T8 "universities" (programs and course catalogues)

### Summary per slot

| Slot | Best candidate | Colour | Note |
|---|---|---|---|
| A (static HTML) | Beirut Arab University, https://www.bau.edu.lb | GREEN | Course code, credits, description, prerequisite in the raw HTML |
| B (JavaScript) | AUST, https://www.aust.edu.lb | YELLOW | True AngularJS single-page app (raw HTML is an empty shell); terms page is itself JS-rendered, so not read. Second option: AUB majors page (YELLOW, copyright wording). USEK is borderline (server-rendered Next.js with "Load More") |
| C (500+ pages) | Beirut Arab University | YELLOW | 185 program pages + course pages (94 distinct courses seen in only 2 programs), but reached by following links, not by pagination, and the total is an estimate |

Theme verdict: A is solid, B is plausible but not green, C has no real pagination anywhere. LAU and NDU, two obvious sources, are RED.

### Beirut Arab University (BAU)

- Slots: A (GREEN) and C (YELLOW). https://www.bau.edu.lb. Language: English (Arabic version not checked).
- Colour: GREEN for A. Static, allowed by robots.txt, no challenge. For C: YELLOW (no pagination; size is an estimate).
- Static or JS: static.
  - `https://www.bau.edu.lb/Course/Business-Administration/Auditing-BACC402` -> 200, 137,317 bytes. Looked for "BACC402": found, with "Course Code: BACC402 Credits: 3 Hours Distribution: 3 Lec Course Type: Major Requirements", a description and "Pre-req: BACC401".
  - `https://www.bau.edu.lb/Program/Business-Administration/Bachelor/Accounting` -> 200, 209,720 bytes, contains 39 distinct `/Course/...` links with codes (BACC201, BACC202, ...).
- Size and structure: the homepage (200, 557,781 bytes) links 185 distinct `/Program/<Faculty>/<Level>/<Name>` pages across 10 faculties. Each program page links its courses: 39 (Accounting) and 55 (Biomedical Engineering), 94 distinct across the two. No `?page=` pagination. Estimate: 185 program pages plus more than 500 course pages, but only 2 programs were measured. `https://www.bau.edu.lb/sitemap.xml` returns an HTML page (200, 134,437 bytes, 0 `<loc>`), so there is no XML sitemap to count from.
- robots.txt (complete): `User-agent: *` / `Disallow: /bin/` / `Disallow: /Content/` / `Disallow: /design/` / `Disallow: /alumni-preview`. `/Program/` and `/Course/` are allowed. No Crawl-delay.
- Terms: no terms page found; looked at all links on the homepage and the footer ("2026 © All Rights Reserved. | In Focus | News & Events | FAQ") and searched for terms, privacy, legal, disclaimer.
- Blockers: none seen. Pages are heavy (137 KB to 558 KB).
- Item fields: course code, title, credits, hours distribution, course type, description, prerequisite; program page: faculty, level, study plan with course list.
- Changes over time: slowly (per academic year). No dates on the course page.
- Requests used: 6.

### AUST (American University of Science and Technology)

- Slot: B. https://www.aust.edu.lb. Language: English (the site has a "French section").
- Colour: YELLOW. Real JS site and robots allows everything, but the terms could not be read without JS, and it has only 295 pages.
- Static or JS: JS (AngularJS, `ng-app="appDeck"`, `ui-view`).
  - `https://www.aust.edu.lb/` -> 200, 12,395 bytes; the only visible text is the title.
  - `https://www.aust.edu.lb/facultydetails/faculty-of-arts-and-sciences/undergraduate-programs/bs-in-computer-science-107-crhr/135` -> 200, 10,305 bytes, generic title "AUST | AMERICAN UNIVERSITY OF SCIENCE & TECHNOLOGY", no program text in the body.
  - Data source seen in `https://www.aust.edu.lb/assets/js/_services.js?v=2`: relative paths such as `api/CorporatePageSections/GetSectionDataById?`. Not called.
- Size: `https://www.aust.edu.lb/sitemap.xml` -> 200, 67,003 bytes, 295 URLs, of which 190 are `/facultydetails/...` (programs, study plans, faculty pages). No pagination.
- robots.txt (complete): `Sitemap: https://www.aust.edu.lb/sitemap.xml` / `User-agent: *` / `Allow:/`. No Crawl-delay.
- Terms: pages exist in the sitemap (`https://www.aust.edu.lb/section/university-policies/policies/107` and `https://www.aust.edu.lb/section/privacy-policy/privacy-policy/571`) but they are JS-rendered like the rest, so they were not read. Unverified.
- Blockers: none seen. Served through Cloudflare (rocket-loader script) with no challenge for our client.
- Item fields: unverified (needs a browser). URL names show program name, credit hours and "course flowchart / study plan" pages.
- Changes over time: sitemap `lastmod` is 2026-11-30 on every entry (generated on request), so not informative.
- Requests used: 5.

### AUB (American University of Beirut)

- Slot: B. https://www.aub.edu.lb/academics/Pages/majors_programs.aspx. Language: English.
- Colour: YELLOW (leaning red). The list is JS-rendered, but the copyright page asks for written permission to copy.
- Static or JS: JS for the majors list. `https://www.aub.edu.lb/academics/Pages/majors_programs.aspx` -> 200, 72,068 bytes. Looked for "Computer Science": 0 occurrences in the raw HTML. SharePoint page that loads `main.bundle.8.js` from a CDN. Data URL not identified.
- Size: not measured. The course catalogue itself (`/registrar/Pages/catalogue.aspx`) redirected to the Registrar home page; not explored further.
- robots.txt (complete): `User-agent: *` / `Disallow: /_catalogs/` / `Disallow: /_layouts/` / `Disallow: /search/` / `Disallow: /register/` / `Disallow: /*?*/` / `Sitemap: https://www.aub.edu.lb/sitemap.xml`. No Crawl-delay.
- Terms: https://www.aub.edu.lb/Pages/CopyRight.aspx. Quote: "Written permission is needed to copy or disseminate all or part of the materials".
- Blockers: the copyright wording. Also, the Banner course-schedule host is RED: `https://www-banner.aub.edu.lb/robots.txt` is `User-agent: *` / `Disallow: /`.
- Requests used: 4 on www.aub.edu.lb + 1 on www-banner.aub.edu.lb.

### USEK (Holy Spirit University of Kaslik)

- Slots: A or B, borderline. https://www.usek.edu.lb. Language: English.
- Colour: YELLOW. Next.js (App Router) with server rendering: the first items are in the raw HTML, the rest sit behind "Load More" buttons.
- Static or JS:
  - `https://www.usek.edu.lb/academics/programs` -> 200, 262,911 bytes. Says "149 + Degrees Available". Raw HTML has "Bachelor of Arts in Cinema and Television" and others, but only 9 distinct `/academics/programs/<slug>` links (and "Load More" text). The first attempt at this URL failed with a TLS close error; the retry worked.
  - `https://www.usek.edu.lb/academics/programs/bachelor-of-arts-in-history` -> 200, 259,995 bytes. 13 distinct course codes in the raw HTML (BIO101, ENG101, MAT101, ...) and "Load More". No separate course pages seen.
- Size: 149+ programs, no course pages found. Below 500.
- robots.txt: `https://www.usek.edu.lb/robots.txt` -> 404 (a Next.js error page). No rules, no Crawl-delay.
- Terms: no terms page found; the footer has only "All Documents" (`/usek-documents`, 200, a list of university policy documents) and a cookie banner.
- Blockers: none seen. Cookie banner (Reject / Accept).
- Item fields: degree name, level, credits, description, course codes.
- Requests used: 7 (one failed).

### LAU (Lebanese American University)

- Colour: RED (blocked for our client).
- Evidence: `https://catalog.lau.edu.lb/` -> 403, 4,547 bytes, title "Attention Required! | Cloudflare". `https://www.lau.edu.lb/` -> 403, same page.
- robots.txt on both hosts (200) is the Cloudflare managed file with `User-agent: *` / `Allow: /`, but the pages themselves are refused.
- Requests used: 2 per host.

### NDU (Notre Dame University - Louaize)

- Colour: RED (robots.txt).
- Evidence: `https://www.ndu.edu.lb/robots.txt` ends with `User-agent: *` / `Disallow:/` / `Crawl-delay: 10`. Only named search-engine bots are allowed.
- Requests used: 1.

### USJ (Université Saint-Joseph)

- Colour: YELLOW, weak. Reachable and allowed, but the catalogue is PDF files.
- Evidence: `https://www.usj.edu.lb/catalogue/26-27` -> 200 (final URL `https://usj.edu.lb/fr/catalogue/26-27`), 499,977 bytes. The page is a long static text plus links to PDFs such as `https://usj.edu.lb/catalogues/.../fr/FS/...Faculte.pdf`. Catalogue years 23-24 to 26-27 exist in French and English.
- robots.txt: standard Drupal file, system paths only (for example `Disallow: /search/`). No Crawl-delay.
- Terms: no terms page found; searched homepage links for terms, legal, mentions, confidentialité, policy.
- Requests used: 4.

### Could not verify (T8)

- AUST terms and item fields (JS-rendered; we did not run a browser in this round).
- AUB: where the majors data comes from, and the size of the HTML catalogue.
- BAU: the true number of course pages (only 2 of 185 programs sampled).
- Lebanese University (`https://ul.edu.lb/ar/majors-main` -> 200, 60,112 bytes, Drupal, Arabic/English/French): the raw HTML seems to hold only navigation, no clear list of majors. One guessed faculty URL returned 404. robots.txt is the standard Drupal file. No terms link found on the homepage. Unverified.
- LIU (`https://liu.edu.lb/cms26/`, static PHP, `page.php?slug=...`; robots.txt -> 404 on both hosts): no course list checked. Unverified.

### Rejected quickly (T8)

- Balamand (www.balamand.edu.lb): catalogue and course offerings are PDF files (`/Style Library/PDFs/Catalogue/...pdf`, `/CurrentStudents/Documents/CourseOffering/Fall26-27.pdf`). robots.txt is `User-agnet: *` / `Disallow: /it/` (typo in the file).
- RHU (www.rhu.edu.lb): course offerings are PDF downloads per term.
- Antonine University (www.ua.edu.lb): homepage is a 211-byte JavaScript redirect; robots.txt has `Crawl-delay: 10` and `Disallow: /en/faculties-institutes-and-schools`.
- AUB Banner schedule (www-banner.aub.edu.lb): RED, `Disallow: /`.

---

## Fetch log (every request, UTC)

Format: time | URL requested | HTTP status, bytes, redirects, final URL, content type. Status 000 means no HTTP answer (DNS failure, timeout or connection closed).

- `2026-11-30T20:57:24Z | https://catalog.lau.edu.lb/robots.txt | 200 3373 0 https://catalog.lau.edu.lb/robots.txt text/plain; charset=utf-8`
- `2026-11-30T20:57:24Z | https://daleel-madani.org/robots.txt | 200 2676 0 https://daleel-madani.org/robots.txt text/plain; charset=utf-8`
- `2026-11-30T20:57:24Z | https://lebanon.tanqeeb.com/robots.txt | 200 323 0 https://lebanon.tanqeeb.com/robots.txt text/plain;charset=UTF-8`
- `2026-11-30T20:57:24Z | https://www.aub.edu.lb/robots.txt | 200 164 0 https://www.aub.edu.lb/robots.txt text/plain`
- `2026-11-30T20:57:24Z | https://www.balamand.edu.lb/robots.txt | 200 29 0 https://www.balamand.edu.lb/robots.txt text/plain`
- `2026-11-30T20:57:24Z | https://www.bau.edu.lb/robots.txt | 200 98 0 https://www.bau.edu.lb/robots.txt text/plain`
- `2026-11-30T20:57:24Z | https://www.bayt.com/robots.txt | 200 913 0 https://www.bayt.com/robots.txt text/plain; charset=utf-8`
- `2026-11-30T20:57:24Z | https://www.for9a.com/robots.txt | 200 2697 0 https://www.for9a.com/robots.txt text/plain; charset=UTF-8`
- `2026-11-30T20:57:24Z | https://www.hirelebanese.com/robots.txt | 404 1245 0 https://www.hirelebanese.com/robots.txt text/html`
- `2026-11-30T20:57:24Z | https://www.jobsforlebanon.com/robots.txt | 200 120 0 https://www.jobsforlebanon.com/robots.txt text/plain; charset=utf-8`
- `2026-11-30T20:57:24Z | https://www.lau.edu.lb/robots.txt | 200 3576 0 https://www.lau.edu.lb/robots.txt text/plain; charset=utf-8`
- `2026-11-30T20:57:24Z | https://www.liu.edu.lb/robots.txt | 404 808 0 https://www.liu.edu.lb/robots.txt text/html`
- `2026-11-30T20:57:24Z | https://www.ndu.edu.lb/robots.txt | 200 736 0 https://www.ndu.edu.lb/robots.txt text/plain`
- `2026-11-30T20:57:24Z | https://www.ul.edu.lb/robots.txt | 200 1594 0 https://www.ul.edu.lb/robots.txt text/plain`
- `2026-11-30T20:57:24Z | https://www.usek.edu.lb/robots.txt | 404 13242 0 https://www.usek.edu.lb/robots.txt text/html; charset=utf-8`
- `2026-11-30T20:57:24Z | https://www.usj.edu.lb/robots.txt | 200 2027 0 https://www.usj.edu.lb/robots.txt text/plain; charset=UTF-8`
- `2026-11-30T20:57:51Z | https://daleel-madani.org/jobs | 403 5472 0 https://daleel-madani.org/jobs text/html; charset=UTF-8`
- `2026-11-30T20:57:51Z | https://lebanon.tanqeeb.com/ | 202 0 0 https://lebanon.tanqeeb.com/ text/html; charset=UTF-8`
- `2026-11-30T20:57:51Z | https://www.bayt.com/en/lebanon/jobs/ | 200 242800 0 https://www.bayt.com/en/lebanon/jobs/ text/html; charset=UTF-8`
- `2026-11-30T20:57:51Z | https://www.for9a.com/ | 200 515343 0 https://www.for9a.com/ text/html; charset=utf-8`
- `2026-11-30T20:57:51Z | https://www.hirelebanese.com/ | 200 40217 0 https://www.hirelebanese.com/ text/html; charset=utf-8`
- `2026-11-30T20:57:51Z | https://www.jobsforlebanon.com/ | 200 122205 0 https://www.jobsforlebanon.com/ text/html; charset=UTF-8`
- `2026-11-30T20:57:51Z | https://www.liu.edu.lb/ | 200 81420 1 https://liu.edu.lb/cms26/ text/html; charset=UTF-8`
- `2026-11-30T20:57:51Z | https://www.usek.edu.lb/ | 200 236403 0 https://www.usek.edu.lb/ text/html; charset=utf-8`
- `2026-11-30T20:58:25Z | https://daleel-el3amal.com/robots.txt | 000 0 0 https://daleel-el3amal.com/robots.txt curl: (6) Could not resolve host: daleel-el3amal.com`
- `2026-11-30T20:58:25Z | https://lebanon.un.org/robots.txt | 200 2071 0 https://lebanon.un.org/robots.txt text/plain`
- `2026-11-30T20:58:25Z | https://www.akhtaboot.com/robots.txt | 200 1346 0 https://www.akhtaboot.com/robots.txt text/plain; charset=utf-8`
- `2026-11-30T20:58:25Z | https://www.hirelebanese.com/terms.aspx | 200 10511 0 https://www.hirelebanese.com/terms.aspx text/html; charset=utf-8`
- `2026-11-30T20:58:25Z | https://www.joblebanon.net/robots.txt | 000 0 0 https://www.joblebanon.net/robots.txt curl: (6) Could not resolve host: www.joblebanon.net`
- `2026-11-30T20:58:25Z | https://www.jobsforlebanon.com/terms-and-conditions | 200 100998 1 https://www.jobsforlebanon.com/terms-and-conditions/ text/html; charset=UTF-8`
- `2026-11-30T20:58:25Z | https://www.naukrigulf.com/robots.txt | 000 0 0 https://www.naukrigulf.com/robots.txt curl: (28) Operation timed out after 30012 milliseconds with 0 bytes received`
- `2026-11-30T20:58:31Z | https://www.hirelebanese.com/searchresults.aspx?top=0 | 200 51290 0 https://www.hirelebanese.com/searchresults.aspx?top=0 text/html; charset=utf-8`
- `2026-11-30T20:58:32Z | https://www.jobsforlebanon.com/job?id=b06e3ad3-b6b2-44d6-8aee-2ddf4aefb36a | 200 52713 1 https://www.jobsforlebanon.com/job/?id=b06e3ad3-b6b2-44d6-8aee-2ddf4aefb36a text/html; charset=UTF-8`
- `2026-11-30T20:58:38Z | https://www.jobsforlebanon.com/search/?latest=1 | 200 94930 0 https://www.jobsforlebanon.com/search/?latest=1 text/html; charset=UTF-8`
- `2026-11-30T20:59:16Z | https://www.hirelebanese.com/jobdetails.aspx?id=289594 | 200 16213 0 https://www.hirelebanese.com/jobdetails.aspx?id=289594 text/html; charset=utf-8`
- `2026-11-30T20:59:20Z | https://www.hirelebanese.com/searchresults.aspx?top=0&order=date&keywords=&category=&type=&duration=&country=&state=&city=&emp=&pg=65&s=-1 | 200 17092 0 https://www.hirelebanese.com/searchresults.aspx?top=0&order=date&keywords=&category=&type=&duration=&country=&state=&city=&emp=&pg=65&s=-1 text/html; charset=utf-8`
- `2026-11-30T20:59:57Z | https://www.bayt.com/en/pages/terms/ | 200 122818 0 https://www.bayt.com/en/pages/terms/ text/html; charset=UTF-8`
- `2026-11-30T20:59:57Z | https://www.for9a.com/en/terms | 200 150131 1 https://www.for9a.com/en/privacy-policy text/html; charset=utf-8`
- `2026-11-30T21:00:37Z | https://berytech.org/robots.txt | 200 170 0 https://berytech.org/robots.txt text/plain; charset=utf-8`
- `2026-11-30T21:00:37Z | https://daleelel3amal.com/robots.txt | 000 0 0 https://daleelel3amal.com/robots.txt curl: (6) Could not resolve host: daleelel3amal.com`
- `2026-11-30T21:00:37Z | https://forasna.com/robots.txt | 200 2676 0 https://forasna.com/robots.txt text/plain; charset=utf-8`
- `2026-11-30T21:00:37Z | https://jobs.laimoon.com/robots.txt | 000 0 0 https://jobs.laimoon.com/robots.txt curl: (6) Could not resolve host: jobs.laimoon.com`
- `2026-11-30T21:00:37Z | https://unjobs.org/robots.txt | 200 340 0 https://unjobs.org/robots.txt text/plain; charset=utf-8`
- `2026-11-30T21:00:37Z | https://www.daleel-el3amal.org/robots.txt | 200 1706 1 https://daleel-el3amal.org/robots.txt text/plain`
- `2026-11-30T21:00:37Z | https://www.drjobpro.com/robots.txt | 200 1780 0 https://www.drjobpro.com/robots.txt text/plain; charset=UTF-8`
- `2026-11-30T21:00:37Z | https://www.dubizzle.com.lb/robots.txt | 200 1399 1 https://www.olx.com.lb/robots.txt text/plain; charset=UTF-8`
- `2026-11-30T21:00:37Z | https://www.edarabia.com/robots.txt | 200 3630 0 https://www.edarabia.com/robots.txt text/plain`
- `2026-11-30T21:00:37Z | https://www.expertiserecruitment.com/robots.txt | 403 52 0 https://www.expertiserecruitment.com/robots.txt text/html`
- `2026-11-30T21:00:37Z | https://www.gulftalent.com/robots.txt | 200 4506 0 https://www.gulftalent.com/robots.txt text/plain; charset=utf-8`
- `2026-11-30T21:00:37Z | https://www.lebjobs.com/robots.txt | 404 19 0 https://www.lebjobs.com/robots.txt text/plain`
- `2026-11-30T21:00:37Z | https://www.marj3.com/robots.txt | 200 91 1 https://www.emonovo.com/robots.txt text/plain; charset=utf-8`
- `2026-11-30T21:00:37Z | https://www.mihnati.com/robots.txt | 200 466 0 https://www.mihnati.com/robots.txt text/plain`
- `2026-11-30T21:00:37Z | https://www.neo.gov.lb/robots.txt | 000 0 0 https://www.neo.gov.lb/robots.txt curl: (6) Could not resolve host: www.neo.gov.lb`
- `2026-11-30T21:00:37Z | https://www.opportunitiesforyouth.org/robots.txt | 200 976 1 https://opportunitiesforyouth.org/robots.txt text/plain; charset=utf-8`
- `2026-11-30T21:01:05Z | https://daleel-el3amal.org/ | 200 33653 0 https://daleel-el3amal.org/ text/html; charset=UTF-8`
- `2026-11-30T21:01:05Z | https://lebanon.un.org/en/jobs | 200 49670 0 https://lebanon.un.org/en/jobs text/html; charset=UTF-8`
- `2026-11-30T21:01:05Z | https://www.edarabia.com/jobs/lebanon/ | 200 225240 0 https://www.edarabia.com/jobs/lebanon/ text/html; charset=UTF-8`
- `2026-11-30T21:01:05Z | https://www.for9a.com/sitemap/opportunities | 200 320337 0 https://www.for9a.com/sitemap/opportunities text/xml; charset=utf-8`
- `2026-11-30T21:01:05Z | https://www.lebjobs.com/ | 404 19 0 https://www.lebjobs.com/ text/plain`
- `2026-11-30T21:01:23Z | https://daleel-el3amal.org/jobs | 200 80174 0 https://daleel-el3amal.org/jobs text/html; charset=UTF-8`
- `2026-11-30T21:01:30Z | https://daleel-el3amal.org/terms-and-conditions | 200 28079 0 https://daleel-el3amal.org/terms-and-conditions text/html; charset=UTF-8`
- `2026-11-30T21:01:34Z | https://daleel-el3amal.org/jobs/grants-and-program-officer | 200 31552 0 https://daleel-el3amal.org/jobs/grants-and-program-officer text/html; charset=UTF-8`
- `2026-11-30T21:01:58Z | https://lb.opensooq.com/robots.txt | 200 9018 0 https://lb.opensooq.com/robots.txt text/plain`
- `2026-11-30T21:01:58Z | https://www.labor.gov.lb/robots.txt | 404 1245 0 https://www.labor.gov.lb/robots.txt text/html`
- `2026-11-30T21:01:58Z | https://www.olx.com.lb/en/jobs/ | 200 440408 0 https://www.olx.com.lb/en/jobs/ text/html; charset=utf-8`
- `2026-11-30T21:02:27Z | https://www.for9a.com/en/opportunity/country/Lebanon | 404 65296 0 https://www.for9a.com/en/opportunity/country/Lebanon text/html; charset=utf-8`
- `2026-11-30T21:02:46Z | https://catalog.lau.edu.lb/ | 403 4547 0 https://catalog.lau.edu.lb/ text/html; charset=UTF-8`
- `2026-11-30T21:02:46Z | https://www-banner.aub.edu.lb/robots.txt | 200 26 0 https://www-banner.aub.edu.lb/robots.txt text/plain`
- `2026-11-30T21:02:46Z | https://www.aub.edu.lb/registrar/Pages/catalogue.aspx | 200 106098 2 https://www.aub.edu.lb/Registrar/Pages/default.aspx text/html; charset=utf-8`
- `2026-11-30T21:02:46Z | https://www.aust.edu.lb/robots.txt | 200 71 0 https://www.aust.edu.lb/robots.txt text/plain`
- `2026-11-30T21:02:46Z | https://www.balamand.edu.lb/ | 200 239239 1 http://www.balamand.edu.lb/home/Pages/default.aspx text/html; charset=utf-8`
- `2026-11-30T21:02:46Z | https://www.bau.edu.lb/ | 200 557781 0 https://www.bau.edu.lb/ text/html; charset=utf-8`
- `2026-11-30T21:02:46Z | https://www.rhu.edu.lb/robots.txt | 200 106 0 https://www.rhu.edu.lb/robots.txt text/plain`
- `2026-11-30T21:02:46Z | https://www.ua.edu.lb/robots.txt | 200 366 0 https://www.ua.edu.lb/robots.txt text/plain`
- `2026-11-30T21:02:46Z | https://www.ul.edu.lb/ | 200 202963 0 https://www.ul.edu.lb/ text/html; charset=UTF-8`
- `2026-11-30T21:02:46Z | https://www.usj.edu.lb/ | 200 398593 2 https://usj.edu.lb/fr text/html; charset=utf-8`
- `2026-11-30T21:03:17Z | https://ul.edu.lb/ar/majors-main | 200 60112 0 https://ul.edu.lb/ar/majors-main text/html; charset=UTF-8`
- `2026-11-30T21:03:17Z | https://www.aub.edu.lb/academics/Pages/majors_programs.aspx | 200 72068 0 https://www.aub.edu.lb/academics/Pages/majors_programs.aspx text/html; charset=utf-8`
- `2026-11-30T21:03:17Z | https://www.balamand.edu.lb/CurrentStudents/Pages/Catalogue.aspx | 200 103510 0 https://www.balamand.edu.lb/CurrentStudents/Pages/Catalogue.aspx text/html; charset=utf-8`
- `2026-11-30T21:03:17Z | https://www.bau.edu.lb/Program/Business-Administration/Bachelor/Accounting | 200 209720 0 https://www.bau.edu.lb/Program/Business-Administration/Bachelor/Accounting text/html; charset=utf-8`
- `2026-11-30T21:03:17Z | https://www.usj.edu.lb/fr/catalogue | 200 341141 1 https://usj.edu.lb/fr/catalogue text/html; charset=utf-8`
- `2026-11-30T21:04:01Z | https://www.bau.edu.lb/Course/Business-Administration/Auditing-BACC402 | 200 137317 0 https://www.bau.edu.lb/Course/Business-Administration/Auditing-BACC402 text/html; charset=utf-8`
- `2026-11-30T21:04:01Z | https://www.usek.edu.lb/discover | 200 1691347 0 https://www.usek.edu.lb/discover text/html; charset=utf-8`
- `2026-11-30T21:04:01Z | https://www.usj.edu.lb/catalogue/26-27 | 200 499977 2 https://usj.edu.lb/fr/catalogue/26-27 text/html; charset=utf-8`
- `2026-11-30T21:05:08Z | https://www.aust.edu.lb/ | 200 12395 0 https://www.aust.edu.lb/ text/html; charset=utf-8`
- `2026-11-30T21:05:08Z | https://www.balamand.edu.lb/CurrentStudents/Pages/CourseOffering.aspx | 200 95085 0 https://www.balamand.edu.lb/CurrentStudents/Pages/CourseOffering.aspx text/html; charset=utf-8`
- `2026-11-30T21:05:08Z | https://www.bau.edu.lb/sitemap.xml | 200 134437 0 https://www.bau.edu.lb/sitemap.xml text/html; charset=utf-8`
- `2026-11-30T21:05:08Z | https://www.rhu.edu.lb/ | 200 165338 1 https://www.rhu.edu.lb/home text/html; charset=utf-8`
- `2026-11-30T21:05:08Z | https://www.ua.edu.lb/ | 200 211 0 https://www.ua.edu.lb/ text/html; charset=utf-8`
- `2026-11-30T21:05:08Z | https://www.usek.edu.lb/academics/programs | 000 0 0 https://www.usek.edu.lb/academics/programs curl: (56) schannel: server closed abruptly (missing close_notify)`
- `2026-11-30T21:05:45Z | https://www.aub.edu.lb/Pages/CopyRight.aspx | 200 69269 0 https://www.aub.edu.lb/Pages/CopyRight.aspx text/html; charset=utf-8`
- `2026-11-30T21:05:45Z | https://www.usek.edu.lb/academics/programs | 200 262911 0 https://www.usek.edu.lb/academics/programs text/html; charset=utf-8`
- `2026-11-30T21:06:25Z | https://liu.edu.lb/cms26/public/page.php?slug=school-of-engineering | 200 72494 0 https://liu.edu.lb/cms26/public/page.php?slug=school-of-engineering text/html; charset=UTF-8`
- `2026-11-30T21:06:25Z | https://liu.edu.lb/robots.txt | 404 808 0 https://liu.edu.lb/robots.txt text/html`
- `2026-11-30T21:06:25Z | https://www.aust.edu.lb/sitemap.xml | 200 67003 0 https://www.aust.edu.lb/sitemap.xml text/xml`
- `2026-11-30T21:06:25Z | https://www.rhu.edu.lb/academics/course-offerings | 200 106792 0 https://www.rhu.edu.lb/academics/course-offerings text/html; charset=utf-8`
- `2026-11-30T21:06:25Z | https://www.usek.edu.lb/academics/programs/bachelor-of-arts-in-history | 200 259995 0 https://www.usek.edu.lb/academics/programs/bachelor-of-arts-in-history text/html; charset=utf-8`
- `2026-11-30T21:06:43Z | https://www.aust.edu.lb/facultydetails/faculty-of-arts-and-sciences/undergraduate-programs/bs-in-computer-science-107-crhr/135 | 200 10305 0 https://www.aust.edu.lb/facultydetails/faculty-of-arts-and-sciences/undergraduate-programs/bs-in-computer-science-107-crhr/135 text/html; charset=utf-8`
- `2026-11-30T21:06:45Z | https://www.aust.edu.lb/assets/js/_services.js?v=2 | 200 76232 0 https://www.aust.edu.lb/assets/js/_services.js?v=2 application/javascript`
- `2026-11-30T21:07:28Z | https://ul.edu.lb/ar/colleges-faculties-details/311/ | 404 15580 0 https://ul.edu.lb/ar/colleges-faculties-details/311/ text/html; charset=UTF-8`
- `2026-11-30T21:07:28Z | https://www.bau.edu.lb/Program/Engineering/Bachelor/Biomedical-Engineering | 200 259722 0 https://www.bau.edu.lb/Program/Engineering/Bachelor/Biomedical-Engineering text/html; charset=utf-8`
- `2026-11-30T21:07:28Z | https://www.lau.edu.lb/ | 403 4547 0 https://www.lau.edu.lb/ text/html; charset=UTF-8`
- `2026-11-30T21:07:28Z | https://www.usek.edu.lb/usek-documents | 200 322299 0 https://www.usek.edu.lb/usek-documents text/html; charset=utf-8`
