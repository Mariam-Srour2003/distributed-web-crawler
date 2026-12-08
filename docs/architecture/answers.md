# Hybrid search and cited answers (P14)

Brief Part A, items 4 to 6, the API and the Ask page. Decisions D-091
to D-094. The code is in `src/crawler/rag/`, the endpoints in
`src/crawler/api/routers/rag.py`, the page in `ui/src/views/Ask.tsx`,
the prompt in `prompts/answer_rag.v1.md`.

## 1. The way of a question

```
UI (Ask page)                API                     scheduler          workers
-------------                ---                     ---------          -------
POST /ask  ───────────────►  insert answer job  ───► publish to   ───►  worker-answer:
                             (pending), 202 + id      pipeline.answer      1. question vector (cache, else embed)
GET /ask/{id} every second ◄ read the job row                             2. hybrid retrieval
  pending, queued, running,                                               3. refusal before the model?
  retry_wait, done or dead                                                4. sources balanced across sites
                                                                          5. prompt file + qwen3:8b (JSON)
                                                                          6. citation check, refusal after
                                                                          7. result stored on the job
```

`GET /search/hybrid` is synchronous for the client but calls no model:
it reads the query's vector from the embedding cache, or adds a `query`
job that an embed worker answers within about a second, and waits for
it (section 3).

## 2. Hybrid retrieval (A4)

- **Keywords.** The Phase 1 full-text vectors (`search_en`,
  `search_simple`), ranked with `ts_rank`. A question does not contain
  the exact words of the listing it is about, so the words are joined
  with OR (Phase 1's search box keeps AND); Arabic words and numbers go
  to the `simple` configuration, the rest to `english`, which drops
  English stop words itself.
- **Vectors.** The cosine distance from the query's vector to every
  active chunk of one chunking setting; each property keeps its closest
  chunk. An exact search: about 11,000 chunks.
- **One hit per property**, on both sides: a listing published in two
  languages is one property (Phase 1's `variant_group`), and several
  chunks of one listing are one hit (the P12 spike saw one listing fill
  the top 5).
- **Fusion.** Reciprocal rank fusion with k = 60 over the top 50 of
  each side: score = Σ 1 / (k + position). Only positions are fused, so
  `ts_rank` (unbounded) and a distance (0 to 2) need no scaling.
- **Filter.** One site or all real sites; listings the site removed are
  left out, like Phase 1.

`GET /search/hybrid` returns, for every hit, its place and score on
each side (`keywords.position`, `keywords.score` = ts_rank;
`vectors.position`, `vectors.score` = distance) and `rrf_score`, so the
fusion can be checked by hand.

## 3. The model rule and the query's vector (D-091)

`CLAUDE.md`: no model call inside an API request. The API never calls
one:

1. it normalizes the text (spaces) and looks it up in `embeddings` by
   (model, text hash): a text searched before costs nothing;
2. on a miss it inserts a `query` job and reads the cache every 100 ms;
   the scheduler publishes the job to `pipeline.query`, which the embed
   workers read beside `pipeline.embed`;
3. after `QUERY_WAIT_SECONDS` (20) without a vector, or if the job dies,
   the search runs on keywords only and says so (`vector.used` false).

An answer embeds its question inside its own job, through the same
cache.

## 4. Answers, citations and refusals (A5, A6; D-092, D-093, D-095, D-096)

- **Sources.** The best fused hits, one chunk per property, at most 8.
  When two or more sites have hits, every site gets its best hit first,
  then no site may take more than half of the places while another site
  still has hits (`context.pick_balanced`). Places nobody else can fill
  go back to the best remaining hits.
- **The prompt** (`prompts/answer_rag.v2.md` since P15; `v1` in P14):
  answer only from the
  numbered sources, cite each statement as [n], answer in the language
  of the question, say "not found" instead of guessing, never give phone
  numbers or e-mail addresses. The model must answer as JSON
  (`found`, `answer`, `citations`), with the schema passed to Ollama.
- **The review of every answer** (P15), in this order:
  1. contact details are removed with the Phase 1 rules and counted
     (`contacts_removed`), a second guard besides rule 7 of the prompt;
  2. **markers**: only the `[n]` markers in the text count (D-095). A
     number is valid only if it names one of the sources the model was
     given; invalid ones are dropped and their markers removed. The
     model's `citations` list is not used: in P14 an Arabic answer with
     no marker fell back to a list that named all 8 sources;
  3. **figures** (D-096): every price or size must appear, digits only,
     in a source cited next to it (the nearest marker group before or
     after it in its sentence). "2,000", "2000" and "٢٠٠٠" match.
  If the answer has no valid marker or an unsupported figure, the model
  is asked once more, with its first answer and the problems named (the
  prompt's retry part). After that, an answer with no valid marker is
  refused (`no_valid_citation`); unsupported figures are kept and shown
  above the answer as a warning that names them. The links shown come
  from the stored chunks, never from text the model wrote.
- **Refusals**, two signals:
  1. retrieval: if no chunk is within `RAG_MAX_DISTANCE` of the
     question, the model is not called at all;
  2. the model: `found` false.
  The UI shows a refusal as a notice with its reason, never as an
  answer.
- **Failures.** A model error, a time-out or JSON that does not fit the
  schema is a failed attempt: the job is retried with backoff and, after
  the last attempt, it is in `pipeline_dead_letters` like any pipeline
  job. The Ask page shows "retrying" and "failed".

## 5. The dispatch cap (first commit of P14)

See `pipeline.md`, section 8. With one answer worker at tens of seconds
per answer, the scheduler queues one or two answer jobs at a time and
keeps the rest `pending`, so no waiting question is republished.

## 6. Measurements on `lr-dev`

Measured on 2026-12-08: 3,403 documents, 16,379 active chunks,
`qwen3:8b` (context 8,192) and `bge-m3` on the host's Ollama, an RTX
3050 with 6 GB. `qwen3:8b` needs 6.4 GB with this context (34 % on the
CPU), so the two models cannot stay loaded together and swap.

### Chunking setting: `large`

Both settings were compared on 12 questions before the 10 below. The
retrieval was about equal (mean best distance 0.236 for large, 0.230
for small; the same top listing for 9 of 12), but 94 % of the large
chunks that were picked held a price, against 62 % of the small ones
(676 against 363 characters on average). A rental question nearly
always needs the price, so `RAG_SETTING=large`.

### Refusal threshold: `RAG_MAX_DISTANCE=0.38`

The best distance was 0.17 to 0.30 for 12 questions our sites can
answer and 0.39 to 0.67 for 12 they cannot (a capital city, hotels,
the airport, translations, ski lessons and others). 0.38 sits in the gap. The model's own "not found" catches what
is close in words but not in content (question 7).

### Seconds per answer

| | end to end | of which the model |
|---|---|---|
| first call (qwen3:8b not loaded) | 33.2 s | 31.0 s |
| warm, the 8 other questions that reached the model | 8.2 to 31.9 s (mean 18.6, median 18.3) | 7.1 to 30.7 s; grows with the answer's length |
| the first question again, warm | 24.7 s | 22.8 s |
| refusal by retrieval (no model call) | 0.8 s (0.8 to 1.3 s in other runs) | none |
| `/search/hybrid`, new query, bge-m3 cold | 7.6 s | the `query` job |
| `/search/hybrid`, new query, bge-m3 warm | 0.4 to 1.2 s | the `query` job |

An earlier round, before the vectors were cached and with the two
models swapping on every question, gave 35.9 s for the first call and
22 to 48 s warm (mean about 34 s).

### Ten questions

Each answer was read against the listings it cites (the document view
and the source page). Jobs 20371 to 20381.

| # | question | kind | sources (cited) | result, end to end | verdict |
|---|---|---|---|---|---|
| 1 | Which furnished studios near LAU Byblos are for rent, and at what price? | English, one area | 3 sites (Confidence 4, iSOLD 1) | answered, 33.2 s | **partly right**: 4 of 5 correct ($350 and $500 in Blat, two at $600); the $550 one [7] is in Beit Mery, not near Byblos |
| 2 | Is there a chalet for rent in Faqra, and what does it cost? | English, one area | 3 sites (all three) | answered, 31.9 s | **mostly right**: 7 of 8 prices correct; [8] is in Tabarja but is presented as Faqra |
| 3 | I need a warehouse in Bauchrieh: what is available and what is the rent? | English, one area | 3 sites (iSOLD, Confidence) | answered, 24.4 s | **right**: $2,500 for 1,200 m², $1,500 for 850 m²; the Bchamoun listing is named as another place |
| 4 | شقة للإيجار في الأشرفية مع موقف سيارة، كم الإيجار الشهري؟ (an Achrafieh flat with parking: the monthly rent?) | Arabic | Confidence only (Confidence) | answered, 12.0 s | **right but thin**: $1,300, and the listing has one parking space; one listing only, and all 8 sources are Confidence (section 7); the answer has no marker in its text, the model's list gave [1] |
| 5 | هل يوجد مكتب للإيجار في جل الديب؟ وما مساحته وسعره؟ (an office in Jal El Dib: its size and price?) | Arabic | 3 sites (Confidence) | answered, 14.3 s | **right**: 75 m², $500 a month plus one month's commission, two Confidence listings |
| 6 | What is the average salary of a nurse in Beirut? | must be refused | none given to the model | refused by retrieval (best distance 0.41), 0.8 s | **right** |
| 7 | How much is the yearly property tax of the warehouse for rent in Bauchrieh? | must be refused | 3 sites (none) | refused by the model, 8.2 s | **right**: the warehouse listings are close (0.31) but none mentions tax |
| 8 | Compare the offices for rent in Badaro on iSOLD and on PBM: sizes and monthly rents. | needs two sites | 3 sites (iSOLD 2, PBM 3) | answered, 22.9 s | **partly right**: iSOLD's $2,500 matches the listing text (Phase 1 extracted 2,600 from the same page); PBM's "$15,600 a month" is what that listing says, though it probably means a year; the 170 m² PBM office is given as $15,000 a year, its source says $18,000 |
| 9 | I need an office in Antelias: what do iSOLD and PBM offer, and at what rents? | needs two sites | 3 sites (iSOLD 2, PBM 3) | answered, 22.3 s | **right**: all 5 figures match their listings |
| 10 | What is the cheapest 2-bedroom apartment for rent in Achrafieh? | aggregation | iSOLD, Confidence (iSOLD) | answered $850, 12.5 s | **wrong**: the database has 2-bedroom flats there at $650, $750 and $800; "the cheapest" over all listings cannot come from 8 retrieved chunks. This belongs to the graph or SQL side (P15, P16) |

Question 1 was asked a second time at the end (job 20381) for the warm
time; the answer was the same.

Every citation in the final round named one of the sources the model
was given; the check removed none. In the first round the model listed
two sources it did not use in its text; since then the markers in the
text decide (D-092).

### The dispatch cap during a full re-index

A forced re-index (generation 2, 3,389 index jobs that add 6,778 embed
jobs) took 216.8 s. Sampled every 10 s, the database kept up to 2,878
index jobs `pending` while about 1,500 were `queued`; the broker's
message counts followed the `queued` counts (within what moved between
the two reads of a sample). The longest wait in the queue was about
100 s, under the 120 s lost-message window, and the two workers whose
logs remain show 0 deliveries ending as `dropped` (a job delivered a
second time) out of 1,860 index and 4,201 embed jobs; the others had
been scaled down and their logs are gone.

The cap aimed at half the window (60 s) and reached about 100 s: for
jobs of 0.08 s, the time a worker spends between jobs (receiving,
acknowledging) is as long as the job itself, and `seconds` measures the
job only. For the 36 s extraction jobs of P16 this overhead is small.

## 7. P15: the fixes measured on `lr-dev`

Measured on 2026-12-08 after the fixes of entry #76, on the ten
questions of section 6 plus "كم إيجار مكتب في جل الديب؟".

### Markers and figures

- Applied to the stored P14 answers, the new review changes **2 of
  the 10**: question 4 (Arabic, no marker: it would be asked again) and
  question 8 ("$15,000/year" next to [2] and [4], which say $15,600
  and $18,000). The other answers pass; the refusals are unchanged.
- Asked again with `answer_rag.v2` (jobs 30586 to 30596), all 11 carry
  markers, including the three Arabic ones. One answer was asked twice:
  question 8 first added monthly sums it had calculated ("$15,600/year
  ($1,300/month)"); the second answer dropped them. No answer ended
  with a warning. The second answer also turned PBM's "$15,600 / Month"
  into "/year": a changed period is not a figure, so the check does not
  see it (`docs/evidence/data-issues.md`).
- On the first version of the rule (any marker of the sentence),
  question 8 of P14 passed, because [6] holds 15,000. On a "next marker
  only" rule, the Faqra answer ("the chalet in source [1] costs 1250$")
  failed on 7 correct figures. Hence the nearest marker on either side.

### The wait for a new search (D-097)

On a 6 GB GPU `bge-m3` and `qwen3:8b` evict each other. Measured on the
host's Ollama:

| | `bge-m3` on the GPU (before) | `bge-m3` on the CPU (`OLLAMA_EMBED_NUM_GPU=0`) |
|---|---|---|
| embed a query, model loaded | 0.03 s | 0.06 to 0.15 s |
| embed a query right after an answer | 5.3 to 5.4 s (reload) | 0.1 s (both stay loaded)¹ |
| next answer's model load | 9.6 to 9.7 s (reload) | 0.4 to 0.5 s |
| bulk embedding | 37.5 chunks/s | 2.0 chunks/s |
| memory | 0.64 GB of VRAM | 1.16 GB of RAM |

¹ The first load of `qwen3:8b` after both were unloaded still evicts
`bge-m3` once (2.5 s to reload it on the CPU); after that both stay.

Through the API on `lr-dev` (`/search/hybrid` with a new query right
after an answer): the vector wait was 6.4 and 7.1 s before; after, in
three rounds with both models loaded, 0.6 to 1.1 s, and answers took 17
to 22 s instead of 33 to 37 s since `qwen3:8b` is no longer reloaded.
Most of the remaining second is the `query` job's trip through the
scheduler, not the model (0.1 s). One search waited 20.6 s and fell
back to keywords: the model answered in 0.31 s, then the worker stalled
for 12 s while every worker missed its heartbeat. The laptop had 0.5 GB
of 11.7 GB free; the 1.16 GB that `bge-m3` takes in RAM adds to that
pressure. The full re-embedding of every chunk on the CPU would take
about 2 h 15 min instead of about 7 min; with the cache, a daily
re-crawl embeds only changed pages.

### A context of 4,096 tokens

The same 11 questions with `LLM_CONTEXT_TOKENS=4096` (168 s for the
run, against 217 s at 8,192): warm answers 14.9 s on average (median
10.8 s) against 20.2 s (median 14.7 s). `qwen3:8b` still runs partly on
the CPU (4.03 of 5.39 GB on the GPU). Ten answers were the same; the
Byblos answer added a seventh studio, the $550 one in Beit Mery that
P14 already got wrong. The longest prompt was 3,904 tokens, so 4,096
leaves almost no room: 8 longer chunks or the retry prompt would not
fit, and Ollama then cuts the prompt without an error. 8,192 is kept
(D-098).

## 8. Limits and open points

- **Question 10 is a named limit.** "What is the cheapest 2-bedroom
  apartment for rent in Achrafieh?" needs every 2-bedroom listing in
  Achrafieh, compared; RAG gives the model 8 retrieved chunks, so it
  answers with the cheapest it was shown ($850; the database has $650,
  $750 and $800). This is not solved in RAG. The question is kept for
  the comparison with the graph mode in P18.
- **Arabic questions reach English listings poorly.** bge-m3 puts an
  Arabic question nearer Confidence's Arabic titles than any English
  listing (question 4). The per-site floor does not help when the other
  sites' nearest chunks are wrong places. Next: expand Arabic place
  names through the places table (P15, P16).
- **Data found while checking**: a PBM listing that gives $15,600 a
  month for an office (probably a year) and an iSOLD listing whose
  price field and description disagree (2,600 and 2,500); both in
  `docs/evidence/data-issues.md`, the data unchanged.
- **Hardware**: `qwen3:8b` runs partly on the CPU; answers take 10 to
  30 s. A context of 4,096 tokens saves about a quarter but leaves no
  room (section 7). The laptop's RAM is nearly full with both models
  loaded.
- **Periods are not checked by the code.** The figure check compares
  digits, so "US$15,600 / Month" answered as "$15,600/year" passes: a
  changed period is not a different figure (seen once, in the retry of
  question 8, section 7). No parser is built for it (Mariam's decision,
  entry #77): listings write the period in too many ways ("/ Month",
  "yearly", "شهريًا", "1 year in advance", or not at all). It is counted
  by hand instead: the hand check of ten answers in the evaluation has
  a "period right" box per answer, reported beside citation precision
  (`docs/evidence/evaluation.md`).
- **Tests**: the scenarios index one test site, so the balance across
  two sites is checked by unit tests and on `lr-dev`.
