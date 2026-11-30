# Progress tracker

Last updated: 2026-11-30 (prompt log entry #5).

Deadline: Friday 2026-12-04 (as stated by Mariam in entry #2).

## Phases

"Phase 1" is the assignment phase (GitHub milestone). The work phases
below are numbered P0 to P11. Each has one issue and one pull request.

| #   | Phase | Brief | Status | Issue | Pull request |
|-----|-------|-------|--------|-------|--------------|
| P0  | Repository setup and working rules | — | done (merged 2026-11-30) | [#1](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/1) | [#2](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/2) |
| P1  | Theme and websites research (three sites, compliance checks) | Sites, Compliance | in progress (PR open, waiting for review) | [#3](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/3) | [#4](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/4) |
| P2  | Architecture and data model (language, database, queue, storage, versioning) | Tasks 1.1, 3.1, 4 | not started | | |
| P3  | Skeleton: containers, compose, env config, linter, test setup, CI | Task 1 | not started | | |
| P4  | Crawl core: URL normalization, robots.txt, static fetcher, parser, limits | Task 2.1 | not started | | |
| P5  | Queue and workers: shared seen set, shared rate limit, backoff, idempotent jobs, dead-letter queue, local test server | Tasks 2.2, 3.1, 3.2 | not started | | |
| P6  | Headless-browser fetcher and the paginated site | Task 2.1 | not started | | |
| P7  | Processing and storage: raw pages, cleaning, schema, tables or PDFs, versioning, links, re-crawls | Tasks 2.3, 4 | not started | | |
| P8  | API: auth, roles, endpoints, full-text search, OpenAPI | Task 5 | not started | | |
| P9  | Web UI: login, dashboard, search, document page | Task 6 | not started | | |
| P10 | Failure demos, scaling benchmark, autoscaling bonus | Tasks 3.2, 3.3 | not started | | |
| P11 | Deliverables: data export, README, report, video script | Deliverables | not started | | |

## Current phase

**P1 — Theme and websites research.** Complete on its branch; the pull
request waits for Mariam's review.

Chosen (decision D-012): theme T13, electronics and backup-power
equipment prices in Lebanon. Site A: EKT. Site B: TechStore Lebanon.
Site C: Ayoub Computers. Backups: T5 grocery prices, then T3 solar.

Done:

- Tag `v0.1.0` created on `392d032` (P0).
- Round 1 screening of 12 themes by six sub-agents; Round 2
  verification of five themes by the main session.
- Final re-verification of the three chosen sites by the main session.
- `docs/research/websites.md` complete, with product-matching notes.

Next:

- Mariam reviews and merges the P1 pull request.
- Mariam answers the seven scope questions of entry #5 (categories,
  products per site, discovery method, languages, framing).
- Then: switch to `main`, pull, propose tag `v0.2.0`, present the plan
  for P2 (architecture and data model).

## Open risks

- **Time.** Twelve work phases and a deadline on Friday 2026-12-04,
  four days after setup. Phases may have to be merged or the bonus
  (autoscaling) dropped; any such change needs a decision entry.
- **Public repository.** Prompts are published word for word; secrets
  must be redacted before they reach the log.
- **Ruleset.** "Require status checks" is on with an empty list. The CI
  checks must be added to it once CI exists (P3).
- **Existing service.** SoukCompare already compares electronics
  prices across 54 Lebanese shops, including solar and backup power.
  The report must say so, and the project needs its own angle.
- **Small overlap.** The three shops rarely stock the same model;
  comparison works by category and specification, not by exact model.
- **Discovery.** EKT's and Ayoub's listings are filled by JavaScript;
  products are found through sitemaps or the headless browser.
- **Size and weight.** Ayoub has at least 39,865 products and pages of
  2.5 MB; the crawl must be limited to chosen categories.
- **Unknown rate limits.** No site was tested beyond 20 requests.
- **EKT's robots.txt** says `ai-train=no`; the data must not be used
  to train models (relevant for Phase 2).
