# Evaluation run `large-2bf7804ddc`

- Setting: `large`; models: `qwen3:8b` (ollama), embeddings `bge-m3` (ollama), context 8192 tokens
- Prompts: `answer_rag.v2`, judge `judge.v1`
- Commit: `fba8844`; questions `questions.json` (sha256 fc3032fad96bf0c6)
- Questions asked: 30 of 30

| Category | n | large: Hit@5 | large: Recall@5 | large: correct | large: refusals | large: s mean/median |
|---|---|---|---|---|---|---|
| Single fact | 10 | 100% | 100% | 85% (10) | 1/10 wrongly refused | 319.1 / 40.3 |
| Multi-source | 6 | 100% | 86% | 25% (6) | 1/6 wrongly refused | 70.8 / 70.8 |
| Multi-hop | 8 | 100% | 62% | 31% (8) | 2/8 wrongly refused | 35.1 / 36.1 |
| Listing | 2 | 100% | 100% | 75% (2) | 0/2 wrongly refused | 31.1 / 31.1 |
| Unanswerable | 4 | – | – | 100% (4) | 4/4 refused | 7.3 / 6.7 |
| **All** | 30 | 100% | 85% | 60% (30) | 4/4 right, 4/26 wrong | 132.9 / 33.1 |

Hit@5: an expected listing in the top 5 retrieved (the brief's measure). Recall@5: the share of the expected listings there. Correct: the judge's score (correct 1, partly 0.5, wrong 0), with the number graded; a refusal of an answerable question counts as wrong. Seconds: from the question to the stored answer, mean / median.

**The judge's weakness.** The judge is the model that wrote the answers (judge.v1 on the same language model): it is likely to be too kind to them. Its agreement with the hand check is the measure of how far to trust it.

**Hand check:** not done yet (`hand-check.md`).

| Question | Lang | State | Refused | Hit@5 | Recall@5 | Verdict | Judge | Seconds |
|---|---|---|---|---|---|---|---|---|
| S01 | en | done | no | yes | 100% | correct | correct | 2805.628 |
| S02 | en | done | no | yes | 100% | correct | correct | 19.033 |
| S03 | en | done | no | yes | 100% | correct | correct | 25.399 |
| S04 | en | done | no | yes | 100% | correct | correct | 15.735 |
| S05 | en | done | no | yes | 100% | correct | correct | 32.96 |
| S06 | en | done | no | yes | 100% | partly_correct | partly_correct | 47.585 |
| S07 | ar | done | no | yes | 100% | correct | correct | 77.278 |
| S08 | ar | done | retrieval | yes | 100% | wrong | – | 9.862 |
| S09 | ar | done | no | yes | 100% | correct | correct | 67.683 |
| S10 | ar | done | no | yes | 100% | correct | correct | 89.659 |
| M01 | en | done | no | yes | 100% | partly_correct | partly_correct | 113.109 |
| M02 | ar | done | no | yes | 67% | wrong | wrong | 117.758 |
| M03 | en | done | no | yes | 50% | wrong | wrong | 85.842 |
| M04 | en | done | no | yes | 100% | partly_correct | partly_correct | 55.814 |
| M05 | en | done | no | yes | 100% | partly_correct | partly_correct | 33.141 |
| M06 | en | done | retrieval | yes | 100% | wrong | – | 18.921 |
| H01 | en | done | retrieval | yes | 100% | wrong | – | 4.902 |
| H02 | en | done | no | yes | 100% | partly_correct | partly_correct | 86.866 |
| H03 | en | done | no | yes | 50% | partly_correct | partly_correct | 48.772 |
| H04 | ar | done | no | yes | 50% | partly_correct | partly_correct | 55.06 |
| H05 | en | done | no | yes | 20% | wrong | wrong | 45.61 |
| H06 | en | done | no | yes | 100% | correct | correct | 12.377 |
| H07 | en | done | no | yes | 33% | wrong | wrong | 26.624 |
| H08 | en | done | retrieval | yes | 40% | wrong | – | 0.905 |
| L01 | en | done | no | yes | 100% | partly_correct | partly_correct | 22.337 |
| L02 | en | done | no | yes | 100% | correct | correct | 39.891 |
| U01 | en | done | retrieval | – | – | correct | – | 5.231 |
| U02 | en | done | retrieval | – | – | correct | – | 2.073 |
| U03 | en | done | model | – | – | correct | – | 13.761 |
| U04 | ar | done | retrieval | – | – | correct | – | 8.255 |

## Where the measures disagree

- **S08**: refused (retrieval); an expected listing was in the top 5
- **M06**: refused (retrieval); an expected listing was in the top 5
- **H01**: refused (retrieval); an expected listing was in the top 5
- **H08**: refused (retrieval); an expected listing was in the top 5
