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
  `{question}` and `{sources}`. A file may have a third part,
  `## retry`, sent when the first answer could not be used.
- Everything above `## system` is a note for people and is not sent.

| File | Job | Used since |
|---|---|---|
| `answer_rag.v1.md` | `answer` (mode `rag`): an answer from retrieved chunks, with citations | P14 |
| `answer_rag.v2.md` | `answer` (mode `rag`): markers required in the text, a retry part (D-095, D-096) | P15 |
| `judge.v1.md` | `judge`: grades an evaluation answer against the expected answer (`eval/`) | P15 |
| `extract.v1.md` | `extract`: the facts of one chunk for the knowledge graph (near a landmark, in a project, has an amenity); a retry part; `{amenities}` is filled from the vocabulary (`graph/ontology.md`) | P16 |
| `answer_graph.v1.md` | `answer` (mode `graph`): an answer from the listings the knowledge graph reached; each source shows its fields, the edges that led to it with their evidence, and a part of its text (D-115) | P16 |
| `answer_graph.v3.md` | `answer` (mode `graph`): the price and period as the site states them, nothing computed in `Fields`; the job states in the notes whether two sources ask the same monthly rent (D-123) | P17 |
| `answer_graph.v2.md` | `answer` (mode `graph`): the price as the site states it with the computed rent marked; a listing reached through a place is described by that place; the type of the `Fields`; "probably the same property"; the notes of the graph walk as `{notes}` (D-121) | P16 |
