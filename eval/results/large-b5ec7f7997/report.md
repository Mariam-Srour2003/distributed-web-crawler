# Evaluation run `large-b5ec7f7997`

- Setting: `large`; models: `qwen3:8b` (ollama), embeddings `bge-m3` (ollama), context 8192 tokens
- Prompts: `answer_rag.v2`, judge `judge.v1`
- Commit: `516868f`; questions `questions.json` (sha256 eba481574f9308ab)
- Questions asked: 5 of 30

| Category | n | large: Hit@5 | large: Recall@5 | large: correct | large: refusals | large: s mean/median |
|---|---|---|---|---|---|---|
| Single fact | 10 | 100% | 100% | 100% (2) | 0/2 wrongly refused | 24.7 / 24.7 |
| Multi-source | 6 | 100% | 100% | 50% (1) | 0/1 wrongly refused | 19.5 / 19.5 |
| Multi-hop | 8 | 100% | 100% | 100% (1) | 0/1 wrongly refused | 13.2 / 13.2 |
| Listing | 2 | – | – | – (0) | 0/0 wrongly refused | – |
| Unanswerable | 4 | – | – | 100% (1) | 1/1 refused | 2.2 / 2.2 |
| **All** | 30 | 100% | 100% | 90% (5) | 1/1 right, 0/4 wrong | 16.9 / 19.5 |

Hit@5: an expected listing in the top 5 retrieved (the brief's measure). Recall@5: the share of the expected listings there. Correct: the judge's score (correct 1, partly 0.5, wrong 0), with the number graded; a refusal of an answerable question counts as wrong. Seconds: from the question to the stored answer, mean / median.

**The judge's weakness.** The judge is the model that wrote the answers (judge.v1 on the same language model): it is likely to be too kind to them. Its agreement with the hand check is the measure of how far to trust it.

**Hand check:** not done yet (`hand-check.md`).

| Question | Lang | State | Refused | Hit@5 | Recall@5 | Verdict | Judge | Seconds |
|---|---|---|---|---|---|---|---|---|
| S01 | en | done | no | yes | 100% | correct | correct | 29.454 |
| S02 | en | – | – | – | – | – | – | – |
| S03 | en | – | – | – | – | – | – | – |
| S04 | en | – | – | – | – | – | – | – |
| S05 | en | – | – | – | – | – | – | – |
| S06 | en | – | – | – | – | – | – | – |
| S07 | ar | done | no | yes | 100% | correct | correct | 19.887 |
| S08 | ar | – | – | – | – | – | – | – |
| S09 | ar | – | – | – | – | – | – | – |
| S10 | ar | – | – | – | – | – | – | – |
| M01 | en | – | – | – | – | – | – | – |
| M02 | ar | – | – | – | – | – | – | – |
| M03 | en | – | – | – | – | – | – | – |
| M04 | en | done | no | yes | 100% | partly_correct | partly_correct | 19.486 |
| M05 | en | – | – | – | – | – | – | – |
| M06 | en | – | – | – | – | – | – | – |
| H01 | en | – | – | – | – | – | – | – |
| H02 | en | – | – | – | – | – | – | – |
| H03 | en | – | – | – | – | – | – | – |
| H04 | ar | – | – | – | – | – | – | – |
| H05 | en | – | – | – | – | – | – | – |
| H06 | en | done | no | yes | 100% | correct | correct | 13.245 |
| H07 | en | – | – | – | – | – | – | – |
| H08 | en | – | – | – | – | – | – | – |
| L01 | en | – | – | – | – | – | – | – |
| L02 | en | – | – | – | – | – | – | – |
| U01 | en | done | retrieval | – | – | correct | – | 2.204 |
| U02 | en | – | – | – | – | – | – | – |
| U03 | en | – | – | – | – | – | – | – |
| U04 | ar | – | – | – | – | – | – | – |
