# Evaluation of the RAG mode (P15, brief Part B)

The questions, the runner and the measures are described in
`eval/README.md` and decisions D-099 to D-101. The full run on the
`large` and `small` chunking settings comes after Mariam's check of the
questions; this page will hold its table and the recommendation.

## Trial on 5 questions (before the check)

Run `large-b5ec7f7997` on `lr-dev`, commit `516868f`: `qwen3:8b` with
8,192 tokens of context, `bge-m3` on the CPU (D-097), prompts
`answer_rag.v2` and `judge.v1`, setting `large`. The questions are
not checked by Mariam yet, so these numbers only show that the runner
works end to end.

| Question | Category | Answer | Top 5 holds the expected listing | Judge | Seconds |
|---|---|---|---|---|---|
| S01 Fanar warehouse | single fact | US$65,000 a year, 2,400 m² | yes (1st) | correct | 29.5 |
| S07 Laqlouq villa (Arabic) | single fact | $1,000 a month yearly, $1,250 seasonal | yes (1st) | correct | 19.9 |
| M04 Zouk Mikael offices | multi-source | iSOLD 250$ a month, PBM US$7,200 a year, plus a 4,000$ showroom | both (1st and 3rd) | partly correct | 19.5 |
| H06 Clemenceau 220 m² office | multi-hop | on two sites, both US$18,000 a year | both (1st and 2nd) | correct | 13.2 |
| U01 Tyre (unanswerable) | unanswerable | refused by retrieval | – | (right refusal) | 2.2 |

The whole command took 1 min 58 s, the judge included. The judge's
"partly correct" on M04 is fair: the answer left out the sizes (70 m²
and 300 m²) and added a showroom the question did not ask about.
