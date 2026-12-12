# Video script — Phase 2 (at most 10 minutes)

The video shows what the brief names: a single-fact, a multi-source
and a multi-hop question with working citations, an unanswerable
question refused, a changed page updating the answer, the graph view
with an edge's sources, and the evaluation results.

**Rehearsed once on `lr-dev` on 2026-12-11** (Claude, through the same
API calls the pages make; the times below are from that rehearsal).
The clicks in the UI itself were not rehearsed, because `lr-dev` uses
Mariam's own sign-in. Answers can differ in wording from one run to
the next; the figures and the cited listings were the ones given here.

## Before recording

- `lr-dev` running, Ollama up on the host. Warm the models with one
  question first (the first answer after a pause took 36 s; later ones
  6 to 20 s).
- Sign in to the UI (`lr-dev`: http://localhost:18080) as admin.
- Index the test site, for step 6, on the crawl worker only (in the
  `lr-dev` environment; it leaves the database container alone):

```powershell
$env:INDEX_TEST_SITES = "true"; docker compose up -d --no-deps worker
```

- Open three tabs: the Ask page, the graph page, and the API's
  documentation page (`lr-dev`: http://localhost:18000/docs, then
  **Authorize** with the admin account).
- Have `docs/report/report.md` open at section 14.

## 1. What Phase 2 adds (0:00 – 1:00)

**Show:** report figure 6 (`docs/report/diagrams/architecture-phase2.png`),
then figure 7 (`url-to-answer.png`).

**Say:** "Phase 2 answers questions about the 3,389 listings, in
English or Arabic, with citations to the source pages. Track 1,
GraphRAG. Four new worker pools do all the model work as queued jobs,
with the Phase 1 retries and dead-letter list; the API never calls a
model. When a page changes, one transaction stores the new version and
an index job; only that page is cut into chunks again, embedded, and
read for graph facts. Models are local: qwen3:8b and bge-m3 through
Ollama, so indexing cost 0 dollars and about five hours of this
laptop."

## 2. A single fact (1:00 – 2:00)

**Ask page**, mode RAG, all sites:

> What is the yearly rent and the total area of the warehouse for rent
> in Fanar?

**Expect** (rehearsal: 36 s, first question): "The yearly rent is
US$65,000 and the total area is 2400 m² [1]." Citation [1]: PBM,
`https://pbm-leb.com/en/property/7916383`.

**Show:** click [1]; the source page opens; point at the price and the
area.

**Say:** "Hybrid retrieval: the Phase 1 keyword search and vector
search, fused. The model may answer only from the sources it was
given; a citation to any other source is removed, and every figure
must be in the source cited next to it."

## 3. Multi-source (2:00 – 3:00)

**Ask page**, mode RAG:

> Compare the villas for rent in Batroun on PBM and on iSOLD: size,
> bedrooms and rent.

**Expect** (rehearsal: 17 s): the PBM villa, 500 m², 5 bedrooms,
US$42,000 a year [PBM]; the iSOLD villa, 300 m², 3 bedrooms, "600$/year"
[iSOLD]. Two citations, one per site:
`https://pbm-leb.com/en/property/85445032` and
`https://www.isoldrealestate.com/real-estate/property/44278-villa-for-rent-batroun-town`.

**Say:** "Two sites, both cited. At most half the sources may come
from one site while another has hits, so a comparison sees both. The
iSOLD price is written per year on the site itself, which is surely a
monthly price; the answer keeps the site's own words."

## 4. Multi-hop, RAG against GraphRAG (3:00 – 4:45)

**Ask page**, mode RAG first:

> Which apartments are for rent near Notre Dame University (NDU), and
> what are their rents?

**Expect** (rehearsal: 2.8 s): "No answer" with "No listing is close
enough to the question, so the model was not asked." (In the
evaluation runs its best vector distance was 0.4474, over the limit of
0.38.)

**Say:** "Plain RAG refuses: no chunk is close enough to the question."

**Same question, mode GraphRAG.**

**Expect** (rehearsal: 16 s): two apartments in Zouk Mosbeh, 750 USD
a month [iSOLD, `.../48510-apartment-for-rent-zouk-mosbeh`] and 500
USD a month [Confidence, `https://confidencerealestate.com/property/29862`],
and the path the walk took: NDU → `NEAR` → 2 listings, then
`OF_TYPE` apartment, "2 of the 2 listings reached are of the type the
question names".

**Say:** "Graph mode finds the landmark NDU in the question and walks
the graph: listings with a NEAR edge to NDU, then only those of the
type asked, apartments. Their place and rent come from their fields. Each NEAR edge was proposed by the model from one
sentence of a listing and validated: the landmark must be in our
checked list and the sentence must be in the chunk word for word. The
answer cites those listings, and the API returns the subgraph it used."

## 5. An unanswerable question (4:45 – 5:15)

**Ask page**, mode RAG:

> What is the rent of a 3-bedroom apartment in Tyre?

**Expect** (rehearsal: 1.1 s): "No answer" with "No listing is close
enough to the question, so the model was not asked."

**Say:** "No site lists Tyre. Retrieval finds nothing close enough, so
the model is not even asked. When the model itself says the listings
found do not hold the answer, that is shown as a refusal too."

## 6. A changed page updates the answer (5:15 – 7:15)

On the test site's editable listing, because the real sites cannot be
changed on demand. "Apartment 1" in Hadath; the rehearsal ended with
its rent at 1,250 a month.

**API docs tab**, `POST /ask`, body:

```json
{"question": "What is the monthly rent of the apartment for rent in Hadath?", "mode": "rag", "site": "testsite_edit"}
```

then `GET /ask/{id}` with the id it returns.

**Expect** (rehearsal: 6 to 19 s): "The monthly rent is USD 1,250 [1]",
citing `http://edit.testsite:8000/edit/item/1`.

**Change the page and crawl it again** (terminal):

```powershell
docker compose exec api python -c "import httpx; print(httpx.post('http://testsite:8000/__edit', params={'item': 1, 'rent': 1400}).json())"
```

```powershell
docker compose exec api python -m crawler.cli crawl start testsite_edit --mode incremental
```

**Say:** "The site changes one listing's rent. The incremental crawl
reads the list page, sees that only this card changed, and fetches
that listing alone. Storing its new version adds an index job in the
same transaction: only this page is cut into chunks again and
embedded, and its old chunks are retired."

Wait about 10 seconds (rehearsal: the new chunks were active about 5 s
after the crawl was started), then ask the same question again in the
API docs tab.

**Expect:** "The monthly rent is USD 1,400 [1]".

**Show:** the Search page, site "Test site, listings that change",
open "Apartment 1", scroll to the version history: the new version
next to the old ones.

## 7. The graph view (7:15 – 8:15)

**Graph page:** search "NDU" (one result: the landmark), choose
"Notre Dame University - Louaize (NDU)", depth "Neighbours of
neighbours too". The page opens on the "As a graph" tab: NDU in the
middle with a dark border, its neighbours around it, coloured by type
(legend above the drawing).

**Expect** (rehearsal by API on 2026-12-12: 4 nodes and 3 edges at
depth 1; 7 nodes and 9 edges at depth 2; nothing capped).

**Show:** click the NEAR edge from the Zouk Mosbeh apartment (iSOLD)
to NDU. The panel under the drawing shows `NEAR`, "read by the
model", and its sources: two passages of that listing, "PRIME
RESIDENTIAL AREA NEAR NDU UNIVERSITY" and "easy access to the
highway, schools, NDU UNIVERSITY", each with the source URL. Then
click the apartment node: "Open the listing" and "Centre the graph
here". Optionally switch to "As a list" to show the same edges as
text.

**Say:** "Seven node types and ten edge types, fixed before the code.
Fields Phase 1 already extracted become edges with no model; the model
adds only NEAR, IN_PROJECT and HAS_AMENITY, and every edge keeps the
version, the chunk and the sentence it stands on, and through the
document its URL. When a page
changes, its old evidence is removed and an edge no page supports any
more is deleted."

## 8. The evaluation (8:15 – 9:40)

**Show:** report section 14, the comparison table, then section 16.

**Say** (figures from the report):

- "30 questions, checked against the pages: single fact, multi-source,
  multi-hop, listing and unanswerable, seven in Arabic."
- "By the judge, RAG scores 58% and GraphRAG 65%. GraphRAG's Recall@5
  is 95% against 82%, and it wrongly refused no answerable question,
  where RAG refused four."
- "On multi-hop, GraphRAG did not win on 'correct': one of eight
  either way. But of the listings it cites, 94% are the expected ones,
  against 36% for RAG; by hand, its three multi-hop answers in the
  checked ten are correct. The judge is the same model that wrote the
  answers, and it marked them down for a detail left out."
- "Two runs of the same setting gave 58% and 60%, so one or two
  verdicts is noise."
- "The re-ranker raised Recall@5 from 85% to 88% and the judge's score
  from 60% to 63%, for about 40 seconds more per question on the CPU;
  it stays off by default. The link-table edges changed nothing but
  time."

## 9. End (9:40 – 10:00)

**Say:** "Everything is in the repository: the questions with their
results in eval/results, the ontology in graph/ontology.md, the prompt
templates in prompts/, the report, and a database dump."

## Total

About 10 minutes. If it runs long, shorten step 1 to figure 7 alone
and step 8 to its first three points.
