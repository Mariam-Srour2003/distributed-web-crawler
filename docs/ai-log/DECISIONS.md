# Decisions record

Every significant decision of the project. Entries are never rewritten;
a decision that changes gets a new entry that refers to the old one.

---

## D-001 — How to create `main` on an empty protected repository

- **Date:** 2026-11-30
- **Question:** The GitHub repository was empty, so there was no `main`
  to open a pull request against, and the first branch pushed would
  have become the default branch. How do we create `main` without
  breaking the "never push to main" rule?
- **Options considered:**
  1. Push `chore/project-setup` first (it would become the default
     branch and receive the `protect-main` ruleset by mistake).
  2. Create `main` from the GitHub web UI with an auto-generated README.
  3. Push one empty commit `chore: initialize repository` to `main`,
     as a single documented exception.
- **Choice:** Option 3.
- **Reason:** It keeps `main` empty of content, so every real file
  still arrives through a reviewed pull request, and the exception is
  visible in the history and recorded here.
- **Who decided:** Mariam (Claude recommended it).
- **Prompt log entry:** #2 (question asked in #1).

## D-002 — Repository visibility

- **Date:** 2026-11-30
- **Question:** The repository is public, although it was described as
  private. Keep it public or make it private?
- **Options considered:** make it private and give the grader access;
  keep it public.
- **Choice:** Keep it public.
- **Reason:** Mariam's choice. Consequences accepted: prompts are
  published word for word, so secrets are redacted in the log, the
  course brief is not committed (D-003), and commits use a noreply
  e-mail address (D-004).
- **Who decided:** Mariam (Claude had recommended private).
- **Prompt log entry:** #2.

## D-003 — Do not commit the assignment brief

- **Date:** 2026-11-30
- **Question:** Should `docs/assignment/` (brief PDF and course
  announcement) be committed?
- **Options considered:** commit it; keep it local and ignore it.
- **Choice:** Keep it local; `docs/assignment/` is in `.gitignore`.
- **Reason:** It is course material written by the instructors, and the
  repository is public.
- **Who decided:** Mariam.
- **Prompt log entry:** #2.

## D-004 — Commit author e-mail

- **Date:** 2026-11-30
- **Question:** Which e-mail address should appear on commits?
- **Options considered:** the personal address from the global git
  config; the GitHub noreply address.
- **Choice:** The GitHub noreply address, set in this repository's
  local git config only.
- **Reason:** Commit e-mails are permanently visible in a public
  repository; the noreply address still links commits to Mariam's
  GitHub account.
- **Who decided:** Mariam.
- **Prompt log entry:** #2.

## D-005 — Work phases and their naming

- **Date:** 2026-11-30
- **Question:** Into which phases is the work split, and how are they
  named, given that "Phase 1" already means the assignment phase?
- **Options considered:**
  1. Eleven phases P0 to P10, with research and architecture together
     in one phase (Claude's proposal).
  2. Twelve phases P0 to P11, with "Theme and websites research" (P1)
     and "Architecture and data model" (P2) as separate phases.
- **Choice:** Option 2. The milestone stays "Phase 1"; work phases are
  P0 to P11 as listed in `PROGRESS.md`.
- **Reason:** Research and architecture get separate issues and pull
  requests, so each can be reviewed on its own.
- **Who decided:** Mariam (changed Claude's proposal).
- **Prompt log entry:** #2.

## D-006 — How the prompt log handles three practical limits

- **Date:** 2026-11-30
- **Question:** Three log rules cannot be followed literally: entry #1
  precedes the log file; a commit cannot contain its own hash; entries
  cannot be committed on `main`.
- **Options considered:** follow the rules literally (impossible);
  adapt them as below.
- **Choice:**
  1. Entry #1 is written at the start of setup with its original time.
  2. Hashes and PR links are filled in by a follow-up `docs(ai-log):`
     commit.
  3. A message received while on `main` is logged uncommitted and
     committed on the next branch.
- **Reason:** Keeps the log complete and honest without breaking the
  protection of `main` or rewriting history.
- **Who decided:** Mariam (Claude proposed it).
- **Prompt log entry:** #2.

## D-007 — No AI attribution in commits or pull requests

- **Date:** 2026-11-30
- **Question:** Should commits carry an AI co-author trailer and pull
  requests a "Generated with Claude Code" line?
- **Options considered:** add them; leave them out.
- **Choice:** Leave both out.
- **Reason:** The AI collaboration is documented completely and openly
  in `docs/ai-log/`; the trailers would add noise without information.
- **Who decided:** Mariam.
- **Prompt log entry:** #1 (rule), #2 (pull request line).

## D-008 — Keep every branch after its merge

- **Date:** 2026-11-30
- **Question:** After a pull request is merged, should its branch be
  deleted (the rule in entry #1) or kept?
- **Options considered:** delete the local branch after each merge
  (original rule); keep every branch, on GitHub and locally.
- **Choice:** Keep every branch, on GitHub and locally. After a merge,
  only switch to `main` and pull.
- **Reason:** Mariam's choice; the branches stay visible as a record of
  how each phase was built. This replaces the "delete the local branch"
  step of the workflow rules given in entry #1.
- **Who decided:** Mariam.
- **Prompt log entry:** #3.

## D-009 — Rules for the website research

- **Date:** 2026-11-30
- **Question:** Under which rules are candidate websites researched?
- **Options considered:** Claude's proposal (three general themes,
  English only) against Mariam's method.
- **Choice:**
  - Themes: Mariam's ten Lebanon-focused themes, plus up to three added
    by Claude (added: consumer electronics, books, and electronics
    combined with backup-power equipment).
  - Languages: Arabic and/or English; both is a plus.
  - Scraping sandbox: only if no real site meets a requirement;
    preferably none.
  - User-Agent contact: the repository URL. A real contact e-mail may be
    set later through `.env` only and is never committed.
  - Budget: at most 20 requests per candidate site, one every 2 seconds.
  - Colours: green only if verified by a fetch in the session; yellow if
    plausible or borderline; red if a hard rule fails.
- **Reason:** The project should solve a real problem in Lebanon, and
  the choice must rest on verified facts.
- **Who decided:** Mariam.
- **Prompt log entry:** #4.

## D-010 — Tag v0.1.0 for the repository setup

- **Date:** 2026-11-30
- **Question:** Should P0 be tagged?
- **Options considered:** tag `v0.1.0` on merge commit `392d032`; no tag
  until project code exists.
- **Choice:** Annotated tag `v0.1.0` on `392d032`.
- **Reason:** Every completed and merged phase gets a tag, as set in the
  workflow rules.
- **Who decided:** Mariam (Claude proposed it).
- **Prompt log entry:** #4.

## D-011 — Two reading rules for the research colours (provisional)

- **Date:** 2026-11-30
- **Question:** How is a site coloured when (1) it publishes no terms of
  use at all, and (2) its product pages are static but its listings need
  JavaScript?
- **Options considered:**
  1. Treat "no terms page" as yellow (the sub-agents' reading), or as
     passing because nothing is forbidden.
  2. Treat a mixed site as green for slot B, or as yellow.
- **Choice:** (1) A site with no terms page passes, and the table says
  "none published". (2) A mixed site is green for slot A and yellow for
  slot B.
- **Reason:** The hard rule asks that the terms "do not forbid"
  automated access; and slot B asks that the data itself needs a
  browser.
- **Who decided:** Claude, applied provisionally; waiting for Mariam's
  approval (asked in entry #4).
- **Prompt log entry:** #4.

## D-012 — Theme and the three websites

- **Date:** 2026-11-30
- **Question:** Which theme and which three websites does the project
  crawl?
- **Options considered:** thirteen themes were researched
  (`docs/research/websites.md`). The realistic options were:
  1. T13, electronics and backup-power equipment: EKT, TechStore
     Lebanon, Ayoub Computers. All three slots green.
  2. T5, grocery prices: Clickomart, Le Charcutier, SoukCompare. All
     three slots green, but SoukCompare already offers this comparison
     and is itself one of the three sites.
  3. T3, solar and backup power: Fakih Energy Plus, TechStore Lebanon,
     Active Tech Solutions. Slot C only just reaches 500 pages.
  4. T11 electronics alone and T9 events: one slot short each.
  5. The other eight themes failed at least one slot; housing rentals
     (T1) had no usable JavaScript site.
- **Choice:** T13, electronics and backup-power equipment prices in
  Lebanon.
  - Site A (static): EKT, https://ekt1.com
  - Site B (JavaScript): TechStore Lebanon, https://techstorelb.com
  - Site C (500+ pages): Ayoub Computers, https://ayoubcomputers.com
  - Backups, in order: T5 grocery prices, then T3 solar.
- **Reason (Mariam's):** She buys from Ayoub and several other stores
  herself, and comparing the same product across Lebanese shops (price,
  availability, price changes over time) is a real need. She judged
  that nobody does this today, unlike groceries, where SoukCompare
  exists. Housing rentals stay out because the JavaScript slot failed
  in Round 1.
- **Notes from the final verification (Claude's, for the record):**
  - SoukCompare does also compare electronics: 105,608 products across
    54 Lebanese shops, including a "Solar & backup power" category. The
    need is real, but it is not unserved.
  - Exact-model overlap between the three chosen shops is small;
    comparison by category and specification is the realistic goal.
  - Both points were reported to Mariam in entry #5. If she changes the
    choice or the framing, a new decision entry will record it.
- **Who decided:** Mariam.
- **Prompt log entry:** #5 (research in #4).

## D-013 — Theme changed to housing rentals (replaces D-012)

- **Date:** 2026-12-01
- **Question:** After the final checks on T13 and the wider round on
  housing, which theme and which three websites does the project crawl?
- **Options considered:**
  1. Keep T13, electronics and backup-power equipment (EKT, TechStore
     Lebanon, Ayoub Computers), as recorded in D-012.
  2. T1, housing rentals by area: a static agency site (iSOLD Real
     Estate or The DAG Properties), Confidence Real Estate (JavaScript)
     and PBM Real Estate (500+ pages).
  Both had all three slots verified green by the main session
  (`docs/research/websites.md`, section 9.6).
- **Choice:** T1, housing rentals in Lebanon by area. **D-012 is
  replaced.**
  - Site B (JavaScript): Confidence Real Estate,
    https://confidencerealestate.com
  - Site C (500+ pages): PBM Real Estate, https://pbm-leb.com
  - Site A (static): **iSOLD Real Estate**,
    https://www.isoldrealestate.com, as recommended by Claude. Mariam
    chose the theme without naming site A, so this site is recorded as
    proposed and waits for her confirmation (asked in entry #7). The
    alternative is The DAG Properties, https://www.thedag.co.
  - Backups if a site fails later: for A, The DAG Properties, Terra
    Casa or REVERA Realty; for C, iSOLD or Terra Casa; for B, none was
    found, so a failure of Confidence Real Estate would reopen the
    theme. Backup themes: T13, then T5 grocery prices.
- **Reason (Mariam's, entry #6):** The two findings of the T13 check
  changed her choice. SoukCompare already compares electronics, "which
  is the same reason I rejected groceries", and with so little overlap
  the three shops "can only be compared by category". She asked for the
  wider housing round and chose T1 once it had all three slots green.
- **Facts behind the choice (from the research):** the three housing
  sites describe the same kind of thing (price, m², bedrooms, district),
  so they can be compared directly; no public service that compares
  rents across Lebanese listing sites was found.
- **Known risks accepted with it:** phone numbers inside listing
  descriptions must be stripped; Confidence may carry private ads; the
  same apartment may appear on several sites; prices are yearly on some
  sites and monthly on others; only one JavaScript site passed the
  rules.
- **Who decided:** Mariam.
- **Prompt log entry:** #7 (research in #6; earlier choice in #5).
