# Graph extraction: the trial, the long run and the reading (P16)

Sections 1 to 7 are the trial, run on `lr-dev` on 2026-12-08, 23:04
to 23:14 (UTC+02:00), with `qwen3:8b` on the host's Ollama, through
`extract` jobs on `worker-extract`. They are left as written that
evening, when the seed (59 entries) was not yet checked and the long
run not started. Sections 8 to 12 are the long run of 2026-12-09, with
the seed as Mariam's check left it (52 right, 7 fixed, D-110). The
ontology is `graph/ontology.md`; the prompt is `prompts/extract.v1.md`;
the seed is `graph/landmarks.yaml`.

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

## 7. Limits seen in the trial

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

## 8. The long run (2026-12-09)

Started at 13:41 and ended at 18:15 (Asia/Beirut), on the local model
`qwen3:8b`, one extract worker, nothing paid.

| | |
|---|---|
| Chunks (one job each) | 1,178, of 895 listings: the 1,093 of the prefilter and the 84 amenity chunks of listings that name a seed entry make 1,177; the run had one more, which I did not trace |
| Done | 1,178 |
| Failed for good | 0 |
| Dead-lettered | 0 |
| Done with no usable answer | 1 (chunk 10873: the answer was not valid JSON twice, 227 s; counted as `invalid_output`, no fact) |
| Wall time | 4 h 34 min |
| Time inside the jobs | 4.48 h; 13.7 s per chunk on average, 227 s the longest |
| Model calls logged | 1,112 (the 62 chunks of the trial were answered from the cache) |

What went wrong during the run, in order:

1. **Postgres was recreated at 15:01.** Not by the run: I rebuilt the
   API image with `docker compose up -d --build` to try the graph mode,
   and Compose recreated the database container with it. The shutdown
   was clean, the volume was kept (3,403 listings before and after) and
   the worker took the next job when the database was back. Since then
   no image of `lr-dev` is rebuilt while a run is going.
2. **One job went round three times** (chunk 13110, about 11 minutes
   lost). The sweeper gave a job 150 s before it took it back, and this
   chunk needs about 215 s, so the job was handed out again while the
   worker was still on it, and each finished answer was thrown away
   ("lock lost"). Fixed during the run: an extract job now has its own
   limit in the sweeper (`extract_hard_time_limit_seconds` + 30 s,
   commit `c393edf`, with a unit test). The job then ended in 205 s.
3. **One more answer was thrown away** at 15:33 (job 31338, 77 s),
   around the time the scheduler was restarted to load that fix. The
   job was run again and ended `done`.

**Edges made by the model**, after validation:

| Edge | Edges | Listings | Targets |
|---|---|---|---|
| `HAS_AMENITY` | 634 | 211 | 22 amenities |
| `NEAR` | 124 | 111 | 45 of the 46 landmarks |
| `IN_PROJECT` | 2 | 2 | 2 of the 13 projects |

**Items the validation refused**, by reason (1,715 in all):

| Reason | Items | Listings |
|---|---|---|
| `landmark_not_in_seed` | 1,054 | 704 |
| `amenity_not_in_vocabulary` | 249 | 129 |
| `name_not_in_evidence` | 165 | 96 |
| `evidence_not_in_chunk` | 101 | 42 |
| `wrong_endpoint` | 53 | 35 |
| `project_not_in_seed` | 48 | 45 |
| `duplicate` | 31 | 22 |
| `is_the_place` | 9 | 9 |
| `bad_item` | 2 | 1 |
| `wrong_place` | 2 | 2 |
| `invalid_output` (a whole answer) | 1 | 1 |

Most refusals are names the seed does not hold: streets, highways,
general words ("all amenities"), plain places, and real landmarks the
seed lacks. Section 12 sorts them.

## 9. What the seven seed fixes changed

Measured by `scripts/seed_fix_effect.py` on the stored answers, with
no model call: every answer is validated with the seed as it is and
with the seed in which one entry is put back to what it was at
`b037bb8`. 760 model edges with the seed as it is.

| Entry | Fix | Edges added | Edges removed |
|---|---|---|---|
| `boulevard-heights` | place Tripoli -> Baouchriye, Metn | 0 | 0 (its `PROJECT_IN` edge now ends at Baouchriye) |
| `le-mall-sin-el-fil` | read only in Sin El Fil and Horsh Tabet | 0 | 0 |
| `grand-lycee` | read only in Beirut | 0 | 0 |
| `saint-george-hospital` | read only in Beirut | 0 | 0 |
| `eastwood-college` | read only in Metn | 0 | 0 |
| `aqua-marina` | names "AquaMarina", "Aqua Marina 2" | 0 | 0 |
| `raouche-rock` | names "Raouche Rocks", "Rouche rocks" | 1 (listing 4583) | 0 |

So the fixes changed one edge. The four "read only in" fixes removed
nothing because no listing outside those places named the entry in
this crawl: they guard against a case that did not occur. The Aqua
Marina names added nothing for another reason, the fault of section
11.

## 10. The fresh reading

The rule was fixed and committed (`d557827`) while the run was going,
before any of these edges existed to be seen: per edge type, the model
edges that have no evidence from the trial's 62 chunks, in the order of
a hash of (type, listing, target), the first 20
(`src/crawler/graph/reading.py`, decision D-116). The file is
`graph/reading-edges.md`, with each edge's evidence and the text
around it. **The reader was Claude**, not Mariam; her marks replace
mine if she changes one.

| Edge | Model edges outside the trial | Read | Right | Wrong | Mention, not nearness | Share right |
|---|---|---|---|---|---|---|
| `NEAR` | 96 | 20 | 20 | 0 | 0 | 100 % |
| `HAS_AMENITY` | 599 | 20 | 19 | 1 | 0 | 95 % |
| `IN_PROJECT` | 2 | 2 (all there are) | 2 | 0 | n/a | 2 of 2 |

- The wrong `HAS_AMENITY`: listing 2258, "Heating systems
  (Installation)". The text says the pipes are there, not the heating.
  Read strictly, it is wrong.
- Neither of the two known faults (a public car park counted as
  parking; "not included" next to an amenity) is among the 20. They
  stay named limits: I found no rule without a model call that removes
  them and loses no true edge.
- With 20 edges a share of 100 % says little more than "under about
  14 % wrong" (the 95 % upper bound when 0 of 20 are wrong).
- `IN_PROJECT`: two edges are all the model produced, so its first
  number rests on two edges. Why there are so few is section 11.

No rule was written from these edges.

**A mention is not nearness: the two named listings.**

- Confidence 4965 ("perfect for LAU students"): the model made
  `NEAR lau-byblos` with distance "5 minutes", from another sentence
  of the page: "Location: Jbeil, 5 minutes from LAU". The edge is
  right, and it does not rest on the students sentence.
- Confidence 13689 ("NDU highway"): the model made `NEAR ndu` with
  distance "on the main road", from "Located in Zouk Mosbeh, NDU
  highway". This is a mention, not nearness: the highway is named
  after the university and is several kilometres long. **The edge is
  wrong and is in the graph.**

Neither is among the 20 (the rule did not choose them), so the count
of mentions in the reading is 0 of 20. Outside the measure, I looked
through the evidence of all 124 `NEAR` edges once for the same thing:
13689 is the only one where the landmark is only part of a road's
name. Seven more say the property is *in* the thing or in the area
named after it ("located in Beirut Souks", "the Spinneys area of
Jnah", "in the heart of Batroun souks"), which I count as right for a
question about nearness. This look is not a measurement.

**Is it worth a rule?** One edge of 124 is not, in my view. A rule
such as "refuse a `NEAR` whose evidence has the landmark directly
before highway/road/street" needs no model call, but it would be
written from one case, and by your condition it would have to be
judged on other chunks. It is question 3 of Stop 2.

## 11. A fault found while listing the refused names: projects called landmarks

Not from the 60. The model must say whether a named thing is a
Landmark (then the edge is `NEAR`) or a Project (`IN_PROJECT`), and
the validation takes an entry of the seed only under the type the
model gave. For the projects of the seed the model mostly says
Landmark:

| Seed project | Listings refused for the type | Example |
|---|---|---|
| `aqua-marina` | 3 | "located in Aqua Marina, Tabarja" |
| `samaya` | 3 | "Furnished Chalet For Rent In Samaya kaslik" |
| `zaarour-club` | 2 | "less then 1 minute walking from Zaarour club Ski Station" |
| `boulevard-heights` | 1 | "one of the area's finest commercial centres, Boulevard Heights" |
| `malibu-bay` | 1 | "Pool & Beach Access/Malibu Bay Resort" |
| `qubic-center` | 1 | "office for rent in Horech Tabet /Qubic square center" |

Eleven listings had an item refused this way. One of them (13263,
Zaarour Club) got its edge from another item of the same answer, so
ten listings are without an edge they should have, against two
`IN_PROJECT` edges made. The reverse happened twice (a landmark called a project), and
both of those refusals were right ("Jounieh City Center" is not City
Centre Beirut).

A rule with no model call is possible: when the name is a project of
the seed and the model said Landmark, make the edge `IN_PROJECT` if
the evidence says in/at/of the project, and `NEAR`-like wording
("1 minute walking from Zaarour club Ski Station") stays refused,
because the ontology has no `NEAR` to a project. It was **not
written**: it is a new rule, and it would be judged on these same
eleven cases, which I have now seen. It is question 2 of Stop 2.

## 12. The names the seed lacks (second check file)

`graph/check-landmarks-2.md`, written by `crawler graph lacking`. 527
different names were refused as not in the seed:

| | Names |
|---|---|
| Listed for marking, ranked by the number of listings | 139 |
| Left out: plain place names | 189 |
| Left out: general words | 186 |
| Left out: in the seed already, under the other type (section 11) | 13 |

The rule that leaves a name out: nothing is left of it after taking
away every place the graph knows (any spelling) and the general words
of `GENERAL` in `src/crawler/graph/lacking.py`. The names left out are
at the end of the file with their counts, so the rule can be checked.
The word list was written twice, both times before any name was
marked: once on the partial run, and once after the full run, when the
list still held "prime location", "everything", "students" and the
like. That second pass is my judgement of what a general word is; it
is in the code under its own name with its date.

What the list still holds that is not a landmark: spellings of places
the graph does not know as such ("Adma", "Burj Hamoud", "Gemayze",
"Ashrafieh"), streets and highways with a proper name, and Arabic
names of entries the seed has only in Latin letters ("فندق كومودور",
"نادي زعرور", "ايه بي سي", "بيروت سوكس"). The last group shows that
the seed needs Arabic names, which is not done here. Nothing from the
list enters the seed before it is marked.

## 13. After Mariam's checks (2026-12-10): the seed, two rules, no model call

**Undone for 35 hours, and applied again (entry #82).** The counts below
held on `lr-dev` from 22:16 UTC on 2026-12-09 until 00:11 UTC on
2026-12-10, when the `migrate` container started again with an image
built before the check: its `graph seed` loaded the old seed file and
removed the 19 new entries with their edges, and the old Arabic names
file removed the 31 new names. Mariam found it on 2026-12-11 (46
landmarks, 13 projects, `NEAR` 125, `IN_PROJECT` 10). The `migrate`
image was rebuilt and run on 2026-12-11 at 10:50 UTC, and `graph
reapply` gave, on `lr-dev`: 61 landmarks and 17 projects; `NEAR` 125
to 147; `IN_PROJECT` 10 to 15 (5 by the model's own label, 10 by the
project rule); `HAS_AMENITY` 634; 1,670 rejects, by the same reasons as
below; 41 chunks not read. The same numbers as on 2026-12-09. Decision
D-125 says how it is kept from happening again.

Mariam marked the four check files (prompt log entry #81). Each was
compared with the listings and with what is known of the places, with
a helper, and she went through the marks. The files are committed as
marked (739f3a7).

| File | Result |
|---|---|
| `graph/check-merges.md` | 18 right, 2 wrong (merges 108 and 109, both `same_property`) of 20 |
| `graph/check-place-names.md` | 246 names right; a second spelling for Assia; 31 names written in for localities that had none (Dbayeh 83 listings, Zalka 74, Jal El Dib 66, ...); the "Other in ..." rows and four she does not know stay empty |
| `graph/check-landmarks-2.md` | 31 to add to the seed, 108 to leave out |
| `eval/results/graph-large-d937523658/hand-check.md` | 8 correct, 2 partly correct, none wrong (`evaluation.md`) |

**What entered the seed.** By the notes of the file, the 31 are 19 new
entries, 8 other names of entries the seed had, and 4 second spellings
of new entries (D-122). The seed has 78 entries now: 61 landmarks and
17 projects. `config/place-names-ar.yaml` has 277 localities with an
Arabic name (246 + 31).

**Applied to the cached answers** with `crawler graph reapply`: every
one of the 1,178 answers the model gave in the long run is validated
again with the new seed and the two new rules, and what it gives is
stored. No model was called.

| Model edges | Before | After | Change |
|---|---|---|---|
| `NEAR` | 124 | 147 | 24 added by the new names; 1 removed by the road rule |
| `IN_PROJECT` | 2 | 15 | 3 added by the new names; 10 by the project rule |
| `HAS_AMENITY` | 634 | 634 | – |

So the new names add **27 edges** by themselves (24 `NEAR`, 3
`IN_PROJECT`), and 3 of the project rule's 10 edges exist only because
their project is new in the seed (Holiday Beach twice, Siwar).

Rejects after it, 1,670 (1,715 before): `landmark_not_in_seed` 1,005,
`amenity_not_in_vocabulary` 249, `name_not_in_evidence` 166,
`evidence_not_in_chunk` 101, `wrong_endpoint` 51,
`project_not_in_seed` 45, `duplicate` 32, `is_the_place` 14,
`road_name` 2, `bad_item` 2, `wrong_place` 2, `invalid_output` 1.

**Not read.** 41 chunks now pass the prefilter because they name one
of the new entries, and the model has never read them. They are
counted by `graph reapply` and left: reading them is a model run
(about ten minutes at 13.7 s a chunk) that was not asked for.

## 14. The road rule (D-119)

A `NEAR` is refused (`road_name`) when the landmark's name stands in
the evidence only as part of a road's name: followed directly by
highway, hwy, autostrade, road or street, or by their Arabic words; in
Arabic also when the word stands before the name.

It refused 2 facts and removed 1 edge. Both were read:

| Listing | Evidence | Before | Reading |
|---|---|---|---|
| Confidence 13689 | "Located in Zouk Mosbeh, NDU highway this office is 60sqm ..." | a `NEAR` edge to NDU | right to remove: the known fault of section 10 |
| Confidence 4465 | "Just seconds from the Port of Beirut highway" | no edge (the port was not in the seed) | right to refuse; the listing keeps a `NEAR` to the port from "directly facing Port of Beirut" |

The Arabic "word before the name" part removed nothing.

## 15. The project rule (D-120)

A fact whose name is a project of the seed, given by the model with
`NEAR` or as a `Landmark`, becomes `IN_PROJECT` when the evidence says
the listing is in the project: a word of being in before the name, no
word of nearness between them. The edge carries `rule: project_in`.

10 edges, on 10 listings. Every one was read, from its evidence:

| Listing | Project | Evidence | Right |
|---|---|---|---|
| iSOLD 1130 | Damac Tower | "for rent in Down town/Damac Tower" | yes |
| Confidence 13143 | Malibu Bay | "located in Malibu Bay Resort" | yes |
| Confidence 13242 | Aqua Marina | "located in Aqua Marina, Tabarja" | yes |
| iSOLD 639 | Aqua Marina | "for rent in Aquamarina 2 / Tabarja" | yes |
| Confidence 13261 | Holiday Beach | "Furnished Chalet For Rent In holiday beach zouk mosbeh" | yes |
| Confidence 4588 | Holiday Beach | "في منتجع هوليداي بيتش زوق مصبح" | yes |
| Confidence 13727 | Samaya | "Furnished Chalet For Rent In Samaya kaslik" | yes |
| Confidence 13729 | Siwar | "Chalet FOR RENT in siwar resort zouk mosbeh" | yes |
| iSOLD 1394 | Qubic Center | "office for rent in Horech Tabet /Qubic square center" | yes |
| Confidence 4705 | Boulevard Heights | "located in one of the area's finest commercial centres, Boulevard Heights" | yes |

**10 of 10 right, and that is not a fair measure.** Claude had seen
all ten before writing the rule: seven in the list of refused facts of
section 11, three in the examples of the second seed check. The reader
was Claude, and read the evidence, not the pages. A fair measure needs
chunks from a later crawl.

What the rule does not reach, of the cases of section 11: Confidence
4714 ("Samaya Beach Resort,kaslik,keserouan": no word of being in),
Confidence 13744 ("less then 1 minute walking from Zaarour club Ski
Station": nearness to a project, which the ontology does not have),
iSOLD 272 (the evidence is the word "Location"). On `lr-dev`, "Which
chalets are for rent in Samaya in Kaslik?" is now answered with the one
chalet that has the edge (Confidence 13727), not with seven chalets of
Kaslik; the chalets whose page names Samaya without "in" are missed.

## 16. `same_property` after reading all 16 (D-118)

The sample of 20 merges had 7 `same_property`, 2 of them wrong, so
Mariam read all 16:

| Her reading | Merges |
|---|---|
| One property | 107, 115, 116, 118, 119, 120, 121 (7) |
| Two properties | 108, 109, 114 (3) |
| The texts do not tell | 110, 111, 112, 113, 117, 122 (6) |

**The rule's precision as it was: 7 right, 3 wrong, 6 undecided of
16.** The three wrong ones are undone by hand and are never made
again.

The rule then got one more condition: no stated field may disagree
(bedrooms, bathrooms, furnished, floor) when both pages give it.

| | Merges |
|---|---|
| Kept by the new condition | 11 of 16: 107, 109, 110, 111, 112, 113, 115, 116, 117, 118, 119 |
| Of the three wrong, caught | 108 (4 bathrooms against 5), 114 (3 against 4) |
| Of the three wrong, not caught | 109: both pages say 1 bedroom and 1 bathroom; the studio near LAU and the flat with the sea-view balcony differ only in their texts |
| Ended although read as one property | 120, 121: Confidence 13515 says 3 bathrooms, the PBM and iSOLD pages say 4 |
| Ended, undecided | 122 |

Active now: 10 (the 11 less 109). The condition was written after all
16 were read, so its result on them is not a fair measure of it. It
also shows what a rule on fields costs: two pairs Mariam read as one
property are no longer joined, because one site counts a bathroom
less. An answer never states such a pair as a fact: "probably the same
property (same place, type, area and rent)".

Merges after the resolver ran again: `same_listing` 106, `same_name`
18, `same_property` 10.

## 17. Samaya: the recall of the project edges (2026-12-11, entry #82)

On `lr-dev`, "Which chalets are for rent in Samaya in Kaslik?" is
answered with one chalet. Five listings name Samaya; one has an
`IN_PROJECT` edge. Each was traced through the prefilter, the model's
cached answer and the validation, with the seed and the rules of
2026-12-11 (`graph reapply` above). **All five chunks passed the
prefilter and were read by the model**: no miss is the prefilter's.

| Listing | What its text says | What the model gave | Result |
|---|---|---|---|
| Confidence 13727 | "Furnished Chalet For Rent In Samaya kaslik" | `NEAR` the landmark "Samaya kaslik", evidence that sentence | `IN_PROJECT` samaya by the project rule (D-120): a name of the project, given as a landmark, after "in" |
| Confidence 13725 | "Furnished chalet for rent in Samaya kaslik/سمايا كسليك" | no fact that names Samaya | no edge: **the model left it out** |
| Confidence 4714 | "CHALET/PRIME LOCATION/FULLY FURNISHED/Samaya Beach Resort,kaslik,keserouan" | `NEAR` the landmark "Samaya Beach Resort" | no edge: **the wording**. "Samaya Beach Resort" is a name of the project, but nothing says the chalet is in it (no "in", "at"), so the rule leaves it; given as a landmark, a project's name is not a landmark of the seed, and the reject reads `landmark_not_in_seed` |
| iSOLD 272 | "Chalet for Rent in kaslik samaya" | `NEAR` "kaslik samaya", evidence "Location" | no edge: **the model's evidence** is one word that does not name the project, so neither the rule nor any check can take it |
| iSOLD 2060 | "for rent in Kaslik/Samaya" | `NEAR` the landmark "Kaslik", with that sentence | no edge: **the model named the place**, not the project |

**Recall of the `IN_PROJECT` edges for Samaya: 1 of 5 listings.** The
losses are the model's (three: a fact left out, a wrong evidence, the
place named instead of the project) and the wording (one: no word of
being in). This is a limit of the project edges as built, recorded and
not tuned: a rule written to catch these four would be written on this
question. The graph mode says so in its answer when it falls back to
the place (D-121), and the listings are still found by the text search
of mode `rag`.

## 18. The 41 chunks the model had not read (2026-12-11, entry #82)

The second seed check (section 13) made 41 more chunks pass the
prefilter: they name one of the new entries. With Mariam's yes they
were read by the local `qwen3:8b`, through the same `extract` job
(`graph extract` queued one job per prefiltered chunk; the 1,178 read
before came from the cache with no model call). Read on `lr-dev` from
11:11 to 11:28 UTC, 41 model answers, all valid.

| | Before | After |
|---|---|---|
| Chunks read by the model | 1,178 | 1,219 (1,214 valid answers in the cache, 1 invalid, as before) |
| `HAS_AMENITY` | 634 | 672 |
| `NEAR` | 147 | 148 |
| `IN_PROJECT` | 15 (5 by the model's label, 10 by the project rule) | 15 (the same) |
| Items refused | 1,670 | 1,720 |

The 41 chunks were let through for the names of new landmarks and
projects, and gave one `NEAR` edge: most of what the model gave from
them is amenities. The new seed entries had already made their edges
from the chunks read before (section 13).
