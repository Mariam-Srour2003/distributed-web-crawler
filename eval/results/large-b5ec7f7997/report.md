# Evaluation run `large-b5ec7f7997`

- Setting: `large`; models: `qwen3:8b` (ollama), embeddings `bge-m3` (ollama), context 8192 tokens
- Prompts: `answer_rag.v2`, judge `judge.v1`
- Commit: `fd1950b`; questions `questions.json` (sha256 fc3032fad96bf0c6)
- Questions asked: 30 of 30

| Category | n | large: Hit@5 | large: Recall@5 | large: correct | large: refusals | large: s mean/median |
|---|---|---|---|---|---|---|
| Single fact | 10 | 90% | 90% | 80% (10) | 1/10 wrongly refused | 23.5 / 21.5 |
| Multi-source | 6 | 100% | 81% | 25% (6) | 1/6 wrongly refused | 33.0 / 25.7 |
| Multi-hop | 8 | 100% | 68% | 31% (8) | 2/8 wrongly refused | 20.5 / 17.9 |
| Listing | 2 | 100% | 100% | 75% (2) | 0/2 wrongly refused | 26.9 / 26.9 |
| Unanswerable | 4 | – | – | 100% (4) | 4/4 refused | 4.8 / 2.0 |
| **All** | 30 | 96% | 82% | 58% (30) | 4/4 right, 4/26 wrong | 22.4 / 18.9 |

Hit@5: an expected listing in the top 5 retrieved (the brief's measure). Recall@5: the share of the expected listings there. Correct: the judge's score (correct 1, partly 0.5, wrong 0), with the number graded; a refusal of an answerable question counts as wrong. Seconds: from the question to the stored answer, mean / median.

**The judge's weakness.** The judge is the model that wrote the answers (judge.v1 on the same language model): it is likely to be too kind to them. Its agreement with the hand check is the measure of how far to trust it.

**Hand check** (10 answers): judge agrees on 6 of 8; hand score 70%; citation precision 86% over 21 citations; period right in 8 of 8 answers that state one.

Judge and hand check differ on:

- M01: judge partly_correct, hand correct
- M02: judge wrong, hand partly_correct

| Question | Lang | State | Refused | Hit@5 | Recall@5 | Verdict | Judge | Seconds |
|---|---|---|---|---|---|---|---|---|
| S01 | en | done | no | yes | 100% | correct | correct | 29.454 |
| S02 | en | done | no | yes | 100% | correct | correct | 47.727 |
| S03 | en | done | no | yes | 100% | correct | correct | 28.585 |
| S04 | en | done | no | yes | 100% | correct | correct | 15.114 |
| S05 | en | done | no | yes | 100% | correct | correct | 15.319 |
| S06 | en | done | no | yes | 100% | partly_correct | partly_correct | 33.707 |
| S07 | ar | done | no | yes | 100% | correct | correct | 19.887 |
| S08 | ar | done | retrieval | yes | 100% | wrong | – | 6.346 |
| S09 | ar | done | no | no | 0% | partly_correct | partly_correct | 23.014 |
| S10 | ar | done | no | yes | 100% | correct | correct | 16.332 |
| M01 | en | done | no | yes | 100% | partly_correct | partly_correct | 47.02 |
| M02 | ar | done | no | yes | 33% | wrong | wrong | 81.753 |
| M03 | en | done | no | yes | 50% | wrong | wrong | 31.984 |
| M04 | en | done | no | yes | 100% | partly_correct | partly_correct | 19.486 |
| M05 | en | done | no | yes | 100% | partly_correct | partly_correct | 15.265 |
| M06 | en | done | retrieval | yes | 100% | wrong | – | 2.679 |
| H01 | en | done | retrieval | yes | 100% | wrong | – | 2.613 |
| H02 | en | done | no | yes | 100% | partly_correct | partly_correct | 17.56 |
| H03 | en | done | no | yes | 50% | partly_correct | partly_correct | 18.33 |
| H04 | ar | done | no | yes | 100% | partly_correct | partly_correct | 46.542 |
| H05 | en | done | no | yes | 20% | wrong | wrong | 35.724 |
| H06 | en | done | no | yes | 100% | correct | correct | 13.245 |
| H07 | en | done | no | yes | 33% | wrong | wrong | 23.389 |
| H08 | en | done | retrieval | yes | 40% | wrong | – | 6.606 |
| L01 | en | done | no | yes | 100% | partly_correct | partly_correct | 19.923 |
| L02 | en | done | no | yes | 100% | correct | correct | 33.853 |
| U01 | en | done | retrieval | – | – | correct | – | 2.204 |
| U02 | en | done | retrieval | – | – | correct | – | 1.688 |
| U03 | en | done | model | – | – | correct | – | 13.473 |
| U04 | ar | done | retrieval | – | – | correct | – | 1.703 |

## Where the measures disagree

- **S08**: refused (retrieval); an expected listing was in the top 5
- **S09**: judge: partly_correct, but no expected listing in the top 5
- **M06**: refused (retrieval); an expected listing was in the top 5
- **H01**: refused (retrieval); an expected listing was in the top 5
- **H08**: refused (retrieval); an expected listing was in the top 5
