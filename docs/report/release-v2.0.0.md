# v2.0.0 — Phase 2: RAG and GraphRAG

Every figure below is copied from `docs/report/report.md` (Part 2),
with the run it comes from.

## Files

- **Phase2-Report-Mariam-Srour.pdf**: the report, Parts 1 and 2. Part 2
  covers the architecture from a URL to a cited answer, chunking,
  models and the cost of indexing, the ontology and the merge check,
  RAG against GraphRAG, three failures examined, the two bonuses and
  the limits.
- **Phase2-Demo-Video-Mariam-Srour.mp4**: the demo video (9:36), with
  captions on screen and no sound: a single fact, two sites at once, a
  multi-hop question in RAG and GraphRAG side by side, a question that
  cannot be answered, a changed page re-crawled and asked again, the
  graph view, the evaluation results, and what was learned.
- **Phase2-Database-Dump-Mariam-Srour.dump**: the database
  (`pg_dump -Fc`), without the raw HTML and the accounts (D-127).

Phase 2 builds Track 1 (GraphRAG), with both bonuses, on top of the
Phase 1 crawler (`v1.1.0`). It covers about 3,400 rental listings from
three Lebanese real-estate websites. The crawler itself stays free of
any model; every model runs in queued pipeline jobs, behind one model
interface, and locally.

## What Phase 2 adds

- **A queued pipeline** after each stored page version: clean, chunk,
  embed and graph extraction. Jobs sit in `pipeline_jobs` with the
  same lifecycle as crawl tasks, and the graph is updated when a page
  changes.
- **RAG:** chunks of 1,200 characters (`large`), embedded with
  `bge-m3` into pgvector. Search mixes vector and keyword results, and
  `qwen3:8b` writes answers that cite their listings. An answer is
  never written inside an API request: `POST /ask` stores a job and
  returns its id. The Ask page shows the answer and its sources.
- **GraphRAG:** an ontology of 7 node types and 10 edge types
  (`graph/ontology.md`). Edges come from page fields, from rules, and
  from the model, checked against a hand-checked seed of 78
  landmarks and projects. Entity resolution uses three rules and no
  model. The walk is a recursive SQL query. The graph view draws a node's
  neighbourhood with Cytoscape.js; clicking an edge shows its passages
  and source URLs.
- **Evaluation:** 30 questions in five categories (`eval/questions.json`)
  and a runner. The measures are Recall@5, a judge's score, refusals,
  and for hand-checked runs, citation precision and the rent period.
- **Bonus A+, re-ranking:** `BAAI/bge-reranker-v2-m3` in its own CPU
  container, off by default (profile `rerank`).
- **Bonus C+, link-table edges:** `CO_LISTED`, a separate optional
  layer counted apart from the ten edge types and off by default.

## Headline figures

**RAG against GraphRAG**, 30 questions. RAG is run `large-b5ec7f7997`
(2026-12-08), Graph 1 is `graph-large-d937523658` (2026-12-09), and
Graph 2 is `graph-large-3e8f4b8104` (2026-12-10):

| | RAG | Graph 1 | Graph 2 |
|---|---|---|---|
| Recall@5, all | 82% | 95% | 96% |
| Judge's score, all | 58% | 65% | 65% |
| Multi-hop, judge's score | 31% | 44% | 56% |
| Answerable questions wrongly refused (of 26) | 4 | 0 | 0 |
| Unanswerable questions refused (of 4) | 4 | 3 | 2 |
| Seconds per answer, mean | 22.4 | 40.3 | 39.9 |

- **Hand checks:** made with a helper, the marks read and approved by
  Mariam, on the same ten questions:
  - RAG: 70% by hand, citation precision 18 of 21;
  - Graph 1: 90% by hand, citation precision 16 of 18.
- **Multi-hop citations:** expected listings among those cited are
  9 of 25 for RAG, against 17 of 21 and 16 of 17 for the two graph
  runs.
- **Noise:** two RAG runs of the same `large` setting gave 58% and 60%
  (`large-b5ec7f7997`, `large-2bf7804ddc`). A difference of one or two
  verdicts is noise.
- **The judge** is `qwen3:8b`, the same model that wrote the answers.
- **Chunking:** `large` scored 58% against 40% for `small` (400
  characters), with the same Recall@5 of 82% (`large-b5ec7f7997`,
  `small-b2cd4286a7`). `large` was kept.
- **Re-ranker:** off against on (`large-2bf7804ddc`,
  `large-5cfd96b887`, 2026-12-11):
  - Recall@5 85% → 88%;
  - judge's score 60% → 63%;
  - the same 4 questions wrongly refused;
  - time of the job's steps 38.2 s → 61.4 s per question, of which
    41.6 s is re-ranking on the CPU.

  Neither run was hand-checked.
- **Link-table edges:** 2,976 `CO_LISTED` edges. Recall@5 is 96% with
  the layer off and on. The five questions the layer touches keep
  their verdicts, and on those five the mean time per question goes
  from 44.0 s to 58.1 s. It changes nothing but time.
- **Merge check:** 18 of 20 merges right. The rule that made the two
  wrong ones (`same_property`) now needs every field both pages state
  to agree. The three merges Mariam read as two properties were undone.
- **Cost of indexing:** 0 dollars; everything ran locally, in about
  5 h 15 min on one laptop (RTX 3050 6 GB Laptop GPU, 11.7 GB of RAM).
  The paid alternative, Claude Haiku 5.5, was estimated in P12 at about
  $1.36 for all chunks. It was never called.

## Deliverables and where they are

| Deliverable | Where |
|---|---|
| Report, Parts 1 and 2 | `Phase2-Report-Mariam-Srour.pdf`, attached to this release; source `docs/report/report.md` |
| Architecture and URL-to-answer diagrams | `docs/report/diagrams/architecture-phase2.*`, `url-to-answer.*` |
| Video | `Phase2-Demo-Video-Mariam-Srour.mp4`, attached to this release; script: `docs/report/video-script-phase2.md` |
| Questions and results | `eval/questions.json`; every run in `eval/results/`, listed in `eval/README.md` |
| Ontology | `graph/ontology.md` |
| Prompt templates | `prompts/` (`answer_rag.v2`, `answer_graph.v3`, `extract.v1`, `judge.v1`) |
| How to run Phase 2 | `README.md`, section "Run Phase 2" |
| AI log and decisions | `docs/ai-log/PROMPT_LOG.md` (Phase 2: entries 70 to 95), `docs/ai-log/DECISIONS.md` (D-075 to D-133) |
| Database dump | `Phase2-Database-Dump-Mariam-Srour.dump`, attached to this release (D-129), not in the repository. It is made with `pg_dump -Fc`, without the raw HTML and the accounts (D-127) |

## Named limits

- **The evaluation is small:** 30 questions, one run per
  configuration. The judge is the answering model, and only two runs
  were hand-checked, ten answers each.
- **Not hand-checked:** the second graph run, which also ran on the
  graph from before the second seed check (D-125). The two re-ranker
  runs were not hand-checked either.
- **The refusal threshold of 0.38** refuses four answerable questions.
  It acts before the re-ranker, so the re-ranker cannot help them.
- **The graph's recall:** landmarks and projects exist only if the seed
  has them. Amenities were read only in prefiltered chunks. Project
  edges reach 1 of the 5 Samaya listings.
- **Rent periods:** the model can still write the opposite of the
  job's rent note when it compares a yearly and a monthly rent.
- **`same_property`** can still make a wrong merge of two flats with
  the same fields.
- **Arabic questions** reach English-only pages only through a list of
  277 place names.
- **Speed:** an answer takes about 20 to 60 seconds on this laptop, and
  re-ranking adds 41.6 seconds of CPU time.
- **A changed page** is shown on the test site, because the real sites
  cannot be changed on demand.
- **A changed page is briefly not found** while it is indexed again:
  13 seconds in the video rehearsal, between its old passages being
  retired and the new ones being embedded.
- **Next steps, not built:**
  - re-rank 10 candidates instead of 20;
  - skip re-ranking when retrieval already refuses.
