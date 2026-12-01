# Progress tracker

Last updated: 2026-12-01 (prompt log entry #14).

Deadline: Friday 2026-12-04 (as stated by Mariam in entry #2). The time
of day is not yet known (asked in entry #14).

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
| P4 | Crawl engine, proven on the test site: fetcher, robots.txt, tasks in the database, sweeper, shared rate limit, backoff, dead-letter list | old P4 + P5 | Tasks 2.1, 2.2, 3.1, 3.2 | not started (plan presented, waiting for "go") | | |
| P5 | Storage and extraction for the two static sites: cleaning, schema, tables, versions, links, contact removal, places, price rules; first real crawls | old P7 | Tasks 2.3, 4 | not started | | |
| P6 | The JavaScript site: browser fetcher, Confidence Real Estate | old P6 | Task 2.1 | not started | | |
| P7 | API and web UI | old P8 + P9 | Tasks 5, 6 | not started | | |
| P8 | Failure scenarios, scaling benchmark, full real crawls, re-crawl with versions, sample export; autoscaling only if time remains | old P10 + export from P11 | Tasks 3.2, 3.3, Deliverables | not started | | |
| P9 | README, report (Markdown, for Mariam to export to PDF), video script | rest of old P11 | Report and video | not started | | |

Estimates of Claude's working time (entry #13; estimates, not
promises): P4 3 to 4 hours; P5 3 to 4 hours; P6 2 hours; P7 3 to 4
hours; P8 2 to 3 hours plus about 6 hours of unattended crawling; P9 2
hours plus Mariam's own time.

Suggested days: Tuesday P4 and P5; Wednesday P6 and P7, real crawls
overnight; Thursday P8 and P9; Friday reserve, video, submission.

**Cut order if time runs short (D-043):** 1. the autoscaling bonus;
2. PBM's Arabic pages reduced to a sample; 3. places matching reduced
to exact aliases; 4. the comparison of the `arabic` search
configuration.

## Current phase

**P4 — Crawl engine.** Not started: the plan was presented in entry #14
and waits for Mariam's "go".

Theme (D-013): **housing rentals in Lebanon by area.** Sites (D-014):
iSOLD Real Estate (A, static), Confidence Real Estate (B, JavaScript),
PBM Real Estate (C, 500+ pages). Scope: D-015. Design: `docs/architecture/`.

What runs today (P3, verified from a fresh clone):

- `docker compose up --build` starts every container, with no `.env`
  file. `docker compose up --build --scale worker=4` gives four workers,
  and `GET /health` reports them.
- API with `/health` and OpenAPI; worker with one Celery process and a
  test job; scheduler and test site in a minimal form; an empty first
  migration; a UI placeholder in English and Arabic.
- CI on every push, and since 2026-12-01 01:59 **required by the
  `protect-main` ruleset**: "Backend (lint and unit tests)", "UI
  (tokens, languages, types, build)", "Containers (build and start)".

What does not exist yet: crawling, the queue logic, tables, login, the
UI views.

On Mariam's computer, Windows Application Control blocks the test
runner and the UI build tool. They run inside containers instead
(D-039): `docker compose run --rm tests` and
`docker compose run --rm ui-checks`.

Design commitments that the phases must keep:

- **P4:** robots.txt rules; URL normalization; no automatic redirects;
  tasks in the database; scheduler-only publishing; claim with a lock
  token; sweeper; counters; token bucket; pauses; circuit breaker; one
  queue per site.
- **P5:** show Mariam the price distribution per site and property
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

- Mariam answers the questions of entry #14 and says "go" for P4.
- Then: open the P4 issue, cut the branch, commit the pending log
  changes (entries #13 and #14), and build the crawl engine.

## Open risks

- **Time.** Six phases remain and the deadline is Friday 2026-12-04.
  The estimates add up to 15 to 19 hours of Claude's working time, plus
  reviews, crawling time and Mariam's work on the report and the video.
- **The design is unproven.** P4 is where the queue and worker design
  first runs. Section 15 of the architecture lists what must be shown
  by test; the statements about Celery and RabbitMQ behaviour come from
  knowledge, not from a run.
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
