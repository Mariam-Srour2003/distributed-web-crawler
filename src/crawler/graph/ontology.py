"""The ontology as code: node types, edge types and what each edge may join.

`graph/ontology.md` is the readable form (the brief's deliverable); a
unit test checks that its two tables say what this module says. Every
edge written to the graph, whatever its origin, passes `check_edge`.
"""

from dataclasses import dataclass

# --- Where a node or an edge comes from ------------------------------------------
FIELDS = "fields"  # the Phase 1 fields of a listing, no model
SEED = "seed"  # a hand-checked file: config/places.yaml, graph/landmarks.yaml
MODEL = "model"  # the `extract` job, validated
RULE = "rule"  # a stated rule on other nodes and edges (resolution, P16 point 5)
LINKS = "links"  # the crawler's link table: the optional layer, not one of the ten (P17)

# --- Node types -------------------------------------------------------------------
LISTING = "Listing"
SITE = "Site"
PLACE = "Place"
PROPERTY_TYPE = "PropertyType"
LANDMARK = "Landmark"
PROJECT = "Project"
AMENITY = "Amenity"


@dataclass(frozen=True)
class NodeType:
    name: str
    origin: str
    definition: str
    identity: str


NODE_TYPES: dict[str, NodeType] = {
    node.name: node
    for node in (
        NodeType(
            LISTING,
            FIELDS,
            "One rental listing as one site publishes it.",
            "the same site and the same reference",
        ),
        NodeType(SITE, FIELDS, "A crawled website, the agency that lists.", "the site key"),
        NodeType(
            PLACE,
            SEED,
            "A governorate, a district or a locality of Lebanon.",
            "the row of the places table",
        ),
        NodeType(
            PROPERTY_TYPE,
            FIELDS,
            "A kind of property, as the selectors normalize it.",
            "the normalized type",
        ),
        NodeType(
            LANDMARK,
            SEED,
            "A named, fixed point people orient by: a university campus, a hospital, "
            "a mall, a school, a hotel, an embassy, a museum, a square.",
            "the entry of the landmark seed; one name in two places is two landmarks",
        ),
        NodeType(
            PROJECT,
            SEED,
            "A named building or development that holds several units.",
            "the entry of the landmark seed",
        ),
        NodeType(
            AMENITY,
            SEED,
            "A feature of a property, from a fixed vocabulary.",
            "the entry of the vocabulary",
        ),
    )
}

# --- Edge types -------------------------------------------------------------------
LISTED_BY = "LISTED_BY"
LOCATED_IN = "LOCATED_IN"
PART_OF = "PART_OF"
OF_TYPE = "OF_TYPE"
NEAR = "NEAR"
LANDMARK_IN = "LANDMARK_IN"
IN_PROJECT = "IN_PROJECT"
PROJECT_IN = "PROJECT_IN"
HAS_AMENITY = "HAS_AMENITY"
SAME_PROPERTY_AS = "SAME_PROPERTY_AS"
CO_LISTED = "CO_LISTED"


@dataclass(frozen=True)
class EdgeType:
    name: str
    source: str
    target: str
    origin: str
    definition: str


EDGE_TYPES: dict[str, EdgeType] = {
    edge.name: edge
    for edge in (
        EdgeType(LISTED_BY, LISTING, SITE, FIELDS, "The site that publishes the listing."),
        EdgeType(
            LOCATED_IN, LISTING, PLACE, FIELDS, "The place the listing's location text names."
        ),
        EdgeType(
            PART_OF,
            PLACE,
            PLACE,
            SEED,
            "A locality in its district, a district in its governorate.",
        ),
        EdgeType(OF_TYPE, LISTING, PROPERTY_TYPE, FIELDS, "The listing's kind of property."),
        EdgeType(
            NEAR,
            LISTING,
            LANDMARK,
            MODEL,
            "The listing's text says it is near, or a stated distance from, the landmark.",
        ),
        EdgeType(LANDMARK_IN, LANDMARK, PLACE, SEED, "The locality the landmark stands in."),
        EdgeType(
            IN_PROJECT,
            LISTING,
            PROJECT,
            MODEL,
            "The listing's text says the unit is in the project.",
        ),
        EdgeType(PROJECT_IN, PROJECT, PLACE, SEED, "The locality the project stands in."),
        EdgeType(
            HAS_AMENITY,
            LISTING,
            AMENITY,
            MODEL,
            "The listing's text says the property has the amenity.",
        ),
        EdgeType(
            SAME_PROPERTY_AS,
            LISTING,
            LISTING,
            RULE,
            "Two listings on different sites that a resolver rule takes for one property.",
        ),
    )
}

# The optional link layer (P17, bonus C+, decision D-126). Not one of the
# ten edge types above, which are the brief's maximum: it is counted
# apart, built only by `graph links`, not shown by the graph view, and
# read by graph answers only when GRAPH_LINK_EDGES is on.
LINK_EDGE_TYPES: dict[str, EdgeType] = {
    CO_LISTED: EdgeType(
        CO_LISTED,
        LISTING,
        LISTING,
        LINKS,
        "Two listings shown next to each other on one of the site's list pages.",
    )
}

# What the `extract` job may propose: all start at the chunk's listing.
MODEL_EDGES: dict[str, str] = {
    name: edge.target for name, edge in EDGE_TYPES.items() if edge.origin == MODEL
}


class OntologyError(ValueError):
    """An edge the ontology does not allow."""


def check_edge(edge_type: str, source_type: str, target_type: str) -> None:
    """Raise unless the ontology has this edge type with these endpoints."""
    edge = EDGE_TYPES.get(edge_type) or LINK_EDGE_TYPES.get(edge_type)
    if edge is None:
        raise OntologyError(f"unknown edge type {edge_type!r}")
    if source_type not in NODE_TYPES or target_type not in NODE_TYPES:
        raise OntologyError(f"unknown node type in {source_type!r} -> {target_type!r}")
    if (source_type, target_type) != (edge.source, edge.target):
        raise OntologyError(
            f"{edge_type} joins {edge.source} -> {edge.target}, not {source_type} -> {target_type}"
        )


# --- How a question names a property type ---------------------------------------------
# normalized type (Phase 1) -> the words a question may use for it. Only
# for finding the type in a question; a listing's type comes from its
# fields.
PROPERTY_TYPE_WORDS: dict[str, tuple[str, ...]] = {
    "apartment": ("apartment", "apartments", "flat", "flats", "شقة", "شقق"),
    "office": ("office", "offices", "مكتب", "مكاتب"),
    "villa": ("villa", "villas", "فيلا", "فلل", "فيلات"),
    "chalet": ("chalet", "chalets", "شاليه", "شاليهات"),
    "shop": ("shop", "shops", "store", "stores", "retail shop", "محل", "محلات"),
    "warehouse": ("warehouse", "warehouses", "depot", "مستودع", "مستودعات"),
    "land": ("land", "plot", "أرض", "قطعة أرض"),
    "building": ("building", "buildings", "مبنى", "بناية"),
    "house": ("house", "houses", "منزل", "بيت"),
    "factory": ("factory", "factories", "مصنع", "معمل", "مصانع"),
    "commercial": ("commercial",),
}

# --- The amenity vocabulary --------------------------------------------------------
# name -> the other ways listings write it (lower case; matched after
# normalization, whole phrase). The model must answer with a name; a
# synonym is mapped to it, anything else is rejected.
AMENITIES: dict[str, tuple[str, ...]] = {
    "swimming pool": ("pool", "private pool", "shared pool", "مسبح"),
    "generator": (
        "engine generator",
        "private generator",
        "building generator",
        "مولد",
        "مولد كهربائي",
    ),
    "24/7 electricity": (
        "electricity 24/7",
        "24 7 electricity",
        "24h electricity",
        "electricity 24/24",
        "24/24 electricity",
        "كهرباء 24/7",
    ),
    "solar power": (
        "solar system",
        "solar panels",
        "solar energy",
        "طاقة شمسية",
        "نظام طاقة شمسية",
    ),
    "elevator": ("lift", "elevators", "24/7 elevator", "مصعد", "مصعدان"),
    "parking": (
        "parking spot",
        "parking spots",
        "underground parking",
        "covered parking",
        "indoor parking",
        "parking space",
        "parking spaces",
        "موقف",
        "موقفان",
        "مواقف",
        "موقف سيارات",
    ),
    "garden": ("private garden", "حديقة"),
    "terrace": ("terraces", "تراس"),
    "balcony": ("balconies", "بلكون", "شرفة"),
    "sea view": ("open sea view", "panoramic sea view", "إطلالة بحرية"),
    "mountain view": ("open mountain view", "إطلالة جبلية"),
    "air conditioning": ("ac", "a/c", "air-conditioning", "air conditioner", "تكييف"),
    "heating": ("heating system", "central heating", "chauffage", "تدفئة", "شوفاج"),
    "fireplace": ("chimney", "cheminee", "مدفأة", "شومينيه"),
    "storage room": ("storage", "cave", "غرفة تخزين"),
    "maid's room": ("maid room", "maids room", "helper's room", "غرفة خادمة", "غرفة للخادمة"),
    "security": ("24/7 security", "security guard", "أمن"),
    "concierge": ("natour", "ناطور", "كونسيرج"),
    "gym": ("fitness room", "نادي رياضي"),
    "water well": ("well", "artesian well", "بئر ارتوازي"),
    "double glazing": ("double glass", "double glazed windows"),
    "internet": ("wifi", "wi-fi", "high-speed wifi", "واي فاي"),
}
