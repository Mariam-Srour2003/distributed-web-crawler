# Graph extraction: the trial before the long run (P16)

Run on `lr-dev` on 2026-12-08, 23:04 to 23:14 (UTC+02:00), with
`qwen3:8b` on the host's Ollama, through `extract` jobs on
`worker-extract`. The ontology is `graph/ontology.md`; the prompt is
`prompts/extract.v1.md`; the seed is `graph/landmarks.yaml` (59
entries, not yet checked by Mariam).

The long run has **not** been started.

## 1. What was run

- **Prefilter:** 1,093 of the 5,217 active `large` chunks pass it: 214
  name a seed entry, the others hold a word of place or distance
  ("near", "minutes", "tower", "بالقرب"). They belong to 894 of the
  3,389 listings. The P12 spike counted 706 with an earlier word list
  and no seed; the list is longer now and has Arabic words.
- **The 50 chunks** were chosen by a rule fixed before the run: the
  prefiltered chunks in the order of their content hash, the first 25
  that name a seed entry and the first 25 that do not
  (`crawler graph extract --limit 50`).
- Every model edge and every reject was then read by Claude against
  the chunk's text (`crawler graph read`).

## 2. Results on the 50 chunks

| | |
|---|---|
| Answers that were valid JSON of the asked shape | **50 of 50** (100%), all on the first call |
| Facts the model proposed | 95 |
| Facts kept as edges | 44 (`NEAR` 20, `HAS_AMENITY` 24, `IN_PROJECT` 0) |
| Facts rejected, each stored with its reason | 51 |
| **Edges right when read** | **41 of 44 (93%)**: `NEAR` 20 of 20, `HAS_AMENITY` 21 of 24 |
| Seconds per chunk (model time) | mean **12.0**, median 7.7, longest 52.7 |
| Wall time for the 50 | 608 s, one worker |
| Tokens | 43,478 in, 4,750 out |

"Right" means: the chunk says this of the listing, and the evidence
passage is where it says it.

**The three wrong edges**, all `HAS_AMENITY`:

| Listing | Edge | Evidence given | Why it is wrong |
|---|---|---|---|
| Confidence 4436 | air conditioning | "Thoughtfully designed with contemporary finishes" | the text names no air conditioning |
| Confidence 4777 | elevator | "The property consists of 5 floors in total…" | floors, not an elevator |
| Confidence 4777 | parking | "A public parking area directly opposite the property…" | a public car park near the building, not the listing's own |

**A fault in a property, not in an edge:** 4 of the 20 `NEAR` edges
carried a distance the chunk does not give: "walking distance" three
times (Spinneys Jnah twice, Beirut Souks) and "near" once for an Arabic
passage. The edges themselves are right.

**Rejects, by reason:**

| Reason | Count | What they were |
|---|---|---|
| `landmark_not_in_seed` | 33 | 27 general words or places (a highway 10 times, "restaurants", "main road", "Broumana", "Downtown"); 6 proper names the seed does not have (section 4) |
| `amenity_not_in_vocabulary` | 6 | "all amenities" 3 times, "all expenses included", "laundry room", "24/7 elevator" |
| `evidence_not_in_chunk` | 3 | passages the model stitched from two lines or reworded |
| `wrong_endpoint` | 3 | a `NEAR` edge to a project, an amenity edge to a landmark, a project edge to a road |
| `project_not_in_seed` | 2 | "central Jounieh", "luxurious tower" |
| `is_the_place` | 2 | PBM's neighbourhood "Hotel Dieu" |
| `name_not_in_evidence` | 2 | a landmark of the seed, with a sentence that does not name it |

Two rejects threw away a true fact: "24/7 elevator" (not a synonym
then) and a generator whose evidence joined two lines of a list
("Services - Engine generator" for "Services - Lift - Engine
generator"). The other 49 were right to refuse.

**What was not measured:** recall, that is, the facts a chunk holds and
the model did not give. That needs a hand-labelled set; the comparison
of P18 measures the graph by its answers instead.

## 3. Two rules added after the reading

Both are checks on the model's answer, with no model call. The answers
are cached in `kg_extractions`, so the rules were applied to the same
50 answers again (`--generation 1`: 50 jobs, 3.7 s in all, 0 model
calls).

1. **A distance is kept only in the chunk's own words.** Otherwise the
   edge stays and its distance is empty.
2. **The evidence of an amenity must say the amenity**, by its name or
   a synonym, as whole words, in English or Arabic
   (`name_not_in_evidence`). Synonyms the trial showed missing were
   added: "24/7 elevator", "electricity 24/24", "كونسيرج", "موقفان",
   "parking spaces" and a few more.

| On the same 50 chunks | As run | With the two rules |
|---|---|---|
| Edges | 44 | 43 (`NEAR` 20, `HAS_AMENITY` 23) |
| Edges right when read | 41 (93%) | **42 (98%)** |
| Distances the chunk does not give | 4 | 0 |
| Rejects | 51 | 52 |

The edge still wrong is the public car park of Confidence 4777: the
sentence does say "parking", and no rule here reads whose it is.

These numbers come from the 50 chunks the rules were written on, so
they flatter the rules. Twelve more chunks, read for section 5 and not
used to write any rule, gave 20 edges with the rules, 19 of them right;
the wrong one is "internet" for "Wifi and the generator (NOT included
in the rent)". Before the rules those twelve had 26 edges, among them
five amenities of one listing given with the single sentence "New
building with all amenities around": that case is what rule 2 is for.
Over the 62 chunks: 63 edges, 61 right (97%).

## 4. Names the model found that the seed does not have

For Mariam's check of the seed. Each was rejected, as the rule says;
none is in the graph.

| Name in the text | Listing | Kind |
|---|---|---|
| Sanayeh Garden | Confidence 4994 | park |
| Beirut Port | iSOLD 629 | port |
| Beirut International Airport | iSOLD 629 | airport |
| Spinney's (Dbayeh, Waterfront City) | iSOLD 699 | supermarket |
| Aqua Marina 2 (Tabarja) | Confidence 13365 | resort, given as a landmark |
| Kaslik "Samaya" | iSOLD 272 | not identified |
| Armenia Street (Mar Mikhael) | iSOLD 2244 | street |

After the full run this list is complete and can be ranked by how many
listings name each one.

## 5. Stopping and starting

Tested on twelve further chunks (`--limit 62`), same evening.

| Action | What happened |
|---|---|
| `docker compose stop worker-extract` while a job was in progress | the worker finished its model call first (22 s; the stop grace is 2 minutes), the job ended `done`; the 11 others stayed `queued` |
| `docker compose start worker-extract` | the next job was taken 1 s after the worker was ready |
| `docker compose kill worker-extract` in the middle of a model call | the job stayed `in_progress`; after `start`, it was run again from its beginning and ended `done` 35 s after the kill |
| At the end | 12 of 12 jobs `done`; one row in `kg_extractions` per chunk (62 rows, 62 different texts) |

A killed call's answer is lost, so that chunk costs one more call: at
most one chunk of work per stop.

## 6. What the full run would cost

- 1,093 prefiltered chunks, 62 already answered: **1,031 to read**.
- At 12.0 s (the 50) to 13.6 s (all 62) per chunk on one worker:
  **3.4 to 3.9 hours**. The time follows the number of facts in the
  answer; the longest chunk took 52.7 s.
- Nothing paid, no download: the model is the local one.
- Rules can still be changed after the run without a model call, as in
  section 3. A new prompt would mean a new run.

## 7. Limits

- **Amenities are read only where a chunk passed the prefilter.** The
  prefilter looks for words of place and distance, not for amenities.
  3,064 other chunks, of 1,922 other listings, name an amenity of the
  vocabulary and are not read. Reading them all would be about 11
  hours. Of those chunks, 84 belong to the 165 listings that name a
  seed entry.
- **Whose amenity it is** is not checked (the public car park).
- **"Not included"** next to an amenity is left to the model, which
  got it wrong once in 62 chunks.
- **`IN_PROJECT`** did not appear in the trial: none of the 62 chunks
  named a project of the seed. The scenarios cover the rule; the real
  model has not shown it yet.
- The trial's judge of "right" is Claude, the author of the rules.
