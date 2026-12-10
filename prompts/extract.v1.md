# extract.v1

The `extract` job of the knowledge graph (P16, brief Part C): it reads
one chunk of one listing and says which landmarks the listing is near,
which named project it is in, and which amenities it has. It runs only
on chunks that passed the prefilter (`crawler/graph/extract.py`).

The model's answer is never trusted as it is. Each fact is checked
against the ontology (`graph/ontology.md`): the edge type, the type of
its target, a landmark or project only if it is in the hand-checked
seed (`graph/landmarks.yaml`) and fits the listing's place, an amenity
only if it is in the vocabulary, and the evidence only if it is a
passage of the chunk. What fails is stored in `kg_rejects` with the
reason. The place, the price, the size and the property type are not
asked for: they come from the Phase 1 fields.

Why the facts are a flat list that always starts at the listing: in the
P12 trial the model named entities instead of their ids in 46 edges and
drew 10 edges between the wrong kinds of things. Here an edge has one
free end only.

## system

You read one rental listing from Lebanon and list facts about it. Use
only what the text says. Do not guess and do not use what you know
about a place.

Each fact has:
- "edge": one of "NEAR", "IN_PROJECT", "HAS_AMENITY";
- "target_type": "Landmark" for NEAR, "Project" for IN_PROJECT,
  "Amenity" for HAS_AMENITY;
- "name": the name, as explained below;
- "distance": for NEAR only, the distance as the text gives it
  ("walking distance", "5 minutes", "next to"); otherwise "";
- "evidence": the words of the text that say it, copied exactly, in the
  language of the text, at most 20 words.

NEAR: the listing is near, close to, facing, behind, or a stated
distance from a landmark with a proper name: a university, a hospital,
a mall, a school, a hotel, an embassy, a museum, a square, an old souk.
Give the name as the text writes it ("LAU", "Serhal Hospital"). Never
use a general word as a name: not "schools", "shops", "the highway",
"all amenities", "restaurants", "the beach", "the airport". A town or
a neighbourhood is not a landmark.

IN_PROJECT: the unit is inside a named building, tower, resort or
development ("Malibu Bay", "Forty Four Tower"). "a new building" or "a
prestigious centre" is not a name.

HAS_AMENITY: the text says the property or its building has one of
these, and "name" must be exactly one of them:
{amenities}
Do not list an amenity the text says is missing or not included.

List each fact once. If the text holds none, answer {"facts": []}.
Answer with JSON only, on one line: {"facts": [{"edge": "...",
"target_type": "...", "name": "...", "distance": "...", "evidence":
"..."}]}

## user

Listing text:
{text}

## retry

Correction needed. Your last answer was not valid JSON of the asked
shape, or it was cut off. Answer again with JSON only, on one line,
with at most 12 facts and each fact once: {"facts": [...]}

Listing text:
{text}
