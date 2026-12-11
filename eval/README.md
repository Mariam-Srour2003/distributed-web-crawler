# Evaluation (Phase 2, brief Part B)

| File | What it is |
|---|---|
| `questions.json` | The 30 questions: category, language, question, expected answer, and for each source the document id, url, property and the exact passages that hold the answer |
| `check-questions.md` | Mariam's check of the questions, as she marked it on 2026-12-08: 27 right, 3 to fix. The fixes are applied in `questions.json` (each fixed question has a `note`); the header's `checked_by` records how the check was done |
| `results/<setting>-<key>/` | One run: `run.json` (models, prompts, setting, commit), `answers.jsonl` (every step of every question), `report.md`, `hand-check.md` |

The key of a run is a hash of what decides its answers: the models, the
context size, the answer and judge prompts and the retrieval settings
(decision D-101). A run with the same key reuses the answers already
there.

## The runs in `results/`

| Folder | Mode | Date | What it is | Hand-checked |
|---|---|---|---|---|
| `large-b5ec7f7997` | RAG, `large` | 2026-12-08 | The RAG baseline of the report | yes, ten answers |
| `small-b2cd4286a7` | RAG, `small` | 2026-12-08 | The second chunking setting | no |
| `graph-large-d937523658` | graph | 2026-12-09 | First graph run | yes, ten answers |
| `graph-large-3e8f4b8104` | graph | 2026-12-10 | Second graph run, after D-118 to D-122 (on the graph without the second seed check, D-125) | no |
| `large-2bf7804ddc` | RAG, `large` | 2026-12-11 | Re-ranker off (Arabic place names on) | no |
| `large-5cfd96b887` | RAG, `large` | 2026-12-11 | Re-ranker on | no |

Other measurements: `extra/rent-comparison.md` (the rent note, D-123)
and `extra/link-layer/` (the link-table edges, D-126). The results are
summed up in `docs/evidence/evaluation.md` and in the report, sections
11, 14 and 16.

## Commands

The system must be running (`docker compose up -d`). Each command runs
in the api container, which has the database, the API and the
deployment's models, and copies `eval/` in and back out.

```bash
scripts/eval.sh prepare                    # check every passage, write check-questions.md
scripts/eval.sh run --setting large        # ask the 30 questions, then the judge
scripts/eval.sh run --setting small
scripts/eval.sh report eval/results/large-<key> eval/results/small-<key>
```

`run --only S01,M02` asks some questions only; `--no-judge` skips the
judge. A run that stops is started again with the same command.

## What is measured

- **Hit@5 / Recall@5**: an expected listing (property) in the top 5 of
  the fused ranking; the share of the expected ones there.
- **Correctness**: the judge (`prompts/judge.v1.md`, the same model as
  the answers: likely too kind), and ten answers checked by hand in
  `hand-check.md`, with the agreement between the two.
- **The ten answers** follow a rule that does not look at the answers:
  3 single fact, 2 multi-source, 3 multi-hop, 1 listing and 1
  unanswerable; in each category the first questions by id, English and
  Arabic in turn; refusals included.
- **Citation precision**: on the ten hand-checked answers, the cited
  sources that hold their statement. The file quotes each cited passage.
- **Period right**: on the same answers, whether "per month" and "per
  year" are as in the cited listing. The figure check compares digits
  only, so this is counted by hand.
- **Disagreements**: every report lists, one by one, the answers judged
  right without an expected listing found or cited, those judged wrong
  with every expected listing found, the wrong refusals, the
  unanswerable questions answered and the answers shown with a figure
  warning. `report` on two runs adds the multi-hop and listing
  questions one by one (the baseline for the graph mode).
- **Refusals**, both sides: unanswerable questions refused, answerable
  ones refused by mistake.

A run's `answers.jsonl` holds no listing text: only document ids, sites
and links, and answers that have been through the contact scan. The
hand-check file quotes the cited passages from the stored text (where
contact details are already removed), through the contact scan again.
