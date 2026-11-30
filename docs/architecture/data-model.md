# Data model

Work phase P2. Companion to [`architecture.md`](architecture.md). All
durable data lives in PostgreSQL. Redis holds only coordination state
that can be rebuilt (section 12).

Column lists show what matters for the design; exact types, indexes and
names are fixed by the migrations in the phase that builds each part.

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
    documents ||--o{ document_versions : "has"
    raw_bodies ||--o{ document_versions : "extracted from"
    documents ||--o| listings : "current fields"
    document_versions ||--o{ links : "contains"
    pages ||--o{ links : "target of"
    places ||--o{ places : "parent of"
    places ||--o{ place_aliases : "also written as"
    places ||--o{ listings : "located in"
    crawl_tasks ||--o| dead_letters : "failed as"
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

One row per configured site: `id`, `key` (`isold`, `confidence`, `pbm`,
`testsite`), `name`, `base_url`, `fetcher`, `config_hash` (hash of the
site's configuration, so a crawl records which configuration it used).

### `crawls`

One row per crawl run: `id`, `site_id`, `mode` (`full` or
`incremental`), `status` (`pending`, `running`, `completed`, `failed`,
`cancelled`), `started_at`, `finished_at`, `started_by` (user),
`limits` (depth, page count), `config_hash`, `complete` (true only if
every list page was fetched successfully; section 6 depends on it).

Progress is not stored as counters. It is counted from `crawl_tasks` by
state, so it cannot drift.

### `crawl_tasks`

The frontier: one row per URL per crawl (architecture, section 4).

| Column | Purpose |
|--------|---------|
| `id` | Carried in the queue message |
| `crawl_id`, `site_id` | |
| `url`, `url_hash` | Normalized URL and its hash |
| `kind` | `list` or `listing` |
| `depth`, `discovered_from` | For the depth limit and for explaining the crawl |
| `carried` | Values the list card stated for this URL, such as the offer type |
| `state` | `queued`, `in_progress`, `retry_wait`, `done`, `skipped`, `dead` |
| `attempts` | Fetch attempts that ended in a retryable error |
| `deliveries` | Times the message was handed to a worker |
| `next_attempt_at` | When a `retry_wait` task is due |
| `locked_by`, `locked_at` | Which worker has it, since when |
| `last_error`, `skip_reason` | |

**Unique:** `(crawl_id, url_hash)`. Inserting a task uses "insert, on
conflict do nothing", so a URL found twice is one task.

### `dead_letters`

One row per task that ended as `dead`: `task_id` (unique), `crawl_id`,
`url`, `last_error`, `attempts`, `deliveries`, `failed_at`, `status`
(`open`, `retried`), `retried_at`, `retried_by`.

Retrying creates a fresh task for the same URL and marks the row
`retried`. The row is kept as history.

## 3. Raw data

### `raw_bodies` — each distinct body stored once (D-027)

| Column | Purpose |
|--------|---------|
| `hash` (primary key) | SHA-256 of the body bytes |
| `body` | The bytes, compressed |
| `size`, `content_type`, `first_seen_at` | |

For a JavaScript page the body is the rendered HTML after the
render-proof selector appeared.

A page that returns the same bytes on ten crawls costs one row here.
Inserting uses "on conflict do nothing".

### `fetches` — every request recorded

| Column | Purpose |
|--------|---------|
| `id` | |
| `task_id`, `crawl_id`, `page_id` | |
| `attempt` | Attempt number within the task |
| `url`, `final_url` | Requested and after redirects |
| `fetcher` | `http` or `browser` |
| `status_code` | Including 304, 404, 429 |
| `request_headers`, `response_headers` | As JSON; includes validators and `Retry-After` |
| `fetched_at`, `duration_ms` | |
| `body_hash` | Reference to `raw_bodies`; empty for 304 and for failures |
| `error` | Timeout, connection error, render-proof missing |

**Unique:** `(task_id, attempt)`. A job that runs twice for the same
attempt writes one row.

This table answers the brief's "raw HTML, status code and fetch time",
and it is the audit trail: what was asked of each site, and when.

## 4. Pages, documents and versions

### `pages`

One row per URL per site, across all crawls.

| Column | Purpose |
|--------|---------|
| `id`, `site_id` | |
| `url`, `url_hash` | **Unique** `(site_id, url_hash)` |
| `kind`, `lang` | `list` or `listing`; language |
| `canonical_page_id` | Set when the page declares another page as canonical |
| `first_seen_at`, `last_seen_at`, `last_fetch_id` | |
| `etag`, `last_modified` | Validators for the next conditional request (static sites only) |
| `state` | `active` or `removed` |
| `missing_count`, `removed_at` | Section 6 |

### `documents`

One per listing page that produced valid content: `id`, `page_id`
(unique), `site_id`, `site_ref` (the site's own reference, such as
`IH143115`), `current_version`, `created_at`.

Language variants of one listing (PBM in English and Arabic) are
separate documents with the same `site_ref`, linked by `variant_group`.

### `document_versions`

| Column | Purpose |
|--------|---------|
| `id`, `document_id`, `version` | **Unique** `(document_id, version)`; versions count 1, 2, 3 |
| `content_hash` | Hash of the cleaned content and fields |
| `title` | |
| `blocks` | The cleaned content as an ordered list of blocks (JSON) |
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

**Blocks.** Each block has a type and content:

| Type | Content |
|------|---------|
| `heading` | Level and text |
| `paragraph` | Text |
| `list` | Items |
| `table` | Rows and columns, with header cells marked |
| `key_value` | Label and value pairs, such as "Bedrooms: 3" |

Scripts, styles, navigation, footers, advertisements and contact details
are removed before blocks are built.

### The document schema

Every cleaned document is validated before it is stored. Required: ID,
URL, site, title, at least one content block, content hash, crawl time,
version. Listing fields are validated by type and range (a price is a
positive number; a currency is one of the known codes; an area is
between sensible bounds).

### `extraction_rejects`

A document that fails validation is not stored. A row records
`fetch_id`, `page_id`, `reason` (which rule failed), `details`,
`extractor_version`, `created_at`. The reason is also logged. The raw
body stays, so the page can be extracted again later.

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
| `site_ref`, `date_posted`, `date_modified` | As stated by the site |
| `location_text` | The location exactly as the site wrote it |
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

**Known case.** Confidence Real Estate states a rental price without a
period, on the card and on the listing page. The period is inferred by a
rule and stored as `inferred`. If no rule applies with confidence, the
period is `unknown` and `price_monthly` stays empty: the listing is then
left out of rent comparisons instead of being compared wrongly.

### Prices

- The original amount, currency and period are always kept.
- `price_monthly` exists so that a yearly price on PBM and a monthly
  price on iSOLD can be compared.
- Amounts in different currencies are never mixed. A comparison is made
  within one currency. No exchange rate is applied in Phase 1.

## 6. Removed listings (D-028)

A listing that is gone is **marked removed, never deleted**, and it is
marked only when there is good evidence.

A listing counts as missing in a crawl when the crawl was a **complete**
full crawl of its site (every list page fetched successfully) and
either the listing was not on any list page, or its own URL answered
404, 410 or a soft 404.

| Event | Effect |
|-------|--------|
| Missing in a complete crawl | `missing_count + 1` |
| Seen in any crawl | `missing_count = 0`; if it was `removed`, it becomes `active` again |
| `missing_count` reaches 3 | `state = removed`, `removed_at` set |
| Crawl failed, was cancelled or was incomplete | No change for any page |

Three is a configuration value. One missing crawl proves little: a
single failed list page would otherwise "remove" 24 listings.

A removed listing keeps its documents and versions. It is still found
by ID and in history; searches exclude it unless asked.

### `page_events`

One row per change of fate: `page_id`, `crawl_id`, `event` (`first_seen`,
`missing`, `removed`, `reappeared`), `at`. **Unique:**
`(page_id, crawl_id, event)`. It lets the UI show when a listing
disappeared and came back, and it is the trend data for a later phase.

## 7. Links

### `links`

For each document version, the links the page contained.

| Column | Purpose |
|--------|---------|
| `source_version_id` | The version the link was found in |
| `source_page_id` | For "which pages link to which" without joining through versions |
| `position` | Order on the page |
| `target_url`, `target_url_hash` | Normalized |
| `target_page_id` | Filled when the target is a known page |
| `link_text` | |
| `kind` | `internal`, `external` |
| `followed` | Whether the crawl followed it (architecture, section 8.6) |

**Unique:** `(source_version_id, position)`.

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

Each listing keeps `location_text` exactly as written. Matching is a
separate, repeatable step:

1. Exact match of the normalized text against the aliases.
2. Match of the parts of the text (locality, then district), using the
   tree to resolve names that exist in two districts.
3. Nearest place by coordinates, when the site gives them.
4. No match: `place_id` stays empty, and the unmatched spelling is
   listed for review.

The listing stores the place, the method and a score.

**Re-matching without crawling.** When aliases or places are added, a
job runs matching again over all listings from their stored
`location_text` and coordinates. No request to any site is needed.

The table is seeded by the `migrate` service from a file in the
repository. Governorates and districts are a fixed, small set;
localities grow from the spellings the three sites actually use. Where
the seed data comes from, and its licence, is recorded when the file is
created.

## 9. Search and re-extraction

### Full-text search in two configurations (D-030)

PostgreSQL has no Arabic stemmer. A single `english` index would stem
English well and treat Arabic poorly; a single `simple` index would not
stem English at all. So each version has two vectors:

| Column | Configuration | Good for |
|--------|---------------|----------|
| `search_en` | `english` | English words, with stemming: "apartments" finds "apartment" |
| `search_simple` | `simple` | Arabic, names, references and numbers, matched as written |

Arabic text is normalized before it goes into `search_simple`:
diacritics and elongation marks removed, forms of alef, yaa and taa
marbuta unified. The same normalization is applied to the query.

A search runs against both vectors and combines the ranks. Snippets with
highlighted terms come from PostgreSQL's headline function. Both columns
have a GIN index. This is a real full-text index, not a `LIKE` search.

### Re-running extraction on stored bodies (D-027)

Because extraction reads only the raw body, the site configuration and
its own code, it can be run again at any time on what is already
stored.

- Every version records `raw_body_hash` and `extractor_version`.
- A re-extraction job takes each document's latest raw body, runs the
  current extractor, validates, and compares hashes.
- If the result differs, it writes a new version with
  `change_source = extractor`. The earlier version stays.
- Pages that were rejected (`extraction_rejects`) are tried again too;
  a better extractor can turn a reject into a document.

So a wrong selector or a new field is fixed in the stored data without
one new request to the sites. Version history stays honest, because a
change made by the extractor is labelled differently from a change made
by the site.

## 10. Idempotent writes

Jobs can run more than once. Every write has a key that makes the
second run a no-op.

| Write | Key | Second run |
|-------|-----|------------|
| New task | `(crawl_id, url_hash)` | Nothing inserted |
| Fetch record | `(task_id, attempt)` | Nothing inserted |
| Raw body | `hash` | Nothing inserted |
| Page | `(site_id, url_hash)` | Row updated to the same values |
| Document | `page_id` | Nothing inserted |
| Version | `(document_id, fetch_id, extractor_version)`, under a row lock on the document | Nothing inserted |
| Links | `(source_version_id, position)` | Nothing inserted |
| Page event | `(page_id, crawl_id, event)` | Nothing inserted |
| Dead letter | `task_id` | Nothing inserted |
| Task finished | State check: only `in_progress` becomes `done` | Nothing changes |

The fetch record, the raw body, the page, the version, its links and the
task's final state are written in **one transaction**. Either all of it
exists or none of it does.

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
| Token bucket per host | Rate limit | Refills; at most one extra request |
| Pause per host | `Retry-After` and backoff pauses | The next 429 sets it again |
| Circuit breaker per host | Failure window and state | Starts closed; reopens on new failures |
| robots.txt per host | Cached rules | Fetched again |
| Claim per URL | "Being fetched now" | A URL might be fetched twice; the writes are idempotent |
| Seen set per crawl | "Result stored" | Rebuilt from tasks in state `done` |
| Worker heartbeats | Who is alive, for `/health` and for taking over claims | Workers write them again within seconds |
