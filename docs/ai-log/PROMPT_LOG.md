# Prompt log

Every message Mariam sends to Claude Code in this project, in order,
with what was done in response. Messages are copied word for word; only
secrets are replaced with `[REDACTED]`. Earlier entries are never
rewritten; only missing commit hashes or pull request links are filled
in afterwards. Times are Asia/Beirut (UTC+02:00), taken when work on
the message started.

---

## Entry #1

- **Date and time:** 2026-11-30 22:30 (UTC+02:00)
- **Phase:** P0 — Repository setup and working rules
- **Git branch:** `main` (no commits yet)
- **Model:** session on Fable 5.2 (`claude-fable-5-2`), selected by
  Mariam just before this message. No sub-agents.

**Message:**

```text
Hi Claude. You are my pair programmer for a course assignment. The assignment brief is in docs/assignment/brief.pdf (read it fully before anything else). This folder is a clone of my empty private GitHub repository Mariam-Srour2003/distributed-web-crawler.

The grader will judge the result AND how I worked with you: they must be able to follow, prompt by prompt, how I guided you to build the project in phases, the way a professional team works. So this first message is ONLY about setting up the working rules, the prompt log and the repository basics. Do not research topics and do not write any project code yet.

BEFORE CREATING ANY FILE, ask me every question you need, as numbered questions, each with your recommended answer, and wait for my answers. For example: how I want to be named in the log, my timezone, whether to commit the brief PDF, and anything about the rules below that is unclear or that you would do differently (say why).

After I answer, do the following.

1. PROMPT LOG: create docs/ai-log/PROMPT_LOG.md and keep it for the whole project.
   - Every message I send you becomes one numbered entry, starting with THIS message as entry #1.
   - Each entry has:
     - number;
     - date and time (my timezone);
     - phase;
     - git branch;
     - model: the model this session ran on for that message, and the model of every sub-agent you started (with what each one did);
     - my message copied word for word in a fenced block, unedited, typos included (replace only secrets such as passwords or tokens with [REDACTED]);
     - "Why I asked this" in one line, inferred from context;
     - what you did (short bullets: research, files, commands, tests);
     - questions you asked me and my answers;
     - the outcome (what is now true, what works, what doesn't yet);
     - files changed;
     - commits (short hash and message) and pull requests (number and link);
     - next step.
   - Write the entry when the work for that message is finished, before your final reply, and commit it with that work. If a message is only a question, log it anyway.
   - Never rewrite or delete earlier entries. You may only fill in a missing hash or PR link afterwards.
   - End every reply with one line: "Logged as entry #N."

2. PROGRESS TRACKER: create docs/ai-log/PROGRESS.md with:
   - a table of the project phases with status (not started / in progress / done) and links to their pull requests;
   - the current phase, what is done, what is next, and open risks.
   Update it whenever a phase changes or a pull request is merged. Derive the phases from the brief; propose them to me first.

3. DECISIONS RECORD: create docs/ai-log/DECISIONS.md. Every significant decision (topic, websites, database, queue, libraries, architecture, trade-offs) gets an entry:
   - number and date;
   - the question;
   - the options considered;
   - the choice;
   - the reason;
   - who decided (me or you on my approval);
   - the prompt log entry it came from.

4. CLAUDE.md at the repository root, holding the rules below, so they apply in every later session in this folder. Keep it short and precise.

   Working rules:
   - Work in phases. Before each phase, show the plan (steps, files, how it will be tested) and wait for my "go". At the end of each phase, give a summary: what was built, test results, what is not done, and what I should check myself.
   - Ask me questions whenever a decision is mine or the brief is ambiguous: numbered, each with your recommended answer. Never guess on scope, topic, websites, data model, technology choices or naming. Ask as many questions as you need.
   - Verify instead of assuming: run the code, the tests and the containers; check websites by actually fetching them. Report failures honestly with the real output. Never claim something works without having run it.
   - Stay inside this folder. Do not read other folders on my computer, other Claude Code sessions, or other projects' notes or memories.
   - Models:
     - I choose the model of this session myself in the app and switch it per phase; you cannot change it, so do not try.
     - Run every sub-agent on Fable (model "fable") unless I name another model for a task.
     - Use sub-agents only for work that runs in parallel or reads a lot (web research, wide code searches, independent reviews, test runs). Do the decisions, the final checks and the code changes that depend on each other yourself.
     - If you think a task needs a stronger model than the one I picked, tell me before starting and say why.
     - Record the models used in every prompt log entry.
   - Ethics: respect robots.txt and websites' terms of use. Never bypass bot protection, logins, paywalls or CAPTCHAs, and never call private or key-protected APIs. Never store or export personal contact details (phone numbers, e-mails).
   - Secrets: never commit .env files, passwords or tokens. Keep a .env.example with safe defaults.

   Git and GitHub workflow:
   - main is protected: never commit or push directly to main. Never force-push. Never rewrite history that has been pushed.
   - One branch per feature or phase, cut from an up-to-date main. Names: <type>/<short-kebab-description>, where type is one of feat, fix, docs, test, ci, chore, refactor, perf. Example: feat/static-site-fetcher.
   - Commits:
     - small and focused, one logical change each; commit at every working step, not once at the end;
     - Conventional Commits format: <type>(<scope>): <summary>;
     - the summary is imperative, lower case, no final period, at most 72 characters. Example: feat(fetcher): add robots.txt check before every request;
     - add a body (wrapped at 72 characters) that explains WHY whenever the change is not obvious;
     - reference the issue with "Refs #<n>";
     - use real dates only (never fake commit dates);
     - add no AI co-author trailer.
   - Issues: open a GitHub issue for each phase or feature before starting it (title, goal, acceptance criteria as a checklist), with a label (feature, bug, docs, chore) and the milestone "Phase 1". Use the gh CLI.
   - Pull requests: when a branch is done and its tests pass, push it and open a pull request with gh.
     - Title in Conventional Commits style.
     - Body with these sections: Summary, Why, How it was tested (real commands and results), Screenshots (for UI changes), Checklist, Prompt log entries (the entry numbers), and "Closes #<n>".
     - Then STOP and ask me to review. I merge pull requests myself, with a merge commit. Never merge a pull request yourself.
     - After I merge: switch to main, pull, and delete the local branch.
   - Once CI exists, remind me to add "Require status checks to pass" to the main ruleset on GitHub.
   - Tags: when a phase is complete and merged, propose a tag (v0.1.0, v0.2.0, …) and create it only when I say so.

5. Repository basics, on a branch named chore/project-setup:
   - a short README.md (project name, one-line purpose, "work in progress", and a link to the docs/ai-log folder);
   - a .gitignore suitable for Python, Node and Docker (including .env);
   - .gitattributes with "* text=auto eol=lf";
   - .editorconfig;
   - .github/pull_request_template.md with the sections above;
   - .github/ISSUE_TEMPLATE/feature.md and bug.md;
   - the docs/ai-log files;
   - CLAUDE.md;
   - the brief, if I agree.
   Make several small commits (for example: chore: add editor and git attributes, docs: add AI collaboration log and rules, …). Push the branch, open issue #1 "Set up repository and working rules" and a pull request that closes it, then stop and wait for me to merge.

When you reply after setup, show me:
- the file tree;
- the list of commits;
- the pull request link;
- what you need from me (for example, merging the pull request on GitHub).
```

**Why I asked this:** To fix the working rules, the logging and the Git
workflow before any project work, so the grader can follow the whole
collaboration from the first prompt.

**What Claude did:**

- Read `docs/assignment/brief.pdf` (7 pages) and
  `docs/assignment/announcement.md`.
- Checked the local repository: `git remote -v`, `git status`, git
  identity, `core.autocrlf`, system timezone.
- Checked GitHub with `gh`: login, repository visibility and merge
  settings, `git ls-remote` (empty), rulesets (`protect-main`),
  milestones (none), labels (no `feature`, `docs`, `chore`).
- Created no file, as instructed. Asked 12 numbered questions.

**Questions asked** (answers are in entry #2):

1. The repository is public, not private. Make it private?
   (Recommended: private.)
2. The remote has no `main`; allow one empty bootstrap commit on `main`?
   (Recommended: yes.)
3. Commit the brief and the announcement? (Recommended: only if the
   repository becomes private.)
4. Name in the log? (Recommended: "Mariam" and "Claude".)
5. Timezone? (Recommended: Asia/Beirut, UTC+02:00.)
6. Commit e-mail? (Recommended: GitHub noreply if the repository stays
   public.)
7. Three log rules that cannot be followed literally: entry #1 written
   at setup; hashes filled in by a follow-up commit; messages received
   on `main` committed on the next branch. (Recommended: yes to all.)
8. Create labels `feature`, `docs`, `chore` and milestone "Phase 1"?
   (Recommended: yes.)
9. Naming: milestone "Phase 1", work phases P0, P1, P2…?
   (Recommended: yes.)
10. Leave the "Generated with Claude Code" line out of pull requests
    too? (Recommended: yes.)
11. Proposed work phases P0 to P10. (Recommended: accept.)
12. Is there a submission deadline?

Claude also said it would not use Claude Code's memory folder (it is
outside this repository), and noted that the ruleset has "Require
status checks" on with an empty list.

**Outcome:** Brief read; repository state known; nothing created.
Waiting for Mariam's answers.

**Files changed:** none.

**Commits and pull requests:** none.

**Next step:** Mariam answers the questions; then the setup is done.

**Note:** Before this message, Mariam sent a greeting ("hi") in the same
session, on Opus 5.5; Claude answered with a greeting only. It is not
numbered, because Mariam set this message as entry #1.

---

## Entry #2

- **Date and time:** 2026-11-30 22:35 (UTC+02:00)
- **Phase:** P0 — Repository setup and working rules
- **Git branch:** `main` (bootstrap commit only), then
  `chore/project-setup`
- **Model:** session on Fable 5.2 (`claude-fable-5-2`). No sub-agents.

**Message:**

```text
Answers:
1. Keep the repository public. It is my choice.
2. Accepted: one empty commit "chore: initialize repository" on main, recorded in DECISIONS.md.
3. Do not commit the brief or the announcement; add docs/assignment/ to .gitignore
4. "Mariam" only.
5. Accepted: Asia/Beirut, UTC+02:00.
6. Use my GitHub noreply address for commits in this repository (set it in the local git config only). Find it with the gh CLI.
7. Accepted, all three.
8. Accepted: create the labels feature, docs, chore and the milestone "Phase 1".
9. Accepted: milestone "Phase 1", work phases P0, P1, P2…
10. Accepted: no AI attribution line in pull requests either.
11. Accepted with one change: split P1 into P1 "Theme and websites research" and P2 "Architecture and data model" (database, queue, storage, versioning), and renumber the rest. Research and architecture get separate issues and pull requests.
12. Deadline: by Friday

Go ahead with the setup.
```

**Why I asked this:** To answer the setup questions and start the
repository setup.

**What Claude did:**

- Found the GitHub noreply address with `gh api user` and set it as
  `user.email` in the local git config only. The first attempt (in
  PowerShell) failed on quoting and set nothing; it was redone in Bash
  and checked with `git config --local --list`.
- Created the empty commit `chore: initialize repository` on `main` and
  pushed it; checked that `main` is now the default branch.
- Created labels `feature`, `docs`, `chore` and milestone "Phase 1";
  opened issue #1 with label `chore`.
- Cut `chore/project-setup` and added the repository basics,
  `CLAUDE.md` and the three `docs/ai-log/` files in small commits.
- Pushed the branch and opened pull request #2.
- Checks: `git status` shows `docs/assignment/` as ignored; `git log`
  shows the noreply address on every commit; no tests exist yet, since
  there is no project code.

**Questions asked and answers:** none new. The answers above settle
the 12 questions of entry #1; they are recorded as decisions D-001 to
D-007. "By Friday" is read as Friday 2026-12-04.

**Outcome:**

- `main` exists on GitHub with one empty commit and is protected by the
  `protect-main` ruleset.
- The setup is complete on `chore/project-setup` and waits for review
  in pull request #2. Nothing is merged yet.
- The work phases are P0 to P11 (see `PROGRESS.md`).
- Not done yet: no project code, no CI, no `.env.example` (they belong
  to later phases).

**Files changed:**

- `.gitattributes`, `.editorconfig`, `.gitignore`, `README.md`
- `.github/pull_request_template.md`
- `.github/ISSUE_TEMPLATE/feature.md`, `.github/ISSUE_TEMPLATE/bug.md`
- `CLAUDE.md`
- `docs/ai-log/PROMPT_LOG.md`, `docs/ai-log/PROGRESS.md`,
  `docs/ai-log/DECISIONS.md`

**Commits:**

- `9fb0267` chore: initialize repository (on `main`, see D-001)
- `387fd59` chore(repo): add editor and git attributes
- `486a412` chore(repo): add gitignore for python, node and docker
- `85dc5d0` docs(readme): add project readme
- `1c40c0c` chore(github): add pull request and issue templates
- `2ec769e` docs(claude): add working rules for the ai pair programmer
- `c734cd4` docs(ai-log): add prompt log, progress tracker and decisions record
- one follow-up commit, `docs(ai-log): fill in commit hash for entry #2`,
  which cannot list its own hash (see D-006)

**Pull requests:** [#2](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/2) chore(repo): set up repository and working rules (open, closes #1)

**Issues:** [#1](https://github.com/Mariam-Srour2003/distributed-web-crawler/issues/1)
Set up repository and working rules

**Next step:** Mariam reviews and merges the pull request with a merge
commit. Then Claude switches to `main`, pulls, deletes the local branch
and presents the plan for P1 (theme and websites research).

---

## Entry #3

- **Date and time:** 2026-11-30 22:43 (UTC+02:00)
- **Phase:** P0 closed; P1 — Theme and websites research (planning)
- **Git branch:** `main` (changes left uncommitted, see D-006)
- **Model:** session on Fable 5.2 (`claude-fable-5-2`). No sub-agents.

**Message:**

```text
Merged, continue.

One change to the rules: I want to keep every branch, both on GitHub and locally. After a merge, switch to main and pull, but do not delete the branch. Update CLAUDE.md, record it in DECISIONS.md, and include it in the next pull request.
```

**Why I asked this:** To confirm the merge of the setup, change the
branch rule so that the branch history stays visible, and move on to
the next phase.

**What Claude did:**

- `git switch main` and `git pull` (fast-forward to merge commit
  `392d032`); checked with `gh` that pull request #2 is merged and
  issue #1 is closed.
- Kept `chore/project-setup` locally and on GitHub (both still exist).
- Changed the after-merge rule in `CLAUDE.md`: keep every branch.
- Added decision D-008 to `DECISIONS.md`.
- Updated `PROGRESS.md`: P0 done, P1 current (not started).
- Presented the plan for P1 and asked 7 questions. Did not start P1:
  no issue, no branch, no research yet.

**Plan presented for P1:**

1. Open the P1 issue (label `docs`, milestone "Phase 1") and cut the
   branch; first commit carries the rule change and this entry.
2. Research three candidate themes in parallel, one Fable sub-agent per
   theme: candidate sites for A (static), B (JavaScript), C (500+
   paginated pages), with robots.txt, terms of use, rendering, page
   counts and structured fields.
3. Claude verifies the finalists itself by fetching: robots.txt, terms,
   raw HTML against the rendered page, pagination size, `ETag` and
   `Last-Modified` headers.
4. Comparison and recommendation; Mariam chooses; decisions recorded.
5. Write the research document with a compliance table per site, update
   the log, open the pull request, stop.

**Questions asked** (answers will be in the next entry):

1. Theme: compare three candidates (book catalogs, open-source
   software documentation, university course catalogs), or does Mariam
   have one in mind? (Recommended: compare the three.)
2. Scraping sandbox: allowed for at most one site, only if no real site
   meets a requirement? (Recommended: yes.)
3. English-language sites only? (Recommended: yes.)
4. Contact in the User-Agent: the repository URL instead of an e-mail
   address? (Recommended: yes.)
5. Research request budget: at most 20 requests per candidate site, one
   request every 2 seconds? (Recommended: yes.)
6. Names: branch `docs/theme-and-websites-research`, document
   `docs/research/websites.md`, label `docs`? (Recommended: yes.)
7. Tag `v0.1.0` on the merge commit of P0 now? (Recommended: yes.)

**Outcome:**

- `main` contains the setup (merge commit `392d032`); P0 is done.
- The rule change, D-008, the progress update and this entry are
  written but not committed, because commits on `main` are forbidden.
  They go into the first commit of the P1 branch.
- P1 waits for Mariam's answers and "go".

**Files changed (uncommitted):**

- `CLAUDE.md`
- `docs/ai-log/DECISIONS.md`, `docs/ai-log/PROGRESS.md`,
  `docs/ai-log/PROMPT_LOG.md`

**Commits and pull requests:** none in this entry. Merged by Mariam:
pull request [#2](https://github.com/Mariam-Srour2003/distributed-web-crawler/pull/2),
merge commit `392d032`. The changes of this entry will be committed on
the P1 branch; the hash will be filled in here afterwards.

**Next step:** Mariam answers the 7 questions and says "go" for P1.
