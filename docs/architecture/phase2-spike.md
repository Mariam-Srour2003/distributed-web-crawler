# Phase 2 spike (P12): results

Measured on 2026-12-08 (prompt log entry #73, issue #43) on Mariam's
laptop (RTX 3050 6 GB Laptop GPU, Windows 11, Docker Desktop), with the
Ollama installed on Windows (version 0.40.19) and only the models already
on it: `bge-m3` (embeddings) and `qwen3:8b` (extraction). No paid call,
no model downloaded. The data is the current version of the 3,389 real
documents of iSOLD, Confidence and PBM in `lr-dev`, read only (test sites
left out, D-081).

What is kept and what is throwaway:

| Part | Kept or throwaway |
|---|---|
| `src/crawler/models/providers/ollama.py`, registry wiring, its unit tests | **kept**: the real providers behind the P11 interface |
| `docker/postgres.Dockerfile` | **kept**: the pgvector image, not used by compose until Mariam decides |
| `scripts/spike/` (chunker, trials, analysis, chain finder) | **throwaway**: P13 writes the real chunker, P16 the extraction job and graph |
| The export, vectors and raw outputs | not in the repository (they hold crawled text); in the session scratchpad |

**Summary of the recommendations**

| # | Question | Result | Recommendation |
|---|---|---|---|
| 1 | pgvector image | 420 MB, 541 kB of its own; starts on a physical copy of `lr-dev` with no warning; Phase 1 search byte-identical on 10 queries | Keep the plan; switch `lr-dev` when Mariam says so |
| 2 | bge-m3 | 0.035 s per chunk; **all 4,733 chunks in 145 s**; the 5 checks make sense, Arabic included | Keep the plan |
| 3 | qwen3:8b extraction | 96 % valid JSON; 3.2 valid edges per chunk; 36 s per chunk; 28 to 47 h for every chunk; half of the `NEAR` edges are generic words | **Change:** extract only prefiltered chunks (706); landmarks from the seed; validator fixes |
| 4 | Multi-hop chains | Chain 1 (LAU Byblos) found: 5 listings, 2 agencies; chain 2 found by the rule; chain 3 only with a fallback rule | The landmark seed becomes required |
| 5 | Haiku 5.5 cost | $1.36 for every chunk ($0.68 in batch; up to $1.77 with another tokenizer); about $0.20 for the 706 prefiltered chunks | Mariam decides on the key |
| 6 | Ollama in compose | Image 3.4 GB compressed; proposal checked with `docker compose config` | Default CPU service, GPU override file, host file in `COMPOSE_FILE` |
| 7 | Chromium | About 500 MB per rebuild of the browser image (341 MB measured) | Ask before the first rebuild (P13); consider `--only-shell` |

## 1. pgvector image

`docker/postgres.Dockerfile`: `FROM postgres:16-alpine` (the same image
ID `f2f98726820d` that `lr-dev` runs, PostgreSQL 16.16 on Alpine 3.24),
pgvector **0.8.7** compiled in a throwaway stage with `gcc`, `make` and
`musl-dev` only (`OPTFLAGS=""` so it runs on any x86-64 CPU,
`with_llvm=no` so clang is not needed).

| | Size |
|---|---|
| Final image `lr-postgres-pgvector:spike` | 420 MB, of which **541 kB** are its own layer; the rest is shared with `postgres:16-alpine` |
| Downloaded by the build | about 70 MB (17 Alpine packages, 69.7 MB measured) plus the 0.3 MB pgvector source |
| Build stage left in Docker's build cache | about 190 MB |
| Build time | 2 min 28 s |

**Test on a copy, not on `lr-dev`** (throwaway container
`lr-spike-postgres`, volume `lr-spike_postgres-data`):

1. **Copy.** A physical copy of the `lr-dev` data directory, taken with
   `pg_basebackup` inside the `lr-dev` container (read only; it asks
   for a checkpoint), streamed into the new volume (173 MB). This copies
   the files themselves, so it tests exactly what switching the existing
   volume would do.
2. **Start.** The new image started on the copy, replayed the backup
   (0.0 s of redo) and was ready in about 2 s. **No warning in the log
   (0 lines with "warning"), no collation message.** On this image the
   databases have no collation version at all
   (`datcollversion` and `pg_database_collation_actual_version` are both
   empty, as on `lr-dev`): Alpine's musl C library does not version its
   collations, so the mismatch warning cannot appear.
3. **Extension.** `CREATE EXTENSION vector` → `vector 0.8.7`; a cosine
   distance query works, and an HNSW index (`vector_cosine_ops`) on
   2,000 random 1,024-dimension vectors (a temporary table) is built and
   used by the planner.
4. **Phase 1 search, 10 queries** (`scripts/spike/search_compare.py`,
   the API's own `search()` function, 20 results each, read-only
   transaction): `"walking distance"`, `RB141394`, `apartment
   Achrafieh`, `furnished studio LAU`, `generator elevator`, `office
   Badaro`, `sea view Jounieh`, `shop -office`, `شقة للإيجار`,
   `الأشرفية`. Totals 47, 1, 113, 4, 69, 20, 32, 393, 68, 370 on both.
   **The two outputs are byte for byte identical** (216,547 bytes each,
   same SHA-256): same totals, order, ranks, snippets and highlights.

**Recommendation: keep the plan (D-079).** Switch `lr-dev` to this image
when Mariam says so: stop `postgres`, change the service to
`build: {context: docker, dockerfile: postgres.Dockerfile}`, start it on
the same volume, then `CREATE EXTENSION vector` in a migration (P13). No
dump and restore, no reindex. The throwaway container is stopped and
removed; its volume `lr-spike_postgres-data` (173 MB) is left for Mariam
to keep or remove.

## 2. Embeddings: bge-m3

Chunks come from a throwaway trial chunker (blocks in reading order,
heading path kept, the boilerplate paragraphs of section 0 dropped, cut
at block boundaries, at most 1,200 characters plus the title): **4,733
chunks** for the 3,389 documents (iSOLD 800, Confidence 2,770, PBM
1,163), median 410 characters, 2.88 million characters in all.

| Measure | Value |
|---|---|
| Sample | 200 chunks: iSOLD 55, Confidence 65, PBM English 45, PBM Arabic 35 |
| Time for the 200, batches of 16 (model already loaded) | 7.0 s: **0.035 s per chunk** |
| English / Arabic | 0.029 s / 0.023 s per chunk; 153 / 84 tokens per chunk |
| Estimate for all 4,733 chunks | 166 s |
| **Measured for all 4,733 chunks** | **145 s** (843,185 tokens) |
| First call (loads the model) | 14.5 s |

So embedding the whole dataset takes under three minutes on this GPU;
re-embedding after a chunking change is cheap.

**Five queries, nearest chunks among all 4,733** (cosine similarity):

| Query | Top 5 | Verdict |
|---|---|---|
| furnished studio near LAU Byblos | 0.80 Confidence furnished studio in Blat "within walking distance of LAU Byblos"; 0.68 furnished studio in Jbeil; 0.63 furnished apartment "near LAU", Blat; then two more chunks of the first listing | right |
| office space for rent in Badaro | four Confidence offices in Badaro (0.76 to 0.72), then an iSOLD office in Badaro (0.71, for sale) | right; one is for sale |
| apartment with sea view and a generator in Jounieh | three iSOLD sea-view apartments in Jounieh (two for rent, one for sale), a Confidence Jounieh apartment with sea view, an iSOLD sea-view office in Jounieh | right place and view; the generator is not checked |
| شقة للإيجار في الأشرفية مع موقف سيارة (Arabic: apartment for rent in Achrafieh with parking) | five Confidence apartments in Achrafieh (0.71 to 0.69) | right place, across languages |
| مكتب للإيجار في جل الديب (Arabic: office for rent in Jal El Dib) | five Confidence offices in Jal El Dib (0.76 to 0.74) | right |

What to carry into P13 and P14:

- The Arabic queries find English chunks, partly because Confidence
  titles carry the place name in Arabic. The PBM Arabic pages did not
  reach the top 5 for these two queries.
- Several chunks of one listing can fill the top 5 (the LAU query): the
  hybrid search should keep one hit per document (or per property, as
  Phase 1 search does).
- "For sale" listings come up for "for rent" queries: the offer type is
  a filter, not something to leave to the vectors.

**Recommendation: keep bge-m3 (D-077).** Fast enough to re-embed
everything in minutes, good on both languages in this check.

## 3. Extraction with qwen3:8b

Prompt `spike-v1` (in `scripts/spike/extract_trial.py`): the draft
ontology of the plan's section 6 for the four node types the LLM
supplies (Landmark, Project, Amenity with a 27-word vocabulary, Place)
and six edge types (`NEAR`, `LANDMARK_IN`, `IN_PROJECT`, `PROJECT_IN`,
`HAS_AMENITY`, `LOCATED_IN`). Each entity and edge must quote its
evidence. Settings: `qwen3:8b` (Q4_K_M), the JSON schema passed to
Ollama (constrained output), thinking off, temperature 0, context 4,096
tokens, at most 1,500 output tokens.

**The 50 chunks** (fixed seed): the 14 LAU listings of section 6 (9
around Byblos, 5 in Beirut), the DIYA listing, the Badaro pair, 8
chunks with a landmark word, 8 PBM Arabic chunks and 17 random chunks
(iSOLD 5, Confidence 5, PBM 7). By site: Confidence 19, iSOLD 13, PBM
English 10, PBM Arabic 8.

| Measure | Value |
|---|---|
| **Valid JSON** | **48 of 50** (96 %). The 2 failures hit the 1,500-token cap in a repetition loop (the same `HAS_AMENITY` edge with the same quote, over and over) and were cut off. |
| Entities per chunk (valid answers) | 4.1 returned, **2.7 pass validation** (197 → 130) |
| Edges per chunk | 4.5 returned, **3.2 pass validation** (214 → 152); 192 pass once edges that name an entity instead of its id are mapped back |
| Edges by type | `HAS_AMENITY` 105, `LOCATED_IN` 46, `NEAR` 38, `LANDMARK_IN` 15, `IN_PROJECT` 7, `PROJECT_IN` 3 |
| Chunks with nothing found | 8 (7 PBM pages that are only a property sheet, 1 Confidence chunk) |
| **Seconds per chunk** | mean **35.9**, median 24.2, max 138 (30 min for the 50) |
| By part of the sample | chosen landmark chunks 55.3 s; PBM Arabic 6.2 s; random chunks 21.5 s |
| Output speed | 12.4 tokens per second |
| Tokens per chunk | 640 in, 446 out (max 1,500) |
| **Estimate for all 4,733 chunks** | **28 to 47 hours** of the laptop's GPU (21.5 s per random chunk to 35.9 s per sampled chunk) |

Why so slow: `qwen3:8b` needs 5.8 GB with its context, and only 4.3 GB
fit in the 6 GB of VRAM (Ollama's `/api/ps`); the rest runs on the CPU.
GPU use stays around 33 %. The pgvector build ran during chunks 5 and 6
and may have slowed them a little.

**Validation** (the rules a P16 job would apply; `scripts/spike/analyze.py`),
mistakes counted over the 48 valid answers:

| Mistake | Count | Example (real output) |
|---|---|---|
| Amenity outside the vocabulary | 57 | "Pool", "Air Conditioning (AC)", "Prime Location Near LAU", "Quiet & Peaceful Area" instead of "swimming pool", "air conditioning" |
| Edge points to an id that does not exist (mostly a name instead of the id) | 46 (40 recovered by mapping names back) | iSOLD Badaro office: `LOCATED_IN listing -> "Badaro"` (the entity is `e1`) |
| Same entity twice | 9 | "Hamra" twice and "LAU" twice in one Hamra listing; "DIYA" three times |
| Wrong edge endpoints | 10 | `HAS_AMENITY` from the landmark LAU to LAU; `LANDMARK_IN` from a place to a place |
| Evidence not in the chunk | 7 | a quote with a word changed |
| Cut off in a loop | 2 chunks | see above |

**Precision, checked by hand** (every `NEAR`, `IN_PROJECT`,
`LANDMARK_IN` and `PROJECT_IN` edge; these are the edges only the LLM
can supply):

- **`NEAR`: 19 of 38 right.** The LAU mention is found in **13 of the
  14** LAU listings (the 14th is one of the two cut-off answers), plus
  Jbeil Souk, AUB, the Hilton Habtoor hotel and Le Mall (Sin El Fil).
  The 19 wrong ones are generic words taken as landmarks: 12 come from
  one PBM page's proximity list ("Airport", "Bus", "Doctor",
  "Hospital/clinic", "Shops", "Taxi"…); the others are "reputable
  schools", "popular retail stores", "well-known local businesses",
  "popular restaurants and nightlife", "all amenities", "highway", a
  place name ("New Jdeideh"), and one `NEAR` LAU edge whose quote
  ("close to all shops and services") does not mention LAU.
- **Projects: 1 right out of 4.** DIYA is right; "new building", "a
  well known Commercial center" and "very prestigious building" are not
  names.
- **`LANDMARK_IN`: 6 usable of 15**, and those 6 are the listing's own
  place taken from the text ("Studio for Rent in Blat – Near LAU"), not
  a statement of where the landmark is. That is right for LAU in Blat,
  but by luck.
- **Arabic:** the 8 PBM Arabic chunks are property sheets (type, price,
  area, place) with no free text. 4 gave nothing, 4 gave the place
  (بيروت). There is nothing more in our Arabic data to judge the
  model's Arabic on.

**Recommendation: change the plan for extraction.**

1. **Do not run the LLM on every chunk.** Run it only on chunks that
   can hold an LLM-only fact. A cheap rule (words such as "near",
   "minutes from", "walking distance", "project", "tower", "بالقرب")
   keeps **706 of the 4,733 chunks** (Confidence 563, iSOLD 127, PBM
   16): about 4 to 11 hours with `qwen3:8b` here. Amenities, places and
   PBM's proximity lists come from selectors, as the plan already says
   for amenities.
2. **Landmarks from the hand-checked seed.** Where a landmark is cannot
   be read from a listing. The seed gives each landmark its locality
   (LAU Byblos → Blat, LAU Beirut → Koraytem); the LLM only says which
   landmark is mentioned and at what distance, and a landmark is kept
   only if it matches the seed's aliases. That removes the generic
   "schools", "shops" and "Airport".
3. **Validator and prompt fixes** (P16): map edges that use names to
   their ids; map amenity words to the vocabulary with a synonym list
   and drop the rest; drop repeated entities; ask for compact JSON and
   stop at 800 output tokens, retry once, then reject; require a proper
   name for a Project.
4. **Model:** keep `qwen3:8b` as the local default (one-command start,
   free). For the full run the choice is Mariam's: local on the 706
   filtered chunks (hours, free), or Claude Haiku 5.5 (section 5: about
   $1.36 for every chunk, about $0.20 for the filtered ones). The trial
   did not measure Haiku's quality, because no paid call was made.

## 4. Multi-hop chains in the output

The graph used here (`scripts/spike/chains.py`) is what P16 would
combine: selector edges from Phase 1 (`LOCATED_IN` from
`listings.place_id`, `PART_OF` from the places hierarchy, `LISTED_BY`
from the site), the LLM edges of the 50 chunks with place names resolved
by the Phase 1 aliases, and `SAME_PROPERTY_AS` from the resolver's rule.
Landmark identity is "normalized name + locality", with a five-line LAU
alias list (the real one is the landmark seed).

**Chain 1, LAU Byblos: found.** *"Which apartments near LAU's Byblos
campus rent for $600 or less, and which agencies list them?"*

| Listing | $/month | Path found | Evidence quoted by the model |
|---|---:|---|---|
| Confidence #RB141394 | 350 | listing –NEAR(walking distance)→ LAU –LANDMARK_IN→ Blat –PART_OF→ Jbeil –PART_OF→ Mount Lebanon | "within walking distance of LAU Byblos" |
| Confidence #WR140359 | 550 | listing –NEAR(5 minutes)→ LAU –LANDMARK_IN→ Jbeil –PART_OF→ Mount Lebanon | "5 minutes from LAU" |
| iSOLD EK53.A.5 | 300 | listing –NEAR→ LAU –LANDMARK_IN→ Blat –PART_OF→ Jbeil | "Furnished Studio for Rent in Blat – Near LAU, Jbeil" |
| iSOLD EK53.A.6 | 600 | the same (the two listings share one description) | the same |
| iSOLD JZ10.A.451 | 500 | listing –NEAR→ LAU –LANDMARK_IN→ Jbeil | "Studio for Rent Near LAU" |

The answer from the graph: five listings, two agencies (Confidence and
iSOLD). Three more LAU listings in Blat (Confidence RB141390 at $600,
iSOLD EY75.W.1 at $500, Confidence #NI140337 at $1,000) have a correct
`NEAR` edge but no `LANDMARK_IN`, so the chain breaks at the landmark;
with the landmark seed (section 3, recommendation 2) they join. Keeping
the two campuses apart works: the Hamra listing's LAU resolves to Hamra
(Beirut), not to Blat. Two alias misses ("LAU University", "Lebanese
American University (LAU)") show why the seed needs aliases.

**Chain 2, one property on two sites: found, by the rule, not by the
LLM.** PBM 11025090 and iSOLD NE15.O.58 share Badaro, 130 m² and $2,000
a month (the rule of section 6) → `SAME_PROPERTY_AS`; both –LOCATED_IN→
Badaro –PART_OF→ Beirut, and the model's `LOCATED_IN` agrees on both
("Badaro"). One caution for the resolver: the iSOLD page is titled
"Office for sale in Badaro" and also gives the monthly rent. It is the
same office, so this merge is right, but such pairs belong in the hand
check.

**Chain 3, DIYA → Brazilia → Baabda: not found as written.** The model
found the project (`IN_PROJECT` DIYA, three times) but no
`PROJECT_IN`: the chunk that names DIYA does not name its place; only
the title says "Brazilia", and the model did not link them. The
"Hazmieh junction" of section 6 is not in this chunk either. With the
rule "a project with no place takes the listing's place" (selectors:
Brazilia), the chain is complete: DIYA –PROJECT_IN→ Brazilia
–PART_OF→ Baabda, which holds **155 other listings** (PBM 69, iSOLD 51,
Confidence 35).

**Chain 4** (multi-source by district) was not tested: it needs the
landmark seed, because the model's "hospital" and "school" hits were
generic words (section 3).

**Recommendation: keep multi-hop questions 1 and 2, keep 3 with the
fallback rule, and make the landmark seed (P16) part of the plan, not an
option.** The graph's value is real but narrow: LAU is the strongest
case (8 listings, two sites, two campuses).

## 5. Cost of the hosted model (not called)

Price: **Claude Haiku 5.5, $0.10 per million input tokens and $0.50
per million output tokens** (prompts up to 100,000 tokens; Batch API
$0.05 and $0.25), from
<https://platform.claude.com/docs/en/about-claude/pricing>, read on
**2026-12-08**. Nothing was sent to the API.

Tokens: counted by Ollama for the 50 extractions, **31,997 input and
22,305 output** (640 and 446 per chunk), scaled to the 4,733 chunks:
3.03 million input and 2.11 million output.

| Run | Cost |
|---|---:|
| The 50 trial chunks | $0.014 |
| Per 100 chunks | $0.029 |
| **All 4,733 chunks, standard** | **$1.36** |
| All chunks, Batch API (half price, results within 24 h) | $0.68 |
| All chunks, with compact JSON output (Ollama's was indented; compact is 70 % of the characters) | $1.04 |
| Only the 706 chunks of the prefilter (section 3), standard | about $0.20 |

The limits of this estimate:

- The tokens are Qwen's. Claude's tokenizer counts differently; with
  30 % more tokens the full run is $1.77 (standard) or $0.88 (batch).
- The sample leans towards long landmark chunks (chosen on purpose), so
  the scaled output tokens are more likely too high than too low.
- Structured output adds tokens on Claude's side that the price page
  does not give; retries and a second chunking setting add more.
- Answers (P14) and the judge (P15) come on top: a few cents per
  evaluation run with Haiku.

So extracting the whole dataset with Haiku 5.5 costs **between about
$0.70 and $1.80**, against **28 to 47 hours** of the laptop's GPU with
`qwen3:8b`. This is the number for Mariam's decision on the key.

## 6. Ollama in the stack: proposal (nothing pulled)

**Image:** `ollama/ollama:0.40.19` (the version on the laptop), about
**3.4 GB compressed** for linux/amd64 (Docker Hub, read 2026-12-08; it
carries the CUDA libraries). Models on top: `bge-m3` 1.16 GB and
`qwen3:8b` 5.03 GB. Both numbers are over the 500 MB limit, so nothing
is pulled without Mariam's yes, and on her laptop nothing needs to be.

The proposal, checked with `docker compose config` (and `up --no-start`
for the host case) on a test file, nothing pulled:

```yaml
# docker-compose.yml (default: CPU, works on any machine, no key)
services:
  ollama:
    image: ollama/ollama:0.40.19
    volumes: [ollama-models:/root/.ollama]
    healthcheck:
      test: ["CMD", "ollama", "list"]
  ollama-pull:            # one-time job: pulls the two models into the volume
    image: ollama/ollama:0.40.19
    environment: {OLLAMA_HOST: "http://ollama:11434"}
    entrypoint: ["sh", "-c", "ollama pull bge-m3 && ollama pull qwen3:8b"]
    depends_on: {ollama: {condition: service_healthy}}
  worker-pipeline:        # and every other service that calls a model
    environment:
      OLLAMA_BASE_URL: ${OLLAMA_BASE_URL:-http://ollama:11434}
    extra_hosts: ["host.docker.internal:host-gateway"]   # for Linux hosts
    depends_on:
      ollama-pull:
        condition: service_completed_successfully
        required: false   # the service may be switched off (below)
```

```yaml
# docker-compose.gpu.yml (optional): the GPU for the ollama service
services:
  ollama:
    deploy:
      resources:
        reservations:
          devices: [{driver: nvidia, count: all, capabilities: [gpu]}]
```

```yaml
# docker-compose.host-ollama.yml (optional): use an Ollama already on the host
services:
  ollama: {profiles: [own-ollama]}       # a profile nobody turns on
  ollama-pull: {profiles: [own-ollama]}
```

- **Clean checkout:** `docker compose up --build` starts Ollama on CPU
  and pulls the models once into a volume. One command, no key. On CPU
  the extraction of the whole dataset is not realistic (section 3); the
  one-command start must still answer questions, which needs the
  embedder and one LLM call per question.
- **GPU:** `docker compose -f docker-compose.yml -f docker-compose.gpu.yml up`.
- **Mariam's laptop:** two lines in her `.env` (not committed), and the
  compose services `ollama` and `ollama-pull` are neither created nor
  pulled:

  ```
  COMPOSE_FILE=docker-compose.yml;docker-compose.host-ollama.yml
  OLLAMA_BASE_URL=http://host.docker.internal:11434
  ```

  (`;` is the separator on Windows; `:` on Linux and macOS.) Checked:
  with these, `docker compose config --services` lists no Ollama service
  and the `required: false` dependency does not fail. From the
  containers, `http://host.docker.internal:11434` reaches the Windows
  Ollama (checked from `lr-dev-api-1`).

**Recommendation:** this proposal, added in P13 with `worker-pipeline`
and `worker-embed`; `.env.example` documents the two lines above.

## 7. Rebuilding images: the Chromium download

Docker's build cache is empty, so the next build of the backend images
starts from nothing. The browser worker's image then downloads Chromium
again:

| What | Size |
|---|---|
| Chrome for Testing 159.0.8154.6, `chrome-linux64.zip` | 209.0 MB (measured, HEAD request) |
| `chrome-headless-shell-linux64.zip` | 131.9 MB (measured) |
| ffmpeg, Debian packages of `--with-deps` (fonts, libraries), Python wheels (Playwright's driver is in its wheel) | about 150 MB (estimate) |
| **Total** | **about 500 MB** for the browser image; the other backend images share the Python wheels |

**When it is needed:** at the first `docker compose up --build` of
`lr-dev` after P13 (new services and code), and at every later rebuild
in which `pyproject.toml` or `uv.lock` changes, because the browser
stage is built on the dependencies stage. CI builds on GitHub's network
and does not use this laptop's connection.

**Two ways to make it smaller** (Phase 1 files, so not done here; for
Mariam to decide):

1. `playwright install --with-deps --only-shell chromium`: headless
   crawling only needs the headless shell. Saves the 209 MB download
   and 414 MB of disk. To be checked with the browser scenarios.
2. Install Chromium in a stage that does not depend on `uv.lock`, so a
   new Python dependency does not download Chromium again.

The download is not started; it needs Mariam's yes.

## 8. What changes in the plan

| Plan item | Change |
|---|---|
| P13 chunker | A boilerplate rule also for PBM's Arabic breadcrumb ("تأجير >"), which the trial's rule missed. One hit per document in search results (section 2). |
| P13 compose | The Ollama services of section 6; the pgvector image once Mariam has switched `lr-dev`. |
| P16 extraction | The prefilter (706 chunks), the landmark seed with localities and aliases (required, not optional), the validator fixes of section 3; amenities and PBM proximity lists from selectors. |
| P16 projects | A project's place falls back to the listing's place. |
| P15 evaluation | Multi-hop questions built on chains 1 to 3; chain 4 only if the seed brings hospitals and schools. |
| Time | A local extraction of every chunk does not fit the schedule; the prefiltered run (hours, free) or Haiku (minutes, about $0.20 to $1.80) does. |
