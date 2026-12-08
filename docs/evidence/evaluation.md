# Evaluation of the RAG mode (P15, brief Part B)

The questions, the runner and the measures are described in
`eval/README.md` and decisions D-099 to D-104. This page holds the
results of the two full runs of 2026-12-08 on `lr-dev`.

**Not done yet:** Mariam's hand check of ten answers
(`eval/results/large-b5ec7f7997/hand-check.md`). Until then, every
"correct" below is the judge's opinion only, and citation precision and
"period right" have no number.

## The questions and their check

`eval/questions.json`: 30 questions (10 single fact, 6 multi-source,
8 multi-hop, 2 listing, 4 unanswerable; 7 in Arabic), 60 sources with
168 quoted passages, all found in the stored text by
`crawler eval prepare`.

Checked on 2026-12-08: the passages were compared with the stored text
again and every question was searched in the database for other
matching listings, with a helper; Mariam read and approved the marks in
`eval/check-questions.md` (27 right, 3 to fix). The three fixes
(D-103):

| Question | What was wrong | What changed |
|---|---|---|
| S05 | Three Confidence offices in Kousba are also on the highway | The question names iSOLD and Amioun. Amioun alone was not enough: Confidence documents 4949 and 4951 are on the road there too |
| M01 | iSOLD writes "600$/year", surely a monthly price | 600$ is right per year or per month; the period is not counted |
| H05 | Two iSOLD apartments in Brazilia / Baabda were missing | Documents 858 and 1461 added as required sources (the question asks for the other apartments there), so H05 now expects 5 listings |

## The two runs

| | `large` | `small` |
|---|---|---|
| Run folder | `eval/results/large-b5ec7f7997` | `eval/results/small-b2cd4286a7` |
| Commit recorded | `fd1950b` | `7069218` (report code only; the answer code is the same) |
| Wall time, judge included | 13 min 01 s | 10 min 59 s |
| Mean question tokens given to the model | 2,385 | 1,810 |

Both: `qwen3:8b` with 8,192 tokens of context, `bge-m3` on the CPU
(D-097), prompts `answer_rag.v2` and `judge.v1`, 30 of 30 questions
asked through `POST /ask` and the `answer` jobs, the judge as a `judge`
job. In the `large` run, five answers (S01, S07, M04, H06, U01) are
those of the trial of the same afternoon: same key, questions unchanged,
so the runner did not ask them again.

| Category | n | large: Hit@5 | large: Recall@5 | large: correct | large: refusals | large: s mean/median | small: Hit@5 | small: Recall@5 | small: correct | small: refusals | small: s mean/median |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Single fact | 10 | 90% | 90% | 80% (10) | 1/10 wrongly refused | 23.5 / 21.5 | 90% | 90% | 45% (10) | 1/10 wrongly refused | 11.5 / 12.1 |
| Multi-source | 6 | 100% | 81% | 25% (6) | 1/6 wrongly refused | 33.0 / 25.7 | 100% | 81% | 58% (6) | 0/6 wrongly refused | 28.5 / 19.3 |
| Multi-hop | 8 | 100% | 68% | 31% (8) | 2/8 wrongly refused | 20.5 / 17.9 | 100% | 68% | 12% (8) | 2/8 wrongly refused | 16.7 / 14.2 |
| Listing | 2 | 100% | 100% | 75% (2) | 0/2 wrongly refused | 26.9 / 26.9 | 100% | 100% | 50% (2) | 0/2 wrongly refused | 21.1 / 21.1 |
| Unanswerable | 4 | – | – | 100% (4) | 4/4 refused | 4.8 / 2.0 | – | – | 50% (4) | 2/4 refused | 4.7 / 4.6 |
| **All** | 30 | 96% | 82% | 58% (30) | 4/4 right, 4/26 wrong | 22.4 / 18.9 | 96% | 82% | 40% (30) | 2/4 right, 3/26 wrong | 16.0 / 12.4 |

Hit@5: an expected listing in the top 5 retrieved (the brief's
measure). Recall@5: the share of the expected listings there. Correct:
the judge's score (correct 1, partly 0.5, wrong 0); a refusal of an
answerable question counts as wrong, a refusal of an unanswerable one
as correct. Seconds: from the question to the stored answer.

**The judge's weakness.** The judge is `qwen3:8b`, the model that wrote
the answers: it is likely to be too kind to them, and it has no second
opinion. Its agreement with Mariam's hand check will say how far to
trust the "correct" columns.

Judge's verdicts, counted: `large` 9 correct, 9 partly, 4 wrong, 4
wrong refusals; `small` 5 correct, 10 partly, 8 wrong, 3 wrong
refusals, and 2 unanswerable questions answered.

By language (answerable questions, judge's score): English 52% on
`large` and 48% on `small` (20 questions); Arabic 50% on `large` and
8% on `small` (6 questions).

## Retrieval is the same; the answers are not

Hit@5 and Recall@5 are equal for every one of the 26 answerable
questions, although the top 5 differ in order or content for 23 of the
30. The setting changes what the model reads, not which listings are
found.

On `small`, the model more often joins a figure to the wrong listing,
because a small chunk can hold a price without the listing's place or
size:

- S05: "$800 [8]" for the iSOLD office (350 $);
- S07 (Arabic): 8,400$ and 700$ for the Laqlouq villa ($1,000 and
  $1,250);
- S10 (Arabic): 3,000$ for the Amioun villa (1,500$);
- H06: "the rents do not agree" (both listings say 18,000 a year);
- U02: "The monthly generator subscription is $100 [8]", a fee the
  Laqlouq listing does not give.

`small` needed a second model call for three answers (H02, H03, H04),
and two were still shown with a figure warning (H02: 1200; H03:
1,500). `large` needed none and showed no warning.

## Recommendation: keep `large`

| | `large` | `small` |
|---|---|---|
| Judge's score, all 30 | 58% | 40% |
| Single fact | 80% | 45% |
| Unanswerable refused | 4 of 4 | 2 of 4 |
| Answers shown with a figure warning | 0 | 2 |
| Mean seconds per question | 22.4 | 16.0 |

`large` is the setting to keep (it is already the default,
`RAG_SETTING=large`): the retrieval is equal, the answers are better
where a wrong figure costs most (single facts, refusals), and Arabic
questions fall apart on `small`. The price is 6.4 s more per question
on this laptop and about 600 more tokens per prompt.

What speaks against reading too much into it: 30 questions, one run per
setting, and the judge is the answering model. `small` did better on
the 6 multi-source questions (58% against 25%), which is a difference
of two answers. The choice is Mariam's (D-104, proposed).

## Multi-hop and listing questions: the baseline for the graph mode (P18)

| Question | Category | large: Recall@5 | large: judge | large: s | small: Recall@5 | small: judge | small: s |
|---|---|---|---|---|---|---|---|
| H01 | Multi-hop | 100% | refused (retrieval) | 2.6 | 100% | refused (retrieval) | 1.6 |
| H02 | Multi-hop | 100% | partly_correct | 17.6 | 100% | wrong | 27.9 |
| H03 | Multi-hop | 50% | partly_correct | 18.3 | 50% | partly_correct | 18.0 |
| H04 | Multi-hop | 100% | partly_correct | 46.5 | 100% | wrong | 48.0 |
| H05 | Multi-hop | 20% | wrong | 35.7 | 20% | wrong | 15.0 |
| H06 | Multi-hop | 100% | correct | 13.2 | 100% | wrong | 7.8 |
| H07 | Multi-hop | 33% | wrong | 23.4 | 33% | partly_correct | 13.4 |
| H08 | Multi-hop | 40% | refused (retrieval) | 6.6 | 40% | refused (retrieval) | 1.8 |
| L01 | Listing | 100% | partly_correct | 19.9 | 100% | partly_correct | 16.9 |
| L02 | Listing | 100% | correct | 33.9 | 100% | partly_correct | 25.3 |

On `large`: multi-hop 31% by the judge (1 correct, 3 partly, 2 wrong,
2 refused) with Recall@5 68%; listing 75% (1 correct, 1 partly) with
Recall@5 100%. Only one of the eight multi-hop questions is judged
correct.

The multi-hop failures are of the kind a graph should fix. H05 finds
the DIYA listing but none of the four other apartments in Brazilia
(Recall@5 20%), and the answer lists apartments in Adma, Achrafieh and
Dbayeh as "in the area". H07 names Metn, then lists warehouses, shops
and an office as "other factories".

## Where the measures disagree

Listed one by one, so that no case hides in an average.

### `large`

- **S08** (Arabic), **M06**, **H08**: refused by retrieval, though an
  expected listing was in the top 5. The best vector distances were
  0.3813, 0.3804 and 0.3859, just over the limit of 0.38
  (`RAG_MAX_DISTANCE`), which was set on the 24 calibration questions.
  The keyword side had found the listing; the refusal rule looks at the
  vector distance only.
- **H01**: refused by retrieval at 0.4474, with every expected listing
  in the top 5.
- **S09** (Arabic): judged partly correct, but no expected listing was
  in the top 5 and none is cited. The answer ("100 m², 30,000 dollars
  a year [1]") comes from Confidence document 13274, a 100 sqm office
  in Downtown at $30,000 a year; the expected PBM office in Dfouny is
  350 m² at US$30,000. The yearly rent is the same by chance, and the
  judge gave half for it. PBM writes
  "Dfouny" in Latin letters even on its Arabic page, so the Arabic
  "الدفوني" does not reach it.

The limit of 0.38 is not changed here: moving it to fit these 30
questions would be tuning on the test questions. It is a decision for
Mariam (see the pull request).

### `small`

- **S05, S07, S10, H02, H04, H06**: judged wrong, though every expected
  listing was in the top 5: the figure mix-ups described above.
- **S08, H01, H08**: refused by retrieval with an expected listing in
  the top 5 (0.3910, 0.4592, 0.4016). M06, at 0.3765, was answered.
- **H02, H03**: shown with a figure warning (1200; 1,500).
- **U02**: unanswerable, but answered with an invented fee ($100).
- **U03**: unanswerable, counted as answered: the text says "The
  listings do not mention the owner's name or phone number", which is
  the right content in the wrong form (an answer with markers instead
  of a refusal).

### Where the judge itself looks doubtful

Seen while reading the answers, not measured; the hand check will say:

- **M02** (`large`, Arabic): judged wrong. The answer gives two of the
  three expected Bikfaya apartments with the right size and rent, then
  adds a shop, a villa and commercial listings. "Partly correct" would
  be the fairer verdict. M02 is in the hand check.
- **S09** (`large`): judged partly correct for an answer from the wrong
  listing, as above.

## The hand check (waiting for Mariam)

`eval/results/large-b5ec7f7997/hand-check.md`: ten answers of the
`large` run, each with the question, the expected answer, the system's
answer and the passage of every cited source (21 citations), and boxes
for the verdict, for each citation, and for the period.

The ten follow a rule fixed before the runs, which does not look at the
answers (D-102): 3 single fact, 2 multi-source, 3 multi-hop, 1 listing,
1 unanswerable; in each category the first questions by id, English and
Arabic in turn; refusals included. They are S01, S07, S02, M01, M02,
H01, H04, H02, L01 and U01: three in Arabic, two refusals (H01 wrongly,
U01 rightly), and by the judge 3 correct, 4 partly correct, 1 wrong.

**Period.** The figure check does not see "per month" turned into "per
year" (`docs/architecture/answers.md`, section 8). It is counted here
by hand: one box per answer, reported with citation precision once the
file is marked.

## Contact details

The contact scan found nothing in the 60 stored answers (0 removed in
both runs). The passages of the hand-check file come from the stored
text, where contact details were already removed, and go through the
scan again.
