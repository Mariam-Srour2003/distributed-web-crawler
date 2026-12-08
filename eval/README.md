# Evaluation (Phase 2, brief Part B)

| File | What it is |
|---|---|
| `questions.json` | The 30 questions: category, language, question, expected answer, and for each source the document id, url, property and the exact passages that hold the answer |
| `check-questions.md` | Mariam's check of the questions: right, wrong or to fix |
| `results/<setting>-<key>/` | One run: `run.json` (models, prompts, setting, commit), `answers.jsonl` (every step of every question), `report.md`, `hand-check.md` |

The key of a run is a hash of what decides its answers: the models, the
context size, the answer and judge prompts and the retrieval settings
(decision D-101). A run with the same key reuses the answers already
there.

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
- **Citation precision**: on the ten hand-checked answers, the cited
  sources that hold their statement.
- **Refusals**, both sides: unanswerable questions refused, answerable
  ones refused by mistake.

Nothing with contact details is stored: no listing text, only document
ids, sites and links; the answers have been through the contact scan.
