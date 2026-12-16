# Progress tracker

Last updated: 2026-12-15 (prompt log entry #95).

Phase 2 deadline: Saturday 2026-12-19 (D-075). Phase 1 deadline was
the end of Friday 2026-12-04 (confirmed in entry #19, D-052).
Mariam answers within about an hour while awake.

## Phases

"Phase 1" is the assignment phase (GitHub milestone). The work phases
are numbered P0 to P9. Each has one issue and one pull request.

The plan had twelve phases (P0 to P11) until entry #14. The eight that
remained after P3 were merged into six (decision D-043); the mapping to
the old numbers is in the "Contains" column.

| #  | Phase | Contains (old numbers) | Brief | Status | Issue | Pull request |
|----|-------|------------------------|-------|--------|-------|--------------|
| P0 | Repository setup and working rules | P0 | — | done (merged 2026-11-30), tag `v0.1.0` | [#1](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/1) | [#2](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/2) |
| P1 | Theme and websites research | P1 | Sites, Compliance | done (merged 2026-12-01), tag `v0.2.0` | [#3](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/3) | [#4](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/4) |
| P2 | Architecture and data model | P2 | Tasks 1.1, 3.1, 4 | done (merged 2026-12-01), tag `v0.3.0` | [#5](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/5) | [#6](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/6) |
| P3 | Skeleton: containers, compose, configuration, linter, tests, CI | P3 | Task 1 | done (merged 2026-12-01), tag `v0.4.0` | [#7](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/7) | [#8](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/8) |
| P4 | Crawl engine, proven on the test site: fetcher, robots.txt, tasks in the database, sweeper, shared rate limit, backoff, dead-letter list | old P4 + P5 | Tasks 2.1, 2.2, 3.1, 3.2 | done (merged 2026-12-01), tag `v0.5.0` | [#9](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/9) | [#10](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/10) |
| P5 | Storage and extraction for the two static sites: cleaning, schema, tables, versions, links, contact removal, places, price rules; first real crawls | old P7 | Tasks 2.3, 4 | done (merged 2026-12-01), tag `v0.6.0` | [#13](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/13) | [#14](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/14) |
| P6 | The JavaScript site: browser fetcher, Confidence Real Estate | old P6 | Task 2.1 | done (merged 2026-12-02), tag `v0.7.0` | [#16](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/16) (with the follow-ups of P5, [#15](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/15)) | [#17](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/17) |
| P7 | API and web UI | old P8 + P9 | Tasks 5, 6 | done (merged 2026-12-02), tag `v0.8.0` | [#18](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/18) | [#19](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/19) |
| P8 | Failure scenarios (with a killed browser worker, entry #22), scaling benchmark, full real crawls, re-crawl with versions, sample export; autoscaling only if time remains | old P10 + export from P11 | Tasks 3.2, 3.3, Deliverables | done (merged 2026-12-02 and 03), tag `v0.9.0` | [#22](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/22) | [#23](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/23), #24, #25, #26 |
| P9 | README, report (Markdown, for Mariam to export to PDF), video script | rest of old P11 | Report and video | done (merged 2026-12-03 and 04), tag `v1.0.0` | [#27](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/27), [#29](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/29) | [#28](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/28), [#30](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/30) |
| P10 | Autoscaling on queue length (bonus), one stage (D-074) | — | Bonus | done (merged 2026-12-04), tag `v1.1.0` after the version bump (entry #49) | [#33](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/33) | [#34](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/34) |

Estimates of Claude's working time (entry #13; estimates, not
promises): P4 3 to 4 hours; P5 3 to 4 hours; P6 2 hours; P7 3 to 4
hours; P8 2 to 3 hours plus about 6 hours of unattended crawling; P9 2
hours plus Mariam's own time.

Suggested days: Tuesday P4 and P5; Wednesday P6 and P7, real crawls
overnight; Thursday P8 and P9; Friday reserve, video, submission.

**Cuts accepted (D-050, entry #19):** 1. the autoscaling bonus is
dropped first; 2. PBM's Arabic pages are a sample of 100; 3. places
are matched by exact alias; 4. no comparison of the `arabic` search
configuration; 5. canonical handling simplified; 6. no scenario for a
crawl that fails on a blocked host; 7. the UI has four views.

## Phase 2 phases

"Phase 2" is the assignment phase and the GitHub milestone: Track 1
(GraphRAG) with both bonuses (D-075). The plan is
`docs/architecture/phase2-readiness.md`, approved in entry #71 with the
changes in its section 10. Each work phase has one issue.

| #   | Phase | Brief | Estimate | Status | Issue | Pull request |
|-----|-------|-------|----------|--------|-------|--------------|
| —   | Readiness audit and plan | all | — | done (merged 2026-12-08, `116ce9e`) | [#39](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/39) | [#41](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/41) |
| P11 | Refactor: golden extraction test, one job lifecycle, `job.py` split, model interface skeleton; API and UI splits if the day allows; `CLAUDE.md` changes; track in the README (D-080, D-084) | Engineering, Track | 1 day | done (merged 2026-12-08, `4d631e8`) | [#40](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/40) | [#42](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/42) |
| P12 | Spike: pgvector image, Ollama on the host (`OLLAMA_BASE_URL`), embeddings, measured extraction trial on a sample, cost shown before any full run | A2, C1–C2 trial | 0.5–1 day | done (merged 2026-12-08, `7d8f4f6`) | [#43](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/43) | [#44](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/44) |
| P13 | Pipeline and RAG index: `pipeline_jobs`, outbox, chunker, boilerplate rules, embeddings with cache, re-index; `lr-dev` on pgvector; Chromium headless shell | A1–A3 | 1.5 days | done (merged 2026-12-08, `ff3f440`) | [#45](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/45) | [#46](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/46) |
| P14 | Hybrid search, cited answers, Ask page; the dispatch cap for pipeline jobs | A4–A6, API, UI | 1.5 days | done (merged 2026-12-08, `926c7ca`) | [#47](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/47) | [#48](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/48) |
| P15 | Evaluation: 30 questions (Mariam checks), runner, metrics, two chunking settings; first the three answer fixes of entry #76 | B | 1 day + Mariam | done (merged 2026-12-08, `35b3050`); hand check done and reported in entry #78 | [#49](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/49) | [#50](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/50) |
| P16 | Graph: ontology, extraction, resolution (20 merges, Mariam checks), traversal, updates, graph view | C1–C6 | 2.5 days | done, merged 2026-12-10 | [#51](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/51) | [#52](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/52) |
| P17 | Bonuses: re-ranker, link-table edges, both measured | A+, C+ | 0.5–1 day | done (merged 2026-12-11, `5090bfe`) | [#53](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/53) | [#54](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/54) |
| P18 | Comparison, report, video, deliverables | C7, Report, Video | 1 day | done (merged 2026-12-11, `3cf86a6`); submission preparation in [#57](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/57) | [#55](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/55) | [#56](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/56) |
| P19 | UI redesign in steps: 1. look, frame and Home; 2. Ask side by side; 3. Search cards and the listing page; 4. Dashboard charts and Results; 5. Arabic, phone width, documents | — | — | step 1 merged ([#64](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/64)); step 2 merged ([#66](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/66)); step 3 merged ([#68](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/68)); step 4 merged ([#70](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/70)); step 5 in review | [#63](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/63), [#65](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/65), [#67](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/67), [#69](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/69), [#71](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/71) | step 5 linked in entry #95 |

**Cuts, in order, if time runs short:** 1. the link-table bonus; 2. the
second chunking setting reduced to one parameter; 3. the graph view at
depth 1 and 2 only; 4. the re-ranker measured on the multi-source and
multi-hop questions only. In P11, the API and UI splits move to a later
pull request first.

## Current phase

**P19 step 5: polish, documents and the video script (entry #95,
2026-12-14 and 15).** Branch `docs/release-polish`, issue #71, cut from
`main` at `3cf9080` after #70 was merged. The last pull request before
the video and the release.

- Every page walked in English and Arabic at 375, 800, 1024 and 1440 px
  (measured in the page; the pane shows about 550 to 800 px). Fixed:
  chart labels cut off (they wrap now), no heading on the not-found
  page, run dates broken at their hyphens on the Results page. 31 unused
  locale keys removed; Start a crawl stays disabled until a site is
  chosen.
- README: one paragraph per page, eight current screenshots (one in
  Arabic), and where the 16 open dead letters come from.
- Report: the web UI described with two screenshots (figures 8 and 9);
  "time of the job's steps" for the re-ranker; a unit test checks every
  Part 2 figure against `ui/src/data/results.json`; ranges up to entry
  #95 and D-133; one new limit (a changed page is not found for about
  13 s while it is indexed again).
- Video script rewritten for the new pages and rehearsed on `lr-dev`
  with real waits.
- Next: Mariam reviews the pull request, records the video, and makes
  the `v2.0.0` release with the dump attached.

**Earlier: P19 step 4: the Dashboard and a Results page (entry #94, 2026-12-13).**
Branch `feat/ui-dashboard-and-results`, issue #69, cut from `main` at
`2b608c7` after #68 was merged.

- Dashboard: a health strip with one tile per thing `/health` reports
  (no model tile: it reports none); the running crawl as a progress
  card with one stacked bar; the last ten crawls with a small bar each
  and a chart of requests per crawl; starting a crawl in its own card
  (same rules); dead letters as a tile and a table; a card per site.
  Same endpoints as before.
- Results (new, `/results`): every figure from `ui/src/data/results.json`,
  written by `scripts/results_data.py` from `eval/results/` and checked
  by a unit test against the files and the report (D-133). Scores by
  category as grouped bars, the measures, the multi-hop card, the hand
  checks, both bonuses, the 30 questions with each stored answer, the
  limits. Home's figures come from the same file, with "See all
  results".
- Step 3 fault fixed: "probably the same property" is a sentence built
  from both listings' stored fields; the rule is in small muted text.
- The re-ranker's seconds are the time of the job's steps (38.2 s and
  61.4 s), Mariam's choice; the report's label is corrected in step 5.
- No back-end change. Next: Mariam reviews the pull request; step 5 is
  Arabic, phone width and the documents.

**Earlier: P19 step 3: Search results as cards and the listing page (entry #93,
2026-12-13).** Branch `feat/ui-search-and-listing`, issue #67, cut
from `main` at `372eb9e` after #66 was merged.

- Search: cards (a band and icon per kind of property) or a compact
  table, remembered in the browser; filters in a side column, a drawer
  under 56rem; active filters as removable chips; order by newest or
  price when there are no words; everything in the address; a calm
  empty result with what to loosen and "Ask this as a question".
- "Words | Words and meaning" over `/search/hybrid` as it is: only the
  site filter, the best 48 hits paged here, found by words, meaning or
  both on each card (D-132).
- Listing page: title, price as the site gives it and the facts in a
  header; the text; the graph box with each edge's words; the versions
  as a timeline; similar listings; fields and raw page folded.
- Step 2 faults fixed: the lone "Or", the type node of the NDU path,
  the edge's words marked in the panel, Home's sideways scroll at
  375 px. `index.html` is no longer cached after a deploy.
- No back-end change. Merged as #68.

**Earlier: P19 step 2: the Ask page with RAG and GraphRAG side by side (entry
#92, 2026-12-12).** Branch `feat/ui-ask-compare`, issue #65, cut from
`main` at `61c8c2d` after #62 and #64 were merged.

- One question box for Home and Ask: RAG | GraphRAG | Both, a smaller
  site filter, example chips, and the last six questions of this
  browser (D-131).
- Both: two ordinary `/ask` jobs side by side; the address holds both
  job numbers; a strip counted from the two results.
- Answer card with citation chips, a side panel with the marked
  passage and the listing's facts, sources as cards, the graph path
  drawn small, "How this answer was made" folded.
- The wait shows the API's states and seconds; a refusal is a calm
  card with what to try; a dead job says when the model is down.
- Home fixes at 800 px; card entrances move without fading.
- No back-end change. Next: Mariam reviews the pull request; step 3 is
  Search cards and the listing page.

**Earlier: P19 step 1: the new look, the frame and the Home page (entry #91,
2026-12-12).** Branch `feat/ui-frame-and-home`, issue #63, started
2026-12-12 14:44. It contains the branch of pull request #62 (merged
in, not rebased), so #62 should be merged first.

- New look in the theme tokens (D-130): light page, dark side bar,
  teal and a warm orange, a type scale, cards with a coloured band,
  small motion that stops under reduced motion. Hand-drawn SVG icons;
  shared parts in `ui/src/ui/parts.tsx`; no new npm package.
- A frame with a side bar (right in Arabic) and a narrow-screen top bar
  with a menu. Home is now `/`, the Dashboard `/dashboard`.
- Home: question box with RAG / GraphRAG and example chips, eight stat
  tiles, three hand-drawn charts, six latest listings, a drawn
  neighbourhood of the busiest landmark, RAG against GraphRAG.
- New read-only endpoint `GET /stats/overview`, with a unit test.
- The five framed pages got a header and empty states; what they do is
  unchanged. Their own redesign is steps 2 to 4.
- Next: Mariam reviews #62, then this pull request.

**Earlier: P18 follow-up: how the dump is delivered (entry #90, 2026-12-12).**
Branch `docs/dump-release-asset`, issue #61. Mariam chose a release
asset of `v2.0.0` (D-129); the README and the release notes say so.
Nothing uploaded; she attaches the file when she creates the release.

**Earlier: P18 follow-up: the drawn graph view and document corrections (entry
#89, 2026-12-12).** Branch `fix/graph-view-and-docs`, issue #59,
started 2026-12-12 12:28.

- The graph page draws the neighbourhood with Cytoscape.js 3.35.1
  (D-128): colours by type, legend, start node marked, depth 1 to 3,
  English and Arabic; edge click shows passages and source URLs;
  listing click opens it; other nodes re-centre; at most 80 nodes
  drawn, the list kept as a second tab. Screenshots 21 and 22.
- The node search matches word starts; named things before listings.
- Report and ontology corrected: hops, chunk URL, node provenance,
  prompt version per graph run (`v1`, `v2`; no full run with `v3`);
  `check-merges.md` header and the first graph run's report brought in
  line with the marks.
- Video step 7 (graph view) changed; script updated.
- `lr-dev`: every image rebuilt, app containers recreated (not the
  database); the crawl worker keeps `INDEX_TEST_SITES=true`; the test
  site's rent set back to 1,250 after its restart.

Merged on 2026-12-12 (pull request #60).

**Earlier: P18 follow-up: corrections and the submission material
(entry #87, 2026-12-11).** Branch `docs/submission-prep`, issue #57, started
2026-12-11 23:50.

- Sections 9 and 17 now say who did what (entry #88): a helper
  (Claude, in a separate session) reviewed each pull request (code
  read, tests, contact scan, CI) and merged it from Mariam's account;
  in Phase 1 each time she said so, in Phase 2 with her standing
  permission once its review passed. Mariam decided each step.
- Ranges checked: Phase 1 entries 1 to 69 (#67 and #68 left out),
  Phase 2 entries 70 to 88, D-075 to D-127; 677 unit tests.
- A marked placeholder `VIDEO-LINK-PLACEHOLDER` in the README and the
  report header.
- Draft release notes `docs/report/release-v2.0.0.md`; no tag, no
  release.
- The dump command, in PowerShell form, is in the README; tested on
  2026-12-11 (90,616,843 bytes, no data of `raw_bodies` or `users`).

Next: Mariam reviews the pull request, records the video, fills the
link, and decides on the tag, the release and where the dump goes.

**Earlier: P18, the report, the video script and the deliverables
(entry #86, 2026-12-11).** Branch `docs/phase2-report`, issue #55, started
2026-12-11 19:48.

- **Report:** Part 2 of `docs/report/report.md` (sections 10 to 17),
  with two new diagrams (figures 6 and 7). Every figure names its run;
  noise stated from the two `large` runs (58% and 60%); the runs not
  hand-checked are named.
- **Video script:** `docs/report/video-script-phase2.md`, ten minutes,
  rehearsed on `lr-dev` through the API. The UI clicks were not
  rehearsed (Mariam's own sign-in).
- **Dump (D-127):** `backups/lr-dev-submission-20261211-2022.dump`,
  90,615,881 bytes, without the raw HTML and the accounts; no e-mail
  address, phone-shaped matches all look-alikes; restore checked. The
  full dump `backups/lr-dev-20261211-2021.dump` (164,802,057 bytes) is
  a backup only. Neither is uploaded.
- **`lr-dev`:** the crawl worker runs with `INDEX_TEST_SITES=true` for
  the video's changed-page step; the test listing "Apartment 1" is at
  1,250 a month.

P18 was merged on 2026-12-11 (pull request #56).

**Earlier: P17, the bonuses (entries #82, #83, 2026-12-11).** Branch
`feat/rerank-and-link-edges`, issue #53, started 2026-12-10 20:45.

- The graph on `lr-dev` matches the report again (an old `migrate`
  image had removed the second seed check; D-125). The second graph
  evaluation ran without it, said in `evaluation.md`.
- Samaya traced (recall 1 of 5, a limit); U03 refused
  (`said_not_found`); the job states rent comparisons (D-123: 0 → 2
  partly right of 5); the 41 chunks read (+38 amenities, +1 `NEAR`);
  the "commercial" rule named in the ontology.
- **Link layer (C+, D-126):** `CO_LISTED`, outside the ten edge types,
  off by default. Recall@5 96% off and on; same verdicts; slower.
- **Re-ranker (A+, D-124, entries #84, #85):** `bge-reranker-v2-m3`
  pinned at `953dc6f`, 4 GB container limit. `large` RAG run on the
  30 questions: Recall@5 85% to 88%, judge 60% to 63%, wrongly refused
  4 of 26 both ways, +41.6 s a question for re-ranking on the CPU. Off
  by default; two proposals (10 candidates; skip it when retrieval
  refuses) not made.

P17 was merged on 2026-12-11 (pull request #54).

**P16, the knowledge graph: the review of pull request #52 is answered
(entry #81, 2026-12-10).** The four checks are recorded, the seed has
78 entries, two rules were added (road names, projects), three wrong
merges are undone and `same_property` is tightened (10 active), graph
answers keep the asked type and say a fallback, and the graph run was
measured again: 65% by the judge, as before (multi-hop 44% to 56%,
multi-source 42% to 33%). Open with Mariam: five questions of entry
#81, among them the comparison of a yearly with a monthly rent, which
is still wrong on new questions. What follows is the state at stop 2.

**Stop 2 (entries #79, #80).**
All eleven points are built, the long extraction run is done and read,
and the pull request is open for review. Branch `feat/knowledge-graph`,
issue #51, started 2026-12-08 (the three-day limit ends on 2026-12-11;
stop 2 came on the second day).

- **Seed check** (D-110, Mariam): 52 right, 7 fixed. Measured on the
  stored answers, the seven fixes changed one edge.
- **The long run** (`docs/evidence/graph-extraction.md`, sections 8 to
  12): 1,178 chunks of 895 listings, all done, none failed or
  dead-lettered, 4 h 34 min on the local model, 13.7 s per chunk. One
  answer was not valid. Model edges: 634 `HAS_AMENITY`, 124 `NEAR`, 2
  `IN_PROJECT`; 1,715 items refused, 1,054 of them names the seed does
  not hold. During the run the database container was recreated by my
  own rebuild (no data lost) and the sweeper took back a slow job three
  times (fixed, `c393edf`).
- **Fresh reading** (D-116; the reader was Claude): `NEAR` 20 of 20
  right, `HAS_AMENITY` 19 of 20, `IN_PROJECT` 2 of 2 (all there are).
  No rule written from them (D-117).
- **Faults named, not fixed** (D-117): a `NEAR` made from "NDU
  highway" (listing 13689); projects of the seed called landmarks by
  the model, so ten listings lack an `IN_PROJECT` edge; "installation"
  of heating read as heating; and the two from the trial.
- **Resolution** (D-111): 140 merges (106 same listing, 18 same name,
  16 same property), each stored with its reason and reversible.
  **For Mariam:** `graph/check-merges.md`, 20 merges chosen by a hash.
- **For Mariam:** `graph/check-landmarks-2.md`, 139 refused names to
  mark (527 in all; 189 places, 186 general words and 13 already in
  the seed are left out by rule), and `graph/check-place-names.md`.
- **Arabic place names** (D-112), **traversal and its API** (D-113),
  **updates** (D-114), **graph mode of `/ask`** (D-115), **graph view**
  in both languages: built; `docs/architecture/graph.md`.
- **Graph mode evaluated** on the 30 questions
  (`docs/evidence/evaluation.md`):

  | | RAG `large` | Graph |
  |---|---|---|
  | Recall@5 | 82% | 95% |
  | Judge's score, all | 58% | 65% |
  | Multi-hop, judge's score | 31% | 44% |
  | Multi-hop, judged correct | 1 of 8 | 0 of 8 |
  | Multi-hop, cited listings that are expected | 9 of 25 | 17 of 21 |
  | Wrongly refused | 4 of 26 | 0 of 26 |
  | Unanswerable refused | 4 of 4 | 3 of 4 |

  H01, H02 and H04 (the NEAR questions) cite only expected listings.
  Graph mode is worse on H06 and M06 (the computed monthly rent set
  against a yearly one) and answers U02, which has no answer.
- **Tests:** 640 unit tests; 101 scenarios on a throwaway project with
  the fake models: 100 passed and 1 error (a deadlock in a fixture's
  cleanup, not fixed; the file passes alone); UI checks pass.

Next: Mariam reviews the pull request, marks the two check files and
answers the questions of stop 2. Then P17 (bonuses).

**Earlier: P15, evaluation: the full runs and the pull request (entry
#77).** Branch `feat/rag-evaluation`, issue #49.

- **Questions checked** (D-103): Mariam approved the marks on
  2026-12-08 (27 right, 3 to fix: S05, M01, H05); the fixes are in
  `eval/questions.json`, 168 passages, all found.
- **Full runs** on `lr-dev`, 30 of 30 questions each
  (`docs/evidence/evaluation.md`):

  | | `large` | `small` |
  |---|---|---|
  | Hit@5 / Recall@5 | 96% / 82% | 96% / 82% |
  | Judge's score, all | 58% | 40% |
  | Multi-hop (judge) | 31% | 12% |
  | Listing (judge) | 75% | 50% |
  | Unanswerable refused | 4 of 4 | 2 of 4 |
  | Answerable wrongly refused | 4 of 26 | 3 of 26 |
  | Seconds per question, mean | 22.4 | 16.0 |

- **Proposed** (D-104): keep `large`.
- **Hand check** (D-102): `eval/results/large-b5ec7f7997/hand-check.md`,
  ten answers picked by a rule blind to the answers, with the cited
  passages and boxes for verdict, citations and period. Citation
  precision, "period right" and the judge's agreement wait for it.
- **Earlier in P15** (entry #76): the three answer fixes (D-095 to
  D-098, kept by Mariam in entry #77), the judge job, the runner.
- **Tests:** 525 unit tests; 91 scenarios on a throwaway project with the fake models.

Next: Mariam marks the hand-check file and reviews the pull request;
then the hand-check numbers are added, and her decisions on the setting
(D-104) and on the retrieval limit of 0.38.

**Earlier: P14, hybrid search and cited answers, is built and in review (entry
#75).** P13 is merged (`ff3f440`). Details and measurements:
`docs/architecture/answers.md`; decisions D-091 to D-094.

- **Dispatch cap** (first commit): the scheduler queues a pipeline kind
  only as far as its workers reach in half the 120 s lost-message
  window; the rest stay `pending`, and the autoscaler counts the
  backlog from the database. A full re-index on `lr-dev` (216.8 s)
  kept up to 2,878 index jobs pending, waited at most about 100 s in
  the queue, and no delivery ended as a duplicate.
- **Hybrid retrieval:** Phase 1 full-text (words joined with OR) and
  exact vector search, reciprocal rank fusion (k = 60, top 50 a side),
  one hit per property, site filter, a per-site floor of 3.
  `GET /search/hybrid` shows each hit's position and score on both
  sides.
- **Model rule (D-091):** the API never calls a model; a new query's
  vector comes from a short `query` job read by the embed workers,
  through the cache. `POST /ask` adds an `answer` job (retries and
  dead-letter list like every pipeline job); `GET /ask/{id}` reads it.
- **Answers:** prompt file `prompts/answer_rag.v1.md`, JSON from
  `qwen3:8b`, citations checked against the sources given, refusals by
  retrieval distance (0.38) and by the model's `found` false, at most
  half of the 8 sources from one site while another has hits.
- **Ask page** in English and Arabic, with states, refusals and
  citations linking to the document view.
- **Tests:** 490 unit tests; 86 scenarios (10 new); four kill scripts;
  UI checks.
- **On `lr-dev`:** first answer 33.2 s, warm 8.2 to 31.9 s (mean
  18.6 s); of the 10 questions, 6 right (both refusals among them), 1
  mostly right, 2 partly right, 1 wrong (an aggregation); see
  `answers.md` section 6.

**Open risks (Phase 2):**
- the graph's yield depends on the landmark seed: in the trial 6
  proper names were rejected because the seed does not have them;
- amenities are read only in prefiltered chunks: 3,064 other chunks
  name one (`graph-extraction.md` section 7);
- no chunk of the trial named a project of the seed, so `IN_PROJECT`
  is untried on the real model;
- local extraction takes about four hours (a resumable run, D-108 and
  `pipeline.md` section 7);
- Arabic questions reach the English-only listings poorly (place-name
  expansion planned for P15 or P16);
- answers take 10 to 30 s on this GPU (model swaps, CPU offload);
- disk space on C:.

**Earlier: P13, the pipeline and the RAG index, is built and in review (entry
#74).** P12 is merged (`7d8f4f6`); Mariam agreed to D-085 to D-088 and
chose local models (D-090).

- **`lr-dev` is on the pgvector image**
  (`docs/evidence/pgvector-switch.md`):
  - a full dump of 79.4 MB restored with identical row counts;
  - after the switch, same counts and Phase 1 search byte-identical on
    the 10 queries;
  - the extension is created by migration 0005;
  - migration 0006 adds the pipeline tables.
- **The browser image** installs only the Chromium headless shell, in
  a stage independent of `uv.lock`: 1.88 GB instead of 2.5 GB. The
  browser scenarios and the browser kill script pass on it.
- **The pipeline** (D-089, `docs/architecture/pipeline.md`):
  - the outbox row is written in the version's transaction;
  - `pipeline_jobs` uses the crawl tasks' lifecycle, with a
    dead-letter list;
  - `worker-pipeline` and `worker-embed` are their own pools, both
    autoscaled;
  - the chunker works on structure, with two settings and per-site
    boilerplate;
  - embeddings go through the cache, counted in `model_calls`;
  - a changed page replaces only its own chunks.
- **On `lr-dev`:** all 3,389 documents indexed.
  - Chunks: 5,217 `large` and 11,162 `small`; 15,909 vectors.
  - First run: 834.9 s, 6,752 rows in `model_calls`.
  - Second run: 252.9 s, 100 % cache hits, no model call.
  - The first run sent 93 texts twice because of a race between
    jobs; fixed with advisory locks and a scenario.
- **Tests:** 448 unit tests; 76 scenarios (the 69 of Phase 1 and 7
  new); four kill scripts, including the new embed-worker script.
- **Ollama in compose** as in D-088: CPU by default, plus the GPU and
  host files. CI uses the fake model and pulls nothing.

Next: Mariam reviews the pull request; then P14 (hybrid search, cited
answers, the Ask page).

**Open risks (Phase 2):**
- the graph's yield depends on the landmark seed;
- local extraction takes several hours (planned as a resumable
  overnight run, D-090 and `pipeline.md` section 7);
- a long backlog makes the sweeper republish waiting jobs every 120 s:
  harmless duplicates, but they inflate the autoscaler's backlog
  (`pipeline.md` section 8; Phase 1 behaves the same);
- disk space on C: (about 60 GB free before the P13 builds);
- leftover throwaway project `lr-p13` (containers stopped, volumes
  kept for Mariam to remove).

**Earlier: P12, the spike (entry #73).** P11 is merged
(`4d631e8`). Results in `docs/architecture/phase2-spike.md`:
- the pgvector image works on a copy of `lr-dev` (no warning,
  same search results);
- bge-m3 embeds every chunk in 145 s;
- qwen3:8b gives 96 % valid JSON, but takes 28 to 47 hours for every
  chunk, and half of its `NEAR` edges are generic words;
- the LAU Byblos chain is found;
- Haiku 5.5 would cost about $1.36 for every chunk.

Waiting on Mariam:
1. the paid key;
2. switching `lr-dev` to the pgvector image;
3. the Chromium download (about 500 MB) before the first rebuild in P13;
4. the Ollama compose proposal (D-088);
5. the extraction plan change (D-087).

**Open risks:**
- the graph's yield depends on the landmark seed (now required);
- local extraction time (prefilter: 706 chunks);
- disk space on C: (26 GB free);
- throwaway volume `lr-spike_postgres-data` (173 MB) left for Mariam.

**Phase 1 state, kept as it was:**

**P10, the autoscaling bonus, is merged** (pull request #34, merge
`8b6cffc`, 2026-12-04, entries #45 to #48, D-074). The version is set
to 1.1.0 in a small pull request (entry #49); the tag `v1.1.0` goes on
its merge. Measured: 1 to 4 workers 39 s after a 624-page crawl
starts, back to 1 at 209 s; a rate-limited site held at 1 worker; the
autoscaler killed mid-crawl lost nothing. Next steps left out: the
drain protocol, the dashboard card, the benchmark comparison (report
section 8).

**State before P10, kept as it was:**

**Phase 1 is complete: every work phase (P0 to P9) is merged, and the
submitted version is tagged `v1.0.0`** on `378d194`, the merge of pull
request #30 (2026-12-04, entry #43). On that commit CI passed: the
linter, 386 unit tests, the UI checks, the container builds and 69
scenarios; `/health` reports version 1.0.0.

What the submission holds (README, "Evidence" and "Report and video"):

- the code and the one-command start (`docker compose up --build`);
- the report in Markdown, `docs/report/report.md`, with its diagrams;
- the video script, `docs/report/video-script.md`;
- the sample export, `docs/export-sample/`;
- the evidence: failures, benchmark, rate limit, price rules;
- this AI log: entries 1 to 44, decisions D-001 to D-073.

Left for Mariam: export the report to PDF, record and narrate the
video, and submit the repository link, the PDF and the video link.

**Earlier state of this tracker, kept as it was:**


**P8 — built on 2026-12-02 evening (entry #28), pull request open.**
Results:

- Kill a worker, kill a browser worker: both recover with exactly one
  stored result (`docs/evidence/failures.md`, with the crash of 2
  December as a real example).
- Benchmark over all 624 pages of the test catalogue (the brief asks
  for 500+): 107, 212 and 416 pages per minute with 1, 2 and 4
  workers, with a chart (`docs/evidence/benchmark.md`; entry #32
  replaced a first run of 200 pages).
- Rate limit under load, ten runs: observed rate below the limit
  every time; one gap of 0.248 s against 0.250 s (D-068).
- `docker compose up --build` from a fresh clone of the branch, own
  project name and ports: 52 s with Docker's layer cache warm, every
  service up, two workers alive (a first build without cache still
  downloads Chromium, about 20 to 30 minutes).
- Incremental re-crawls on real data: iSOLD 36 requests, 3 new
  listings; PBM 105 requests, nothing new or changed.
- Sample export, 100 cleaned documents per site and 245 versions,
  checked for contact details (`docs/export-sample/`, D-067).
- The Arabic UI keeps one script per place name; snippets start in
  the listing's own words.
- 68 scenarios and 357 unit tests pass.

Merged on 2026-12-02 (pull request #23). After it (entry #30): the
price rule per square metre applied to the real data (D-069: 6
released, 12 newly held, 36 land held); the margin stays at 0.85
(D-070, `docs/evidence/rate-limit.md`).

**Confidence, 3 December (entry #36).** List page 87 loaded once at
07:39: it rendered in 13 s with 9 rental listings, so it is not past
the end, and crawl 83 stays "not complete" as it was. The incremental
re-crawl (crawl 86, 07:40 to 09:08) read the whole rental list, **165
pages**: 914 page loads, all 200; 709 new listings, 744 skipped
unchanged, **6 new versions made by the site (six price cuts)**, 18
rejected (17 in AED, 1 with no currency), 3 dead letters. Confidence
now has 1,463 listings. Tag `v0.9.0` on `6b4dff1`.

Earlier: P7 merged and tagged `v0.8.0`; the follow-ups of the
Confidence crawl merged (pull request #21, D-066).

**List of P8 (entries #22 to #27):** scenario that kills a browser
worker; the crash of 2 December as a real example; the rate-limit
measurement on a loaded machine; `docker compose up --build` from a
fresh clone; scaling benchmark with 1, 2 and 4 workers; re-crawl with
versions on the real sites; sample export with a test that searches it
for contact details (D-064); Arabic names for places learned from
websites, or the English name alone in the Arabic UI instead of a mix;
search snippets that start inside the "Rooms and area" table.

**Confidence list page 87 (entry #27):** loaded once on 2026-12-02 at
19:55; the site did not answer within 40 seconds, so it is still not
known whether the rental list ends at page 86. Crawl 83 stays marked
"not complete". During the evening the site answered about three
times slower than in the morning (30 s per page load against 10 s),
with 23 of 110 loads failing between 19:00 and 19:31.

**Price thresholds (entry #27):** reviewed and shown to Mariam;
nothing changed. 45 prices without a stated period are at or above a
threshold, 13 stated monthly prices are held out, and 4 inferred
monthly prices lie just below. Her decision is awaited.

**Earlier in this phase — P7, API and web UI: built (entry #26).** Docker
Desktop runs again since 2026-12-02 18:56. On the test stack: 350
unit tests, 66 scenarios, the UI checks, and a walk through the four
views in English and Arabic, as admin and as viewer (screenshots in
`docs/screenshots/`).

**Crawl 83 (Confidence, full) ended on 2026-12-02 at 19:31.** Started
at 07:35; 9 hours 56 minutes of it were the crash of Docker Desktop.

| | |
|---|---:|
| Tasks | 855 (87 list pages, 768 listings) |
| Page loads | 888; every answered page was a 200 |
| Listings stored | 754, all matched to a place; 749 with a monthly price |
| Rejected | 12: priced in AED, so not rentals in Lebanon |
| Dead letters | 3: two listings whose price never appears, and list page 87 |
| Price period inferred | 176 of 754, marked as inferred |

The crawl is marked "not complete" because of list page 87. It is not
known whether page 87 is past the end of the rental list (86 pages of
9 give 774) or was only slow; the plan had assumed 167 pages. One
retry of that dead letter would tell.

**The real data is on the new code since 2026-12-02 at about 19:40**
(entry #24, condition 2): a `pg_dump` of 55 MB is kept outside the
repository (`D:\distributed-web-crawler-backups\`), then migration
0004, `extract rerun` and `contacts clean-versions`. Counts per site
are in D-064; no stored version holds a contact detail any more. The
three sites together: 2,674 documents; the rent table has 41 rows by
district.

**For the failure section of P8 — a real crash (entry #26).** Docker
Desktop crashed on 2026-12-02 at about 09:00, in the middle of crawl
83, and was restarted at 18:56. Every container (PostgreSQL, Redis,
RabbitMQ, scheduler, workers) was gone for 9 hours 56 minutes. What
the database shows:

- Last page load before the crash: 09:00:47. First after the restart:
  18:56:58, with no command from anyone.
- 763 tasks were done before the crash. Five tasks (4661 to 4665)
  were waiting or being worked on when the engine died. All five were
  delivered again and finished after the restart.
- No task was lost and none ran twice: the crawl has 825 tasks for
  825 distinct URLs, each of the five has exactly one stored result,
  and four of them needed exactly one page load.
- The fifth (list page 78) was not rendered within 30 seconds twice
  after the restart and succeeded at the third load: an ordinary
  retry, counted as such.
- Why it works: tasks live in PostgreSQL, not in the queue (design
  section 4); the scheduler publishes again what is not finished, and
  a worker can only finish a task it has claimed.
- Not shown by this event: what happens to a page load that was
  half done at the moment of the crash, because no fetch record is
  written before the answer. The killed-worker scenarios cover that.

Earlier state of this phase: the API was built in entry #23 and
shown to Mariam before the UI. P6 is merged and tagged
`v0.7.0` (with the follow-ups of P5: D-053, D-056, D-058). Mariam
confirmed D-055, D-056, D-057 and D-058 in entry #22 and the plan of
P7 in entry #23 (D-059). The full crawl of Confidence (crawl 83, two
browser workers) was started on 2026-12-02 at 07:35 and must not be
disturbed until it ends (D-062).

What runs since the API part of P7 (349 unit tests; 64 scenarios on a
separate test stack, one of which failed once on a timing
measurement, see the risks):

- Sign-in with two roles and a token valid for eight hours.
- Endpoints for crawls, documents, versions, raw pages, dead letters,
  full-text search with snippets in English and Arabic, and the
  median rent per place and property type.
- Contact removal knows three more forms of phone numbers (D-063).

Crawl 83 at 08:38, after 64 minutes: 541 page loads, all 200; 529
stored, 3 rejected, 1 dead letter; about 7.1 seconds per page load.

**Estimates use measured times (entry #22).** The first estimates
were about half of what the work and the crawls took (P6: 2 hours
estimated, about 3 taken; full crawls: 50 minutes estimated, about
100 taken each). Later estimates start from the measured figures.

Theme (D-013): **housing rentals in Lebanon by area.** Sites (D-014):
iSOLD Real Estate (A, static), Confidence Real Estate (B, JavaScript),
PBM Real Estate (C, 500+ pages). Scope: D-015. Design: `docs/architecture/`.

What runs since P4 (verified with two and with four workers, and from a
fresh clone under its own compose project):

- A crawl of the local test site by several worker containers: every
  page fetched exactly once; robots.txt, `Crawl-delay` and the shared
  rate limit respected, as measured in the test site's own request log.
- Retries with backoff; a host-wide pause after a 429; a dead-letter
  list with retry; 403 never retried.
- A worker killed with `docker kill` mid-job: the task finishes on
  another worker with exactly one stored result.
- A command-line tool to start crawls and handle dead letters.
- CI runs the unit tests and the scenario suite on every push.

What runs since P5 (unit tests, 39 scenarios with two workers, and a
pilot crawl of 60 pages on each of the two static sites):

- Listings of iSOLD and PBM become cleaned, validated documents made
  of blocks (headings, paragraphs, lists, tables), with their fields
  and the source of each field (stated, derived or inferred).
- Phone numbers and e-mail addresses are removed from every stored
  text; contact links are never stored.
- A re-crawl stores a new version only when the content changed.
  Incremental crawls fetch only new or changed listings.
- A listing is marked removed after it was missing from three
  complete crawls, and comes back if it reappears.
- Places: governorates and districts seeded, localities learned.
- Extraction and place matching can be run again on stored pages
  without any request.

Full crawls of the two static sites (entry #20, 2026-12-01):

| Site | Pages fetched | Listings stored | Dead letters | Matched to a place |
|------|--------------:|----------------:|-------------:|-------------------:|
| iSOLD | 810 | 777 | 0 | 100% |
| PBM | 1,248 | 1,143 (100 in Arabic) | 0 | 94.3% (77.4% before D-056) |

Every answer was a 200. 12 stated monthly prices are held out of the
comparisons as not plausible (D-053).

What runs since P6 (329 unit tests, 50 scenarios with two workers and
one browser worker, and a pilot of 60 page loads on Confidence):

- A browser worker loads JavaScript sites in headless Chromium. A
  page counts as rendered only when its data is there; a frame with
  empty values is retried and never stored.
- The page's own data requests are observed; the crawler never calls
  the data service. Images, fonts and other hosts are not requested.
- Confidence pilot (entry #21): 60 page loads, all 200; 53 listings
  stored, all with price, type, area, location and a matched place;
  0 rejects; 1 dead letter, caused by a render rule that was too
  strict and is corrected. A page load takes 9.5 seconds on average.

What does not exist yet: the full crawl of Confidence, API endpoints
beyond `/health`, search, the UI views, the re-crawl with versions on
the real sites, the benchmark, the export.

On Mariam's computer, Windows Application Control blocks the test
runner and the UI build tool. They run inside containers instead
(D-039).

Design commitments that the phases must keep:

- **P4 (done):** robots.txt rules; URL normalization; no automatic
  redirects; tasks in the database; scheduler-only publishing; claim
  with a lock token; sweeper; counters; token bucket; pauses; circuit
  breaker; one queue per site.
- **P5:** conditional requests and incremental crawls (designed, not
  built in P4); show Mariam the price distribution per site and property
  type, to adjust the thresholds of D-036 (D-041); stated or inferred
  per field; contact removal in every stored text and in links, with a
  test built from real examples; tables, with a real HTML table on the
  test site (D-035); versions; removal rule; links; places;
  re-extraction; "not found" markers; noindex and canonical rules.
- **P6:** two selectors for the browser fetcher; the page's own
  requests observed.
- **P7:** search in two configurations; the views built on the theme
  tokens file and the language files (the two CI checks exist, D-040).
- **P9:** the report says openly: no terms pages; one page load per
  token on the JavaScript site; the raw HTML endpoint shows contact
  details; asking rents only; the real sites have no table markup.

Next:

- The demo video is edited (9:44, no sound, outside the repository
  in `D:\crawl-video\final`) with a voice-over script, and Mariam has
  recorded the narration (entries #51–#57).
- Left before submitting: fix two narration lines, export the
  narrated video at 1920x1080, upload it as an unlisted link, export
  the report to PDF, then submit the repository link, the PDF and the
  video link (entries #57, #60).

## Open risks

- **RAG refuses too early** (P15, entry #77). On `large`, 4 of 26
  answerable questions were refused by retrieval although an expected
  listing was in the top 5; three were within 0.006 of the limit of
  0.38. The limit was set on 24 calibration questions and is not
  changed without Mariam's decision.
- **Multi-hop answers are weak in RAG** (31% by the judge on `large`):
  expected, and the baseline for the graph mode in P18.
- **Graph mode is ahead on citations, not on "correct"** (P16): by
  hand the first graph run has 8 of 10 correct (RAG 5) and H01, H02,
  H04 correct; by the judge one multi-hop answer of eight is correct,
  as in RAG. A yearly rent set against a monthly one is still
  answered wrongly (0 of 5 new questions), and M04 and M05 got worse
  in the second run. The second run is not hand-checked.
- **The judge is the answering model**; until the hand check is done,
  "correct" is its opinion only.
- **Time.** Three phases remain after P6 (API and UI, failure
  scenarios and benchmark, report) and the deadline is the end of
  Friday 2026-12-04. P6 ended on Wednesday at about 01:40. With the
  measured pace (entry #22) the remaining work is about 14 to 18
  hours of Claude's working time (P7 6 to 8, P8 4 to 6, P9 4), plus
  reviews, crawling time and Mariam's work on the report and the
  video. That fits only if P7 is merged on Wednesday evening.
- **Docker Desktop crashed once** (2026-12-02, a stale socket file;
  see the current phase). The data survived. A `pg_dump` is taken
  before the real data is changed (entry #24).
- **Phone numbers in earlier versions.** Until D-063 the contact
  rules missed numbers written with a slash. Current versions are
  cleaned by `extract rerun`; earlier versions of the same listings
  still hold the numbers and can be opened through the API. Mariam's
  answer is awaited (entry #23). The real-data stack is cleaned only
  after crawl 83 ends.
- **`docker compose up --build` stopped after building** three times
  on the test stack on 2026-12-02. From a fresh clone it worked (entry
  #28). Cause of the earlier stops unknown.
- **Docker Desktop stopped twice on 2026-12-02** (09:00 and before
  20:30), both times on the same stale socket file. The data survived
  both times.
- **The rate-limit scenario can fail on a very busy machine**
  (D-070): requests held up on their way arrive closer than they were
  sent. The limiter is right; the explanation is in
  `docs/evidence/rate-limit.md`.
- **Any change of the lock file downloads Chromium again** for the
  browser image (about 20 minutes).
- **Building the browser image is slow.** The first build downloads
  Chromium and took about 30 minutes on Mariam's connection; later
  builds reuse it. A grader's first `docker compose up --build` will
  take that long too, and CI is slower by a few minutes.
- **Confidence was loaded 68 times in this phase** (8 to write the
  rules, 60 in the pilot), after about 23 research requests. The
  full crawl has not run; limits that appear later are unknown.
- **Places.** 65 PBM listings (5.7%) still match no place: names seen
  once or twice, and Aramoun, which is ambiguous. The districts and
  Arabic names of the 26 added localities were compiled by hand;
  Mariam checked them in entry #22, and Aramoun stays out. Some neighbourhoods exist twice under
  two spellings ("Gemmayze" and "Gemmayzeh").
- **Arabic versions count twice.** A PBM listing and its Arabic page
  are two documents with one reference; comparisons in P7 must count
  the property once.
- **Scenarios use shortened waits.** The design values of the retry
  settings are the defaults but were not timed end to end.
- **One JavaScript site only.** Confidence Real Estate is the only
  JavaScript site that passed the rules; if it fails, slot B has no
  backup. It has already received 23 research requests.
- **No terms pages.** All three sites publish no terms of use; they
  pass under the rule confirmed in D-016, and the report must say so.
- **Extra content type.** The real sites have no table markup; tables
  are shown through their detail lists and a real table on the test
  site (D-035). A grader could still find this thin.
- **Contact details.** Agents' phone numbers appear inside listing
  descriptions and in links; they must be stripped from cleaned
  documents and exports.
- **Data quality.** The same apartment may appear on several sites;
  prices are yearly on some sites and monthly on others; they are
  asking rents.
- **Unknown rate limits.** No site was tested beyond about 20 requests.
- **Public repository.** Prompts are published word for word; secrets
  must be redacted before they reach the log.
- **Merging from this folder.** `gh pr merge` run here switches the
  local checkout to `main` (entry #13). Claude checks the branch and
  the working tree before every commit.
