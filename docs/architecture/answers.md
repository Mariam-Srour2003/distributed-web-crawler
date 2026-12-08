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

## 4. Answers, citations and refusals (A5, A6; D-092, D-093)

- **Sources.** The best fused hits, one chunk per property, at most 8.
  When two or more sites have hits, every site gets its best hit first,
  then no site may take more than half of the places while another site
  still has hits (`context.pick_balanced`). Places nobody else can fill
  go back to the best remaining hits.
- **The prompt** (`prompts/answer_rag.v1.md`): answer only from the
  numbered sources, cite each statement as [n], answer in the language
  of the question, say "not found" instead of guessing, never give phone
  numbers or e-mail addresses. The model must answer as JSON
  (`found`, `answer`, `citations`), with the schema passed to Ollama.
- **The citation check.** A number is valid only if it names one of the
  sources the model was given; invalid ones are dropped and their
  markers removed. The links shown come from the stored chunks, never
  from text the model wrote. An answer with no valid citation left is
  not shown as an answer.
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

## 7. Limits and open points

- **Arabic questions reach English listings poorly.** bge-m3 puts an
  Arabic question nearer Confidence's Arabic titles than any English
  listing (question 4). The per-site floor does not help when the other
  sites' nearest chunks are wrong places. Next: expand Arabic place
  names through the places table (P15, P16).
- **Aggregation** ("the cheapest", "how many") is not RAG's job
  (question 10).
- **Data found while checking**: a PBM listing that gives
  $15,600 a month for an office (probably a year), and an iSOLD price
  that differs between the listing text (2,500) and the Phase 1
  extraction (2,600).
- **Hardware**: the model swaps and the CPU share make answers 10 to
  30 s; a context of 4,096 tokens could keep `qwen3:8b` on the GPU and
  is worth a test.
- **Tests**: the scenarios index one test site, so the balance across
  two sites is checked by unit tests and on `lr-dev`.
