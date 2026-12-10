# Evaluation run `graph-large-3e8f4b8104`

- Setting: `large`; models: `qwen3:8b` (ollama), embeddings `bge-m3` (ollama), context 8192 tokens
- Prompts: `answer_graph.v2`, judge `judge.v1`
- Commit: `eca80d8`; questions `questions.json` (sha256 fc3032fad96bf0c6)
- Questions asked: 30 of 30

| Category | n | large: Hit@5 | large: Recall@5 | large: correct | large: refusals | large: s mean/median |
|---|---|---|---|---|---|---|
| Single fact | 10 | 100% | 100% | 95% (10) | 0/10 wrongly refused | 17.8 / 11.5 |
| Multi-source | 6 | 100% | 100% | 33% (6) | 0/6 wrongly refused | 25.0 / 19.5 |
| Multi-hop | 8 | 100% | 88% | 56% (8) | 0/8 wrongly refused | 60.4 / 58.1 |
| Listing | 2 | 100% | 100% | 75% (2) | 0/2 wrongly refused | 109.2 / 109.2 |
| Unanswerable | 4 | – | – | 50% (4) | 2/4 refused | 41.4 / 38.5 |
| **All** | 30 | 100% | 96% | 65% (30) | 2/4 right, 0/26 wrong | 39.9 / 25.3 |

Hit@5: an expected listing in the top 5 retrieved (the brief's measure). Recall@5: the share of the expected listings there. Correct: the judge's score (correct 1, partly 0.5, wrong 0), with the number graded; a refusal of an answerable question counts as wrong. Seconds: from the question to the stored answer, mean / median.

**The judge's weakness.** The judge is the model that wrote the answers (judge.v1 on the same language model): it is likely to be too kind to them. Its agreement with the hand check is the measure of how far to trust it.

**Hand check:** not done yet (`hand-check.md`).

| Question | Lang | State | Refused | Hit@5 | Recall@5 | Verdict | Judge | Seconds |
|---|---|---|---|---|---|---|---|---|
| S01 | en | done | no | yes | 100% | correct | correct | 58.169 |
| S02 | en | done | no | yes | 100% | correct | correct | 10.781 |
| S03 | en | done | no | yes | 100% | correct | correct | 11.173 |
| S04 | en | done | no | yes | 100% | correct | correct | 14.072 |
| S05 | en | done | no | yes | 100% | correct | correct | 11.324 |
| S06 | en | done | no | yes | 100% | partly_correct | partly_correct | 10.364 |
| S07 | ar | done | no | yes | 100% | correct | correct | 11.719 |
| S08 | ar | done | no | yes | 100% | correct | correct | 23.031 |
| S09 | ar | done | no | yes | 100% | correct | correct | 17.085 |
| S10 | ar | done | no | yes | 100% | correct | correct | 10.555 |
| M01 | en | done | no | yes | 100% | partly_correct | partly_correct | 18.399 |
| M02 | ar | done | no | yes | 100% | partly_correct | partly_correct | 26.866 |
| M03 | en | done | no | yes | 100% | partly_correct | partly_correct | 18.417 |
| M04 | en | done | no | yes | 100% | wrong | wrong | 20.639 |
| M05 | en | done | no | yes | 100% | wrong | wrong | 12.187 |
| M06 | en | done | no | yes | 100% | partly_correct | partly_correct | 53.525 |
| H01 | en | done | no | yes | 100% | partly_correct | partly_correct | 39.881 |
| H02 | en | done | no | yes | 100% | partly_correct | partly_correct | 47.301 |
| H03 | en | done | no | yes | 100% | partly_correct | partly_correct | 76.744 |
| H04 | ar | done | no | yes | 100% | correct | correct | 106.628 |
| H05 | en | done | no | yes | 60% | partly_correct | partly_correct | 68.873 |
| H06 | en | done | no | yes | 100% | partly_correct | partly_correct | 70.812 |
| H07 | en | done | no | yes | 100% | partly_correct | partly_correct | 42.457 |
| H08 | en | done | no | yes | 40% | partly_correct | partly_correct | 30.763 |
| L01 | en | done | no | yes | 100% | partly_correct | partly_correct | 147.924 |
| L02 | en | done | no | yes | 100% | correct | correct | 70.513 |
| U01 | en | done | graph | – | – | correct | – | 73.675 |
| U02 | en | done | no | – | – | wrong | – | 53.326 |
| U03 | en | done | no | – | – | wrong | – | 23.699 |
| U04 | ar | done | graph | – | – | correct | – | 15.095 |

## Where the measures disagree

- **M04**: judge: wrong, though every expected listing is in the top 5
- **M05**: judge: wrong, though every expected listing is in the top 5
- **H03**: shown with a figure warning: 1,500
- **U02**: unanswerable, but answered
- **U03**: unanswerable, but answered
