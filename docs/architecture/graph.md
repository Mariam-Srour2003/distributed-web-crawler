# The knowledge graph in use (P16)

Brief Part C. The ontology, the validation rules and the tables are in
`graph/ontology.md`; the extraction run and its numbers are in
`docs/evidence/graph-extraction.md`. This page describes what is built
on the graph: resolution, Arabic place names, the walk and its API,
updates, graph mode of `/ask`, and the graph page. Decisions D-110 to
D-116. The code is in `src/crawler/graph/` and
`src/crawler/rag/graph_answer.py`.

## 1. Where each part runs

```
crawl ─► new version ─► index job ─────────────► graph/update.after_index     (no model)
                          │                        field edges again, old evidence out,
                          │                        cached chunks applied, bare edges deleted
                          └─► extract jobs ─────► worker-extract: one model call per new chunk
                                                   validated against the seed ─► kg_edges + kg_evidence

POST /ask {mode: "graph"} ─► answer job ───────► worker-answer: names ─► plan ─► walk (SQL)
                                                   ─► hybrid search on the listings reached
                                                   ─► model (same checks as mode rag) ─► path stored

GET /graph/nodes, /graph/nodes/{id}/neighbors ──► API reads the graph (WITH RECURSIVE, no model)
```

A model is called in two queued jobs only (`extract`, `answer`), never
in the crawler and never inside an API request.

## 2. Resolution (D-111)

`crawler graph resolve` applies three rules, with no model:

| Rule | Joins | What it does |
|---|---|---|
| `same_name` | two Place, Landmark or Project nodes with the same normalized name (English or Arabic) under the same parent | folds one node into the other |
| `same_listing` | two pages of one site with the same reference (English and Arabic page) | folds the page into the English page |
| `same_property` | two listings of different sites with the same locality, property type, area and monthly price (and bedrooms when both give them) | adds a `SAME_PROPERTY_AS` edge; folds nothing |

- **Nothing is deleted.** A folded node keeps its row and points to the
  kept node (`kg_nodes.merged_into`). Every reader takes the kept node
  (`coalesce(merged_into, id)`), so the fold can be undone by clearing
  one column.
- **Every merge is stored** in `kg_merges` with its rule, its reason in
  words, and whether it is active.
- **Undo:** `crawler graph unmerge ID`. A merge undone by hand is not
  made again by the rules; `--redo` allows it.
- **A pair that is not clear is left alone:** a group with two listings
  of one site that both fit is counted as ambiguous and skipped.
- **The check file** `graph/check-merges.md` shows 20 merges chosen by
  a hash order fixed before the merges were looked at.

## 3. Arabic place names (D-112)

`config/place-names-ar.yaml` gives 246 localities an Arabic name. The
names are aliases of the Place nodes. They serve two things:

- **the graph:** a question in Arabic finds its Place node;
- **retrieval:** when a question names a locality in Arabic letters,
  the keyword search also looks for the locality's Latin spellings,
  because the sites write most localities in Latin letters even on
  Arabic pages. Only in this direction (see D-112 for why).

The file is hand-written and waits for Mariam's check
(`graph/check-place-names.md`).

## 4. The walk and its API (D-113)

`GET /graph/nodes?q=&type=` finds nodes by a name.
`GET /graph/nodes/{id}/neighbors?depth=1..3&type=&hub=&limit=` walks.

One `WITH RECURSIVE` query (`traverse.py`):

- **depth** 1 to 3;
- **cycle guard:** each walk carries its path and never enters a node
  twice;
- **hubs are reached, not crossed:** a node with more than `hub` edges
  (default 50) is returned and the walk stops there. Without this a
  depth-3 walk from any listing passes through its district and
  returns most of the graph;
- **evidence with every edge:** the passages of the listing (or the
  field and its value) that the edge stands on; for an edge from a
  checked file, the reason it exists.

`traverse.walk` is the same walk in plain Python. It is the
specification the unit tests check (depth, cycles, hubs); on the real
graph the SQL walk returned the same nodes in 27 of 27 cases.

## 5. Updates (D-114)

`update.after_index` runs at the end of every `index` job:

1. the listing's field edges are written again from the new fields;
2. evidence that an older version gave is removed;
3. the new version's chunks are read: a text the model has read before
   is applied from the cache at once, a new text gets an `extract` job;
4. **an edge with no evidence left is deleted**;
5. the resolver's rules are applied to this listing again.

A page that is marked removed, or that comes back, gets one more
`index` job, so the same code handles it.

**A node with no edges left:** a Listing or PropertyType node is
deleted. Place, Landmark, Project, Amenity and Site nodes stay: they
come from checked files and are true with no listing attached.

Proved by two scenarios (`tests/scenarios/test_graph.py`): a listing
drops the words its NEAR edge stood on and the edge goes while its
other edges stay; a removed listing leaves the graph and, restored,
comes back with no model call.

## 6. Graph mode of `/ask` (D-115)

Same job, same model step, same checks as mode `rag`. The sources come
from the graph:

1. **Entities.** The names of the graph's nodes are looked for in the
   question (`names.py`: whole words, longest first, Arabic articles
   and particles). No model.
2. **Plan.** What each entity is used for:

   | Entity | Role |
   |---|---|
   | Landmark, Project | anchor: listings from its `NEAR` / `IN_PROJECT` edges |
   | Place, with no landmark or project named | anchor: listings `LOCATED_IN` it or a place inside it |
   | Place, next to a landmark | tells two landmarks of one name apart ("LAU" in Beirut) |
   | Amenity | marks listings; **never selects them** (`HAS_AMENITY` is incomplete) |
   | Property type, bedrooms, furnished | preference: orders the listings, removes none |

3. **One more hop when the question asks for it** ("in which area is
   DIYA, and what else is in that area": project → its place → the
   listings there), or when no listing has a `NEAR` edge to the
   landmark: then the listings of the landmark's place are shown, each
   labelled as *not said to be near it*.
4. **Ranking.** The hybrid search of mode `rag`, run on the listings
   reached only.
5. **Sources.** One per listing: its fields, the edges that led to it
   with their evidence, and its chunk closest to the question. A
   listing that the resolver joined to a chosen one
   (`SAME_PROPERTY_AS`) is added.
6. **The path** is stored with the answer (`result.graph`): entities
   and roles, each step with its edge type and how many listings it
   gave, and for each source whether the graph or the text search found
   it.

When the question names nothing the graph can start from, the sources
come from the text search and the path says so. When the graph reaches
the thing and no listing hangs on it, the job refuses without calling
the model (`refusal: graph`).

## 7. The graph page and the Ask page

- **Graph** (`ui/src/views/Graph.tsx`, both languages): find a node by
  a name; see its neighbours at one or two steps, grouped by edge type
  with the smallest groups first; open an edge to read its evidence and
  follow it to the listing.
- **Ask:** a choice between the text search and the graph. In graph
  mode the answer shows how the listings were found, and each source
  shows the edges that led to it.

## 8. Commands

```
crawler graph seed | build | stats
crawler graph extract --generation N        # add the extract jobs
crawler graph resolve | unmerge ID [--redo]
crawler graph merges-check                  # graph/check-merges.md
crawler graph reading                       # graph/reading-edges.md
crawler graph lacking                       # graph/check-landmarks-2.md
crawler graph place-names-check             # graph/check-place-names.md
crawler eval run --setting large --mode graph
```
