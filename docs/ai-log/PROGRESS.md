# Progress tracker

Last updated: 2026-12-01 (prompt log entry #13).

Deadline: Friday 2026-12-04 (as stated by Mariam in entry #2).

## Phases

"Phase 1" is the assignment phase (GitHub milestone). The work phases
below are numbered P0 to P11. Each has one issue and one pull request.

| #   | Phase | Brief | Status | Issue | Pull request |
|-----|-------|-------|--------|-------|--------------|
| P0  | Repository setup and working rules | — | done (merged 2026-11-30) | [#1](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/1) | [#2](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/2) |
| P1  | Theme and websites research (three sites, compliance checks) | Sites, Compliance | done (merged 2026-12-01) | [#3](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/3) | [#4](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/4) |
| P2  | Architecture and data model (language, database, queue, storage, versioning) | Tasks 1.1, 3.1, 4 | done (merged 2026-12-01) | [#5](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/5) | [#6](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/6) |
| P3  | Skeleton: containers, compose, env config, linter, test setup, CI | Task 1 | in progress (PR open, waiting for review) | [#7](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/7) | [#8](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/8) |
| P4  | Crawl core: URL normalization, robots.txt, static fetcher, parser, limits | Task 2.1 | not started | | |
| P5  | Queue and workers: shared seen set, shared rate limit, backoff, idempotent jobs, dead-letter queue, local test server | Tasks 2.2, 3.1, 3.2 | not started | | |
| P6  | Headless-browser fetcher and the paginated site | Task 2.1 | not started | | |
| P7  | Processing and storage: raw pages, cleaning, schema, tables or PDFs, versioning, links, re-crawls | Tasks 2.3, 4 | not started | | |
| P8  | API: auth, roles, endpoints, full-text search, OpenAPI | Task 5 | not started | | |
| P9  | Web UI: login, dashboard, search, document page | Task 6 | not started | | |
| P10 | Failure demos, scaling benchmark, autoscaling bonus | Tasks 3.2, 3.3 | not started | | |
| P11 | Deliverables: data export, README, report, video script | Deliverables | not started | | |

## Current phase

**P3 — Skeleton.** Complete on its branch; the pull request waits for
Mariam's review.

Theme (D-013): **housing rentals in Lebanon by area.** Sites (D-014):
iSOLD Real Estate (A, static), Confidence Real Estate (B, JavaScript),
PBM Real Estate (C, 500+ pages). Scope: D-015. Design: P2, merged
(`docs/architecture/`). Tags: `v0.1.0`, `v0.2.0`, `v0.3.0`.

What runs after P3 (verified by starting it from a fresh clone):

- `docker compose up --build` starts every container, with no `.env`
  file. `docker compose up --build --scale worker=4` gives four workers,
  and `GET /health` reports them.
- API with `/health` and OpenAPI; worker with one Celery process and a
  test job; scheduler and test site in a minimal form; an empty first
  migration; a UI placeholder in English and Arabic.
- CI on every push: backend lint and tests; UI checks (theme tokens,
  language files, types, build); container builds and a start with two
  workers.

What does not exist yet: crawling, the queue logic, tables, login, the
UI views.

On Mariam's computer, Windows Application Control blocks the test
runner and the UI build tool. They run inside containers instead
(D-039): `docker compose run --rm tests` and
`docker compose run --rm ui-checks`.

Design commitments that later phases must keep:

- **P3 (done):** explicit compose project name; one command; one
  Celery process per worker container; RabbitMQ with a fixed host name
  and a volume; development defaults named as such.
- **P4:** robots.txt rules; URL normalization; no automatic redirects;
  "not found" markers; noindex and canonical rules.
- **P5:** tasks in the database; scheduler-only publishing; claim with
  a lock token; sweeper; counters; token bucket; pauses; circuit
  breaker; one queue per site.
- **P6:** two selectors for the browser fetcher; the page's own
  requests observed.
- **P7:** show Mariam the price distribution per site and property
  type, to adjust the thresholds of D-036 (D-041); stated or inferred
  per field; contact removal in every stored
  text and in links, with a test built from real examples; versions;
  removal rule; links; places; re-extraction.
- **P8:** search in two configurations; compare the built-in `arabic`
  one.
- **P9:** build the views on the theme tokens file and the language
  files; the two CI checks already exist (D-040).
- **P11:** the report says openly: no terms pages; one page load per
  token on the JavaScript site; raw HTML endpoint shows contact
  details; asking rents only.

Next:

- **Mariam merges the P3 pull request (#8).** On 2026-12-01 at 01:57 it
  was still open, with all three checks green, although the message of
  entry #13 said it was merged.
- **Mariam adds the CI checks to the `protect-main` ruleset**
  ("Require status checks to pass"): "Backend (lint and unit tests)",
  "UI (tokens, languages, types, build)" and "Containers (build and
  start)". At 01:57 the list was still empty.
- Mariam decides on the proposal of entry #13: six phases instead of
  eight for the rest of the work. The phase table above changes only
  when she accepts it.
- Then: switch to `main`, pull, create tag `v0.4.0` if approved, and
  present the plan of the next phase.

## Open risks

- **Time.** Twelve work phases and a deadline on Friday 2026-12-04,
  four days after setup. Phases may have to be merged or the bonus
  (autoscaling) dropped; any such change needs a decision entry.
- **Public repository.** Prompts are published word for word; secrets
  must be redacted before they reach the log.
- **Ruleset.** "Require status checks" is on with an empty list. CI
  exists since P3; until Mariam adds its three checks to the ruleset, a
  pull request can be merged with failing checks.
- **The design is unproven.** No code exists; section 15 of the
  architecture lists what must be shown by test. The statements
  about Celery and RabbitMQ behaviour come from knowledge, not from
  a run.
- **Extra content type.** The real sites have no table markup; tables
  are shown through their detail lists and a real table on the test
  site (D-035). A grader could still find this thin.
- **Scope against time.** The design is thorough and the deadline is
  2026-12-04. After P3 the later phases must be merged or trimmed.
- **One JavaScript site only.** Confidence Real Estate is the only
  JavaScript site that passed the rules; if it fails, slot B has no
  backup.
- **No terms pages.** All three sites publish no terms of use; they
  pass under the rule confirmed in D-016, and the report must say so.
- **Contact details.** Agents' phone numbers appear inside listing
  descriptions and must be stripped from cleaned documents and
  exports.
- **Data quality.** The same apartment may appear on several sites;
  prices are yearly on some sites and monthly on others; they are
  asking rents.
- **Unknown rate limits.** No site was tested beyond 20 requests;
  Confidence Real Estate has already had 20.
