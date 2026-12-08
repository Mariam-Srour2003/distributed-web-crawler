# Prompts

The prompts of the model jobs, kept as files because the brief asks for
them as a deliverable. A job reads its prompt from here when it runs;
nothing is written into the code.

- The file name is the prompt's name and version: `answer_rag.v1.md` is
  version `answer_rag.v1`. A change to a prompt is a new file with a
  new version, so that answers and cached results can say which prompt
  made them (the version is stored with every answer).
- A file has two parts, under the headings `## system` and `## user`.
  The user part holds placeholders in braces, filled by the job:
  `{question}` and `{sources}`.
- Everything above `## system` is a note for people and is not sent.

| File | Job | Used since |
|---|---|---|
| `answer_rag.v1.md` | `answer` (mode `rag`): an answer from retrieved chunks, with citations | P14 |
| `answer_rag.v2.md` | `answer` (mode `rag`): markers required in the text, a retry part (D-095, D-096) | P15 |
| `judge.v1.md` | `judge`: grades an evaluation answer against the expected answer (`eval/`) | P15 |
