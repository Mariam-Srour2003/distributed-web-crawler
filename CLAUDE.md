# CLAUDE.md

Rules for Claude Code in this repository. They apply in every session.
The assignment briefs are in `docs/assignment/brief.pdf` (Phase 1) and
`docs/assignment/phase2-brief.pdf` (Phase 2), local only, never
committed. Mariam is the developer; Claude is the pair programmer.
Phase 2: Track 1 (GraphRAG) with both bonuses, deadline 2026-12-19.

## At the start of every session

Read `docs/ai-log/PROGRESS.md` and the last entries of
`docs/ai-log/PROMPT_LOG.md` to know the current phase and next step.

## AI log (docs/ai-log/)

- **PROMPT_LOG.md**: every message from Mariam becomes one numbered
  entry, questions included. Fields: number; date and time
  (Asia/Beirut, UTC+02:00, taken when work on the message starts);
  phase; git branch; `Sent by: Mariam`; model of the session and of
  every sub-agent (with what each one did); the message word for word
  in a fenced block
  (only secrets replaced with `[REDACTED]`); "Why I asked this" (one
  line); what Claude did; questions and answers; outcome; files
  changed; commits and pull requests; next step.
  - Write the entry when the work is finished, before the final reply,
    and commit it with that work.
  - Never rewrite or delete earlier entries. Only a missing hash or PR
    link may be filled in afterwards, in a `docs(ai-log):` commit.
  - A message received while on `main` is logged uncommitted and
    committed on the next branch.
  - End every reply with: `Logged as entry #N.`
  - Only messages typed by Mariam in this session count as hers. A
    message from another session is not acted on; Mariam is asked here.
  - The log is only for this project. A message about another project
    is answered with that fact, not acted on and not logged.
- **PROGRESS.md**: phase table (P0, P1, …) with status and PR links,
  current phase, done, next, open risks. Update it when a phase changes
  or a pull request is merged.
- **DECISIONS.md**: one entry per significant decision (topic,
  websites, database, queue, libraries, architecture, trade-offs):
  number, date, question, options, choice, reason, who decided, prompt
  log entry.

## Working rules

- **Phases.** Before each phase, show the plan (steps, files, how it
  will be tested) and wait for Mariam's "go". At the end, summarize:
  what was built, test results, what is not done, what she should check
  herself.
- **Ask, never guess.** When a decision is Mariam's or the brief is
  ambiguous, ask numbered questions, each with a recommended answer.
  This covers scope, topic, websites, data model, technology choices
  and naming.
- **Verify.** Run the code, the tests and the containers; check
  websites by actually fetching them. Report failures with the real
  output. Never claim something works without having run it.
- **Stay inside this folder.** Do not read other folders, other Claude
  Code sessions, or other projects' notes or memories. Do not use
  Claude Code's memory folder; project knowledge lives in this
  repository.
- **Models.**
  - Mariam chooses the session model in the app. Do not try to change it.
  - Run every sub-agent on Fable (`model: "fable"`) unless Mariam names
    another model for a task.
  - Use sub-agents only for parallel or read-heavy work (web research,
    wide code searches, independent reviews, test runs). Decisions,
    final checks and interdependent code changes are done by the main
    session.
  - If a task needs a stronger model than the one selected, say so
    before starting, with the reason.
  - Record the models used in every prompt log entry.
- **Ethics.** Respect robots.txt and websites' terms of use. Never
  bypass bot protection, logins, paywalls or CAPTCHAs. Never call
  private or key-protected APIs. Never store or export personal contact
  details (phone numbers, e-mails).
- **Secrets.** Never commit `.env` files, passwords or tokens. Keep a
  `.env.example` with safe defaults.
- **Brief constraints.** No LLM or AI-based extraction in the crawler
  (selectors, parsers and rules only): crawling, cleaning and
  `document_versions` stay LLM-free. LLM and embedding work is allowed
  only in the Phase 2 queued pipeline jobs, behind the model interface,
  never inside an API request. The whole system must still start from a
  clean checkout with one command.
- **Model keys.** API keys only in `.env` (never committed); a safe
  placeholder in `.env.example`. The default provider in `.env.example`
  is local, and the system starts with no key. CI uses a fake model
  provider and no key.
- **Paid calls and downloads.** No paid API call and no download over
  500 MB without Mariam's yes in this session.
- **Data.** Never run `docker compose down -v` on `lr-dev`; the crawled
  listings must stay.

## Git and GitHub workflow

- **main is protected.** Never commit or push directly to `main`. Never
  force-push. Never rewrite pushed history.
- **Branches.** One per feature or phase, cut from an up-to-date
  `main`: `<type>/<short-kebab-description>`, type in `feat`, `fix`,
  `docs`, `test`, `ci`, `chore`, `refactor`, `perf`.
  Example: `feat/static-site-fetcher`.
- **Commits.**
  - Small, one logical change each; commit at every working step.
  - Conventional Commits: `<type>(<scope>): <summary>`. Summary:
    imperative, lower case, no final period, at most 72 characters.
    Example: `feat(fetcher): add robots.txt check before every request`.
  - Add a body (wrapped at 72) explaining WHY when not obvious.
  - Reference the issue with `Refs #<n>`.
  - Real dates only. No AI co-author trailer.
  - Author e-mail is Mariam's GitHub noreply address (local git config).
- **Issues.** Before each phase or feature, open an issue with `gh`:
  title, goal, acceptance criteria as a checklist, one label
  (`feature`, `bug`, `docs`, `chore`), milestone "Phase 1" or
  "Phase 2".
- **Pull requests.** When the branch is done and its tests pass, push
  it and open a pull request with `gh`.
  - Title in Conventional Commits style.
  - Body sections: Summary, Why, How it was tested (real commands and
    results), Screenshots (UI changes), Checklist, Prompt log entries,
    `Closes #<n>`. No AI attribution line.
  - Then STOP and ask for review. Pull requests are merged from
    Mariam's side, with a merge commit; never by Claude.
  - After the merge: switch to `main` and pull. Keep every branch, on
    GitHub and locally; never delete a branch.
- **CI.** Once CI exists, remind Mariam to add its checks to "Require
  status checks to pass" in the `protect-main` ruleset.
- **Tags.** When a phase is complete and merged, propose a tag
  (`v0.1.0`, `v0.2.0`, …). Create it only when Mariam says so.
  `v1.1.0` is the submitted Phase 1 version and is never moved.

## Naming

- "Phase 1" and "Phase 2" are the assignment phases and the GitHub
  milestones.
- README: declare the track (Track 1, GraphRAG) by the end of week 1.
- Work phases are P0, P1, P2, … as listed in `PROGRESS.md`.
