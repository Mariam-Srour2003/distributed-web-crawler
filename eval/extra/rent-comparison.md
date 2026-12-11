# Rent comparison questions (P17, entry #82)

Written on 2026-12-11, **before** the change to how graph mode states
rents (D-123), to measure it. None of them is one of the 30 evaluation
questions, and none was asked before the change was written.

Each is about one property that two sites give with the same monthly
rent, one site per month and the other per year. The pairs come from a
query on the stored fields (same place, same area, same monthly rent,
different period), run on 2026-12-10 before any of them was asked.

| # | Question | What the sources hold | Right answer |
|---|---|---|---|
| R1 | Is the 500 m² space for rent in Bourj Hammoud offered at the same rent on Confidence and on PBM? | Confidence 13275: 5,000 USD a month; PBM 1623: 60,000 USD a year | Yes: 60,000 a year is 5,000 a month |
| R2 | Do Confidence and PBM ask the same rent for the 800 m² space in Dora? | Confidence 4723: 5,000 USD a month; PBM 1282: 60,000 USD a year | Yes |
| R3 | هل يطلب موقعا Confidence وPBM الإيجار نفسه للعقار بمساحة 750 متر مربع في الجديدة؟ | Confidence 4762: 2,500 USD a month; PBM 2084: 30,000 USD a year | Yes |
| R4 | Do Confidence and PBM ask the same rent for the 250 m² apartment in Sahel Alma that rents for about 1,000 USD a month? | Confidence 4626 and 13331: 1,000 USD a month; PBM 1810: 12,000 USD a year | Yes |
| R5 | Is the rent of the 250 m² apartment in Sahel Alma on PBM, given per year, the same as on Confidence? | PBM 1818: 18,000 USD a year; Confidence 13230: 1,500 USD a month (and the pair of R4) | Yes for 18,000 a year and 1,500 a month |

A question is counted right when the answer says the two rents are the
same and gives both as the sites state them, with the period; partly
right when it says they are the same without the figures; wrong when
it says they differ, or compares other listings.

The five questions asked on 2026-12-10 (section "The price line on new
questions" of `docs/evidence/evaluation.md`) are asked again with the
change, as a second set: they were seen before the change was written,
so they are reported apart.

## Results (2026-12-11, `lr-dev`, graph mode)

Asked once each before the change (prompt `answer_graph.v2`, the
computed monthly rent in the price line) and once after it (prompt
`answer_graph.v3`, D-123), on the same graph (the second seed check
loaded again the same morning). Read by Claude against the rule above;
no judge.

| # | Before (v2) | After (v3) | The job's note after the change |
|---|---|---|---|
| R1 | wrong: "on PBM ... 5,000 USD per month [2], while on Confidence ... 5,000 USD per month [6]": the computed figure given as PBM's price, and no word on whether they are the same | **partly**: "offered at the same rent on Confidence and on PBM [2][6]", no figures | [2] 5,000 and [6] 5,000: the same |
| R2 | wrong: "do not ask the same rent ... 5,000 USD per month [1], while PBM lists the rent as 5,000 USD per month [6]" | **partly**: "ask the same rent ... [1][6]", no figures | [1] 5,000 and [6] 5,000: the same |
| R3 | wrong: two other listings compared | wrong: "the rent differs ... PBM does not give a rent for the 750 m² property". The PBM listing (2084) was not among the eight sources | no note for the right pair (it was not a source) |
| R4 | wrong: "do not ask the same rent", with 1,000 a month and "1,000 per month (computed ...)" | wrong: "do not ask the same rent", **against the job's note** | [1] 1,000 and [2] 1,000: the same |
| R5 | wrong: the wrong pair, and Confidence cited with PBM's source | wrong: "12,000 USD [2], which is not the same as 1,000 USD per month [1]", **against the job's note** | [1] 1,000 and [2] 1,000: the same |
| **All** | **0 right, 0 partly, 5 wrong** | **0 right, 2 partly, 3 wrong** | |

The five questions of 2026-12-10, asked again (seen before the change
was written, so reported apart): before 0 right, 1 partly, 4 wrong;
after 0 right, 2 partly, 3 wrong (Sanayeh moved from wrong to partly;
Badaro, Sahel Alma 180 m² and Jal El Dib stay wrong).

**What this says.** The change takes the computed figure out of what
the model writes as a price (no answer after the change gives it), and
where the model follows the note it says the rents are the same (R1,
R2). It does not make an answer right: no answer gives both rents as
the sites state them, and in two of five (R4, R5) the model wrote the
opposite of a note the prompt calls true. One failure (R3) is
retrieval: the PBM listing was not among the sources. Kept, because it
removed the wrong figure and turned two wrong answers into partly
right ones; the limit is named in `docs/evidence/evaluation.md`.
