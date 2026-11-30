# Progress tracker

Last updated: 2026-11-30 (prompt log entry #3).

Deadline: Friday 2026-12-04 (as stated by Mariam in entry #2).

## Phases

"Phase 1" is the assignment phase (GitHub milestone). The work phases
below are numbered P0 to P11. Each has one issue and one pull request.

| #   | Phase | Brief | Status | Issue | Pull request |
|-----|-------|-------|--------|-------|--------------|
| P0  | Repository setup and working rules | — | done (merged 2026-11-30) | [#1](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/1) | [#2](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/2) |
| P1  | Theme and websites research (three sites, compliance checks) | Sites, Compliance | not started | | |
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

**P1 — Theme and websites research.** Not started: the plan was
presented in entry #3 and waits for Mariam's "go".

Done:

- P0 merged into `main` through pull request #2 (merge commit
  `392d032`); issue #1 closed.
- Rule change: branches are kept after their merge (decision D-008).

Next:

- Mariam answers the P1 questions and gives her "go".
- Then: open the P1 issue, cut the branch, commit the pending log and
  rule changes, and do the research.

## Open risks

- **Time.** Twelve work phases and a deadline on Friday 2026-12-04,
  four days after setup. Phases may have to be merged or the bonus
  (autoscaling) dropped; any such change needs a decision entry.
- **Public repository.** Prompts are published word for word; secrets
  must be redacted before they reach the log.
- **Ruleset.** "Require status checks" is on with an empty list. The CI
  checks must be added to it once CI exists (P3).
- **Site choice.** The three sites must allow crawling in robots.txt and
  terms of use, and one must have 500+ paginated pages; not yet checked.
