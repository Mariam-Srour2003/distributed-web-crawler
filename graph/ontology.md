# Ontology of the knowledge graph

Track 1 (GraphRAG), brief Part C, item 1. P16, issue #51, decision
D-106. The code form is `src/crawler/graph/ontology.py`; a unit test
checks that the two tables below say what the code says, and every edge
written to the graph passes `ontology.check_edge`.

The graph describes **rental listings in Lebanon**: who lists them,
where they are, what they are near and what they offer. It has
**7 node types and 10 edge types** (the brief asks for 4 to 8 and 5 to
10). People and their contact details are not in the graph.

All examples below are real rows of `lr-dev` on 2026-12-08. A listing
is named by its site and its document number.

## 1. Node types

"Origin" says where the nodes come from:

- **fields**: the Phase 1 fields of a listing (selectors and rules). No
  model.
- **seed**: a hand-checked file. No model.
- The model creates **no node**. It may only propose an edge to a node
  that already exists (section 4).

| Node type | Definition | Identity (the same entity when) | Origin |
|---|---|---|---|
| `Listing` | One rental listing as one site publishes it. | the same site and the same reference | fields |
| `Site` | A crawled website, the agency that lists. | the site key | fields |
| `Place` | A governorate, a district or a locality of Lebanon. | the row of the places table | seed |
| `PropertyType` | A kind of property, as the selectors normalize it. | the normalized type | fields |
| `Landmark` | A named, fixed point people orient by: a university campus, a hospital, a mall, a school, a hotel, an embassy, a museum, a square. | the entry of the landmark seed; one name in two places is two landmarks | seed |
| `Project` | A named building or development that holds several units. | the entry of the landmark seed | seed |
| `Amenity` | A feature of a property, from a fixed vocabulary. | the entry of the vocabulary | seed |

Notes on identity:

- **Listing.** One node per stored page (key: the document number). Two
  pages of one site with the same reference, such as PBM's English and
  Arabic page of one property, are the same listing: the resolver joins
  them (P16 point 5), with the rule stored and the merge reversible.
- **Place.** "District" is not a type of its own: a place has a `level`
  (governorate, district, locality), and `PART_OF` gives the hierarchy.
  Two spellings of one locality that the places table still holds as
  two rows ("Gemmayze" and "Gemmayzeh") are for the resolver.
- **Landmark.** "LAU" in Blat and "LAU" in Hamra are two landmarks (the
  Byblos and the Beirut campus). The seed says in which districts a
  mention may be read as each (section 4, rule 5).
- **Price** is not a node. The price, its period, the monthly price, the
  area and the rooms are properties of the `Listing` node, copied from
  the Phase 1 fields; graph questions filter on them.

Where the seeds are:

| Node type | File | Checked by |
|---|---|---|
| `Place` | `config/places.yaml` (governorates, districts, some localities), and the localities learned from the sites' location texts in Phase 1 | Phase 1 |
| `Landmark`, `Project` | `graph/landmarks.yaml` (78 entries: 61 landmarks, 17 projects; 59 before the second check of 2026-12-10) | Mariam, with `graph/check-landmarks.md` and `graph/check-landmarks-2.md` |
| `Amenity` | the vocabulary of 22 names with their synonyms, `AMENITIES` in `ontology.py` (section 5) | this document |

Three real examples of each:

| Node type | Examples |
|---|---|
| `Listing` | Confidence 4755 (reference #RB141394: a furnished studio in Blat, $350 a month, 55 m²); PBM 2120 (reference 11025989: a warehouse in Fanar, US$65,000 a year, 2,400 m²); iSOLD 245 (reference RS49.A.11: an apartment in Kaslik, $1,500 a month, 160 m²) |
| `Site` | `confidence` (Confidence Real Estate, 1,463 listings); `isold` (iSOLD Real Estate, 783); `pbm` (PBM Real Estate, 1,143) |
| `Place` | Blat (locality, 19 listings); Jbeil (district); Mount Lebanon (governorate) |
| `PropertyType` | `apartment` (1,462 listings); `office` (466); `warehouse` (98) |
| `Landmark` | `lau-byblos` (LAU Byblos campus, a university, in Blat); `usek` (Holy Spirit University of Kaslik, in Kaslik); `serhal-hospital` (Serhal Hospital, in Rabieh) |
| `Project` | `diya` (DIYA, in Brazilia); `forty-four-tower` (Forty Four Tower, in Dekwaneh); `malibu-bay` (Malibu Bay resort, in Kaslik) |
| `Amenity` | `generator`; `swimming pool`; `sea view` |

## 2. Edge types

Every edge has one allowed source type and one allowed target type.

| Edge type | Source | Target | Definition | Origin |
|---|---|---|---|---|
| `LISTED_BY` | `Listing` | `Site` | The site that publishes the listing. | fields |
| `LOCATED_IN` | `Listing` | `Place` | The place the listing's location text names. | fields |
| `PART_OF` | `Place` | `Place` | A locality in its district, a district in its governorate. | seed |
| `OF_TYPE` | `Listing` | `PropertyType` | The listing's kind of property. | fields |
| `NEAR` | `Listing` | `Landmark` | The listing's text says it is near, or a stated distance from, the landmark. | model |
| `LANDMARK_IN` | `Landmark` | `Place` | The locality the landmark stands in. | seed |
| `IN_PROJECT` | `Listing` | `Project` | The listing's text says the unit is in the project. | model |
| `PROJECT_IN` | `Project` | `Place` | The locality the project stands in. | seed |
| `HAS_AMENITY` | `Listing` | `Amenity` | The listing's text says the property has the amenity. | model |
| `SAME_PROPERTY_AS` | `Listing` | `Listing` | Two listings on different sites that a resolver rule takes for one property. | rule |

`NEAR` has one property, `distance`: the distance as the text gives it
("walking distance", "2 minutes"), or nothing.

Three real examples of each:

| Edge type | Examples (source → target, with the evidence) |
|---|---|
| `LISTED_BY` | Confidence 4755 → `confidence`; PBM 2120 → `pbm`; iSOLD 245 → `isold` (evidence: the listing's URL) |
| `LOCATED_IN` | Confidence 4755 → Blat ("Blat, Jbeil"); PBM 2120 → Fanar ("Fanar"); iSOLD 245 → Kaslik ("Kaslik, Keserwan") |
| `PART_OF` | Blat → Jbeil; Jbeil → Mount Lebanon; Kaslik → Keserwan |
| `OF_TYPE` | PBM 2120 → `warehouse`; iSOLD 245 → `apartment`; iSOLD 948 → `office` |
| `NEAR` | Confidence 4755 → `lau-byblos`, walking distance ("within walking distance of LAU Byblos"); Confidence 4806 → `usek`, walking distance ("Walking Distance from USEK"); Confidence 4375 → `serhal-hospital` ("Prime location in Rabweh, near Serhal Hospital") |
| `LANDMARK_IN` | `lau-byblos` → Blat; `usek` → Kaslik; `serhal-hospital` → Rabieh |
| `IN_PROJECT` | PBM 1071 → `diya` ("DIYA's 36 units range between 130 and 250 sqm"); Confidence 13614 → `forty-four-tower` ("Office in the prestigious Forty Four Tower, dekwaneh"); Confidence 4982 → `malibu-bay` ("100 sqm chalet in Malibu Bay, Jounieh") |
| `PROJECT_IN` | `diya` → Brazilia; `forty-four-tower` → Dekwaneh; `malibu-bay` → Kaslik |
| `HAS_AMENITY` | PBM 1334 → `swimming pool` ("Swimming pool", in the page's list of services); Confidence 4702 → `generator` ("مولد كهربائي"); iSOLD 616 → `sea view` ("Open sea view") |
| `SAME_PROPERTY_AS` | PBM 983 ↔ iSOLD 1401 ("both of type office in Clemenceau, 220 m², 1500 a month"); iSOLD 539 ↔ Confidence 4585 ("both of type apartment in Achrafieh, 75 m², 1150 a month, 1 bedrooms"); iSOLD 191 ↔ Confidence 13171 ("both of type apartment in Jbeil Town, 60 m², 600 a month, 1 bedrooms"). The evidence is the rule's reason, stored with the merge. 16 such edges; see section 8 for the pairs the rule leaves alone |

The examples of the three model edges are what the listings say and
what the edge must look like; the edges that the model really produced
are in the trial's results (`docs/evidence/graph-extraction.md`).

### The "commercial" rule of `OF_TYPE`

A listing's `OF_TYPE` edge is the type its site gives. Confidence types
943 listings only "commercial", which covers offices, shops,
warehouses, showrooms and land. When a question names office, shop or
warehouse, graph mode counts a "commercial" listing as that type
**only when its title names it** (for example "Office for rent in
Dora"); otherwise the listing is not of the type asked for. A rule on
the title, no model; decided in D-121 and kept by Mariam on 2026-12-11
(prompt log entry #82). It misses a "commercial" listing whose title
does not say what it is, and is listed under the limits (section 11).

### The optional link layer (not one of the ten)

The brief allows at most ten edge types, and the ten above are the
ontology. The link-table bonus (P17, C+, decision D-126) adds one edge
type **outside** them, in a separate layer that is counted apart
(`LINK_EDGE_TYPES` in `ontology.py`):

| Edge type | Source | Target | Definition | Origin |
|---|---|---|---|---|
| `CO_LISTED` | `Listing` | `Listing` | Two listings shown next to each other on one of the site's list pages. | links |

It comes from the crawler's link table, with no model. The sites' list
pages are lists of all rentals, newest first, so two listings next to
each other were posted around the same time; that says little about
the property. The layer is built only by `graph links` (and taken out
by `graph links --remove`), the graph view never shows it, it is not
counted among the ten, and graph answers read it only when
`GRAPH_LINK_EDGES` is on: then the listings shown next to one that has
a `NEAR` or `IN_PROJECT` edge are taken as well, after every other
listing, with a fact that says they are not said to be near the thing
or in it.

## 3. What comes without a model, and what needs it

| | Nodes | Edges |
|---|---|---|
| **No model: Phase 1 fields** | `Listing` (with price, period, monthly price, area, rooms, furnished, reference, URL as properties), `Site`, `PropertyType` | `LISTED_BY`, `LOCATED_IN`, `OF_TYPE` |
| **No model: hand-checked seeds** | `Place` (and so the districts), `Landmark`, `Project`, `Amenity` | `PART_OF`, `LANDMARK_IN`, `PROJECT_IN` |
| **No model: a rule on the fields** | | `SAME_PROPERTY_AS` (the resolver, point 5) |
| **The model, validated** | none | `NEAR`, `IN_PROJECT`, `HAS_AMENITY` |

So six of the ten edge types and every node exist before any model
runs. On `lr-dev` that is 3,389 listings, 325 places, 11 property
types, 3 sites, 46 landmarks, 13 projects, 22 amenities, and 10,461
edges (3,389 `LISTED_BY`, 3,323 `LOCATED_IN`, 3,373 `OF_TYPE`, 317
`PART_OF`, 46 `LANDMARK_IN`, 13 `PROJECT_IN`).

What the model adds is which listing is near which landmark, in which
project, with which amenities: facts that are written in the free text
of a listing and in no field. The model reads only the chunks that can
hold such a fact (the prefilter, `crawler/graph/extract.py`): 1,178 of
the 5,217 active `large` chunks, of 895 listings. A chunk is read when

1. it names a landmark or project of the seed, or
2. it has a word of nearness or a project word ("near", "walking
   distance", "قرب", "tower", "resort", ...), or
3. it names an amenity of the vocabulary **and** its listing names a
   seed entry somewhere (85 chunks, added after stop 1: these are the
   listings that NEAR and IN_PROJECT questions reach, so their
   amenities are worth having).

A limit that follows, and that the answers respect: **`HAS_AMENITY` is
incomplete.** A chunk that lists amenities and passes none of the three
tests is not read by the model, so its amenities are not in the graph:
2,979 chunks, on 2,232 listing pages, name an amenity of the vocabulary
and were not read. The edge says "this listing is known to
have a generator"; its absence says nothing. Graph mode therefore never
selects listings by an amenity: the edge only marks the listings that
other edges or the text search found (D-115).

## 4. Validation of the model's output

The model answers with a flat list of facts, each one edge from the
chunk's listing: `edge`, `target_type`, `name`, `distance`, `evidence`
(`prompts/extract.v1.md`). The P12 spike showed what goes wrong with a
freer format: edges that named an entity instead of its id (46), edges
between the wrong kinds of things (10), and generic words taken as
landmarks (half of the `NEAR` edges). Each fact passes these checks, in
this order; the first that fails rejects it:

| # | Check | Reject reason |
|---|---|---|
| 1 | The answer is a JSON object with a list of facts. If not, the model is asked once more; then the whole answer is rejected. | `invalid_output` |
| 2 | The fact has `edge`, `target_type`, `name` and `evidence` as text, and a name. | `bad_item` |
| 3 | **Type:** the edge is one the model may propose (`NEAR`, `IN_PROJECT`, `HAS_AMENITY`). | `unknown_edge_type` |
| 4 | **Endpoints:** the target type is the one the ontology gives this edge (`NEAR` → `Landmark`, and so on). | `wrong_endpoint` |
| 5 | **Evidence:** the evidence is a passage of the chunk (compared without case, accents, punctuation and extra spaces). | `evidence_not_in_chunk` |
| 6 | **Seed:** a landmark or project name is a name of the seed, for an entry of the right type. | `landmark_not_in_seed`, `project_not_in_seed` |
| 7 | **Place:** the seed entry may be meant by a listing in this place. A name that is the listing's own locality is the place, not a landmark (PBM calls a neighbourhood "Hotel Dieu"). An entry with `only_in` is admitted only inside those places. If several entries are left, the one in the listing's own locality wins; if none or several do, the name is ambiguous. | `is_the_place`, `wrong_place`, `ambiguous` |
| 8 | The evidence itself names the entry (in the spike, one `NEAR` LAU edge quoted "close to all shops and services"). | `name_not_in_evidence` |
| 9 | **Vocabulary:** an amenity is a name of the vocabulary, or one of its synonyms. | `amenity_not_in_vocabulary` |
| 10 | The evidence itself says the amenity, by its name or a synonym, as whole words (in the P16 trial, five amenities came with the one sentence "New building with all amenities around"). | `name_not_in_evidence` |
| 11 | The same edge was not already given in this answer. | `duplicate` |
| 12 | **A road is not a landmark** (added 2026-12-10, D-119): a `NEAR` whose landmark stands in the evidence only as part of a road's name ("NDU highway", "طريق المطار") is refused. | `road_name` |

A second thing is corrected, not rejected (added 2026-12-10, D-120):
the model labels most projects of the seed as landmarks, and the
ontology has no `NEAR` to a project. A fact whose name is a project of
the seed, given with `NEAR` or as a `Landmark`, is read as
`IN_PROJECT` when its evidence says the listing is in the project: a
word of being in (in, at, inside, within, في, ضمن) before the name,
with no word of nearness between the two. The edge carries `rule:
project_in`. 10 edges on `lr-dev`.

One thing is corrected, not rejected: the `distance` of a `NEAR` edge is
kept only if the chunk says those words. In the P16 trial 4 of 20
`NEAR` edges carried a distance their text does not give ("walking
distance" three times); the edge is kept and the distance left empty.

Every reject is stored in `kg_rejects` with its reason, the fact as the
model gave it, the chunk and the document version, and is counted by
`crawler graph stats`. Nothing is dropped silently. The list of
rejected landmark and project names is also how the seed grows: a real
name that is rejected often is a candidate for the next version of the
seed, after a hand check.

What validation cannot see: whether the text really means what the
fact says ("no generator" read as a generator; "LAU students" read as
near LAU). That is measured by reading the edges
(`docs/evidence/graph-extraction.md`).

## 5. The amenity vocabulary

22 names. The model must answer with one of them; a synonym is mapped
to its name; anything else is rejected.

swimming pool, generator, 24/7 electricity, solar power, elevator,
parking, garden, terrace, balcony, sea view, mountain view, air
conditioning, heating, fireplace, storage room, maid's room, security,
concierge, gym, water well, double glazing, internet.

"Furnished" is not an amenity: it is a Phase 1 field and a property of
the listing.

## 6. Evidence

Every edge says why it exists (`kg_evidence`):

| Edge origin | Evidence |
|---|---|
| fields | the document version and the field: its name and its value (`location_text`: "Blat, Jbeil") |
| model | the document version, the chunk, and the passage the model quoted (checked to be in the chunk), with the cached model answer it came from |
| seed | none: the edge is true because the hand-checked file says so |
| rule | the rule and its reason, in `kg_merges` (point 5) |

**Nodes have no evidence rows.** A node's provenance is its origin
(section 1) and the evidence of its edges:

| Node origin | Where it comes from |
|---|---|
| fields | a `Listing` node is one stored page: its key is the document number, so its URL and versions are the document's; `Site` and `PropertyType` nodes come from Phase 1's fields of the listings |
| seed | `Place` from the places table, `Landmark` and `Project` from the landmark seed, `Amenity` from the amenity vocabulary, all hand-checked files |

What a node is linked to, and why, is in the evidence of its edges.
The model creates no node.

An edge of origin `fields` or `model` exists only while it has
evidence. When a page changes, the evidence of its old version is
removed, the edges are computed again, and an edge that is left with no
evidence is deleted (brief Part C, item 5; P16 point 8).

## 7. Tables

Plain PostgreSQL tables (migration `0009`), traversed with
`WITH RECURSIVE`: `kg_nodes` (type, key, names, properties, origin,
`merged_into`), `kg_aliases` (the names a node is found under),
`kg_edges` (type, source, target, properties, origin), `kg_evidence`,
`kg_extractions` (the cache of model answers, by model, prompt version
and chunk text), `kg_rejects`, `kg_merges`.

## 8. Resolution: which nodes are one thing

`crawler graph resolve` (no model, `crawler/graph/resolve.py`, D-111):

| Rule | Joins | Effect | On `lr-dev` |
|---|---|---|---|
| `same_name` | two seed or place nodes of one type with the same normalized name (English or Arabic) under the same parent | the second node is folded into the first | 18 (two spellings of one locality: Gemmayze and Gemmayzeh, Aamchit and Amchit) |
| `same_listing` | two pages of one site with the same reference | the page is folded into the English page | 106 |
| `same_property` | two listings of different sites: same locality, property type, area and monthly price, and no stated field that disagrees (bedrooms, bathrooms, furnished, floor) when both give it | a `SAME_PROPERTY_AS` edge; nothing is folded. The edge means "probably": an answer never gives it as a fact | 10 (16 before 2026-12-10) |

- A folded node is not deleted: it points to the kept node
  (`merged_into`) and every reader takes the kept node. Each merge is a
  row of `kg_merges` with its rule and its reason, and can be undone
  (`crawler graph unmerge ID`); a merge undone by hand is not made
  again.
- **How good `same_property` is** (D-118). All 16 pairs of the first
  rule (bedrooms only) were read by hand on 2026-12-10: 7 one
  property, 3 two properties, 6 the texts do not tell. The three wrong
  ones were undone by hand; bathrooms, furnished and floor were then
  added to the rule, which keeps 11 of the 16, catches two of the
  three wrong ones and ends two pairs read as right. That condition
  was written after the reading, so the 16 are not a fair measure of
  it (`docs/evidence/graph-extraction.md`, section 16).
- **What `same_property` leaves alone** (counted before 2026-12-10). 38 pairs of listings on
  different sites share the locality, the area and the monthly price.
  16 are joined. Of the other 22: 16 differ in property type, 5 in the
  number of bedrooms, and 1 belongs to a group in which two listings of
  one site both fit (ambiguous, skipped). Most of the 16 are an office,
  shop or warehouse on one site and "commercial" on Confidence: the
  Badaro office of the P12 spike (iSOLD 1594, PBM 1488) is one of
  them. They are probably the same property, and the rule does not say
  so: a known limit, kept because "commercial" also covers land and
  whole buildings.
- 20 merges, chosen by a hash order fixed beforehand, are in
  `graph/check-merges.md` for Mariam's check.

## 9. Names in two languages

A node is found by its names (`kg_aliases`): the English and Arabic
names of the seed, the places table and its aliases, and for 246
localities an Arabic name from `config/place-names-ar.yaml` (written by
hand, to be checked in `graph/check-place-names.md`, D-112). A property
type is found by its English and Arabic words ("apartment", "شقة").
Names are matched as whole words, the longest first, with the Arabic
article and the attached particles ("بالكسليك").

## 10. When a page changes or is removed

An edge of origin `fields` or `model` lives only while it has
evidence. The `index` job of a new version removes the evidence of the
older versions, reads the new text (from the cache when the text is
unchanged), and deletes the listing's edges that are left with no
evidence. A page marked removed loses all its evidence, so all its
edges (D-114).

**A node with no edges left:** a `Listing` or `PropertyType` node is
deleted. `Place`, `Landmark`, `Project`, `Amenity` and `Site` nodes
stay: they come from checked files and are true with no listing
attached ("no listing is near NDU" can only be said while NDU is in
the graph).

## 11. Limits

- **`HAS_AMENITY` is incomplete** (section 3): amenities in chunks that
  were not read are not in the graph.
- **Whose amenity it is** is not checked: a public car park next door
  can become `parking`.
- **"Not included" next to an amenity** is left to the model.
- **A mention is not nearness.** "Perfect for LAU students" names LAU
  and does not say the listing is near it. Validation checks that the
  evidence names the landmark, not what the sentence means. How often
  this happens is measured in the reading
  (`docs/evidence/graph-extraction.md`).
- **Landmarks and projects outside the seed** make no edge. The names
  the model gave and the seed lacks are in `graph/check-landmarks-2.md`
  for Mariam's marks.
- **Property types are the sites' own**, and coarse: 943 listings are
  typed "commercial". Since 2026-12-10 graph mode keeps the type a
  question names (D-121): only listings of that type are sources, and
  a "commercial" listing counts as an office, a shop or a warehouse
  only when its title says so.
- **`same_property` is strict** (section 8).
