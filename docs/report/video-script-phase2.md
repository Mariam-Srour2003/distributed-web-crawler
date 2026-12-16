# Video script — Phase 2 (at most 10 minutes)

The video shows what the brief names: a single-fact, a multi-source
and a multi-hop question with working citations, an unanswerable
question refused, a changed page updating the answer, the graph view
with an edge's sources, and the evaluation results.

**Rehearsed on `lr-dev` on 2026-12-15** (Claude), signed in with the
development admin account, Ollama running. The answers were asked
through the same API calls the pages make, and each page and control
named below was opened and checked in the UI. The waits given for each
step are the measured ones. The time for what is said is estimated at
150 words a minute; it was not spoken aloud. Answers can differ in
wording from one run to the next; the figures and the cited listings
were the ones given here.

## Before recording

- [ ] **Docker up** and `lr-dev` running (`docker compose ps` in the
  `lr-dev` environment: every service up).
- [ ] **Ollama running** on the host, and **no other model loaded on
  the GPU** (`ollama ps` lists nothing, or only `qwen3:8b` and
  `bge-m3`). Unload any other model with `ollama stop <name>`.
- [ ] **Warm the models** with one question on the Ask page that the
  video does not use, such as "What is the rent of a studio in
  Jounieh?". The first answer after a pause took 42.5 s in the
  rehearsal; later ones 1 to 19 s.
- [ ] **The test site is indexed** by the crawl worker:
  `docker compose exec worker printenv INDEX_TEST_SITES` prints `true`.
  If not, in the `lr-dev` environment (it leaves the database container
  alone):

```powershell
$env:INDEX_TEST_SITES = "true"; docker compose up -d --no-deps worker
```

- [ ] **"Apartment 1" is at USD 1,250 a month**, on the site and in
  the database. The test site resets it to 900 whenever its container
  restarts (a Docker restart does this). Check, and set it if needed:

```powershell
docker compose exec api python -c "import httpx; print(httpx.get('http://testsite:8000/edit/item/1').text.count('USD 1,250'))"
```

```powershell
docker compose exec api python -c "import httpx; print(httpx.post('http://testsite:8000/__edit', params={'item': 1, 'rent': 1250}).json())"
```

  The first prints 1 when the site is at 1,250. After setting it, start
  an incremental crawl of "Test site, listings that change" on the
  Dashboard, so the stored version is 1,250 too (the listing page's
  version history then starts with "Price from … to 1,250").
- [ ] **Browser window 1280 px wide or more** (1280 × 800 is a good
  size): the side bar is shown from 896 px; below that it becomes a top
  bar with a menu.
- [ ] **Signed in as admin** at http://localhost:18080, in English. The
  script starts on the Home page and does not show sign-in.
- [ ] **Tabs open:** Home; the API's documentation page
  (http://localhost:18000/docs, **Authorize** with the admin account);
  a terminal in the project folder for one command in step 6.
- [ ] Have `docs/report/diagrams/architecture-phase2.png` ready to show.

## 1. What Phase 2 adds (0:00 – 1:00)

**Show:** the Home page: the question box, then scroll to "What is
stored". Then the architecture figure
(`docs/report/diagrams/architecture-phase2.png`).

**Say:** "Phase 2 answers questions about the 3,389 listings of three
Lebanese agencies, in English or Arabic, with citations to the source
pages. Track 1, GraphRAG. The Home page shows what is stored: listings,
passages, and a knowledge graph of 3,705 nodes. Four new worker pools
do all the model work as queued jobs, with the Phase 1 retries and
dead-letter list; the API never calls a model. When a page changes,
one transaction stores the new version and an index job, and only that
page is cut into chunks again, embedded, and read for graph facts.
Models are local, qwen3:8b and bge-m3 through Ollama: indexing cost 0
dollars and about five hours of this laptop."

**Time:** about 1 minute (115 words, no wait).

## 2. A single fact (1:00 – 1:50)

**Ask page**, switch **RAG**, all sites, type and press **Ask**:

> What is the yearly rent and the total area of the warehouse for rent
> in Fanar?

**Expect** (rehearsal: 12.4 s): "The yearly rent is US$65,000 and the
total area is 2400 m² [1]." Source [1]: PBM,
`https://pbm-leb.com/en/property/7916383`.

**Show:** click the citation chip **1**: the side panel opens with the
passage, the cited figures marked, and the listing's price, place and
type. Click **Open on the site**: the PBM page opens; point at the
price and the area.

**Say:** "Hybrid retrieval: the Phase 1 keyword search and vector
search, fused. The model may answer only from the sources it was given;
a citation to any other source is removed, and every figure must be in
the source cited next to it."

**Time:** about 50 s (12 s answer, 15 s for the panel and the site
page, 20 s said).

## 3. Multi-source (1:50 – 2:45)

**Ask page**, switch **RAG**:

> Compare the villas for rent in Batroun on PBM and on iSOLD: size,
> bedrooms and rent.

**Expect** (rehearsal: 19.0 s): the PBM villa, 500 m², 5 bedrooms,
US$42,000 a year [2]; the iSOLD villa, 300 m², 3 bedrooms, "600$/year"
[1]. One source from each site:
`https://pbm-leb.com/en/property/85445032` and
`https://www.isoldrealestate.com/real-estate/property/44278-villa-for-rent-batroun-town`.

**Show:** the two source cards under the answer, each with its site
badge.

**Say:** "Two sites, both cited. At most half the sources may come from
one site while another has hits, so a comparison sees both. The iSOLD
price is written per year on the site itself, which is surely a
monthly price; the answer keeps the site's own words."

**Time:** about 55 s (19 s answer, 35 s said and shown).

## 4. Multi-hop, RAG and GraphRAG side by side (2:45 – 4:25)

**Ask page**, switch **Both**:

> Which apartments are for rent near Notre Dame University (NDU), and
> what are their rents?

The two jobs run one after the other; the page shows which one is
waiting.

**Expect** (rehearsal: RAG 1.1 s, then GraphRAG 17.0 s):

- **RAG:** the card "The listings do not hold this", with "No listing
  is close enough to the question, so the model was not asked."
- **GraphRAG:** two apartments in Zouk Mosbeh, Keserwan, 750 USD a
  month [1] (iSOLD,
  `https://www.isoldrealestate.com/real-estate/property/48510-apartment-for-rent-zouk-mosbeh`)
  and 500 USD a month [2] (Confidence,
  `https://confidencerealestate.com/property/29862`).
- **The strip above them** (rehearsal jobs 33658 and 33659): RAG
  Refused, 0.6 s, 8 sources, 0 listings cited; GraphRAG Answered,
  16.3 s, 2 sources, 2 listings cited; "Only by GraphRAG (2)" with the
  two titles. Its seconds are each job's own time, so they are a little
  under the wait on the page.

**Show:** the strip; then, under the GraphRAG answer, "How the listings
were found": the path drawn (NDU, its `NEAR` edges, the two listings
kept), and **Open in the graph**.

**Say:** "Plain RAG refuses: no passage is close enough to the
question. Graph mode finds the landmark NDU in the question and walks
the graph: listings with a NEAR edge to NDU, then only those of the
type asked, apartments. Each NEAR edge was proposed by the model from
one sentence of a listing and validated: the landmark must be in our
checked list, and the sentence must be in the passage word for word.
The strip is counted by the page from the two stored results; no model
wrote it."

**Time:** about 1 min 40 s (18 s for both answers, 80 s said and
shown).

## 5. An unanswerable question (4:25 – 4:55)

**Ask page**, switch **RAG**:

> What is the rent of a 3-bedroom apartment in Tyre?

**Expect** (rehearsal: 2.1 s): "The listings do not hold this", with
"No listing is close enough to the question, so the model was not
asked.", and what to try (ask in GraphRAG).

**Say:** "No site lists Tyre. Retrieval finds nothing close enough, so
the model is not even asked. When the model itself says the listings
found do not hold the answer, that is a refusal too."

**Time:** about 30 s.

## 6. A changed page updates the answer (4:55 – 7:00)

On the test site's editable listing, because the real sites cannot be
changed on demand: "Apartment 1" in Hadath, USD 1,250 a month. The Ask
page's site filter lists only the three real sites, so this question
is sent from the API's documentation page and its answer opened on the
Ask page.

**API docs tab**, `POST /ask`, body:

```json
{"question": "What is the monthly rent of the apartment for rent in Hadath?", "mode": "rag", "site": "testsite_edit"}
```

It returns an `id`. Open `http://localhost:18080/ask?id=<id>`.

**Expect** (rehearsal: 6.2 s): "The monthly rent is USD 1,250 [1]",
citing `http://edit.testsite:8000/edit/item/1`.

**Change the page** (terminal):

```powershell
docker compose exec api python -c "import httpx; print(httpx.post('http://testsite:8000/__edit', params={'item': 1, 'rent': 1400}).json())"
```

**Crawl it again:** Dashboard, **Start a crawl**: site "Test site,
listings that change", mode **Incremental**, **Start**. The crawl
appears under "Last ten crawls" (rehearsal: completed in 4 to 9 s).

**Say:** "The site changes one listing's rent. The incremental crawl
reads the list page, sees that only this card changed, and fetches that
listing alone. Storing its new version adds an index job in the same
transaction: only this page is cut into chunks again and embedded, and
its old chunks are retired."

**Wait about 30 seconds** from the start of the crawl before asking
again, and use it to show the stored change: **Search** page, in the
filter column choose the site "Test site, listings that change", open
"Apartment 1", scroll to **Version history**: the newest version says
"Price from 1,250 to 1,400".

Then send the same `POST /ask` again in the API docs tab and open the
new `/ask?id=<id>`.

**Expect** (rehearsal: 6.2 s): "The monthly rent is USD 1,400 [1]".

**Time:** about 2 min 5 s (6 s and 6 s for the answers, 9 s crawl,
30 s wait filled by the Search page, 75 s said and shown).

**Why the wait matters.** In the rehearsal, the question asked 12 s
after the crawl ended was refused: the old passage had been retired
and the new one was not yet embedded (13 s between the two,
06:09:59 to 06:10:12). Asked 30 s after the crawl started, it answered
1,400; the same held on the way back to 1,250.

**After recording:** set the rent back to 1,250 and crawl again (the
two commands above, with `'rent': 1250`), so the next take starts from
the same state.

## 7. The graph view (7:00 – 8:00)

**Graph page:** type "NDU" (one result: the landmark), choose "Notre
Dame University - Louaize (NDU)", set **Show** to "Neighbours of
neighbours too". The neighbourhood is drawn: NDU in the middle with a
dark border, the two listings near it, their place, their type and
their sites, coloured by type (legend above the drawing).

**Show:** click the `NEAR` edge from "Apartment for Rent – Zouk Mosbeh
REF#BM124374" to NDU. The panel under the drawing shows `NEAR`, "read
by the model", the passage "2 Minutes away from NDU college", and the
listing with **Open the listing**. Then click the place node "Zouk
Mosbeh" to centre the graph on it, or switch to **As a list** to show
the same edges as text.

**Say:** "Seven node types and ten edge types, fixed before the code.
Fields Phase 1 already extracted become edges with no model; the model
adds only NEAR, IN_PROJECT and HAS_AMENITY, and every edge keeps the
version, the passage and the sentence it stands on, and through the
document its URL. When a page changes, its old evidence is removed, and
an edge no page supports any more is deleted."

**Time:** about 1 minute (graph drawn in 1 to 3 s).

## 8. The evaluation (8:00 – 9:40)

**Results page**, scrolled from the top: "What was measured", the
judge's score chart, "Retrieval, refusals and time", the multi-hop
card, "Re-ranker, off against on", "Link-table edges". If time allows,
open one question in "The questions, one by one".

**Say** (every figure is on the screen):

- "30 questions, checked against the pages: single fact, multi-source,
  multi-hop, listing and unanswerable, seven in Arabic. One local model
  wrote the answers and judged them, so the judge is likely too kind;
  two runs were also checked by hand."
- "By the judge, RAG scores 58% and GraphRAG, run 1, 65%. GraphRAG's
  Recall@5 is 95% against 82%, and it wrongly refused none of the 26
  answerable questions, where RAG refused four."
- "On multi-hop, GraphRAG did not win on 'fully correct': RAG 1 of 8,
  GraphRAG run 1 0 of 8, run 2 1 of 8. But of the listings it cites,
  17 of 21 are the expected ones in run 1, and 16 of 17 in run 2,
  against 9 of 25 for RAG. The judge marked its answers down for a
  detail left out; by hand, the multi-hop answers checked in run 1 are
  correct."
- "Two RAG runs of the same setting gave 58% and 60%, so one or two
  verdicts is noise."
- "The re-ranker raised Recall@5 from 85% to 88% and the judge's score
  from 60% to 63%. The job's steps took 61.4 seconds instead of 38.2,
  of which the re-ranking itself is 41.6 seconds on the CPU, so it
  stays off by default. The link-table edges changed nothing but
  time."

**Time:** about 1 min 40 s (190 words, with scrolling).

## 9. End (9:40 – 10:00)

**Say:** "Everything is in the repository: the questions with their
results in eval/results, the ontology in graph/ontology.md, the prompt
templates in prompts/, the report, and a database dump attached to the
release."

**Time:** about 20 s.

## Total

About 10 minutes: 1:00 + 0:50 + 0:55 + 1:40 + 0:30 + 2:05 + 1:00 +
1:40 + 0:20 = 10:00. The model waits in it add up to about 1 minute
(12 + 19 + 18 + 2 + 6 + 6 s, plus the 30 s wait in step 6, which the
Search page fills). If it runs long, shorten step 1 to the Home page
alone and step 8 to its first three points.
