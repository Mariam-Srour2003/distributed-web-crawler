# Evaluation run `large-5cfd96b887`

- Setting: `large`; models: `qwen3:8b` (ollama), embeddings `bge-m3` (ollama), context 8192 tokens
- Prompts: `answer_rag.v2`, judge `judge.v1`
- Commit: `fba8844`; questions `questions.json` (sha256 fc3032fad96bf0c6)
- Questions asked: 30 of 30

| Category | n | large: Hit@5 | large: Recall@5 | large: correct | large: refusals | large: s mean/median |
|---|---|---|---|---|---|---|
| Single fact | 10 | 100% | 100% | 85% (10) | 1/10 wrongly refused | 61.8 / 63.1 |
| Multi-source | 6 | 100% | 86% | 42% (6) | 1/6 wrongly refused | 62.3 / 60.5 |
| Multi-hop | 8 | 100% | 70% | 38% (8) | 2/8 wrongly refused | 63.5 / 67.2 |
| Listing | 2 | 100% | 100% | 50% (2) | 0/2 wrongly refused | 61.2 / 61.2 |
| Unanswerable | 4 | – | – | 100% (4) | 4/4 refused | 130.3 / 44.1 |
| **All** | 30 | 100% | 88% | 63% (30) | 4/4 right, 4/26 wrong | 71.5 / 61.2 |

Hit@5: an expected listing in the top 5 retrieved (the brief's measure). Recall@5: the share of the expected listings there. Correct: the judge's score (correct 1, partly 0.5, wrong 0), with the number graded; a refusal of an answerable question counts as wrong. Seconds: from the question to the stored answer, mean / median.

**The judge's weakness.** The judge is the model that wrote the answers (judge.v1 on the same language model): it is likely to be too kind to them. Its agreement with the hand check is the measure of how far to trust it.

**Hand check:** not done yet (`hand-check.md`).

| Question | Lang | State | Refused | Hit@5 | Recall@5 | Verdict | Judge | Seconds |
|---|---|---|---|---|---|---|---|---|
| S01 | en | done | no | yes | 100% | correct | correct | 65.44 |
| S02 | en | done | no | yes | 100% | correct | correct | 50.219 |
| S03 | en | done | no | yes | 100% | correct | correct | 49.427 |
| S04 | en | done | no | yes | 100% | correct | correct | 61.174 |
| S05 | en | done | no | yes | 100% | correct | correct | 76.799 |
| S06 | en | done | no | yes | 100% | partly_correct | partly_correct | 72.933 |
| S07 | ar | done | no | yes | 100% | correct | correct | 75.346 |
| S08 | ar | done | retrieval | yes | 100% | wrong | – | 54.24 |
| S09 | ar | done | no | yes | 100% | correct | correct | 47.728 |
| S10 | ar | done | no | yes | 100% | correct | correct | 65.114 |
| M01 | en | done | no | yes | 100% | partly_correct | partly_correct | 58.043 |
| M02 | ar | done | no | yes | 67% | partly_correct | partly_correct | 81.788 |
| M03 | en | done | no | yes | 100% | partly_correct | partly_correct | 71.916 |
| M04 | en | done | no | yes | 100% | partly_correct | partly_correct | 62.859 |
| M05 | en | done | no | yes | 50% | partly_correct | partly_correct | 55.707 |
| M06 | en | done | retrieval | yes | 100% | wrong | – | 43.496 |
| H01 | en | done | retrieval | yes | 100% | wrong | – | 30.683 |
| H02 | en | done | no | yes | 100% | partly_correct | partly_correct | 61.166 |
| H03 | en | done | no | yes | 50% | partly_correct | partly_correct | 73.229 |
| H04 | ar | done | no | yes | 100% | partly_correct | partly_correct | 83.02 |
| H05 | en | done | no | yes | 20% | partly_correct | partly_correct | 90.77 |
| H06 | en | done | no | yes | 100% | partly_correct | partly_correct | 81.636 |
| H07 | en | done | no | yes | 33% | partly_correct | partly_correct | 50.5 |
| H08 | en | done | retrieval | yes | 60% | wrong | – | 36.929 |
| L01 | en | done | no | yes | 100% | partly_correct | partly_correct | 59.621 |
| L02 | en | done | no | yes | 100% | partly_correct | partly_correct | 62.769 |
| U01 | en | done | retrieval | – | – | correct | – | 41.715 |
| U02 | en | done | retrieval | – | – | correct | – | 42.194 |
| U03 | en | done | said_not_found | – | – | correct | – | 46.04 |
| U04 | ar | done | retrieval | – | – | correct | – | 391.177 |

## Where the measures disagree

- **S08**: refused (retrieval); an expected listing was in the top 5
- **M06**: refused (retrieval); an expected listing was in the top 5
- **H01**: refused (retrieval); an expected listing was in the top 5
- **H06**: shown with a figure warning: 220
- **H08**: refused (retrieval); an expected listing was in the top 5
