# Evaluation run `graph-large-d937523658`

- Setting: `large`; models: `qwen3:8b` (ollama), embeddings `bge-m3` (ollama), context 8192 tokens
- Prompts: `answer_graph.v1`, judge `judge.v1`
- Commit: `58a8c94`; questions `questions.json` (sha256 fc3032fad96bf0c6)
- Questions asked: 30 of 30

| Category | n | large: Hit@5 | large: Recall@5 | large: correct | large: refusals | large: s mean/median |
|---|---|---|---|---|---|---|
| Single fact | 10 | 100% | 100% | 95% (10) | 0/10 wrongly refused | 39.3 / 19.3 |
| Multi-source | 6 | 100% | 100% | 42% (6) | 0/6 wrongly refused | 49.7 / 42.3 |
| Multi-hop | 8 | 100% | 83% | 44% (8) | 0/8 wrongly refused | 48.4 / 37.6 |
| Listing | 2 | 100% | 100% | 50% (2) | 0/2 wrongly refused | 46.2 / 46.2 |
| Unanswerable | 4 | – | – | 75% (4) | 3/4 refused | 9.4 / 9.9 |
| **All** | 30 | 100% | 95% | 65% (30) | 3/4 right, 0/26 wrong | 40.3 / 25.7 |

Hit@5: an expected listing in the top 5 retrieved (the brief's measure). Recall@5: the share of the expected listings there. Correct: the judge's score (correct 1, partly 0.5, wrong 0), with the number graded; a refusal of an answerable question counts as wrong. Seconds: from the question to the stored answer, mean / median.

**The judge's weakness.** The judge is the model that wrote the answers (judge.v1 on the same language model): it is likely to be too kind to them. Its agreement with the hand check is the measure of how far to trust it.

**Hand check** (10 answers): judge agrees on 5 of 9; hand score 90%; citation precision 89% over 18 citations; period right in 8 of 9 answers that state one.

Judge and hand check differ on:

- M01: judge partly_correct, hand correct
- H01: judge partly_correct, hand correct
- H04: judge partly_correct, hand correct
- H02: judge partly_correct, hand correct

| Question | Lang | State | Refused | Hit@5 | Recall@5 | Verdict | Judge | Seconds |
|---|---|---|---|---|---|---|---|---|
| S01 | en | done | no | yes | 100% | correct | correct | 234.891 |
| S02 | en | done | no | yes | 100% | correct | correct | 22.435 |
| S03 | en | done | no | yes | 100% | correct | correct | 12.983 |
| S04 | en | done | no | yes | 100% | correct | correct | 16.02 |
| S05 | en | done | no | yes | 100% | correct | correct | 21.49 |
| S06 | en | done | no | yes | 100% | partly_correct | partly_correct | 10.163 |
| S07 | ar | done | no | yes | 100% | correct | correct | 17.397 |
| S08 | ar | done | no | yes | 100% | correct | correct | 13.951 |
| S09 | ar | done | no | yes | 100% | correct | correct | 21.255 |
| S10 | ar | done | no | yes | 100% | correct | correct | 22.05 |
| M01 | en | done | no | yes | 100% | partly_correct | partly_correct | 41.394 |
| M02 | ar | done | no | yes | 100% | partly_correct | partly_correct | 60.9 |
| M03 | en | done | no | yes | 100% | partly_correct | partly_correct | 30.915 |
| M04 | en | done | no | yes | 100% | partly_correct | partly_correct | 84.406 |
| M05 | en | done | no | yes | 100% | partly_correct | partly_correct | 37.366 |
| M06 | en | done | no | yes | 100% | wrong | wrong | 43.243 |
| H01 | en | done | no | yes | 100% | partly_correct | partly_correct | 138.178 |
| H02 | en | done | no | yes | 100% | partly_correct | partly_correct | 23.505 |
| H03 | en | done | no | yes | 100% | partly_correct | partly_correct | 21.944 |
| H04 | ar | done | no | yes | 100% | partly_correct | partly_correct | 44.27 |
| H05 | en | done | no | yes | 60% | partly_correct | partly_correct | 48.567 |
| H06 | en | done | no | yes | 100% | wrong | wrong | 51.231 |
| H07 | en | done | no | yes | 67% | partly_correct | partly_correct | 28.874 |
| H08 | en | done | no | yes | 40% | partly_correct | partly_correct | 30.941 |
| L01 | en | done | no | yes | 100% | partly_correct | partly_correct | 64.486 |
| L02 | en | done | no | yes | 100% | partly_correct | partly_correct | 27.895 |
| U01 | en | done | graph | – | – | correct | – | 3.161 |
| U02 | en | done | no | – | – | wrong | – | 14.325 |
| U03 | en | done | model | – | – | correct | – | 14.742 |
| U04 | ar | done | graph | – | – | correct | – | 5.518 |

## Where the measures disagree

- **M06**: judge: wrong, though every expected listing is in the top 5
- **H06**: judge: wrong, though every expected listing is in the top 5
- **H06**: shown with a figure warning: 220
- **U02**: unanswerable, but answered
