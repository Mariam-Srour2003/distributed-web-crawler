# Evaluation of the RAG mode (P15, brief Part B) and of the graph mode (P16)

The questions, the runner and the measures are described in
`eval/README.md` and decisions D-099 to D-104. This page holds the
results of the two full runs of 2026-12-08 on `lr-dev`.

**The hand check is done** (2026-12-08, section "The hand check"): on
ten answers of the `large` run the hand score is 70%, citation
precision is 86% (18 of 21), no period is wrong, and the judge agrees
with the hand check on 6 of the 8 answers it graded. Everywhere else,
"correct" is still the judge's opinion.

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
the answers, and it has no second opinion. On the ten hand-checked
answers it agreed on 6 of 8, and both times it differed it was
stricter than the hand check, not kinder (see "The hand check").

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

**Decided: `large`** (D-104, accepted by Mariam on 2026-12-08, entry
#78). `large` is the setting to keep (it is already the default,
`RAG_SETTING=large`): the retrieval is equal, the answers are better
where a wrong figure costs most (single facts, refusals), and Arabic
questions fall apart on `small`. The price is 6.4 s more per question
on this laptop and about 600 more tokens per prompt.

What speaks against reading too much into it: 30 questions, one run per
setting, and the judge is the answering model. `small` did better on
the 6 multi-source questions (58% against 25%), which is a difference
of two answers.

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

**A named limit: one fixed threshold.** The RAG mode refuses when the
best vector distance is over 0.38, whatever the keyword side found.
Three answerable questions miss it by at most 0.006 (S08, M06, H08)
and H01 by 0.07; all four had an expected listing in the top 5. Mariam
decided on 2026-12-08 (entry #78, D-105) to leave the limit and the
refusal rule as they are: moving the limit to fit these 30 questions
would be tuning on the test questions. The four refusals stay in the
results as the cost of a single fixed threshold.

**S09 and the Arabic place names.** S09 fails because PBM writes
"Dfouny" in Latin letters on its Arabic page too. Closing this gap
with the Arabic names of the places table is part of P16 (aliases for
the graph and for retrieval); the questions it changes will be named
here when it is done.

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

## The hand check

`eval/results/large-b5ec7f7997/hand-check.md`: ten answers of the
`large` run, each with the question, the expected answer, the system's
answer and the passage of every cited source (21 citations), and boxes
for the verdict, for each citation, and for the period.

The ten follow a rule fixed before the runs, which does not look at the
answers (D-102): 3 single fact, 2 multi-source, 3 multi-hop, 1 listing,
1 unanswerable; in each category the first questions by id, English and
Arabic in turn; refusals included. They are S01, S07, S02, M01, M02,
H01, H04, H02, L01 and U01: three in Arabic, two refusals (H01 wrongly,
U01 rightly).

**How it was checked** (2026-12-08): each answer was compared with its
cited passages and with the expected answer, with a helper; Mariam went
through the marks. The file is committed as she marked it.

| Measure | Value |
|---|---|
| Verdicts by hand | 5 correct (S01, S07, S02, M01, U01), 4 partly correct (M02, H04, H02, L01), 1 wrong (H01, a refusal) |
| Hand score, ten answers | 70% |
| Judge's score on the same ten | 60% |
| **Citation precision** | **18 of 21 (86%)** |
| **Period right** | **8 of 8** answers that state a period (2 refusals state none) |
| Judge agrees with the hand check | 6 of the 8 answers the judge graded (the two refusals are not sent to the judge) |

**The three citations that do not hold.** In each, the figures are in
the cited source but the place the question asks for is not:

- M02 [2]: a flat in Baouchrieh, cited for Bikfaya;
- H04 [7]: a flat in Kaslik whose text does not mention USEK;
- H02 [5]: a flat in Aamchit, cited as near AUB.

The figure check passes all three, because it compares digits only. A
wrong place is what the graph mode is meant to catch: there a listing
is a source only if an edge links it to the place or the landmark.

**Where the judge and the hand check differ:**

| Question | Judge | Hand | What happened |
|---|---|---|---|
| M01 | partly correct | correct | Both villas compared with the right figures. The answer writes "600$/year" as the listing does; the expected answer accepts either period (D-103) |
| M02 (Arabic) | wrong | partly correct | Two of the three expected Bikfaya flats with the right size and rent, then a flat in Baouchrieh, a shop, a villa and two commercial listings |

In both cases the judge was stricter than the hand check. On these ten
answers there is no sign that the judge favours its own model's
answers; eight graded answers are too few to say more, and S09 (judged
partly correct for an answer from the wrong listing) was not among the
ten.

**Period.** The figure check does not see "per month" turned into "per
year" (`docs/architecture/answers.md`, section 8). Counted by hand:
none of the eight answers that state a period has it wrong.

## Graph mode next to the `large` RAG run (P16)

Run on 2026-12-09 on `lr-dev`, after the extraction run: the same 30
questions, the same runner, the same judge (`judge.v1`, `qwen3:8b`),
`POST /ask` with `mode: "graph"`. Results:
`eval/results/graph-large-d937523658/`. The RAG run is the one above
(`large-b5ec7f7997`, 2026-12-08), not run again. The judge's verdicts
have not been checked by hand for the graph run; its `hand-check.md`
is written and empty.

| Category | n | RAG: Recall@5 | RAG: judge score | RAG: verdicts | Graph: Recall@5 | Graph: judge score | Graph: verdicts |
|---|---|---|---|---|---|---|---|
| Single fact | 10 | 90% | 80% | 7 correct, 2 partly, 1 refused | 100% | 95% | 9 correct, 1 partly |
| Multi-source | 6 | 81% | 25% | 3 partly, 2 wrong, 1 refused | 100% | 42% | 5 partly, 1 wrong |
| Multi-hop | 8 | 68% | 31% | 1 correct, 3 partly, 2 wrong, 2 refused | 83% | 44% | 0 correct, 7 partly, 1 wrong |
| Listing | 2 | 100% | 75% | 1 correct, 1 partly | 100% | 50% | 2 partly |
| Unanswerable | 4 | – | 100% | 4 refused | – | 75% | 3 refused, 1 answered |
| **All** | 30 | 82% | 58% | 4 of 26 wrongly refused | 95% | 65% | 0 of 26 wrongly refused |

Seconds per answer, mean / median: RAG 22.4 / 18.9, graph 40.3 / 25.7.

**The multi-hop questions, which graph mode is judged on first.**

| Question | RAG: judge | RAG: cited listings that are expected | Graph: judge | Graph: cited listings that are expected | How graph mode found its sources |
|---|---|---|---|---|---|
| H01 (near NDU) | refused | – | partly | 2 of 2 | `NEAR` edges |
| H02 (near AUB) | partly | 2 of 3 | partly | 2 of 2 | `NEAR` edges |
| H03 | partly | 1 of 2 | partly | 2 of 2 | `NEAR` edges |
| H04 (near USEK) | partly | 2 of 3 | partly | 2 of 2 | `NEAR` edges |
| H05 | wrong | 1 of 7 | partly | 3 of 5 | `PROJECT_IN`, then the place |
| H06 | correct | 2 of 2 | **wrong** | 2 of 2 | the place (Clemenceau) |
| H07 | wrong | 1 of 8 | partly | 2 of 4 | the district (Metn) |
| H08 | refused | – | partly | 2 of 2 | `NEAR` edges |
| **All eight** | 1 correct | 9 of 25 (36%) | **0 correct** | 17 of 21 (81%) | |

What this says, and what it does not:

- **By the judge's "correct", graph mode did not beat the baseline:
  0 of 8 against 1 of 8.** Its score is higher (44% against 31%)
  because nothing is refused or wrong where RAG refused twice and was
  wrong twice, and seven answers are "partly correct".
- **The three NEAR questions (H01, H02, H04) cite only the expected
  listings: 6 of 6.** In the RAG run H01 was refused and H02 and H04
  each cited one listing in the wrong place (the Aamchit flat for AUB,
  the Kaslik flat that does not mention USEK). Those wrong citations
  are gone. The judge still says "partly" for the three, each time for
  a detail left out (the number of bedrooms, the payment terms, "dorm"
  written as "apartment"), not for a wrong listing or a wrong rent.
- The wrong edge of the extraction report (`NEAR ndu` from "NDU
  highway", listing 13689) was among H01's sources. The model did not
  cite it (it is an office and the question asks for apartments), but
  it was offered.
- H08 names two of the five expected listings: the three others have
  no `NEAR hotel-dieu` edge (one says "5 min to Hotel Dieu" in a chunk
  the model read as a list of travel times; two are PBM listings that give "Hotel Dieu" as
  their location, a field, with no sentence of nearness).

**What graph mode made worse.**

- **H06 and M06: the yearly rent against the monthly figure.** Both
  ask whether two sites ask the same rent for one office. The sources
  of graph mode carry a "Fields" line with the monthly rent the crawler
  computed (18,000 a year -> 1,500 a month; 6,000 a year -> 500), and
  the model set that figure against the other site's yearly one and
  said the rents differ. RAG, which has only the text, was right on
  H06. This is a fault of how graph mode presents the fields, not of
  the graph. Not fixed: a fix now would be tuned on these two
  questions. Question 4 of Stop 2.
- **U02 answered though it has no answer.** "How much is the monthly
  generator subscription for the villa in Laqlouq?" Graph mode
  answered "$1,000", the villa's rent. The figure check passed because
  1,000 is in the source. RAG refused this one in the model step.
  Three of the four unanswerable questions are refused (two by the
  graph itself, with no model call).
- L02 went from correct to partly (sizes left out), and answers take
  about twice as long, because the sources are longer.

**Amenities.** No question was answered from `HAS_AMENITY` alone: the
edge is incomplete (2,979 chunks that name an amenity were not read),
so an amenity in a question only marks sources and never selects them
(D-115). The answer path says for each source what found it.

**Arabic place names (D-112).** The expansion of an Arabic place name
to its Latin spellings was tuned on these questions, so its effect is
not a clean measurement. On retrieval alone (no model), with and
without it on the `large` index: S09 Recall@5 0 -> 1, M02 0.33 ->
0.67, H04 1.0 -> 0.5; the other 27 unchanged. The RAG run above was
made without it (`RAG_PLACE_NAMES=false` reproduces its key); a RAG
run with it was not made.

## Contact details

The contact scan found nothing in the 60 stored answers (0 removed in
both runs). The passages of the hand-check file come from the stored
text, where contact details were already removed, and go through the
scan again.
