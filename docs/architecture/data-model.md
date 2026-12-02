# Data model

Work phase P2. Companion to [`architecture.md`](architecture.md). All
durable data lives in PostgreSQL. Redis holds only coordination state
that can be rebuilt (section 12).

Column lists show what matters for the design; exact types, indexes and
names are fixed by the migrations in the phase that builds each part.
This version includes the changes that followed the independent review
(architecture, section 17).

## 1. Overview

```mermaid
erDiagram
    sites ||--o{ crawls : "has"
    sites ||--o{ pages : "has"
    crawls ||--o{ crawl_tasks : "contains"
    crawl_tasks ||--o{ fetches : "produces"
    raw_bodies ||--o{ fetches : "body of"
    pages ||--o{ fetches : "fetched as"
    pages ||--o| documents : "becomes"
    pages ||--o{ page_events : "history"
    pages ||--o{ links : "source of"
    documents ||--o{ document_versions : "has"
    raw_bodies ||--o{ document_versions : "extracted from"
    documents ||--o| listings : "current fields"
    places ||--o{ places : "parent of"
    places ||--o{ place_aliases : "also written as"
    places ||--o{ listings : "located in"
    crawl_tasks ||--o{ dead_letters : "failed as"
    fetches ||--o{ extraction_rejects : "rejected"
    users ||--o{ crawls : "started"
```

| Group | Tables |
|-------|--------|
| Crawling | `sites`, `crawls`, `crawl_tasks`, `dead_letters` |
| Raw data | `fetches`, `raw_bodies` |
| Pages and documents | `pages`, `page_events`, `documents`, `document_versions`, `extraction_rejects` |
| Listing fields | `listings` |
| Links | `links` |
| Places | `places`, `place_aliases` |
| Access | `users` |

## 2. Crawling

### `sites`

One row per configured site entry: `id`, `key` (`isold`, `confidence`,
`pbm`, and one per test-site host), `name`, `base_url`, `fetcher`.

### `crawls`

One row per crawl run.

| Column | Purpose |
|--------|---------|
| `id`, `site_id` | |
| `mode` | `full` or `incremental` (architecture, section 8.7) |
| `status` | `pending`, `running`, `completed`, `failed`, `cancelled` |
| `started_at`, `finished_at`, `started_by` | |
| `max_pages` | The limit in force |
| `capped` | True if the page limit was reached |
| `complete` | True only if the crawl finished, was not capped, and every list page ended as `done` with content |
| `failure_reason` | For example "host refused requests" |

- **One running crawl per site.** A partial unique index allows at most
  one crawl in `pending` or `running` per site.
- **The scheduler sets the status.** A crawl is `completed` when no task
  is left in `pending`, `queued`, `in_progress` or `retry_wait`.
- **Progress is not stored as counters.** It is counted from
  `crawl_tasks` by state, so it cannot drift.

### `crawl_tasks`

The frontier: one row per URL per crawl (architecture, section 4).

| Column | Purpose |
|--------|---------|
| `id` | Carried in the queue message |
| `crawl_id`, `site_id` | |
| `url`, `url_hash` | Normalized URL and its hash |
| `kind` | `list`, `listing` or `robots` |
| `depth`, `discovered_from` | For the depth rule and for explaining the crawl |
| `carried` | Values the list card stated for this URL: the offer type, the card's hash |
| `state` | `pending`, `queued`, `in_progress`, `retry_wait`, `done`, `dead`, `skipped`, `cancelled` |
| `outcome` | For `done`: `stored`, `unchanged`, `not_modified`, `missing`, `no_document`, `alias`, `rejected`, `redirected` |
| `state_changed_at`, `created_at` | For the sweeper and for timing the benchmark |
| `lock_token`, `locked_by` | Set by the claim; checked by the result transaction |
| `attempts` | Fetch attempts that ended in a retryable error; reset by an admin retry |
| `unfinished_deliveries` | Claims that never came back; reset on every controlled exit |
| `fetch_seq` | Counts every fetch of this task; **never reset** |
| `times_dead` | How often the task reached `dead` |
| `next_attempt_at` | When a `retry_wait` task is due |
| `last_error`, `skip_reason` | |

**Unique:** `(crawl_id, url_hash)`. Inserting a task uses "insert, on
conflict do nothing", so a URL found twice is one task.

### `dead_letters`

One row each time a task reaches `dead`: `task_id`, `death_no` (the
task's `times_dead` at that moment), `crawl_id`, `url`, `last_error`,
`attempts`, `unfinished_deliveries`, `failed_at`, `status` (`open`,
`retried`), `retried_at`, `retried_by`.

**Unique:** `(task_id, death_no)`.

**Retry** does not create a new task, because the URL already has one in
its crawl. It sets the same task back to `pending`, with `attempts` and
`unfinished_deliveries` at zero, and marks the dead-letter row
`retried`. If the task dies again, a second row records it. `fetch_seq`
keeps counting, so the fetch records of the retry do not collide with
the earlier ones.

## 3. Raw data

### `raw_bodies` — each distinct body stored once (D-027)

| Column | Purpose |
|--------|---------|
| `hash` (primary key) | SHA-256 of the body bytes |
| `body` | The bytes, compressed |
| `size`, `content_type`, `first_seen_at` | |

For a JavaScript page the body is the rendered HTML after the
render-proof selector appeared.

A static page that returns the same bytes on ten crawls costs one row
here. Rendered pages rarely repeat byte for byte, so on the JavaScript
site there is little saving; that is accepted.

### `fetches` — every request recorded

| Column | Purpose |
|--------|---------|
| `id` | |
| `task_id`, `fetch_seq` | The task and its running fetch number |
| `crawl_id` | |
| `page_id` | Empty for failures before a page is known, and for robots.txt |
| `url`, `final_url` | Requested and, for the browser, where it ended |
| `fetcher` | `http` or `browser` |
| `status_code` | Including 304, 404, 429 |
| `request_headers`, `response_headers` | As JSON; includes validators and `Retry-After` |
| `fetched_at`, `duration_ms` | |
| `body_hash` | Reference to `raw_bodies`; empty for 304 and for failures |
| `carried` | Copy of the task's carried values, so extraction can be repeated without the task |
| `error` | Timeout, connection error, render proof missing |

**Unique:** `(task_id, fetch_seq)`.

This table answers the brief's "raw HTML, status code and fetch time",
and it is the audit trail of what was asked of each site, and when.

**What it does not hold.** A fetch whose worker died before committing
leaves no row: the request happened, and only the web server knows it.
This cannot be avoided without writing before every request, and it is
accepted; the redelivered job fetches again.

## 4. Pages, documents and versions

### `pages`

One row per URL per site, across all crawls.

| Column | Purpose |
|--------|---------|
| `id`, `site_id` | |
| `url`, `url_hash` | **Unique** `(site_id, url_hash)` |
| `kind`, `lang` | `list` or `listing`; language |
| `variant_of` | For a language variant: the page it is a variant of |
| `canonical_page_id` | Set when the page declares another known page as canonical |
| `first_seen_at`, `last_seen_at`, `last_fetch_id` | |
| `last_body_hash` | The latest body actually received; a 304 does not change it |
| `card_hash` | Hash of the listing's card on the list page, for incremental crawls |
| `etag`, `last_modified` | Validators for the next conditional request |
| `state` | `active` or `removed` |
| `missing_count`, `removed_at` | Section 6 |

`GET /pages/{id}/raw` serves `last_body_hash`, so it works after a 304
too.

### `documents`

One per listing page that produced valid content.

| Column | Purpose |
|--------|---------|
| `id`, `page_id` | `page_id` is unique |
| `site_id` | |
| `site_ref` | The site's own reference, such as `IH143115` |
| `variant_group` | Shared by the language variants of one listing |
| `current_version`, `created_at` | |

List pages get no document. Their links are stored (section 7), and
their raw bodies and fetches are kept.

### `document_versions`

| Column | Purpose |
|--------|---------|
| `id`, `document_id`, `version` | **Unique** `(document_id, version)`; versions count 1, 2, 3 |
| `content_hash` | Hash of the cleaned content and the stable fields |
| `title` | |
| `blocks` | The cleaned content as an ordered list of blocks (JSON) |
| `text` | The same content as plain text, for search and snippets |
| `fields` | The listing fields of this version, with their sources (JSON) |
| `lang` | |
| `crawl_id`, `fetch_id` | Where it came from |
| `raw_body_hash` | The exact bytes it was extracted from |
| `extractor_version` | Version of the extraction code and site configuration |
| `change_source` | `content` (the site changed) or `extractor` (section 9) |
| `created_at` | Crawl time |
| `search_en`, `search_simple` | Full-text vectors (section 9) |

**Unique:** `(document_id, fetch_id, extractor_version)`. Together with
a row lock on the document while comparing hashes, this makes "create a
version if the content changed" safe to run twice.

A new version is created only when `content_hash` differs from the
current version's. Old versions are never changed or deleted. If a
listing changes from A to B and back to A, that is three versions: the
history shows what the site showed at each time.

**What the hash covers.** The cleaned blocks and the stable fields.
Values that change without the listing changing are left out: relative
ages ("listed 3 days ago"), view counters, and the site's
"last modified" stamp. They are stored, and they do not create
versions.

**Blocks.** Each block has a type and content:

| Type | Content |
|------|---------|
| `heading` | Level and text |
| `paragraph` | Text |
| `list` | Items |
| `table` | Rows and columns, with header cells marked, and where it came from: `table_markup` or `detail_list` |

Scripts, styles, navigation, footers, advertisements and contact details
are removed before blocks are built.

**Tables (D-035).** This is the extra content type the brief asks for.
No PDFs are handled.

- A real HTML `<table>` becomes a `table` block: one row per `<tr>`,
  one cell per `<td>` or `<th>`, header cells marked.
- A listing's "property details" (label and value pairs such as
  "Bedrooms: 3") becomes a `table` block with two columns, marked
  `detail_list`.

The three real sites use lists for their details, not table markup; the
report says so. Extraction from real table markup is proven on a page
of the local test site that contains a real HTML `<table>`.

### The document schema

Every cleaned document is validated before it is stored. Required: ID,
URL, site, title, at least one content block, content hash, crawl time,
version. Listing fields are validated by type and range (a price is a
positive number; a currency is one of the known codes; an area is
between sensible bounds).

### `extraction_rejects`

A document that fails validation is not stored. A row records
`fetch_id`, `page_id`, `reason` (which rule failed), `details`,
`extractor_version`, `created_at`. **Unique:**
`(fetch_id, extractor_version)`. The reason is also logged. The raw
body stays, so the page can be extracted again later.

A reject is never counted as a missing listing (section 6).

## 5. Listing fields

### `listings` — the current fields of each document

A projection of the current version's `fields`, in typed columns, for
filtering and comparing. It can always be rebuilt from
`document_versions`.

| Column | Notes |
|--------|-------|
| `document_id` (primary key) | |
| `offer_type` | `rent`. Sale-only listings are not stored (D-015) |
| `also_for_sale` | True when the page offers both, as seen on iSOLD |
| `property_type` | Apartment, house, villa, chalet, office, shop, land, other |
| `price_amount` | As shown by the site; empty for "Price on request" |
| `price_currency` | `USD` or `LBP`, as shown; never converted |
| `price_period` | `month`, `year` or `unknown` |
| `price_monthly` | Derived: `price_amount` for `month`, `price_amount / 12` for `year`, empty for `unknown` |
| `bedrooms`, `bathrooms`, `area_m2`, `floor`, `furnished` | |
| `date_posted`, `date_modified` | As stated by the site |
| `location_text` | The location as the site wrote it, after contact removal |
| `latitude`, `longitude` | When the site gives them (PBM does) |
| `place_id`, `place_match_method`, `place_match_score`, `place_matched_at` | Section 8 |
| `field_sources` | For each field: `stated` or `inferred`, and how (JSON) |

### Stated or inferred (D-015)

Every field records where its value came from:

| Source | Meaning | Example |
|--------|---------|---------|
| `stated:json_ld` | The page's structured data | PBM price and currency |
| `stated:page` | A labelled field on the page | iSOLD "$1,700 / month" |
| `stated:list` | The list card or the list's filter | Confidence "Rental" |
| `inferred:<rule>` | A named rule deduced it | Confidence price period |

The API returns the source with the value, and the UI shows inferred
values differently from stated ones. An inferred value is never
presented as stated.

**Known case: the price period on Confidence Real Estate (D-036).** The
site states a rental price without a period, on the card and on the
listing page. The rule, in order:

1. If the listing's own text states a period ("per year", "yearly",
   "سنوي", "per month", "شهري"), that period is stored as
   `stated:page`.
2. Otherwise, if the amount is clearly a yearly or a sale amount (at or
   above a configurable threshold for its property type), the period
   is `unknown`. `price_monthly` stays empty and the listing is **kept
   out of monthly comparisons**. Nothing is guessed.
3. Otherwise the period is `month`, stored as `inferred:default_month`.

An inferred period is shown as inferred in the UI and carries the same
mark in every export. The thresholds are configuration; the proposed
starting values are in D-036 and are not yet confirmed.

### Prices

- The original amount, currency and period are always kept.
- `price_monthly` exists so that a yearly price on PBM and a monthly
  price on iSOLD can be compared.
- Amounts in different currencies are never mixed. A comparison is made
  within one currency. No exchange rate is applied in Phase 1.

## 6. Removed listings (D-028)

A listing that is gone is **marked removed, never deleted**, and it is
marked only when there is positive evidence.

### When a listing counts as missing

Only in a crawl that is **full and complete** (`crawls.complete`: it
finished, it was not capped by the page limit, and every list page was
fetched with content). Then a listing page is missing if either:

- its own fetch ended as `done: missing` (404, 410, or the site's
  "not found" marker); or
- the crawl has no task for its URL at all, which means no list page
  showed it.

These do **not** count as missing: a validation reject, a failed fetch,
a task in the dead-letter list, a capped or failed crawl, an incremental
crawl.

A language variant is not found through list pages. It follows the page
it is a variant of: it is missing when that page is.

### The rule

| Event | Effect |
|-------|--------|
| Missing in a full, complete crawl | `missing_count + 1` |
| Fetched with content in any crawl | `missing_count = 0`; if it was `removed`, it becomes `active` again |
| `missing_count` reaches 3 | `state = removed`, `removed_at` set |
| Any other crawl | No change |

Three is a configuration value. One missing crawl proves little.

The scheduler applies the rule once, when a full crawl completes. The
count is increased in the same transaction that inserts the
`page_events` row for that page and crawl, and only if that insert
happened; running the check twice counts once.

A removed listing keeps its documents and versions. It is still found
by ID and in history; searches exclude it unless asked.

### `page_events`

One row per change of fate: `page_id`, `crawl_id`, `event` (`first_seen`,
`missing`, `removed`, `reappeared`), `at`. **Unique:**
`(page_id, crawl_id, event)`.

## 7. Links

### `links`

The links each page contains, for list pages and listing pages alike.

| Column | Purpose |
|--------|---------|
| `source_page_id` | The page the link is on |
| `target_url`, `target_url_hash` | Normalized |
| `target_page_id` | Filled when the target is a known page |
| `link_text` | After contact removal |
| `kind` | `internal`, `external` |
| `followed` | Whether the crawl follows this kind of link (architecture, section 8.6) |
| `first_seen_at`, `last_seen_at`, `last_seen_crawl_id` | When the link was first and last present |
| `present` | False once a later fetch of the page no longer shows it |

**Unique:** `(source_page_id, target_url_hash)`. Storing the links of a
page is an upsert, so a job that runs twice changes nothing.

This gives the current link graph ("which pages link to which") and its
history by first and last sighting, without tying links to document
versions, which list pages do not have.

Links whose target is a phone number, an e-mail address, WhatsApp or
Telegram are **not stored at all**.

## 8. Places (D-029)

Rents are compared by area, and each site writes areas its own way:
"Achrafieh", "Ashrafieh", "الأشرفية", "Beirut - Achrafieh". A table of
places makes them one.

### `places`

| Column | Purpose |
|--------|---------|
| `id`, `parent_id` | A tree |
| `level` | `governorate`, `district` or `locality` |
| `name_en`, `name_ar` | |
| `latitude`, `longitude` | A point, where known |

### `place_aliases`

| Column | Purpose |
|--------|---------|
| `place_id` | |
| `alias`, `alias_normalized` | The spelling, and its normalized form (lower case, no punctuation, Arabic letters unified) |
| `lang` | |
| `source` | Where the spelling was seen: a site key, or the seed |

**Unique:** `(place_id, alias_normalized)`.

### Matching

Each listing keeps `location_text` as written. Matching is a separate,
repeatable step:

1. Exact match of the normalized text against the aliases.
2. Match of the parts of the text (locality, then district), using the
   tree to resolve names that exist in two districts.
3. No match: `place_id` stays empty, and the unmatched spelling is
   listed for review.

The listing stores the place, the method and a score. Matching by
nearest coordinates is possible later for sites that give them; it is
not planned for Phase 1.

**Re-matching without crawling.** When aliases or places are added, a
job runs matching again over all listings from their stored
`location_text`. No request to any site is needed.

The table is seeded by the `migrate` service from a file in the
repository. Governorates and districts are a fixed, small set;
localities grow from the spellings the three sites actually use. Where
the seed data comes from, and its licence, is recorded when the file is
created.

## 9. Search and re-extraction

### Full-text search in two configurations (D-030)

Each version has two vectors, built from `title` and `text`:

| Column | Configuration | Good for |
|--------|---------------|----------|
| `search_en` | `english` | English words, with stemming: "apartments" finds "apartment" |
| `search_simple` | `simple` | Arabic, names, references and numbers, matched as written |

Arabic text is normalized before it goes into `search_simple`:
diacritics and elongation marks removed, forms of alef, yaa and taa
marbuta unified. The same normalization is applied to the query.

A search runs against both vectors and combines the ranks. Snippets with
highlighted terms come from PostgreSQL's headline function over `text`.
Both columns have a GIN index. This is a real full-text index, not a
`LIKE` search.

**A correction.** The plan for this phase said that PostgreSQL has no
Arabic stemmer. That is not accurate: since version 12 it ships an
`arabic` configuration. The two-configuration design above is kept, as
Mariam asked, and for a real reason: listings mix English and Arabic in
one text, references and place names must match exactly, and our own
normalization behaves predictably. Whether the built-in `arabic`
configuration finds more of what users type is tested in P8
(architecture, section 15), and the report will state the true reason.

### Re-running extraction on stored bodies (D-027)

Extraction reads four things: the raw body, the carried values, the
site configuration and its own code. The first two are stored with each
fetch, so extraction can be run again at any time.

- Every version records `raw_body_hash` and `extractor_version`.
- A re-extraction job, run from the command line, takes each document's
  latest fetch, runs the current extractor on its body and carried
  values, validates, and compares hashes.
- If the result differs, it writes a new version with
  `change_source = extractor`. The earlier version stays.

So a wrong selector or a new field is fixed in the stored data without
one new request to the sites. Version history stays honest, because a
change made by the extractor is labelled differently from a change made
by the site.

Running it over rejected pages too is a small extension, left for when
it is needed.

## 10. Idempotent writes

Jobs can run more than once. Every write has a key that makes the
second run a no-op.

| Write | Key or guard | Second run |
|-------|--------------|------------|
| Claim a task | Conditional update: only `queued` becomes `in_progress` | No row changes; the message is dropped |
| New task | `(crawl_id, url_hash)` | Nothing inserted |
| Fetch record | `(task_id, fetch_seq)` | Nothing inserted |
| Raw body | `hash` | Nothing inserted |
| Page | `(site_id, url_hash)` | Row updated to the same values |
| Document | `page_id` | Nothing inserted |
| Version | `(document_id, fetch_id, extractor_version)`, under a row lock on the document | Nothing inserted |
| Reject | `(fetch_id, extractor_version)` | Nothing inserted |
| Link | `(source_page_id, target_url_hash)` | Row updated to the same values |
| Page event and `missing_count` | `(page_id, crawl_id, event)`; the count changes only if the event was inserted | Nothing changes |
| Dead letter | `(task_id, death_no)` | Nothing inserted |
| Task result | Lock token checked under a row lock | Rolled back if the token changed |

The fetch record, the raw body, the page, the version, the links, the
new `pending` tasks and the task's final state are written in **one
transaction**, which begins by locking the task row and checking its
lock token. Either all of it exists or none of it does.

## 11. Access and export

### `users`

`id`, `username` (unique), `password_hash`, `role` (`admin` or
`viewer`), `created_at`.

### Export

The sample export for the deliverables is built from
`document_versions` and `listings`: cleaned documents only, with all
versions of at least one document. It never includes `raw_bodies`, and
cleaned content has no contact details (D-015).

## 12. What lives in Redis

None of this is a source of truth; all of it can be lost and rebuilt.

| Key | Purpose | If lost |
|-----|---------|---------|
| Token bucket per host | Rate limit | Starts full; at most one extra request |
| Pause per host | `Retry-After` and backoff pauses | The host may be asked once early; the next 429 sets the pause again |
| Circuit breaker per host | Failure window, state, probe permit | Starts closed; reopens on new failures |
| robots.txt per host | Cached rules, or a short-lived failure mark | Fetched again |
| Seen set per crawl | "Result stored"; a fast filter before inserting tasks | Rebuilt from tasks in state `done`; the database key still prevents duplicates |
| Worker heartbeats | Who is alive, for `/health` and the sweeper | Written again within seconds. Meanwhile the sweeper may hand a running task to another worker; the lock token makes that safe |

## 13. What building it changed (P5)

The sections above are the design of P2. Building and running it on
the two static sites changed these points (decision D-051):

- **`links`** are unique per `(source_page_id, target_url_hash)`: the
  current links of a page, updated at each crawl, not one row per
  version. `followed` says whether the crawler made a task of the link.
- **`extractor_version`** is the version of the code plus a hash of the
  site's extraction rules. Changing a rule in `config/sites.yaml` is
  enough for `extract rerun` to produce new versions, marked
  `change_source = extractor`.
- **`pages.card_hash`** keeps a hash of the listing's card on the list
  page. Neither static site sends `ETag` or `Last-Modified`, so an
  incremental crawl decides from the card whether to fetch a listing.
  Conditional requests are used where a site sends validators (the
  test site does).
- **Places.** Only governorates and districts are seeded
  (`config/places.yaml`). A locality is learned when a listing names
  it together with a known district ("Hadath, Baabda"). Matching is by
  exact alias only; there is no score. A name shared by a governorate
  and its district (Beirut) means the district. `places.source` says
  where a place came from.
- **Missing listings.** Three signals count: status 404 or 410 (iSOLD
  answers 410), a redirect to the site's "not found" page (PBM answers
  302 to `/not-found`), and a page with status 200 that says the
  listing does not exist.
- **`listings.site_key`** and **`documents.site_key`** hold the key of
  `config/sites.yaml`; there is no `sites` table.
- **Language versions** (PBM's Arabic pages) are separate documents
  with the same `reference`. Comparisons must count a property once.

## 14. What building it changed (P7)

- **Search columns.** `search_en` and `search_simple` are generated
  columns of `document_versions`: PostgreSQL fills them from `title`
  and `text` at every insert, and filled them for the stored versions
  when the migration ran. No code path can forget them. The title
  weighs more than the text.
- **`search_normalize`** is a database function, used for the stored
  text and for the query. It removes the Arabic marks and the
  elongation mark, unifies the forms of alef, alef maqsura with yaa
  and taa marbuta with haa, and turns Arabic-Indic digits into
  Western digits.
- **Only current versions are searched.** The index covers every
  version; the query joins on `documents.current_version`.
- **`users`** is as designed, with a check that the role is `admin`
  or `viewer`.
- **One property, two languages.** The search and the rents group by
  `variant_group`, so a listing with an English and an Arabic page
  counts once (D-059).
