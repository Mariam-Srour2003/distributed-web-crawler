# Evaluation run `small-b2cd4286a7`

- Setting: `small`; models: `qwen3:8b` (ollama), embeddings `bge-m3` (ollama), context 8192 tokens
- Prompts: `answer_rag.v2`, judge `judge.v1`
- Commit: `7069218`; questions `questions.json` (sha256 fc3032fad96bf0c6)
- Questions asked: 30 of 30

| Category | n | small: Hit@5 | small: Recall@5 | small: correct | small: refusals | small: s mean/median |
|---|---|---|---|---|---|---|
| Single fact | 10 | 90% | 90% | 45% (10) | 1/10 wrongly refused | 11.5 / 12.1 |
| Multi-source | 6 | 100% | 81% | 58% (6) | 0/6 wrongly refused | 28.5 / 19.3 |
| Multi-hop | 8 | 100% | 68% | 12% (8) | 2/8 wrongly refused | 16.7 / 14.2 |
| Listing | 2 | 100% | 100% | 50% (2) | 0/2 wrongly refused | 21.1 / 21.1 |
| Unanswerable | 4 | – | – | 50% (4) | 2/4 refused | 4.7 / 4.6 |
| **All** | 30 | 96% | 82% | 40% (30) | 2/4 right, 3/26 wrong | 16.0 / 12.4 |

Hit@5: an expected listing in the top 5 retrieved (the brief's measure). Recall@5: the share of the expected listings there. Correct: the judge's score (correct 1, partly 0.5, wrong 0), with the number graded; a refusal of an answerable question counts as wrong. Seconds: from the question to the stored answer, mean / median.

**The judge's weakness.** The judge is the model that wrote the answers (judge.v1 on the same language model): it is likely to be too kind to them. Its agreement with the hand check is the measure of how far to trust it.

**Hand check:** not done yet (`hand-check.md`).

| Question | Lang | State | Refused | Hit@5 | Recall@5 | Verdict | Judge | Seconds |
|---|---|---|---|---|---|---|---|---|
| S01 | en | done | no | yes | 100% | correct | correct | 12.685 |
| S02 | en | done | no | yes | 100% | correct | correct | 12.105 |
| S03 | en | done | no | yes | 100% | correct | correct | 9.831 |
| S04 | en | done | no | yes | 100% | correct | correct | 17.613 |
| S05 | en | done | no | yes | 100% | wrong | wrong | 11.712 |
| S06 | en | done | no | yes | 100% | partly_correct | partly_correct | 13.982 |
| S07 | ar | done | no | yes | 100% | wrong | wrong | 15.234 |
| S08 | ar | done | retrieval | yes | 100% | wrong | – | 0.986 |
| S09 | ar | done | no | no | 0% | wrong | wrong | 12.034 |
| S10 | ar | done | no | yes | 100% | wrong | wrong | 8.346 |
| M01 | en | done | no | yes | 100% | correct | correct | 19.876 |
| M02 | ar | done | no | yes | 33% | partly_correct | partly_correct | 83.771 |
| M03 | en | done | no | yes | 50% | partly_correct | partly_correct | 18.783 |
| M04 | en | done | no | yes | 100% | partly_correct | partly_correct | 27.866 |
| M05 | en | done | no | yes | 100% | partly_correct | partly_correct | 11.712 |
| M06 | en | done | no | yes | 100% | partly_correct | partly_correct | 9.243 |
| H01 | en | done | retrieval | yes | 100% | wrong | – | 1.611 |
| H02 | en | done | no | yes | 100% | wrong | wrong | 27.932 |
| H03 | en | done | no | yes | 50% | partly_correct | partly_correct | 18.043 |
| H04 | ar | done | no | yes | 100% | wrong | wrong | 48.02 |
| H05 | en | done | no | yes | 20% | wrong | wrong | 15.025 |
| H06 | en | done | no | yes | 100% | wrong | wrong | 7.783 |
| H07 | en | done | no | yes | 33% | partly_correct | partly_correct | 13.377 |
| H08 | en | done | retrieval | yes | 40% | wrong | – | 1.795 |
| L01 | en | done | no | yes | 100% | partly_correct | partly_correct | 16.868 |
| L02 | en | done | no | yes | 100% | partly_correct | partly_correct | 25.343 |
| U01 | en | done | retrieval | – | – | correct | – | 0.987 |
| U02 | en | done | no | – | – | wrong | – | 8.138 |
| U03 | en | done | no | – | – | wrong | – | 8.765 |
| U04 | ar | done | retrieval | – | – | correct | – | 0.969 |

## Where the measures disagree

- **S05**: judge: wrong, though every expected listing is in the top 5
- **S07**: judge: wrong, though every expected listing is in the top 5
- **S08**: refused (retrieval); an expected listing was in the top 5
- **S10**: judge: wrong, though every expected listing is in the top 5
- **H01**: refused (retrieval); an expected listing was in the top 5
- **H02**: judge: wrong, though every expected listing is in the top 5
- **H02**: shown with a figure warning: 1200
- **H03**: shown with a figure warning: 1,500
- **H04**: judge: wrong, though every expected listing is in the top 5
- **H06**: judge: wrong, though every expected listing is in the top 5
- **H08**: refused (retrieval); an expected listing was in the top 5
- **U02**: unanswerable, but answered
- **U03**: unanswerable, but answered
