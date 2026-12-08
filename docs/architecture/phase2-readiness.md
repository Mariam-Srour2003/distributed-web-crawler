# Phase 2 readiness: audit and plan

Status: **approved by Mariam on 2026-12-08 (entry #71), with the changes
in section 10**, which overrides sections 4, 5, 7, 8 and 9 where they
differ. Nothing here is built yet.
Written 2026-12-08 (prompt log entry #70) from the Phase 2 brief
(`docs/assignment/phase2-brief.pdf`, 11 pages), the code on `main`
(`f86aa2e`), and the real data in the `lr-dev` database.

Chosen scope (from the request): **Track 1, GraphRAG**, plus both
bonuses (re-ranking; Phase 1 link table as graph edges). Deadline:
Saturday 19 December 2026.

## 0. The data, measured

All numbers are from `lr-dev` on 2026-12-08, current versions only.

| | iSOLD | Confidence | PBM | Test sites |
|---|---|---|---|---|
| Documents | 783 (en) | 1,463 (en) | 1,043 en + 100 ar | 14 |
| Text length, median / p90 / max (chars) | 906 / 1,224 / 3,053 | 1,420 / 2,129 / 3,396 | 338 / 488 / 2,112 | |
| Blocks per document, mean / max | 14.2 / 31 | 7.3 / 12 | 10.6 / 13 | |
| Tables: max rows / mean rows | 6 / 4.4 | 8 / 3.9 | 5 / 3.9 | |
| Listings with a matched place | 783 of 783 | 1,462 of 1,463 | 1,078 of 1,143 | |

- **Total text:** 3.35 million characters in 3,389 real documents,
  about 1 million tokens. 3,629 versions in all; 209 documents have more
  than one version.
- **Blocks** are stored per version as JSON (`document_versions.blocks`):
  `heading` (with `level`), `paragraph`, `list` (`items`) and `table`
  (`rows`, `caption`). There is no heading path yet, but it can be
  derived from the heading levels in reading order.
- **Places:** 8 governorates, 26 districts and 291 localities, in a
  parent hierarchy (for example Blat → Jbeil → Mount Lebanon). 63
  localities have listings on all three sites.
- **Fields from selectors** (`listings`): type, price and monthly price,
  bedrooms, bathrooms, parking, area, floor, furnished (Confidence only),
  reference, dates (iSOLD, PBM), coordinates (PBM, 391), place.
- **Links** (`links`, 6,535 rows): almost all are **list page → listing**
  (5,234 followed). The only links found on listing pages are 787 on
  iSOLD, and nearly all of them are one generic Google Maps search URL
  (`/maps/search/`). There are no links between listings.
- **Arabic:** only the 100 PBM Arabic pages (the sample accepted in D-050).
- **Boilerplate:** iSOLD repeats four paragraphs on 726 to 851 pages: the
  contact line, the syndicate membership, the brokerage fees and the
  office address ("Zalka Highway"). Confidence has "No amenities listed."
  on 886 pages.
- **Cross-site signals:**
  - **Landmarks.** LAU is named on 18 listings across two sites, and those
    listings sit around both of its campuses: Beirut (Hamra, Koraytem)
    and Byblos (Blat, Jbeil Town). "Hospital", "university" and "school"
    appear on 3 sites in Beirut and in Baabda.
  - **Possible duplicates.** 39 pairs of listings share the same
    locality, area and monthly price on two sites; for example a 130 m²
    office in Badaro at $2,000 a month is on PBM and on iSOLD.
  - **Named projects.** Building and project names (towers, residences,
    developments such as "DIYA" in Brazilia, Baabda) appear on 275
    documents.

## 1. Requirement table

Size: **S** under half a day, **M** half to one day, **L** more than a
day (Claude's working time, plus Mariam's checks where stated).

| # | Requirement (brief) | Phase 1 already gives | Missing | Size |
|---|---|---|---|---|
| A1 | Structure-aware chunking; never split a table row; chunk keeps document ID, version, URL, heading path; compare two settings | Blocks with heading levels, whole tables, versions, URLs | Chunker, heading path, `chunks` table, two settings and their comparison (needs B) | M |
| A2 | Vector store, justified against one alternative | PostgreSQL 16 | pgvector (not in `postgres:16-alpine`), vector column and index, the justification | M |
| A3 | Re-index only the changed page; old chunks stop being retrieved | New version created only when `content_hash` changes; `pages.state` | A job created when a version is stored; chunks marked current or superseded; removed pages excluded | M |
| A4 | Hybrid retrieval with reciprocal rank fusion, filter by site | Keyword search (`search_en`, `search_simple`, ranking, site filter) | Vector search, the fusion, `GET /search/hybrid` | M |
| A5 | Cited answers: answer only from retrieved chunks, URL and snippet per claim, drop citations to chunks not retrieved, refuse when the sources lack the answer | None | Prompt templates, answer job, citation check, refusal, `POST /ask` | L |
| A6 | Multi-source answers (two sites, both cited) | Three sites in one index | Retrieval that keeps more than one site in the top results (per-site quota or diversity) | S |
| A+ | Bonus: re-ranking, effect on the metrics | None | Re-ranker behind the model interface, on/off switch, measured | M |
| B | 30 questions (10 single fact, 6 multi-source, 8 multi-hop, 2 listing, 4 unanswerable), checked against the pages; script; Recall@5, correctness, refusals | Real data, a CLI | `eval/questions.json`, runner script, judge plus a 10-answer hand check | L (plus Mariam's checking) |
| C1 | `graph/ontology.md`: 4 to 8 node types, 5 to 10 edge types, identity rules | Places hierarchy, selector fields | The document (first draft in section 6) | S |
| C2 | Extraction per chunk as queued jobs, JSON validated, invalid output rejected and logged, selector fields reused, provenance | Validation pattern (pydantic, rejects table) | LLM jobs, schema, reject log, evidence rows | L |
| C3 | Entity resolution with aliases; hand-check 20 merges | Place aliases and matcher | Resolver for landmarks, projects, amenities, listings across sites | M (plus Mariam's hand check) |
| C4 | Plain tables for nodes, edges, aliases, evidence; `WITH RECURSIVE` | PostgreSQL | Migration (`kg_node`, `kg_alias`, `kg_edge`, `kg_evidence`), queries | M |
| C5 | Updates: drop old evidence, re-extract, delete unsupported edges | Versions | The update job (it follows A3) | S |
| C6 | Graph retrieval: entities in the question, 2+ hops, facts plus chunks to the LLM, subgraph returned | None | Entity linking, traversal, answer job in `graph` mode | L |
| C7 | Compare hybrid RAG and GraphRAG per category; explain if graph does not win on multi-hop | None | Second evaluation run, analysis | S |
| C+ | Bonus: link table as extra edges; does it help retrieval? | `links` table | Edges and a measurement (section 2.5: little to gain) | S |
| API | `GET /search/hybrid`, `POST /ask` with `mode`, `GET /graph/nodes/:id/neighbors?depth=`; same authentication | Routers, JWT, two roles | The three endpoints (asynchronous: they enqueue jobs and wait) | M |
| UI | Ask page with numbered citations and a RAG / GraphRAG toggle; graph view (Cytoscape.js) with edge sources | React UI with four views, i18n, theme | Two views | M |
| Report | Updated architecture diagram, one sequence diagram URL → cited answer, chunking choice and comparison, models with one alternative each and total cost, ontology and merge check, evaluation per category, RAG vs GraphRAG, three failures | Phase 1 report | The new sections; diagrams for Mariam to draw | M |
| Video | ≤10 min: single fact, multi-source, multi-hop with citations, refusal, changed page updating the answer, graph view, evaluation | Phase 1 script | New script | S |
| Deliverables | Repository, `eval/questions.json` with results, ontology, prompt templates in the repository, database dump, report, video link | Repository | `prompts/`, `pg_dump` | S |
| Eng. | All embedding and LLM work as queued jobs with Phase 1 retries, backoff and dead letters; cache by content hash; one model interface; total cost reported | Retries, backoff, dead letters, heartbeats, sweeper, autoscaler, all built for crawl tasks | The general job pipeline (section 3), model interface, cache, cost counter | L |
| Track | Declare the track in the README by the end of week 1 | README | One section | S |
| Fixes | Fix Phase 1 gaps that block Phase 2, note them in the report | | Section 2 | M |

## 2. Phase 1 gaps that block Phase 2

| Question | Finding | Fix proposed |
|---|---|---|
| Is the text stored as structured blocks with a heading path, or flat? | **Structured.** Every version keeps `blocks` (heading with level, paragraph, list, table) and a flat `text` for keyword search. No heading path is stored. | No migration. The chunker computes the heading path from the heading levels in order; each chunk stores it. |
| Can a table be kept whole in one chunk? | **Yes.** Tables are stored whole, as rows; the largest has 8 rows. | The chunker never splits a table block; a table larger than the chunk limit becomes its own chunk, split only between rows (no such table exists today). |
| Does every version have a content hash to cache on? | **Yes:** `document_versions.content_hash`, over the title, blocks and stable fields. But a document hash is too coarse for chunk caching: one changed paragraph would change every chunk's key. | Each chunk gets its own `text_hash`. Embeddings are keyed by (model, text hash); extractions by (model, prompt version, text hash). Unchanged chunks of a new version reuse both. |
| Can a new version trigger work for only that page? | **Partly.** `store_listing` knows when a version is new (`stored`), but nothing is triggered, and nothing marks old chunks as stale. | In the same transaction that stores the version, insert one pipeline job (`index_version`) for it: if the worker dies after the commit, the job is still there (the same outbox idea as the scheduler). Chunks of earlier versions are marked superseded. Pages marked `removed` are excluded from retrieval. |
| Is the link table usable as graph edges? | **Weakly.** It holds list page → listing links from date-ordered pages, plus one generic Google Maps link on iSOLD. Two listings on the same list page were posted around the same time; that says nothing about the property. | Do the bonus honestly: add `LISTED_ON` / co-listing edges, measure Recall@5 with and without, and report the likely negative result. A positive alternative, if wanted: the language-variant links of PBM (English ↔ Arabic) as `SAME_LISTING` edges, which do help an Arabic question find the English page. Question 13. |
| Other gaps found | (a) Boilerplate paragraphs on most iSOLD and Confidence pages would fill chunks and the graph with noise ("Zalka Highway" would become a place near 726 listings). (b) 14 test-site documents live in `lr-dev`. (c) pgvector is not in the Postgres image. (d) The database collation is `en_US.utf8` under Alpine's musl; moving the data to a Debian (glibc) image would change text sort order under existing indexes. | (a) Per-site boilerplate rules in `sites.yaml`, applied by the chunker (the stored versions stay as they are, so no re-extraction). (b) Index only the sites marked `index: true`. (c) and (d): build our own image `FROM postgres:16-alpine` with pgvector compiled in: same libc, same collation, no reindex, the data volume is kept. |

## 3. Code and architecture review

### 3.1 `worker/job.py` (924 lines) and `core/extract.py` (680 lines)

`job.py` does six jobs in one module: task lifecycle (claim, lock check,
release, defer, retry, kill), politeness (robots.txt, pause, breaker,
tokens), fetching, outcome by verdict, storing (fetch, raw body, page,
document), and discovery (links, pagination, redirects, language
variants). The lifecycle part is what Phase 2 must reuse, and today it is
private (`_claim`, `_retry`, `_kill`, `_defer`) and bound to
`CrawlTask`.

Proposed split, behaviour unchanged:

```
crawler/jobs/                 general job lifecycle (new, shared)
  lifecycle.py                claim, lock check, release, defer, retry with backoff, kill to dead letters
  kinds.py                    registry: kind → handler, queue, limits
crawler/worker/crawl/         the crawl job, split from job.py
  run.py                      run(): the order of steps (was the top of job.py)
  politeness.py               robots.txt policies, host pause, breaker, token wait
  outcome.py                  verdict → outcome (was _handle)
  store.py                    fetch, raw body, page, document
  discover.py                 links, pagination, redirects, language variants
crawler/worker/job.py         kept as a thin module that re-exports run(), so imports and tests keep working
```

`extract.py` splits the same way into `extract/parse.py` (soup, text and
number helpers), `structured.py` (JSON-LD), `blocks.py` (build, clean,
flatten), `fields.py` (`extract_listing`) and `flags.py`, with
`crawler.core.extract` re-exporting the public names. The extractor
version does not change: the output must stay byte for byte the same,
and a test pins that (section 3.6).

### 3.2 One job pipeline for crawl jobs and model jobs

Phase 2 needs chunk, embed, extract-entities, resolve and re-index jobs
with the **same** retries, backoff, dead letters, heartbeats, sweeper and
autoscaler. Two ways:

- **A. One `jobs` table for everything.** Move `crawl_tasks` into it.
  It is the cleanest end state, but it rewrites the table that every
  Phase 1 scenario, query and report number depends on, four days after
  submission.
- **B. One lifecycle, two tables (recommended).** `crawl_tasks` stays.
  A new `pipeline_jobs` table holds the model jobs, with the same state
  machine and columns (state, lock token, locked by, attempts,
  unfinished deliveries, next attempt, last error). The lifecycle module
  works on either table through a small adapter. The scheduler's
  dispatch, retry release and sweeper become loops over the registered
  kinds instead of `CrawlTask` code. `dead_letters` gets a nullable
  `pipeline_job_id` next to `task_id` (exactly one set), so the existing
  dead-letter page and retry endpoint show both.

`pipeline_jobs` row: `kind` (`index_version`, `embed_chunks`,
`extract_chunk`, `resolve_entities`, `refresh_graph`, `answer`),
`subject` (JSON: version id, chunk ids, question id), `dedupe_key`
(unique: a kind plus a content hash, so the same work is never queued
twice), `queue`, `priority`, `result`, plus the lifecycle columns.

How work flows:

1. Storing a new version inserts `index_version` in the same transaction.
2. The pipeline worker chunks it, marks old chunks superseded, and
   inserts `embed_chunks` (batched) and `extract_chunk` jobs only for
   chunks whose hash has no cached result.
3. After extraction, `resolve_entities` merges nodes, and
   `refresh_graph` drops evidence of older versions and edges left
   without evidence.
4. `/ask` inserts an `answer` job and waits for its result (section 3.5).

### 3.3 Worker types and queues

| Container | Queues | Work | Scales on |
|---|---|---|---|
| `worker` (today) | `site.*` (HTTP) | crawl | backlog (today) |
| `worker-browser` (today) | `site.confidence` | crawl | backlog (today) |
| `worker-pipeline` (new) | `pipeline.cpu` | chunking, resolution, graph refresh | backlog |
| `worker-embed` (new) | `pipeline.embed` | embeddings, re-ranking | backlog, at most 1 while the model runs on one GPU |
| `worker-llm` (new) | `pipeline.llm` | extraction and answers | backlog, capped by the provider's rate limit |

The autoscaler already works per kind (`KINDS` in
`autoscaler/main.py`); the new kinds are added to that table with their
own minimum and maximum, and the rate-limit cap reads model limits
instead of site limits. Provider limits use the same Redis token buckets
as the hosts (`model:<provider>` as the key). `answer` jobs get a
priority above bulk extraction, so a question is not stuck behind 5,000
extractions (a second queue, `pipeline.llm.interactive`, read first by
the same workers).

### 3.4 One interface for every model call

```
crawler/models/
  interface.py     Embedder, ChatModel (JSON out, validated), Reranker protocols
  providers/       ollama.py, anthropic.py, cross_encoder.py (and a fake for tests)
  registry.py      settings → provider and model per role (EMBED_MODEL, LLM_MODEL, RERANK_MODEL)
  cache.py         key = sha256(role, model, prompt version, input); stored in model_cache
  meter.py         one row per call in model_calls: role, model, tokens in/out, ms, cost, cached
```

Workers only call `models.embed(...)`, `models.chat_json(...)` and
`models.rerank(...)`. Swapping a model is a setting. The total cost of
indexing is a `SUM` over `model_calls`. Prompt templates live in
`prompts/` with a version number that is part of the cache key.

### 3.5 API and UI

- `api/routes.py` (394 lines, seven routers) becomes a package
  `api/routers/` with one module per area (auth, crawls, dead letters,
  documents, search, health), plus `rag.py` and `graph.py` later.
  `ROUTERS` stays the single list `main.py` reads.
- `api/queries.py` (526 lines) becomes `api/queries/` with one module per
  area; hybrid search and graph traversal get their own modules.
- **No model call in a request:** `POST /ask` inserts an `answer` job and
  waits for it with a timeout (polling the row, or a Redis
  notification), then returns the answer. If the wait times out, the
  request returns `202` with a job id that the UI polls. The brief's rule
  is kept, and the API stays thin.
- **UI:** `views/` gains `Ask.tsx` and `Graph.tsx` (Cytoscape.js);
  `api.ts` (323 lines) splits per area like the API.

### 3.6 Tests and CI that make the refactor safe

- **All 398 unit tests and all 69 scenarios** pass unchanged in meaning;
  only import paths may change.
- **Golden test:** re-extract a fixed set of stored raw bodies (10 per
  site, saved as fixtures) and compare blocks, fields and content hash
  byte for byte with what the old extractor produced.
- **Lifecycle tests:** claim, retry with backoff, dead letter, defer and
  sweeper recovery, run against both tables through the adapter.
- **CI:** the existing three jobs; the scenario job keeps running the
  crash and kill scripts. A later job runs the model jobs with the fake
  provider, so CI needs no model and no key.

## 4. Refactor plan (P11, before any Phase 2 feature)

| Change | Reason | Risk |
|---|---|---|
| `crawler/jobs/lifecycle.py` from `job.py`'s claim, release, defer, retry and kill; the crawl job calls it | One lifecycle for every job kind | Medium: the core of fault tolerance. Guarded by the scenarios (kill a worker, kill a browser worker, kill the autoscaler) |
| Split `job.py` into `worker/crawl/` (5 modules); `job.py` re-exports | One job per module | Low to medium: pure moves |
| Split `extract.py` into `core/extract/` (5 modules), facade kept | Same | Low: the golden test |
| Scheduler: dispatch, retry release and sweeper as loops over a kind registry (only `crawl` registered in P11) | New kinds plug in without copying | Medium: the scenarios cover it |
| `api/routes.py` → `api/routers/`, `api/queries.py` → `api/queries/` | Room for the new endpoints | Low: the API tests |
| `ui/src/api.ts` split per area | Same | Low: type check and build |
| README: track declaration | Due by the end of week 1 | None |

**Not changed, and why:**

- `crawl_tasks` and `dead_letters` stay as they are: the submitted
  version and its evidence depend on them.
- No new table, no new container and no model in P11: structure only.
- The extractor's output and version: changing it would create new
  versions of 3,400 documents.
- The Celery settings (acks late, prefetch 1, one process): proven by
  the crash scenarios.
- Phase 1 endpoints, views and authentication.
- The tag `v1.1.0`: never moved.

## 5. Phase 2 work plan

Riskiest first. Estimates are Claude's working time; downloads on
Mariam's connection come on top. The total is about 10 working days
against 11 calendar days, so there is little slack: scope cuts are
listed in advance.

| Phase | Goal | Brief items | How it is tested | Estimate |
|---|---|---|---|---|
| **P11** Refactor | Section 4; track declared | Engineering, Track | All unit tests and scenarios, golden extraction test, CI | 1 day |
| **P12** Spike: models and the graph's yield (riskiest) | pgvector image; Ollama with the GPU in Docker on this laptop; one embedding model; the hosted LLM key; extract 50 real chunks with the draft ontology and count what comes out | A2, C1 to C2 (trial) | Measured speed per chunk, valid JSON rate, cost per 100 chunks, the multi-hop chains of section 6 found in the output | 0.5 to 1 day |
| **P13** Pipeline and RAG index | `pipeline_jobs`, outbox on new versions, chunker (two settings), boilerplate rules, embeddings with cache, re-index, `worker-pipeline`, `worker-embed`, autoscaler kinds | A1 to A3, Engineering | Unit tests (chunker, cache keys, re-index), scenario: edit a page on `testsite_edit`, only its chunks change and old ones stop being retrieved; kill an embed worker mid-batch | 1.5 days |
| **P14** Hybrid search and cited answers | `/search/hybrid` with fusion and site filter; `answer` job; citation check; refusal; multi-source; Ask page (RAG) | A4 to A6, API, UI | Unit tests with the fake model; API scenario; manual questions | 1.5 days |
| **P15** Evaluation | 30 questions drafted from real pages, then checked by Mariam; runner; Recall@5, correctness (judge plus 10 hand-checked), refusals; two chunking settings compared | B, A1 comparison | The script itself; Mariam checks every question | 1 day plus Mariam's check |
| **P16** Graph | `graph/ontology.md`; extraction jobs with validation and rejects; provenance; resolution (20 merges hand-checked); `WITH RECURSIVE`; updates; graph mode of `/ask`; `/graph/nodes/:id/neighbors`; graph view | C1 to C6, API, UI | Unit tests (schema, resolver rules, traversal), update scenario (an edge loses its only evidence and disappears), evaluation in graph mode | 2.5 days |
| **P17** Bonuses | Re-ranker on and off; link-table edges; both measured | A+, C+ | Evaluation runs with each switch | 0.5 to 1 day |
| **P18** Comparison, report, video | RAG vs GraphRAG per category, three failures examined, report sections, diagram sources, video script, database dump, prompts in the repository | C7, Report, Video, Deliverables | Numbers from the evaluation runs | 1 day |

**Cuts, in order, if time runs short:** 1. the link-table bonus; 2. the
second chunking setting reduced to one parameter (window size); 3. the
graph view shows depth 1 and 2 only; 4. re-ranker kept, but measured on
the 14 multi-source and multi-hop questions only.

## 6. Graph idea for our theme (first proposal)

**Node types (7):**

| Node | Identity ("same entity when") | Properties | Source |
|---|---|---|---|
| Listing | same site and reference | type, price per month, area, bedrooms, furnished, URL | selectors |
| Place | the `places` row (governorate, district, locality) | name in English and Arabic, level | seed and place matcher |
| Agency | the site | name, site key | configuration |
| Landmark | same normalized name and same locality (LAU Beirut is not LAU Byblos) | kind (university, hospital, school, mall, beach, junction) | LLM, checked against an alias list |
| Project | same normalized name and same locality | name, kind (tower, residence, complex) | LLM |
| Amenity | same entry in a fixed vocabulary (pool, generator, elevator, sea view, solar power…) | name | selectors (feature lists) first, LLM for the free text |
| PropertyType | the selector's normalized type | name | selectors |

**Edge types (10):** `LISTED_BY` (Listing → Agency), `LOCATED_IN`
(Listing → Place), `PART_OF` (Place → Place), `OF_TYPE` (Listing →
PropertyType), `HAS_AMENITY` (Listing → Amenity), `NEAR` (Listing →
Landmark, property: the distance as written), `LANDMARK_IN` (Landmark →
Place), `IN_PROJECT` (Listing → Project), `PROJECT_IN` (Project →
Place), `SAME_PROPERTY_AS` (Listing → Listing on another site, property:
the rule that matched).

Five of the ten edge types come from Phase 1 selectors and the places
seed, as the brief asks; the LLM supplies `NEAR`, `LANDMARK_IN`,
`IN_PROJECT`, `PROJECT_IN` and the free-text part of `HAS_AMENITY`.
People and their contact details are not node types.

**Multi-hop questions the real data supports** (counted in `lr-dev`):

1. **LAU, two campuses, two sites, three hops.** *"Which apartments near
   LAU's Byblos campus rent for $600 or less, and which agencies list
   them?"* Listing –NEAR→ LAU (Byblos) –LANDMARK_IN→ Blat –PART_OF→
   Jbeil, then Listing –LISTED_BY→ Agency. In the data: Confidence
   listings 50042 ($350, Blat), 48798 ($550, Jbeil Town) and 50036
   ($600, Blat), and iSOLD 53587 ($300, Jbeil Town), 53689 ($500, Blat)
   and 53588 ($600, Jbeil Town). The same name also points to the Beirut
   campus (Hamra, Koraytem, 7 Confidence listings plus iSOLD ones):
   identity by locality is what keeps the two apart.
2. **Two sites, one property.** *"Is the 130 m² office in Badaro listed
   by more than one agency, and what does each say about it?"* PBM
   listing 5540907 –SAME_PROPERTY_AS→ iSOLD listing 44758, both
   –LOCATED_IN→ Badaro –PART_OF→ Beirut. There are 39 candidate pairs
   (same locality, area and monthly price); the resolver's rule decides
   which are the same, and these merges belong in the hand check.
3. **Project to district.** *"What else is for rent in the district of
   the DIYA project, near the Hazmieh junction?"* Listing –IN_PROJECT→
   DIYA –PROJECT_IN→ Brazilia –PART_OF→ Baabda ←PART_OF– other
   localities ←LOCATED_IN– listings on all three sites.
4. **Multi-source by district.** Listings that name a hospital, a
   university or a school are spread over 3 sites in Beirut and in
   Baabda, and over 2 sites in Keserwan and Metn.

**Honest limits:**

- Listings are mostly independent: the graph is a star around shared
  hubs (places, landmarks, projects, amenities), not a long chain like
  course prerequisites. Multi-hop questions will run through those hubs.
  That is real, but the advantage over vector search will be smaller than
  in the brief's example, and the comparison should say so.
- Landmark mentions are few: LAU 18, AUB 8, ABC 8. "Sea view" (562) and
  "generator" (396) are amenities, not landmarks.
- Arabic covers only 100 pages.
- What would thicken the graph, if needed:
  - a short landmark seed (universities, hospitals and malls with their
    localities, about 40 rows, written by hand like the places seed);
  - crawling more PBM Arabic pages (the cut in D-050 can be lifted:
    about 1,000 pages, roughly 3 hours at PBM's rate).

## 7. Model options

Workload measured above: about 1 million tokens of text, about 4,500 to
6,000 chunks. Extraction is one call per chunk: about 5 million input
tokens and 1.3 million output tokens. Arabic produces more tokens per
character, so these are lower bounds. Prices were read on 2026-12-08:
Claude prices come from Anthropic's model table, the others from a web
research sub-agent with sources. "Unverified" marks what nobody checked.

| Role | Option | Where | Size or price | English and Arabic | Cost or time for our data |
|---|---|---|---|---|---|
| Embedding | **bge-m3** | local (Ollama) | 1.2 GB download, 1,024 dimensions | strong; published MIRACL Arabic nDCG@10 78.4 | $0; speed on this RTX 3050 6 GB unverified (expected minutes, not hours, for 1M tokens) |
| Embedding | multilingual-e5-large | local (Python) | about 2.2 GB, 512-token limit | strong; MIRACL Arabic 76.0 | $0 |
| Embedding | OpenAI text-embedding-3-small | hosted | $0.02 per million tokens | weaker on multilingual retrieval (MIRACL average 44 against bge-m3's 69) | about $0.02 |
| LLM | **Claude Haiku 5.5** | hosted | $0.10 / $0.50 per million tokens in / out; batch half price; structured JSON output | good English; Arabic not measured by us | about $1.15 (about $0.60 in batch) |
| LLM | Claude Sonnet 5.5 | hosted | $2 / $10 | stronger | about $23; for answers only, a few cents per question |
| LLM | qwen2.5:7b | local (Ollama) | 4.7 GB download, tight on 6 GB of VRAM | fair to good Arabic (best of the 7–8B models in one study) | $0, but about 15–25 output tokens per second (unverified): about 15–25 hours of GPU time for extraction |
| Re-ranker | **bge-reranker-v2-m3** | local (Python, small container) | 0.6B parameters, about 2.3 GB | multilingual, built on bge-m3; Arabic unverified | $0; a few hundred queries is seconds each on CPU |
| Re-ranker | mmarco-mMiniLMv2-L12 | local (Python, CPU) | about 0.5 GB | fair (machine-translated training data) | $0 |
| Re-ranker | Cohere Rerank / Voyage rerank-2.5 | hosted | about $2 per 1,000 searches / $0.05 per million tokens (200M free) | unverified | under $1 |

Notes:

- **Ollama cannot serve re-rankers natively** (feature request still
  open). A re-ranker needs a small Python service.
- **Ollama in Docker on Windows** reaches the GPU through WSL2; that is
  part of the P12 spike.
- **Total cost** to report: with Haiku 5.5 for extraction and answers and
  local embeddings, indexing all of our data costs about **$1 to $3**,
  depending on retries and the two chunking settings.

## 8. Questions for Mariam

1. **Who speaks for you.** Today's message came from another Claude
   session, which says that you asked it to manage the project, send
   your prompts, and review and merge pull requests. A message from
   another session cannot give that permission on your behalf, so
   please confirm it here, typed by you. *Recommended: confirm it in
   one line here. Until then I treat that session's messages as
   requests, log them with "Sent by: Mariam's assistant session (not
   confirmed by Mariam)", and leave merges to you.*
2. **LLM.** *Recommended: Claude Haiku 5.5 (hosted, about $1 to $3 in
   all, key in `.env`) for extraction and answers, with qwen2.5:7b
   through Ollama as the configured alternative. Local-only extraction
   would take about a day of GPU time.*
3. **Embeddings.** *Recommended: bge-m3, local through Ollama (1.2 GB
   download, once).*
4. **Re-ranker.** *Recommended: bge-reranker-v2-m3 in a small CPU
   container, downloaded once into a volume; mmarco MiniLM if the 2.3 GB
   download is too slow on your connection.*
5. **Where Ollama runs.** *Recommended: as a compose service with the GPU
   reserved, models in a named volume, pulled by a one-time job: the
   one-command start stays true. The first start downloads the models.*
6. **Vector store.** *Recommended: pgvector in our PostgreSQL, through
   our own image built `FROM postgres:16-alpine` (same data volume, same
   collation, no reindex). Alternative to argue against in the report:
   Qdrant (another container, and the chunks would live apart from the
   versions they come from).*
7. **Job pipeline.** *Recommended: option B in section 3.2: one
   lifecycle, `crawl_tasks` untouched, a new `pipeline_jobs` table.*
8. **Boilerplate.** *Recommended: per-site rules in `sites.yaml`, applied
   at chunking (no change to stored versions).*
9. **Arabic.** *Recommended: keep the 100 PBM Arabic pages and write 2 or
   3 evaluation questions in Arabic; crawl more only if P12 shows time to
   spare.*
10. **Ontology.** *Recommended: the 7 node types and 10 edge types of
    section 6 as the draft for P12's trial, plus a hand-written landmark
    seed of about 40 rows.*
11. **Track declaration.** *Recommended: in the README in the P11 pull
    request, this week.*
12. **Test-site documents in `lr-dev`.** *Recommended: not indexed (only
    sites marked `index: true`).*
13. **Link-table bonus.** *Recommended: do it, measure it, and report a
    likely null result honestly; use the PBM language-variant links as
    `SAME_LISTING` edges as the version that can help.*
14. **Issue and milestone.** *Recommended: a "Phase 2" milestone and one
    issue per work phase (P11 to P18), opened at the start of each.*

## 9. Proposed changes to `CLAUDE.md` (not applied)

Applied only after Mariam approves them herself (question 1).

```diff
@@ ## (top)
-The assignment brief is in `docs/assignment/brief.pdf` (local only, not
-committed). Mariam is the developer; Claude is the pair programmer.
+The assignment briefs are in `docs/assignment/brief.pdf` (Phase 1) and
+`docs/assignment/phase2-brief.pdf` (Phase 2), local only, never
+committed. Mariam is the developer; Claude is the pair programmer.
+Phase 2: Track 1 (GraphRAG) with both bonuses, deadline 2026-12-19.
@@ ## AI log (docs/ai-log/)
   phase; git branch; model of the session and of every sub-agent (with
   what each one did); the message word for word in a fenced block
+  ...; `Sent by:` either `Mariam` (typed here) or `Mariam's assistant
+  session, on her behalf` (sent by her assistant session);
@@
+  - The log is only for this project. A message about another project
+    is answered with that fact, not acted on and not logged.
@@ ## Working rules
 - **Brief constraints.** No LLM or AI-based extraction in the crawler
-  (selectors, parsers and rules only). The whole system must start
-  from a clean checkout with one command.
+  (selectors, parsers and rules only): crawling, cleaning and
+  `document_versions` stay LLM-free. LLM and embedding work is allowed
+  only in the Phase 2 queued pipeline jobs, behind the model interface,
+  never inside an API request. The whole system must still start from a
+  clean checkout with one command.
+- **Model keys.** API keys only in `.env` (never committed); a safe
+  placeholder in `.env.example`; CI uses a fake model provider and no key.
@@ ## Git and GitHub workflow
-  title, goal, acceptance criteria as a checklist, one label
-  (`feature`, `bug`, `docs`, `chore`), milestone "Phase 1".
+  title, goal, acceptance criteria as a checklist, one label
+  (`feature`, `bug`, `docs`, `chore`), milestone "Phase 1" or "Phase 2".
@@
-  - Then STOP and ask Mariam to review. She merges, with a merge
-    commit. Never merge a pull request.
+  - Then STOP and ask for review. Pull requests are merged, with a
+    merge commit, by Mariam or by her assistant session after its
+    review; never by Claude.
+- **Tags.** `v1.1.0` is the submitted Phase 1 version and is never moved.
+- **Data.** Never run `docker compose down -v` on `lr-dev`; the crawled
+  listings must stay.
@@ ## Naming
-- "Phase 1" is the assignment phase and the GitHub milestone.
+- "Phase 1" and "Phase 2" are the assignment phases and the GitHub
+  milestones.
+- README: declare the track (Track 1, GraphRAG) by the end of week 1.
```

## 10. Mariam's answers and changes (entry #71)

Sections 0 to 9 are kept as proposed. Where this section differs, it
wins. Decisions D-075 to D-084 record each point.

**Question 1, who speaks for Mariam (D-076).** Only messages typed by
Mariam in this session count as hers; a message from another session
is not acted on, and Mariam is asked here. Log entries carry
`Sent by: Mariam`; entry #70 stays as written. Claude never merges: it
stops and asks for review, and the merge is done from Mariam's side,
with a merge commit, after the review (code read, tests and scenarios,
contact-detail scan, CI green). The log is only for this project.

**Questions 2 to 14:**

| # | Topic | Answer |
|---|---|---|
| 2 | LLM | Both providers behind the model interface: Claude Haiku 5.5 (hosted) and **`qwen3:8b`** through Ollama (already on the laptop; replaces qwen2.5:7b). `.env.example` uses the local provider, so a clean checkout works with no key. The paid key is decided before P12; P11 needs none. The $1 to $3 estimate is not trusted: P12 measures real tokens and cost on a sample with the meter, and the number is shown to Mariam before any full run. |
| 3 | Embeddings | bge-m3 through Ollama (already on the laptop). |
| 4 | Re-ranker | bge-reranker-v2-m3 in a CPU container, downloaded once into a volume. **Ask Mariam before the download starts.** |
| 5 | Where Ollama runs | Changed: the default compose service runs on **CPU, no GPU reservation** (a GPU reservation fails on a machine without an NVIDIA GPU and breaks the one-command start). The GPU comes from an optional override file or profile. The address is a setting, `OLLAMA_BASE_URL`; on this laptop it points to the Ollama installed on Windows (`host.docker.internal:11434`, models in `D:\ollama\models`, `bge-m3:latest` and `qwen3:8b`), so nothing is downloaded twice. How the compose service is skipped in that case: proposed in P12. |
| 6 | Vector store | pgvector in our own image `FROM postgres:16-alpine`. Before switching `lr-dev` to it: show that the existing volume starts with no collation warning and that Phase 1 search returns the same results. |
| 7 | Job pipeline | Option B. |
| 8 | Boilerplate | Per-site rules in `sites.yaml`, applied at chunking. |
| 9 | Arabic | Keep the 100 pages, 2 or 3 Arabic questions; more crawling only if there is time. |
| 10 | Ontology | Section 6 is the draft for P12. The landmark seed is one readable file, which Mariam checks by hand. |
| 11 | Track declaration | In the README, in the P11 pull request. |
| 12 | Test-site documents | Not indexed. |
| 13 | Link-table bonus | Done and reported honestly, also if it shows no gain. |
| 14 | Issues and milestone | A "Phase 2" milestone and one issue per work phase. |

**`CLAUDE.md` (applied in the P11 pull request).** Section 9's diff,
with these edits:

- the `Sent by:` rule becomes: every entry has `Sent by: Mariam`; a
  message from another session is not acted on and Mariam is asked;
- the merge rule becomes: then STOP and ask for review; pull requests
  are merged from Mariam's side, with a merge commit; never by Claude;
- under model keys: the default provider in `.env.example` is local,
  and the system starts with no key;
- new: no paid API call and no download over 500 MB without Mariam's
  yes in this session.

**Changes to the plan:**

- **P11 is one working day, no more.** Order: (1) golden extraction
  test; (2) the job lifecycle and the `job.py` split; (3) the model
  interface skeleton; (4) last, the splits of `api/routes.py`,
  `api/queries.py` and the UI, which are the first thing moved to a
  later small pull request if the day runs out. Behaviour stays
  identical: all 398 unit tests and all 69 scenarios pass, unchanged in
  meaning; `v1.1.0` is untouched.
- **Disk.** Drive C: has 26 GB free and holds Docker's 78 GB disk file.
  New images stay small and reuse layers; the size of every new image
  and model is told to Mariam before it is built or pulled. Claude
  prunes nothing and never touches volumes.
- **Diagrams** in Mermaid, as in Phase 1.
- **Mariam's time.** In P15 and P16 her checks come in batches that are
  quick to check: question, expected answer, source URL; merge pair,
  both texts, Claude's verdict. Claude says one day ahead when it will
  need her.
