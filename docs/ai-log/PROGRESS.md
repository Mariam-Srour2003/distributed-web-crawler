# Progress tracker

Last updated: 2026-12-01 (prompt log entry #6).

Deadline: Friday 2026-12-04 (as stated by Mariam in entry #2).

## Phases

"Phase 1" is the assignment phase (GitHub milestone). The work phases
below are numbered P0 to P11. Each has one issue and one pull request.

| #   | Phase | Brief | Status | Issue | Pull request |
|-----|-------|-------|--------|-------|--------------|
| P0  | Repository setup and working rules | — | done (merged 2026-11-30) | [#1](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/1) | [#2](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/2) |
| P1  | Theme and websites research (three sites, compliance checks) | Sites, Compliance | in progress (PR open, not to be merged yet: theme choice reopened) | [#3](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/3) | [#4](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/4) |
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

**P1 — Theme and websites research.** Reopened. The pull request is
open but must not be merged yet.

The choice is between two themes, both with all three slots verified
green by the main session:

- **T13**, electronics and backup-power equipment: EKT, TechStore
  Lebanon, Ayoub Computers. Recorded as decision D-012, which stays
  until Mariam replaces it.
- **T1**, housing rentals by area: iSOLD Real Estate, Confidence Real
  Estate, PBM Real Estate. Found in the wider round of entry #6.

Done:

- Rounds 1 and 2 on 13 themes; final verification of the T13 sites.
- Round 3 on housing rentals by three sub-agents; re-verification of
  the housing finalists by the main session.
- `docs/research/websites.md` section 9: T1 next to T13.

Next:

- Mariam chooses between T1 and T13.
- Then: record the decision (replacing D-012 if T1 wins), ask the scope
  questions for the chosen theme, update the pull request for review.

## Open risks

- **Time.** Twelve work phases and a deadline on Friday 2026-12-04,
  four days after setup. Phases may have to be merged or the bonus
  (autoscaling) dropped; any such change needs a decision entry.
- **Public repository.** Prompts are published word for word; secrets
  must be redacted before they reach the log.
- **Ruleset.** "Require status checks" is on with an empty list. The CI
  checks must be added to it once CI exists (P3).
- **Theme not final.** Every later phase depends on it, and the
  deadline is Friday 2026-12-04.
- **If T13:** SoukCompare already compares electronics prices; the
  three shops rarely stock the same model; EKT's and Ayoub's listings
  need JavaScript; Ayoub is very large and heavy.
- **If T1:** agents' phone numbers appear inside listing
  descriptions and must be stripped; Confidence may carry private
  ads; the same apartment may appear on several sites; prices are
  yearly on some sites and monthly on others.
- **Unknown rate limits.** No site was tested beyond 20 requests;
  Confidence Real Estate has already had 20.
