# Progress tracker

Last updated: 2026-12-01 (prompt log entry #9).

Deadline: Friday 2026-12-04 (as stated by Mariam in entry #2).

## Phases

"Phase 1" is the assignment phase (GitHub milestone). The work phases
below are numbered P0 to P11. Each has one issue and one pull request.

| #   | Phase | Brief | Status | Issue | Pull request |
|-----|-------|-------|--------|-------|--------------|
| P0  | Repository setup and working rules | — | done (merged 2026-11-30) | [#1](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/1) | [#2](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/2) |
| P1  | Theme and websites research (three sites, compliance checks) | Sites, Compliance | done (merged 2026-12-01) | [#3](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/3) | [#4](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/4) |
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

**P2 — Architecture and data model.** Not started: the plan was
presented in entry #9 and waits for Mariam's answers and "go".

P1 is merged into `main` through pull request #4 (merge commit
`ee8e5c5`); issue #3 is closed. Tag `v0.2.0` is proposed, not created.

Theme (D-013): **housing rentals in Lebanon by area.** Sites, final
(D-014): iSOLD Real Estate (A, static), Confidence Real Estate (B,
JavaScript), PBM Real Estate (C, 500+ pages).

Scope (D-015): rentals only, all property types; all 776 rentals on
iSOLD, all 1,043 on PBM, up to 1,500 of the newest on Confidence; all
of Lebanon; English, plus Arabic on PBM.

Commitments for later phases:

- **P2, data model:** rent period; original and monthly price; currency
  (USD or LBP); property type; a "stated or inferred" marker on any
  value that was inferred.
- **Cleaning phase (P7):** remove phone numbers and e-mails from
  cleaned documents and exports, in text and in links (`tel:`,
  `mailto:`, WhatsApp, Telegram), with a test built from real examples.
- **Exports:** never include raw HTML.
- **Report (P11):** say openly that the three sites publish no terms of
  use (D-016).

Next:

- Mariam answers the 10 questions of entry #9 and says "go".
- Then: open the P2 issue, cut the branch, commit the pending log
  changes, verify the open technical points, write the architecture and
  data model documents.

## Open risks

- **Time.** Twelve work phases and a deadline on Friday 2026-12-04,
  four days after setup. Phases may have to be merged or the bonus
  (autoscaling) dropped; any such change needs a decision entry.
- **Public repository.** Prompts are published word for word; secrets
  must be redacted before they reach the log.
- **Ruleset.** "Require status checks" is on with an empty list. The CI
  checks must be added to it once CI exists (P3).
- **One JavaScript site only.** Confidence Real Estate is the only
  JavaScript site that passed the rules; if it fails, slot B has no
  backup.
- **No terms pages.** All three sites publish no terms of use; they
  pass under the rule confirmed in D-016, and the report must say so.
- **Confidence rental filter unknown.** It is not yet known whether
  rentals can be selected by URL; if not, rent or sale must be read
  from each listing, or inferred and marked as inferred.
- **Contact details.** Agents' phone numbers appear inside listing
  descriptions and must be stripped from cleaned documents and
  exports.
- **Data quality.** The same apartment may appear on several sites;
  prices are yearly on some sites and monthly on others; they are
  asking rents.
- **Unknown rate limits.** No site was tested beyond 20 requests;
  Confidence Real Estate has already had 20.
