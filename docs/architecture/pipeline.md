# The Phase 2 pipeline and the RAG index (P13)

Track 1 (GraphRAG), brief part A1 to A3. Decisions D-089 (the pipeline)
and D-090 (local models). Issue #45.

## 1. From a crawled page to vectors

```
crawl worker ── stores a new document version ──┐ one transaction
                adds an `index` row to pipeline_jobs (the outbox)
scheduler ───── publishes pending jobs ── pipeline.index ── worker-pipeline
                                         pipeline.embed ── worker-embed
worker-pipeline: version → chunks (two settings) → retires the old
                 version's chunks → adds one `embed` job per setting
worker-embed:    chunks without a vector in the cache → model → vectors
```

- **Outbox.** `store_listing` writes the `index` job in the transaction
  that stores the version. The job exists if and only if the version
  does. Nothing is sent to the broker there, and the crawler calls no
  model. Only sites with an `index:` block in `config/sites.yaml` are
  indexed; test sites only when `INDEX_TEST_SITES=true` (the scenario
  tests).
- **One lifecycle.** `pipeline_jobs` has the lifecycle columns of
  `crawl_tasks` (decision D-080). The same code claims a job, checks its
  lock token, retries it with backoff and moves it to the dead-letter
  list (`pipeline_dead_letters`). The sweeper gives back a job whose
  worker stopped beating and republishes a `queued` job whose message
  was lost. A dead job is retried with `pipeline dlq retry <id>`.
- **Worker pools.** `WORKER_ROLE=pipeline` reads `pipeline.index`;
  `WORKER_ROLE=embed` reads `pipeline.embed`. Each pool is its own
  compose service, and the autoscaler scales both on their queues, as
  it scales the crawl workers. No rate limit caps them, since they call
  no website. Bounds: `AUTOSCALE_PIPELINE_MIN/MAX` and
  `AUTOSCALE_EMBED_MIN/MAX` (1 to 2 by default).

## 2. Chunking (A1)

`crawler/pipeline/chunker.py` works on the version's `blocks`
(headings, paragraphs, lists, tables, in reading order).

- **Heading path** from the heading levels, for example
  `Features > Inside`. The page title (level 1) is not repeated in the
  path.
- **Tables are never cut.** A table goes whole into one chunk, even
  over the size; our tables have at most 8 rows.
- **Small sections stay together.** A new section starts a new chunk
  only once the current one holds a third of the size. Otherwise its
  heading goes into the text.
- **A long paragraph is cut** at line ends, then at sentence ends
  (Latin and Arabic marks), then at the size.
- **Boilerplate** is left out, by per-site rules (`index.boilerplate`
  in `sites.yaml`, regular expressions on whole paragraphs or list
  items):
  - I SOLD: contact lines, the syndicate line, brokerage fees, the
    address line, and an empty "consists of" line;
  - Confidence: "No amenities listed.";
  - PBM: the breadcrumb, in English and in Arabic (`تأجير >`).
- Every chunk's text starts with the **title and the heading path**,
  so a chunk read alone says what it is about. Its SHA-256 is the
  content hash: the key of the embedding cache.

**Two settings**, for the evaluation (P15) to compare. Only the size
differs:

| Setting | Body size | Chunks on `lr-dev` |
|---|---:|---:|
| `large` | 1,200 characters | 5,217 (5,193 distinct texts) |
| `small` | 400 characters | 11,162 (10,983 distinct texts) |

## 3. Embeddings and the cache (A2)

- Through the model interface only (`registry.embedding_model`):
  `bge-m3` through Ollama, 1,024 dimensions; the fake model in tests
  and CI.
- **The cache** is the `embeddings` table: one vector per
  (model, content hash), with `cache_key = sha256(role, model, prompt
  version, content hash)`. The same text is never embedded twice, for
  any document or setting.
- **Batches** of `EMBED_BATCH_SIZE` (16) chunks. Each batch is stored
  in one transaction, together with its `model_calls` row (role,
  model, job, items, tokens, seconds, cost), after checking the job's
  lock token. A call is counted if and only if its result was kept.
- **A killed embed worker** loses only the batch in flight. That batch
  is sent again by the next worker, but stored and counted once. The
  batches already stored are cache hits.

## 4. Re-indexing (A3)

- **A changed page** gets a new version and so a new `index` job. That
  job writes the chunks of the new version and retires the active
  chunks of every other version of the document: `active = false`,
  with `retired_at`. Retrieval (`crawler/pipeline/retrieve.py`) reads
  active chunks only, so old text is never returned. Retired chunks
  stay, for history.
- **Only the changed texts reach the model.** A chunk whose text did
  not change has the same hash, so its vector comes from the cache.
- **An unchanged page costs nothing.** The crawler stores no version,
  so there is no job and no model call.
- **A version that is no longer current** (a newer one arrived
  meanwhile) is skipped by both jobs (`superseded`).
- **A full re-index** (after a change of the chunker or of the
  boilerplate rules) is a new generation:
  `python -m crawler.cli pipeline reindex --generation N`. Chunks are
  replaced only where they differ; unchanged texts are cache hits.

## 5. Running it

```
python -m crawler.cli pipeline backfill        # documents stored before P13
python -m crawler.cli pipeline reindex --generation 1
python -m crawler.cli pipeline stats
python -m crawler.cli pipeline dlq list
python -m crawler.cli pipeline dlq retry <id>
```

Ollama, as in decision D-088:
- **Default** (`docker compose up --build`): an `ollama` container on
  the CPU, and a one-time `ollama-pull` job that pulls `bge-m3` and
  `qwen3:8b` into a volume.
- **GPU:** add `-f docker-compose.gpu.yml`.
- **Ollama on the host** (Mariam's laptop): two lines in `.env`. The
  container is then neither pulled nor started:

  ```
  COMPOSE_FILE=docker-compose.yml;docker-compose.host-ollama.yml
  OLLAMA_BASE_URL=http://host.docker.internal:11434
  ```

## 6. Measurements on `lr-dev` (2026-12-08)

The whole `lr-dev` dataset: **3,389 documents**, every document of the
three real sites (Confidence 1,463, PBM 1,143, I SOLD 783). The 14
test-site documents are not indexed. Ollama on the host, with
`bge-m3`; the autoscaler kept one to two workers of each pool.

| | First run (backfill) | Second run (re-index, generation 1) |
|---|---:|---:|
| Index jobs | 3,389 | 3,389 |
| Embed jobs | 6,778 | 6,778 |
| Time, from the command to the last job | **834.9 s** (13 min 55 s) | **252.9 s** (4 min 13 s) |
| Texts sent to the model | 16,002 (93 of them twice, see below) | **0** |
| Cache hits | (not the measure of a first run) | **16,377 of 16,377 texts (100 %)** |
| Model calls (rows in `model_calls`) | **6,752** | **0** |
| Model time (sum over calls) | 608.3 s | 0 |
| Input tokens | 1,943,862 | 0 |
| Cost | $0 (local model) | $0 |

Chunk sizes:
- **`large`:** 5,217 active chunks, on average 590 characters, at
  most 1,332. Chunks over 1,200 characters hold a whole table, plus
  the title and the heading path.
- **`small`:** 11,162 chunks, on average 316 characters, at most 662.
- Every document has chunks in both settings, and every active chunk
  has a vector: `active_without_vector` is 0. No dead letter.

**Vectors: 15,909.** The two settings share some texts, and copies of
a listing share all of theirs.

**A flaw the first run showed.** It counted 16,002 texts sent for
15,909 vectors: **93 texts (0.6 %) were sent twice**. Two embed jobs
that shared a text ran at the same moment on the two workers; both
found it missing and both called the model. Fixed after the run
(`fix(pipeline): never send one text to the model from two jobs at
once`):
- each batch takes an advisory lock per text and reads the cache again
  under it;
- a scenario runs two such batches at the same time and checks that
  each text reaches the model once;
- the embed kill script checks that new vectors equal counted items.

The first run cannot be repeated without emptying the cache, which
was not done. The second run, with the fix, sent nothing.

**The second run's 253 s** is the cost of 10,167 jobs that each do
almost nothing: claim, read, compare, release. The sweeper also
republishes jobs that wait in the queue longer than 120 s (section 8).

Two sample searches on the `large` setting
(`crawler/pipeline/retrieve.py`), as a check, not an evaluation:
- "furnished apartment near the sea in Jbeil": three Jbeil Town flats,
  sea-view or furnished (cosine distances 0.21 to 0.23);
- "شقة مفروشة في الحمرا" (Arabic): three furnished flats in Hamra,
  written in English (0.27 to 0.29).

## 7. The overnight extraction run (built in P16, decisions D-090 and D-108)

`qwen3:8b` on the 1,093 prefiltered chunks takes about four hours
(trial of 2026-12-08, `docs/evidence/graph-extraction.md`). The run is
built on the same pipeline, so it can go overnight, resume after a
stop, and never repeat a chunk. As built:

- the command is `crawler graph extract` (`--limit N` for a trial);
- a job is about one chunk: `setting` is `large#<position>` (which
  keeps one job per chunk and generation) and `payload` holds the
  chunk's id;
- `worker-extract` is one worker, not autoscaled, with its own time
  limits (420 s soft, 480 s hard) and a stop grace of 2 minutes;
- the answer is kept in `kg_extractions`; the validator's verdicts
  are in `kg_edges`, `kg_evidence` and `kg_rejects`, and can be
  made again from the kept answers without a model call
  (`--generation N`);
- progress is `crawler graph stats`.

Stopping, starting and killing the worker were tried on `lr-dev`
(section 5 of the evidence page). The plan it was built from:

1. **One `extract` job per prefiltered chunk** in `pipeline_jobs`
   (`kind = 'extract'`, the chunk's version and setting, a generation).
   It is added by a command, not by the crawler. A `worker-extract`
   pool (one worker: the GPU runs one model call at a time) reads
   `pipeline.extract`.
2. **The result is cached** by
   `cache_key("extract", model, prompt version, content hash)`, in the
   same transaction as its `model_calls` row. A chunk whose key is
   already there is skipped without a call.
3. **Stopping is safe at any moment.**
   - `docker compose stop worker-extract`, a closed laptop or a
     reboot: the job in progress stays `in_progress`.
   - The sweeper gives it back when the worker's heartbeat is gone.
   - Finished jobs stay `done`, with their results stored.
4. **Resuming** is `docker compose start worker-extract`: it takes the
   next `queued` job. The stopped chunk is done again from the start,
   at most one chunk of work lost.
5. **Progress** is `pipeline stats`: jobs by state, and model calls
   with their seconds. The time left is (queued jobs) × (mean seconds
   per call).
6. **A new prompt version** changes the cache key, so a deliberate
   re-run is possible. Re-running the same prompt costs nothing.

## 8. Open points

- **Duplicate messages for a long backlog: fixed in P14** (the first
  commit of P14; crawl tasks are left as they were). The sweeper
  republishes a job that stays `queued` longer than 120 s. A backfill
  that queued 3,389 jobs at once made most of them wait longer than
  that, so they got one extra message every 120 s, and the autoscaler,
  which read the broker's queue length, saw 9,580 messages for about 700
  waiting jobs. Now:
  - each finished pipeline job stores how long it took
    (`pipeline_jobs.seconds`, migration 0007);
  - for each kind, the scheduler measures the mean time and the number
    of workers that finished a job in the last 10 minutes, and queues
    only as many jobs as those workers can start within half of the
    120 s window (`queue_room` in `scheduler/engine.py`; 10 jobs while a
    kind has nothing measured, at most `DISPATCH_BATCH_SIZE`); the rest
    stay `pending` in the database;
  - the autoscaler counts a pipeline pool's backlog in `pipeline_jobs`
    (pending, queued and in progress), not in the broker, so it still
    sees the whole backlog, each job once.
  With one answer worker at 36 s a job, one job is queued at a time; with
  index jobs at 0.05 s, the batch size is the only limit.
- **Ranking and the HNSW index** are for P14: `retrieve.nearest` is an
  exact search over the active chunks of one setting.
