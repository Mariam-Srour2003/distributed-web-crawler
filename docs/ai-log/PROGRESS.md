# Progress tracker

Last updated: 2026-11-30 (prompt log entry #4).

Deadline: Friday 2026-12-04 (as stated by Mariam in entry #2).

## Phases

"Phase 1" is the assignment phase (GitHub milestone). The work phases
below are numbered P0 to P11. Each has one issue and one pull request.

| #   | Phase | Brief | Status | Issue | Pull request |
|-----|-------|-------|--------|-------|--------------|
| P0  | Repository setup and working rules | — | done (merged 2026-11-30) | [#1](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/1) | [#2](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/2) |
| P1  | Theme and websites research (three sites, compliance checks) | Sites, Compliance | in progress (research done, waiting for Mariam's choice) | [#3](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/3) | |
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

**P1 — Theme and websites research.** In progress.

Done:

- Tag `v0.1.0` created on `392d032` (P0).
- Issue #3 opened; branch `docs/theme-and-websites-research` cut.
- Round 1 screening of 12 themes by six sub-agents; Round 2
  verification of five themes by the main session.
- `docs/research/websites.md` written. Two themes have all three slots
  green: grocery prices (T5) and electronics with backup-power
  equipment (T13).

Next:

- Mariam chooses the theme and the three sites, and approves or changes
  the two reading rules (decision D-011).
- Then: record the decision, complete the compliance table for the
  chosen sites, open the pull request for P1.

## Open risks

- **Time.** Twelve work phases and a deadline on Friday 2026-12-04,
  four days after setup. Phases may have to be merged or the bonus
  (autoscaling) dropped; any such change needs a decision entry.
- **Public repository.** Prompts are published word for word; secrets
  must be redacted before they reach the log.
- **Ruleset.** "Require status checks" is on with an empty list. The CI
  checks must be added to it once CI exists (P3).
- **Site choice.** Not made yet. No site's real rate limit is known,
  and several sizes were counted by sub-agents only (see section 4 of
  `docs/research/websites.md`).
- **Existing service.** SoukCompare already compares prices across 191
  Lebanese shops; a price theme risks repeating it.
