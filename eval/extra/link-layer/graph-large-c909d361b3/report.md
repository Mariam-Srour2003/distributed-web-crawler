# Evaluation run `graph-large-c909d361b3`

- Setting: `large`; models: `qwen3:8b` (ollama), embeddings `bge-m3` (ollama), context 8192 tokens
- Prompts: `answer_graph.v3`, judge `judge.v1`
- Commit: `2d93a24`; questions `questions.json` (sha256 21cce2bbd2cf5bb3)
- Questions asked: 5 of 5

| Category | n | large: Hit@5 | large: Recall@5 | large: correct | large: refusals | large: s mean/median |
|---|---|---|---|---|---|---|
| Single fact | 0 | – | – | – (0) | 0/0 wrongly refused | – |
| Multi-source | 0 | – | – | – (0) | 0/0 wrongly refused | – |
| Multi-hop | 5 | 100% | 88% | 60% (5) | 0/5 wrongly refused | 44.0 / 33.2 |
| Listing | 0 | – | – | – (0) | 0/0 wrongly refused | – |
| Unanswerable | 0 | – | – | – (0) | 0/0 refused | – |
| **All** | 5 | 100% | 88% | 60% (5) | 0/0 right, 0/5 wrong | 44.0 / 33.2 |

Hit@5: an expected listing in the top 5 retrieved (the brief's measure). Recall@5: the share of the expected listings there. Correct: the judge's score (correct 1, partly 0.5, wrong 0), with the number graded; a refusal of an answerable question counts as wrong. Seconds: from the question to the stored answer, mean / median.

**The judge's weakness.** The judge is the model that wrote the answers (judge.v1 on the same language model): it is likely to be too kind to them. Its agreement with the hand check is the measure of how far to trust it.

**Hand check:** not done yet (`hand-check.md`).

| Question | Lang | State | Refused | Hit@5 | Recall@5 | Verdict | Judge | Seconds |
|---|---|---|---|---|---|---|---|---|
| H01 | en | done | no | yes | 100% | partly_correct | partly_correct | 27.867 |
| H02 | en | done | no | yes | 100% | partly_correct | partly_correct | 24.447 |
| H03 | en | done | no | yes | 100% | partly_correct | partly_correct | 69.984 |
| H04 | ar | done | no | yes | 100% | correct | correct | 64.782 |
| H08 | en | done | no | yes | 40% | partly_correct | partly_correct | 33.161 |

## Where the measures disagree

None.
