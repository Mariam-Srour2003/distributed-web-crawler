"""The knowledge graph (P16): the ontology, the landmark seed, the validator.

No model and no database: the validator and the seed's rules are pure.
"""

import re
from pathlib import Path

import pytest

from crawler.graph import extract, names, ontology, resolve, seed, traverse
from crawler.models.providers.fake import FakeLanguageModel, scripted_answer

ROOT = Path(__file__).resolve().parents[2]


# --- The ontology and its document ------------------------------------------------


def _table(text: str, first_cell: str) -> list[list[str]]:
    """The rows of the first markdown table whose header starts with `first_cell`."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(f"| {first_cell} |"))
    rows = []
    for line in lines[start + 2 :]:
        if not line.startswith("|"):
            break
        rows.append([cell.strip().strip("`") for cell in line.strip("|").split("|")])
    return rows


def test_the_ontology_has_the_size_the_brief_asks_for():
    assert 4 <= len(ontology.NODE_TYPES) <= 8
    assert 5 <= len(ontology.EDGE_TYPES) <= 10


def test_the_document_and_the_code_name_the_same_node_types():
    document = (ROOT / "graph" / "ontology.md").read_text(encoding="utf-8")
    rows = {row[0]: row for row in _table(document, "Node type")}
    assert set(rows) == set(ontology.NODE_TYPES)
    for name, node in ontology.NODE_TYPES.items():
        assert rows[name][1] == node.definition
        assert rows[name][2] == node.identity
        assert rows[name][3] == node.origin


def test_the_document_and_the_code_name_the_same_edges_and_endpoints():
    document = (ROOT / "graph" / "ontology.md").read_text(encoding="utf-8")
    rows = {row[0]: row for row in _table(document, "Edge type")}
    assert set(rows) == set(ontology.EDGE_TYPES)
    for name, edge in ontology.EDGE_TYPES.items():
        assert (rows[name][1], rows[name][2]) == (edge.source, edge.target)
        assert rows[name][3] == edge.definition
        assert rows[name][4] == edge.origin


def test_every_edge_joins_known_node_types():
    for edge in ontology.EDGE_TYPES.values():
        assert edge.source in ontology.NODE_TYPES
        assert edge.target in ontology.NODE_TYPES
        ontology.check_edge(edge.name, edge.source, edge.target)


@pytest.mark.parametrize(
    ("edge", "source", "target"),
    [
        ("NEAR", "Listing", "Amenity"),  # the spike's HAS_AMENITY from a landmark, reversed
        ("LANDMARK_IN", "Place", "Place"),  # seen in the spike
        ("HAS_AMENITY", "Landmark", "Amenity"),
        ("LOCATED_IN", "Place", "Listing"),  # the right types, the wrong way round
        ("OWNS", "Listing", "Site"),
        ("NEAR", "Listing", "Person"),
    ],
)
def test_an_edge_with_wrong_endpoints_is_refused(edge, source, target):
    with pytest.raises(ontology.OntologyError):
        ontology.check_edge(edge, source, target)


def test_the_model_may_only_propose_edges_from_the_listing():
    assert ontology.MODEL_EDGES == {
        "NEAR": "Landmark",
        "IN_PROJECT": "Project",
        "HAS_AMENITY": "Amenity",
    }
    for name in ontology.MODEL_EDGES:
        assert ontology.EDGE_TYPES[name].source == ontology.LISTING


def test_the_amenities_of_the_document_are_the_vocabulary():
    document = (ROOT / "graph" / "ontology.md").read_text(encoding="utf-8")
    section = document.split("## 5. The amenity vocabulary")[1].split("## 6.")[0]
    paragraph = next(part for part in section.split("\n\n") if part.startswith("swimming pool"))
    listed = [name.strip() for name in paragraph.replace("\n", " ").rstrip(".").split(",")]
    assert listed == list(ontology.AMENITIES)


# --- The landmark seed ----------------------------------------------------------------


@pytest.fixture(scope="module")
def entries():
    return seed.load(ROOT / "graph" / "landmarks.yaml")


@pytest.fixture(scope="module")
def matcher(entries):
    return seed.Matcher(entries)


def test_the_seed_file_loads_and_every_entry_is_complete(entries):
    assert len(entries) >= 40
    assert len({entry.key for entry in entries}) == len(entries)
    for entry in entries:
        assert entry.kind in seed.KINDS
        assert entry.en and entry.ar
        assert re.search("[؀-ۿ]", entry.ar), f"{entry.key}: no Arabic name"
        assert 1 <= len(entry.place) <= 2


def test_the_seed_holds_no_contact_detail(entries):
    text = (ROOT / "graph" / "landmarks.yaml").read_text(encoding="utf-8")
    assert not re.search(r"\d{6,}", text)
    assert "@" not in text


def test_a_broken_seed_entry_is_refused(tmp_path):
    path = tmp_path / "seed.yaml"
    path.write_text("landmarks:\n  - {key: x, kind: castle, en: X, ar: س, place: A}\n", "utf-8")
    with pytest.raises(seed.SeedError, match="unknown kind"):
        seed.load(path)
    path.write_text("landmarks:\n  - {key: x, kind: mall, en: X, place: A}\n", "utf-8")
    with pytest.raises(seed.SeedError, match="'ar' is missing"):
        seed.load(path)


def test_a_name_is_found_whole_and_whatever_its_case_or_accents(matcher):
    def keys(text):
        return {mention.entry.key for mention in matcher.mentions(text)}

    assert keys("just 1 minute from Hôpital Notre-Dame de Secours.") == {"notre-dame-des-secours"}
    assert keys("near serhal hospital") == {"serhal-hospital"}
    assert keys("بالقرب من مستشفى سرحال") == {"serhal-hospital"}
    # "الأمريكية" and "الأميركية" are one word.
    assert "aub" in keys("دقائق من الجامعة الأمريكية في بيروت (AUB)")
    # An acronym is matched as written, and never inside a word.
    assert keys("the best bau we had") == set()
    assert keys("LAUNDRY room and ABCD") == set()


def test_a_short_name_inside_a_longer_one_is_not_counted(matcher):
    keys = [mention.entry.key for mention in matcher.mentions("Hamra, near AUB Medical Center")]
    assert keys == ["aubmc"]


def test_one_name_in_two_places_is_resolved_by_the_listings_place(matcher):
    campuses = matcher.by_name("LAU")
    assert {entry.key for entry in campuses} == {"lau-beirut", "lau-byblos"}
    byblos, _ = seed.resolve(campuses, ["Blat", "Jbeil", "Mount Lebanon"])
    beirut, _ = seed.resolve(campuses, ["Hamra", "Beirut", "Beirut"])
    assert (byblos.key, beirut.key) == ("lau-byblos", "lau-beirut")
    nowhere, reason = seed.resolve(campuses, ["Zahle Town", "Zahle", "Beqaa"])
    assert nowhere is None and reason == "wrong_place"


def test_the_listings_own_locality_decides_between_two_entries_of_a_district(matcher):
    malls = matcher.by_name("ABC")
    verdun, _ = seed.resolve(malls, ["Verdun", "Beirut", "Beirut"])
    achrafieh, _ = seed.resolve(malls, ["Sassine", "Beirut", "Beirut"])
    dbayeh, _ = seed.resolve(malls, ["Dbayeh", "Metn", "Mount Lebanon"])
    assert (verdun.key, achrafieh.key, dbayeh.key) == (
        "abc-verdun",
        "abc-achrafieh",
        "abc-dbayeh",
    )


def test_a_name_that_is_the_listings_own_locality_is_the_place(matcher):
    entry, reason = seed.resolve(matcher.by_name("Hotel Dieu"), ["Hotel Dieu", "Beirut"])
    assert entry is None and reason == "is_the_place"
    entry, _ = seed.resolve(matcher.by_name("Hotel Dieu"), ["Achrafieh", "Beirut"])
    assert entry.key == "hotel-dieu"


def test_a_name_that_is_not_in_the_seed_has_no_entry(matcher):
    assert matcher.by_name("schools") == []
    assert seed.resolve([], ["Blat", "Jbeil"]) == (None, "not_in_seed")


# --- The prefilter -----------------------------------------------------------------------


def test_the_prefilter_keeps_what_only_the_model_can_read(matcher):
    assert extract.needs_model("Furnished studio within walking distance of the campus", matcher)
    assert extract.needs_model("شقة للإيجار بالقرب من الجامعة", matcher)
    assert extract.needs_model("Chalet, Satellity, 3 bedrooms", matcher)  # a seed name alone
    assert not extract.needs_model("Property Type: Office Area Size: 120 m² Parkings: 2", matcher)


# --- The validator -------------------------------------------------------------------------

CHUNK = (
    "Furnished studio for rent within walking distance of LAU Byblos, close to all shops "
    "and services. The building has a generator and an elevator. Sea view. "
    "5 minutes from Jbeil Souk."
)
BLAT = ["Blat", "Jbeil", "Mount Lebanon"]


def fact(
    edge="NEAR",
    target_type="Landmark",
    name="LAU",
    evidence="walking distance of LAU Byblos",
    **more,
):
    return {
        "edge": edge,
        "target_type": target_type,
        "name": name,
        "distance": more.pop("distance", ""),
        "evidence": evidence,
        **more,
    }


def check(*facts, chunk=CHUNK, chain=None, matcher):
    return extract.validate(
        {"facts": list(facts)}, chunk, BLAT if chain is None else chain, matcher
    )


def reasons(result):
    return [reject.reason for reject in result.rejects]


def test_a_right_fact_becomes_an_edge_to_the_seed_entry(matcher):
    result = check(fact(distance="walking distance"), matcher=matcher)
    assert reasons(result) == []
    (edge,) = result.facts
    assert (edge.edge, edge.target_type, edge.target_key) == ("NEAR", "Landmark", "lau-byblos")
    assert edge.distance == "walking distance"
    assert edge.passage == "walking distance of LAU Byblos"


def test_the_same_name_in_another_place_is_another_landmark(matcher):
    chunk = "Apartment in Hamra, one minute from LAU."
    result = check(
        fact(evidence="one minute from LAU"),
        chunk=chunk,
        chain=["Hamra", "Beirut", "Beirut"],
        matcher=matcher,
    )
    assert [edge.target_key for edge in result.facts] == ["lau-beirut"]


def test_an_answer_that_is_not_a_list_of_facts_is_rejected_whole(matcher):
    for data in (None, [], {"edges": []}, {"facts": "none"}):
        result = extract.validate(data, CHUNK, BLAT, matcher)
        assert result.facts == []
        assert [(r.level, r.reason) for r in result.rejects] == [("output", "invalid_output")]


def test_an_unknown_edge_type_is_rejected(matcher):
    result = check(fact(edge="LOCATED_IN", target_type="Place", name="Blat"), matcher=matcher)
    assert reasons(result) == ["unknown_edge_type"] and result.facts == []


def test_wrong_endpoints_are_rejected(matcher):
    result = check(
        fact(edge="NEAR", target_type="Amenity", name="generator", evidence="a generator"),
        fact(edge="HAS_AMENITY", target_type="Landmark"),
        matcher=matcher,
    )
    assert reasons(result) == ["wrong_endpoint", "wrong_endpoint"] and result.facts == []


def test_a_generic_word_is_not_a_landmark(matcher):
    result = check(
        fact(name="shops and services", evidence="close to all shops and services"),
        matcher=matcher,
    )
    assert reasons(result) == ["landmark_not_in_seed"] and result.facts == []


def test_a_project_must_be_a_project_of_the_seed(matcher):
    chunk = "Office in a very prestigious building, next to Forty Four Tower."
    result = check(
        fact("IN_PROJECT", "Project", "very prestigious building", "a very prestigious building"),
        fact(
            "IN_PROJECT", "Project", "LAU", "next to Forty Four Tower"
        ),  # a landmark, not a project
        fact("IN_PROJECT", "Project", "Forty Four Tower", "next to Forty Four Tower"),
        chunk=chunk,
        chain=["Dekwaneh", "Metn"],
        matcher=matcher,
    )
    assert reasons(result) == ["project_not_in_seed", "project_not_in_seed"]
    assert [edge.target_key for edge in result.facts] == ["forty-four-tower"]


def test_evidence_that_is_not_in_the_chunk_is_rejected(matcher):
    result = check(fact(evidence="right next to LAU Byblos campus gate"), matcher=matcher)
    assert reasons(result) == ["evidence_not_in_chunk"]


def test_evidence_is_compared_without_case_spaces_and_punctuation(matcher):
    result = check(fact(evidence="WALKING   distance of  lau byblos,"), matcher=matcher)
    assert reasons(result) == []
    assert [edge.target_key for edge in result.facts] == ["lau-byblos"]


def test_evidence_that_does_not_name_the_landmark_is_rejected(matcher):
    result = check(fact(evidence="close to all shops and services"), matcher=matcher)
    assert reasons(result) == ["name_not_in_evidence"]


def test_a_landmark_in_the_wrong_place_is_rejected(matcher):
    result = check(fact(), chain=["Zahle Town", "Zahle", "Beqaa"], matcher=matcher)
    assert reasons(result) == ["wrong_place"]


def test_a_neighbourhood_named_after_a_landmark_is_not_near_it(matcher):
    chunk = "Office for rent in Beirut , Hotel Dieu US$24,000 / Yearly"
    result = check(
        fact(name="Hotel Dieu", evidence="in Beirut , Hotel Dieu"),
        chunk=chunk,
        chain=["Hotel Dieu", "Beirut"],
        matcher=matcher,
    )
    assert reasons(result) == ["is_the_place"]


def test_amenities_come_from_the_vocabulary_and_its_synonyms(matcher):
    result = check(
        fact("HAS_AMENITY", "Amenity", "generator", "has a generator"),
        fact("HAS_AMENITY", "Amenity", "Lift", "an elevator"),
        fact("HAS_AMENITY", "Amenity", "Quiet & Peaceful Area", "Sea view"),
        matcher=matcher,
    )
    assert [edge.target_key for edge in result.facts] == ["generator", "elevator"]
    assert reasons(result) == ["amenity_not_in_vocabulary"]


def test_an_amenity_must_be_said_by_its_own_evidence(matcher):
    """Found in the trial: amenities given with a sentence that named none of them."""
    result = check(
        fact("HAS_AMENITY", "Amenity", "generator", "close to all shops"),
        fact("HAS_AMENITY", "Amenity", "generator", "has a generator"),
        matcher=matcher,
    )
    assert [reject.reason for reject in result.rejects] == ["name_not_in_evidence"]
    assert [edge.target_key for edge in result.facts] == ["generator"]


@pytest.mark.parametrize(
    ("evidence", "amenity", "said"),
    [
        ("Services - Lift", "elevator", True),
        ("split Ac in all rooms", "air conditioning", True),
        ("a large open space", "air conditioning", False),  # "ac" inside a word
        ("Electricity 24/24", "24/7 electricity", True),
        ("موقفان للسيارات في الطابق السفلي", "parking", True),
        ("المصعد والمولد", "elevator", True),
        ("المصعد والمولد", "generator", True),
        ("Sweet water well", "water well", True),
        ("3000 tank of water", "water well", False),
    ],
)
def test_an_amenity_is_found_as_whole_words_in_both_languages(evidence, amenity, said):
    assert extract.names_amenity(evidence, amenity) is said


def test_a_repeated_fact_is_kept_once_and_counted(matcher):
    result = check(
        fact(),
        fact(name="LAU Byblos"),
        fact("HAS_AMENITY", "Amenity", "sea view", "Sea view"),
        fact("HAS_AMENITY", "Amenity", "sea view", "Sea view"),
        matcher=matcher,
    )
    assert [edge.target_key for edge in result.facts] == ["lau-byblos", "sea view"]
    assert reasons(result) == ["duplicate", "duplicate"]


def test_a_malformed_fact_is_rejected_and_the_others_are_kept(matcher):
    result = check(
        "NEAR LAU",
        {"edge": "NEAR", "target_type": "Landmark", "name": 5, "evidence": "x"},
        fact(name=" "),
        fact(),
        matcher=matcher,
    )
    assert reasons(result) == ["bad_item", "bad_item", "bad_item"]
    assert len(result.facts) == 1


def test_only_near_keeps_a_distance(matcher):
    result = check(
        fact("HAS_AMENITY", "Amenity", "generator", "has a generator", distance="5 minutes"),
        matcher=matcher,
    )
    assert result.facts[0].distance == ""


def test_a_distance_the_chunk_does_not_say_is_dropped_and_the_edge_kept(matcher):
    """Found in the trial: "walking distance" written where the text gave none."""
    result = check(fact(distance="5 minutes by car"), matcher=matcher)
    assert result.rejects == []
    assert result.facts[0].distance == ""
    said = check(fact(distance="Walking  Distance"), matcher=matcher)
    assert said.facts[0].distance == "Walking  Distance"


# --- The fake extractor, as the job uses it ------------------------------------------------


def _ask(listing: str, *, again: bool = False):
    model = FakeLanguageModel(scripted_answer)
    prompt = ("Correction needed.\n\n" if again else "") + f"Listing text:\n{listing}"
    return model.complete("system", prompt, schema=extract.SCHEMA, max_tokens=800)


def test_the_fake_extractor_reads_names_and_amenities(matcher):
    completion = _ask("Studio near Serhal Hospital with a generator.")
    result = extract.validate(
        completion.data,
        "Studio near Serhal Hospital with a generator.",
        ["Rabieh", "Metn"],
        matcher,
    )
    assert [(e.edge, e.target_key) for e in result.facts] == [
        ("NEAR", "serhal-hospital"),
        ("HAS_AMENITY", "generator"),
    ]


def test_a_broken_answer_gives_no_data_and_a_second_try_can_mend_it():
    assert _ask("fake-extract-broken near Serhal Hospital").data is None
    assert _ask("fake-extract-broken near Serhal Hospital", again=True).data is None
    assert _ask("fake-extract-broken-once near Serhal Hospital").data is None
    mended = _ask("fake-extract-broken-once near Serhal Hospital", again=True)
    assert extract.check_shape(mended.data)


def test_the_fakes_bad_facts_are_the_ones_validation_rejects(matcher):
    listing = "Flat near Serhal Hospital. fake-extract-wrong-endpoint fake-extract-invented"
    result = extract.validate(_ask(listing).data, listing, ["Rabieh", "Metn"], matcher)
    assert [e.target_key for e in result.facts] == ["serhal-hospital"]
    assert sorted(reasons(result)) == ["evidence_not_in_chunk", "wrong_endpoint"]


def test_the_extract_prompt_has_its_three_parts_and_the_vocabulary_slot():
    from crawler.rag import prompts

    prompt = prompts.load(str(ROOT / "prompts"), extract.PROMPT_VERSION)
    assert "{amenities}" in prompt.system
    assert "{text}" in prompt.user and "{text}" in prompt.retry
    assert prompt.user.startswith("Listing text:")
    assert prompt.retry.startswith("Correction needed.")
    assert '"generator"' in extract.amenity_list()


# --- The extract worker pool ------------------------------------------------------------


def test_the_extract_worker_reads_its_own_queue():
    from crawler.core.settings import Settings
    from crawler.scheduler.engine import pipeline_queue
    from crawler.worker.__main__ import queues_for
    from crawler.worker.app import PIPELINE_QUEUES

    assert queues_for(Settings(worker_role="extract")) == [pipeline_queue("extract")]
    assert pipeline_queue("extract") in PIPELINE_QUEUES
    for role in ("pipeline", "embed", "answer", "crawl"):
        assert pipeline_queue("extract") not in queues_for(Settings(worker_role=role))


def test_the_compose_file_has_one_extract_worker_that_may_finish_its_call():
    import yaml

    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    service = compose["services"]["worker-extract"]
    assert service["environment"]["WORKER_ROLE"] == "extract"
    assert service["command"] == ["python", "-m", "crawler.worker"]
    assert service["stop_grace_period"] == "2m"
    # The autoscaler leaves this pool alone: one model call at a time.
    from crawler.autoscaler.main import KINDS

    assert "worker-extract" not in KINDS


def test_the_images_carry_the_seed_and_the_start_loads_it():
    dockerfile = (ROOT / "docker" / "backend.Dockerfile").read_text(encoding="utf-8")
    assert dockerfile.count("COPY graph ./graph") == 2
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert "python -m crawler.cli graph seed" in compose


# --- The fixes of the seed check (2026-12-09) -------------------------------------------


@pytest.mark.parametrize(
    ("name", "chain", "key", "reason"),
    [
        ("Le Mall", ["Sin El Fil", "Metn", "Mount Lebanon"], "le-mall-sin-el-fil", "seed"),
        ("Le Mall", ["Horsh Tabet", "Metn", "Mount Lebanon"], "le-mall-sin-el-fil", "seed"),
        ("Le Mall", ["Dbayeh", "Metn", "Mount Lebanon"], None, "wrong_place"),
        ("Lycée Français", ["Verdun", "Beirut", "Beirut"], "grand-lycee", "seed"),
        ("Lycée Français", ["Nahr Ibrahim", "Jbeil", "Mount Lebanon"], None, "wrong_place"),
        (
            "Saint George Hospital",
            ["Achrafieh", "Beirut", "Beirut"],
            "saint-george-hospital",
            "seed",
        ),
        ("Saint George Hospital", ["Hadath", "Baabda", "Mount Lebanon"], None, "wrong_place"),
        ("Eastwood College", ["Mansourieh", "Metn", "Mount Lebanon"], "eastwood-college", "seed"),
        ("Eastwood College", ["Kafarshima", "Baabda", "Mount Lebanon"], None, "wrong_place"),
    ],
)
def test_a_shared_name_is_read_only_where_the_check_allows(matcher, name, chain, key, reason):
    entry, why = seed.resolve(matcher.by_name(name), chain)
    assert (entry.key if entry else None, why) == (key, reason)


@pytest.mark.parametrize(
    ("name", "key"),
    [
        ("Aqua Marina 2", "aqua-marina"),
        ("AquaMarina", "aqua-marina"),
        ("Rouche rocks", "raouche-rock"),
        ("Raouche Rocks", "raouche-rock"),
    ],
)
def test_the_names_the_check_added_are_names_of_the_entry(matcher, name, key):
    assert [entry.key for entry in matcher.by_name(name)] == [key]


def test_boulevard_heights_stands_in_baouchriye(entries):
    entry = next(entry for entry in entries if entry.key == "boulevard-heights")
    assert entry.place == ("Baouchriye", "Metn")
    assert entry.fixed.startswith("2026-12-09")


def test_writing_the_check_file_again_keeps_the_marks(tmp_path):
    from crawler.graph import commands

    path = tmp_path / "check.md"
    path.write_text(
        "### aub (university)\n\nCheck: [x] right   [ ] fix   Note:\n\n"
        "### ndu (university)\n\nCheck: [ ] right   [x] fix   Note: the place\n",
        encoding="utf-8",
    )
    assert commands.marks_of(path) == {
        "aub": "Check: [x] right   [ ] fix   Note:",
        "ndu": "Check: [ ] right   [x] fix   Note: the place",
    }
    assert commands.marks_of(tmp_path / "none.md") == {}


def test_an_amenity_chunk_is_recognised_without_a_model():
    assert extract.names_any_amenity("Parking: 2, مولد كهربائي")
    assert not extract.names_any_amenity("Spacious and bright, call today")


# --- The resolver's rules (point 5) ------------------------------------------------------


def listing(node, site, **values):
    defaults = {
        "document_id": node,
        "lang": "en",
        "variant_group": None,
        "place_id": 7,
        "place_level": "locality",
        "place_name": "Badaro",
        "property_type": "office",
        "area_m2": 130.0,
        "price_monthly": 2000.0,
        "bedrooms": None,
    }
    return resolve.ListingRow(node=node, site_key=site, **{**defaults, **values})


def test_two_pages_of_one_listing_are_folded_into_the_english_one():
    rows = [
        listing(2, "pbm", lang="ar", variant_group="pbm:1"),
        listing(5, "pbm", lang="en", variant_group="pbm:1"),
        listing(6, "pbm", lang="en", variant_group="pbm:2"),
    ]
    (merge,) = resolve.same_listing(rows)
    assert (merge.kept, merge.merged, merge.rule, merge.kind) == (5, 2, "same_listing", "merge")
    assert "pbm:1" in merge.reason


def test_a_variant_group_never_joins_two_sites():
    rows = [
        listing(1, "pbm", variant_group="x"),
        listing(2, "isold", variant_group="x"),
    ]
    assert resolve.same_listing(rows) == []


def test_one_property_on_two_sites_gets_an_edge_not_a_merge():
    found, ambiguous = resolve.same_property([listing(1, "isold"), listing(2, "pbm")])
    assert ambiguous == 0
    assert [(c.kept, c.merged, c.rule, c.kind) for c in found] == [(1, 2, "same_property", "edge")]
    assert "Badaro" in found[0].reason and "130 m²" in found[0].reason


@pytest.mark.parametrize(
    "change",
    [
        {"place_id": 8},
        {"property_type": "shop"},
        {"area_m2": 131.0},
        {"price_monthly": 2100.0},
        {"price_monthly": None},
        {"area_m2": None},
        {"place_level": "district"},
        {"property_type": None},
    ],
)
def test_one_different_or_missing_value_is_not_the_same_property(change):
    found, _ = resolve.same_property([listing(1, "isold"), listing(2, "pbm", **change)])
    assert found == []


def test_bedrooms_must_agree_only_when_both_sites_give_them():
    differ = [listing(1, "isold", bedrooms=2), listing(2, "pbm", bedrooms=3)]
    one_side = [listing(1, "isold", bedrooms=2), listing(2, "pbm")]
    assert resolve.same_property(differ)[0] == []
    assert len(resolve.same_property(one_side)[0]) == 1


@pytest.mark.parametrize(
    ("one", "other", "field"),
    [
        ({"bathrooms": 3}, {"bathrooms": 4}, "bathrooms"),
        ({"furnished": True}, {"furnished": False}, "furnished"),
        ({"floor": "4"}, {"floor": "Ground"}, "floor"),
    ],
)
def test_a_stated_field_that_disagrees_is_not_the_same_property(one, other, field):
    # Merges 108 and 114 of the first run: same place, type, area and rent,
    # and 4 bathrooms on one page against 5 (3 against 4) on the other.
    first, second = listing(1, "isold", **one), listing(2, "pbm", **other)
    assert resolve.disagreement(first, second) == field
    assert resolve.same_property([first, second])[0] == []


def test_a_field_only_one_page_states_does_not_stop_the_pair():
    first = listing(1, "isold", bathrooms=4, floor="6", furnished=True)
    second = listing(2, "pbm")
    assert resolve.disagreement(first, second) is None
    assert len(resolve.same_property([first, second])[0]) == 1
    assert (
        resolve.disagreement(listing(1, "isold", floor="4th"), listing(2, "pbm", floor="4TH"))
        is None
    )


def test_two_listings_of_one_site_with_the_same_values_are_left_alone():
    rows = [listing(1, "isold"), listing(2, "pbm"), listing(3, "pbm")]
    assert resolve.same_property(rows) == ([], 1)


def test_the_same_site_is_never_its_own_other_site():
    assert resolve.same_property([listing(1, "pbm"), listing(2, "pbm")]) == ([], 0)


def test_a_folded_page_is_not_paired_a_second_time():
    rows = [
        listing(1, "pbm", lang="en", variant_group="pbm:1"),
        listing(2, "pbm", lang="ar", variant_group="pbm:1"),
        listing(3, "isold"),
    ]
    merges, counts = resolve.candidates([], rows)
    assert [(c.rule, c.kept, c.merged) for c in merges] == [
        ("same_listing", 1, 2),
        ("same_property", 1, 3),
    ]
    assert counts["same_property_ambiguous_groups"] == 0


def test_the_same_name_in_the_same_place_is_one_node_and_elsewhere_two():
    nodes = [
        resolve.NamedNode(1, "Place", "Zouk Mosbeh", "ذوق مصبح", "40"),
        resolve.NamedNode(2, "Place", "Zouk-Mosbeh", None, "40"),
        resolve.NamedNode(3, "Place", "Zouk Mosbeh", None, "41"),
        resolve.NamedNode(4, "Landmark", "LAU", None, "Blat, Jbeil"),
        resolve.NamedNode(5, "Landmark", "LAU", None, "Koraytem, Beirut"),
    ]
    assert [(c.kept, c.merged) for c in resolve.same_name(nodes)] == [(1, 2)]


def test_the_check_order_is_fixed_and_not_the_order_of_the_ids():
    keys = [("same_listing", f"Listing:{n}", f"Listing:{n + 1}") for n in range(1, 30)]
    ordered = sorted(keys, key=lambda key: resolve.check_order(*key))
    assert ordered == sorted(keys, key=lambda key: resolve.check_order(*key))
    assert ordered != keys


# --- Names in a text (points 6 and 9) -------------------------------------------------------


@pytest.fixture(scope="module")
def graph_names():
    nodes = [
        names.Node(1, "Place", "187", "Dfouny", "الدفوني", "locality"),
        names.Node(2, "Place", "2", "Beirut", "بيروت", "district"),
        names.Node(3, "Place", "125", "Zouk Mosbeh", "ذوق مصبح", "locality"),
        names.Node(4, "Place", "131", "Kaslik", "الكسليك", "locality"),
        names.Node(5, "Landmark", "lau-beirut", "LAU Beirut campus", None),
        names.Node(6, "Landmark", "lau-byblos", "LAU Byblos campus", None),
        names.Node(7, "Amenity", "water well", "water well", None),
        names.Node(8, "PropertyType", "apartment", "apartment", None),
        names.Node(9, "Place", "8", "Jbeil", "جبيل", "district"),
        names.Node(10, "Place", "112", "Jbeil Town", "جبيل", "locality"),
    ]
    aliases = [
        (1, "Dfouny"),
        (1, "الدفوني"),
        (2, "Beirut"),
        (2, "بيروت"),
        (3, "Zouk Mosbeh"),
        (3, "Zouk-Mosbeh"),
        (3, "ذوق مصبح"),
        (4, "Kaslik"),
        (4, "الكسليك"),
        (5, "LAU"),
        (6, "LAU"),
        (7, "well"),
        (7, "water well"),
        (8, "apartments"),
        (8, "شقق"),
        (9, "Jbeil"),
        (9, "جبيل"),
        (10, "Jbeil Town"),
        (10, "جبيل"),
    ]
    return names.Names.build(nodes, aliases)


def keys(found):
    return [(item.node.type, item.node.key) for item in found]


def test_an_arabic_place_name_is_found_with_its_particle_and_article(graph_names):
    assert keys(graph_names.find("مكتب في الدفوني")) == [("Place", "187")]
    assert keys(graph_names.find("شقق بالكسليك")) == [
        ("PropertyType", "apartment"),
        ("Place", "131"),
    ]
    assert keys(graph_names.find("والكسليك")) == [("Place", "131")]


def test_names_are_whole_words_and_the_longest_wins(graph_names):
    assert keys(graph_names.find("offices in Zouk-Mosbeh, Keserwan")) == [("Place", "125")]
    assert graph_names.find("the Kaslikian coast") == []
    assert keys(graph_names.find("Jbeil Town")) == [("Place", "112")]


def test_a_name_two_nodes_share_gives_both(graph_names):
    assert keys(graph_names.find("near LAU")) == [
        ("Landmark", "lau-beirut"),
        ("Landmark", "lau-byblos"),
    ]


def test_a_common_word_is_not_a_node(graph_names):
    assert graph_names.find("as well as parking") == []
    assert keys(graph_names.find("a water well")) == [("Amenity", "water well")]


def test_only_a_locality_named_in_arabic_gets_its_latin_spellings(graph_names):
    assert graph_names.other_spellings("مكتب في الدفوني في بيروت") == ["Dfouny"]
    assert graph_names.other_spellings("office in Dfouny, Beirut") == []
    # A district is in too many listings; a name two places share is not decided.
    assert graph_names.other_spellings("شقق في بيروت") == []
    assert graph_names.other_spellings("شقة في جبيل") == []
    assert graph_names.other_spellings("شقق في ذوق مصبح") == ["Zouk Mosbeh"]


def test_spellings_join_the_keyword_search_as_phrases_on_the_side_of_their_script():
    from crawler.rag import retrieve

    english, simple = retrieve.keyword_terms(
        "مكتب في الدفوني", ("Dfouny", "Sin El Fil", "سن الفيل")
    )
    assert english == '"Dfouny" or "Sin El Fil"'
    assert simple == 'مكتب or الدفوني or "سن الفيل"'
    assert retrieve.keyword_terms("office in Dfouny") == ("office or in or Dfouny", "")


def test_the_arabic_place_names_file_loads_and_is_arabic():
    from crawler.graph import build

    found = build.arabic_place_names(str(ROOT / "config" / "place-names-ar.yaml"))
    assert found[("beirut", "dfouny")] == ("الدفوني",)
    assert found[("keserwan", "zouk mosbeh")][0] == "ذوق مصبح"
    assert len(found) > 200
    for arabic in found.values():
        assert all(re.search("[؀-ۿ]", name) for name in arabic)
    assert build.arabic_place_names(str(ROOT / "config" / "no-such-file.yaml")) == {}


# --- The walk (point 7): depth, cycles, hubs -------------------------------------------------

# 1 -a- 2 -b- 3 -c- 4, and 3 -d- 1 closes a triangle.
TRIANGLE = [(10, 1, 2), (11, 2, 3), (12, 3, 4), (13, 3, 1)]


def test_the_walk_stops_at_the_depth_asked():
    assert traverse.walk(TRIANGLE, 1, 1) == ({1: 0, 2: 1, 3: 1}, {10, 13})
    reached, used = traverse.walk(TRIANGLE, 1, 2)
    assert reached == {1: 0, 2: 1, 3: 1, 4: 2}
    assert used == {10, 11, 12, 13}


def test_the_walk_goes_both_ways_along_an_edge():
    reached, _ = traverse.walk(TRIANGLE, 4, 1)
    assert reached == {4: 0, 3: 1}


def test_a_cycle_does_not_make_the_walk_longer_or_count_a_node_twice():
    reached, used = traverse.walk(TRIANGLE, 1, 3)
    # Round the triangle and back at 1: still step 0, and nothing new.
    assert reached == {1: 0, 2: 1, 3: 1, 4: 2}
    assert used == {10, 11, 12, 13}
    ring = [(1, 1, 2), (2, 2, 3), (3, 3, 1)]
    assert traverse.walk(ring, 1, 3) == ({1: 0, 2: 1, 3: 1}, {1, 2, 3})


def test_the_depth_is_never_more_than_the_limit():
    chain = [(n, n, n + 1) for n in range(1, 10)]
    reached, _ = traverse.walk(chain, 1, 99)
    assert max(reached.values()) == traverse.MAX_DEPTH
    assert traverse.clamp_depth(0) == 1 and traverse.clamp_depth(99) == traverse.MAX_DEPTH


def test_a_hub_is_reached_but_not_crossed_and_the_start_is_always_expanded():
    # 1 - 2 (hub: 4 edges) - 3, 4, 5
    star = [(1, 1, 2), (2, 2, 3), (3, 2, 4), (4, 2, 5)]
    reached, used = traverse.walk(star, 1, 2, hub=3)
    assert reached == {1: 0, 2: 1} and used == {1}
    assert traverse.walk(star, 1, 2, hub=4)[0] == {1: 0, 2: 1, 3: 2, 4: 2, 5: 2}
    assert traverse.walk(star, 2, 1, hub=3)[0] == {2: 0, 1: 1, 3: 1, 4: 1, 5: 1}


def test_an_edge_from_a_node_to_itself_is_not_walked():
    assert traverse.walk([(1, 1, 1), (2, 1, 2)], 1, 2) == ({1: 0, 2: 1}, {2})


def test_the_sql_walk_has_a_depth_limit_and_a_cycle_guard():
    assert "WITH RECURSIVE" in traverse._WALK
    assert "w.depth < :depth" in traverse._WALK
    assert "= ANY(w.path)" in traverse._WALK


# --- Graph mode of /ask: the plan (pure) -------------------------------------


def plan_of(question, graph_names):
    from crawler.rag import graph_answer

    stands = {5: "Koraytem, Beirut", 6: "Blat, Jbeil"}
    return graph_answer.plan(question, graph_names, stands)


def roles(planned):
    return {(entity.type, entity.key): entity.role for entity in planned.entities}


def test_a_place_is_the_anchor_when_no_landmark_is_named(graph_names):
    planned = plan_of("Which apartments are for rent in Kaslik?", graph_names)
    assert planned.places == [[4]]
    assert planned.landmarks == []
    assert planned.property_types == ["apartment"]
    assert roles(planned)[("Place", "131")] == "anchor"
    assert roles(planned)[("PropertyType", "apartment")] == "preference"


def test_a_place_next_to_a_landmark_only_tells_two_landmarks_apart(graph_names):
    planned = plan_of("Which apartments near LAU in Beirut rent for less?", graph_names)
    assert planned.landmarks == [[5]]
    assert planned.places == []
    assert roles(planned)[("Landmark", "lau-beirut")] == "anchor"
    assert roles(planned)[("Landmark", "lau-byblos")] == "not used"
    assert roles(planned)[("Place", "2")] == "tells apart"


def test_a_name_of_two_landmarks_takes_both_and_says_so(graph_names):
    planned = plan_of("Which apartments are near LAU?", graph_names)
    assert sorted(planned.landmarks[0]) == [5, 6]
    assert any("does not say which" in note for note in planned.notes)


def test_an_amenity_marks_and_never_selects(graph_names):
    planned = plan_of("Which apartments have a water well?", graph_names)
    assert planned.amenities == [7]
    assert not planned.anchored
    assert roles(planned)[("Amenity", "water well")] == "mark"
    assert any("incomplete" in note for note in planned.notes)


def test_the_area_hop_needs_a_question_about_the_area_not_a_size(graph_names):
    size = plan_of("What is the total area of the apartment in Kaslik?", graph_names)
    assert (size.area_hop, size.district_hop) == (False, False)
    asked = plan_of("In which district is Kaslik, and what is in that district?", graph_names)
    assert (asked.area_hop, asked.district_hop) == (True, True)


def test_bedrooms_and_furnished_are_preferences(graph_names):
    from crawler.rag import graph_answer

    planned = plan_of("3-bedroom furnished apartments in Kaslik", graph_names)
    assert (planned.bedrooms, planned.furnished) == (3, True)
    assert graph_answer.bedrooms_asked("شقة من غرفتي نوم") == 2
    assert graph_answer.bedrooms_asked("an office") is None
    fits = {"property_type": "apartment", "bedrooms": 3, "furnished": True}
    assert graph_answer.fit(fits, planned) == 0
    assert graph_answer.fit({"property_type": "office"}, planned) == 3


def test_a_source_shows_fields_graph_and_text():
    from crawler.rag import graph_answer

    fields = graph_answer.fields_line(
        {
            "property_type": "apartment",
            "price_amount": 800,
            "price_currency": "USD",
            "price_period": "month",
            "area_m2": 120.0,
            "bedrooms": 2,
            "furnished": False,
        },
        "Kaslik, Keserwan",
    )
    assert fields == (
        "type apartment; place Kaslik, Keserwan; price 800 USD per month; area 120 m²; "
        "2 bedrooms; not furnished"
    )
    near = {"edge": "NEAR", "target": "USEK", "evidence": "next to USEK", "distance": "next"}
    hop = {
        "edge": "LOCATED_IN",
        "target": "Kaslik",
        "evidence": "Kaslik, Keserwan",
        "via": "USEK LANDMARK_IN Kaslik; the listing is in the same place and is not said "
        "to be near it",
    }
    text = graph_answer.source_text(fields, [near, hop], "A flat.")
    assert 'NEAR USEK (next). The listing says: "next to USEK".' in text
    assert "not said to be near it" in text
    assert text.endswith("Text: A flat.")
    assert graph_answer.source_text("none", [], "x") == "Fields: none\nGraph: none\nText: x"


# --- The fresh reading: a sample fixed before it is seen -----------------------


def test_the_reading_takes_the_first_edges_in_hash_order_per_type():
    from crawler.graph import reading

    edges = [(n, "NEAR", str(100 + n), "aub", "AUB", {}, 1) for n in range(30)]
    edges += [(900, "HAS_AMENITY", "7", "generator", "generator", {}, 1)]
    chosen = reading.choose(edges, 20)
    assert len(chosen["NEAR"]) == 20
    assert chosen["HAS_AMENITY"] == [edges[-1]] and chosen["IN_PROJECT"] == []
    hashes = [reading.order(e[1], e[2], e[3]) for e in chosen["NEAR"]]
    assert hashes == sorted(hashes)
    left_out = [e for e in edges[:30] if e not in chosen["NEAR"]]
    assert min(reading.order(e[1], e[2], e[3]) for e in left_out) > hashes[-1]
    # The order does not depend on the order the database gives.
    assert reading.choose(list(reversed(edges)), 20) == chosen


def test_a_reading_mark_counts_only_when_exactly_one_box_is_crossed():
    from crawler.graph import reading

    assert reading.verdict(reading.BLANK) is None
    assert reading.verdict(reading.BLANK.replace("[ ] wrong", "[x] wrong")) == "wrong"
    mention = reading.BLANK.replace("[ ] mention", "[x] mention") + " NDU highway"
    assert reading.verdict(mention) == "mention"
    both = reading.BLANK.replace("[ ] right", "[x] right").replace("[ ] wrong", "[x] wrong")
    assert reading.verdict(both) is None
    assert reading.around("a b c near AUB d e", "near aub", width=4) == "…b c near AUB d e"


# --- Names the seed lacks: what the rule leaves out ----------------------------


def test_plain_places_and_general_words_are_left_out_of_the_second_check(graph_names):
    from crawler.graph import lacking

    assert lacking.why_left_out("Kaslik", graph_names) == "place"
    assert lacking.why_left_out("the highway", graph_names) == "general"
    assert lacking.why_left_out("Beirut's top restaurants", graph_names) == "place"
    assert lacking.why_left_out("Zouk Mosbeh main road", graph_names) == "place"
    assert lacking.why_left_out("الطريق السريع", graph_names) == "general"
    assert lacking.why_left_out("main roads and services", graph_names) == "general"


def test_a_name_with_a_word_of_its_own_stays_in_the_second_check(graph_names):
    from crawler.graph import lacking

    assert lacking.why_left_out("Beirut port", graph_names) is None
    assert lacking.why_left_out("Armenia street", graph_names) is None
    assert lacking.why_left_out("Casino du Liban", graph_names) is None
    assert lacking.left_over("Beirut port", graph_names) == (["port"], True)
    line = lacking.BLANK.replace("[ ] add", "[x] add") + " a hospital in Jbeil"
    assert lacking.LINE.match(line).group(1) == "x"


# --- The rules added after the first full run (entry #81) ---------------------------------


def test_a_landmark_that_is_only_part_of_a_road_name_is_not_near(matcher):
    # Confidence 13689: "NDU highway" made a NEAR to NDU in the first run.
    chunk = "Located in Zouk Mosbeh, NDU highway this office is 60sqm. Parking next to NDU."
    chain = ["Zouk Mosbeh", "Keserwan"]
    road = check(
        fact(name="NDU", evidence="Located in Zouk Mosbeh, NDU highway this office is 60sqm"),
        chunk=chunk,
        chain=chain,
        matcher=matcher,
    )
    assert reasons(road) == ["road_name"] and road.facts == []
    # The same name once as a road and once on its own is still near.
    both = check(
        fact(name="NDU", evidence="NDU highway this office is 60sqm. Parking next to NDU"),
        chunk=chunk,
        chain=chain,
        matcher=matcher,
    )
    assert reasons(both) == [] and [f.target_key for f in both.facts] == ["ndu"]


@pytest.mark.parametrize(
    "evidence",
    ["on NDU road", "NDU Street", "off the NDU Highway", "على طريق مطار بيروت", "شارع ABC"],
)
def test_the_words_of_a_road_in_both_languages(matcher, evidence):
    entry = next(
        e
        for e in matcher.entries
        if e.key in ("ndu", "beirut-airport", "abc-achrafieh")
        and any(m.entry.key == e.key for m in matcher.mentions(evidence))
    )
    assert extract.only_in_a_road_name(evidence, entry, matcher)
    assert not extract.only_in_a_road_name("5 minutes from NDU", entry, matcher)


def test_a_seed_project_given_as_a_landmark_is_in_the_project_when_the_evidence_says_in(matcher):
    chunk = (
        "Furnished Chalet For Rent In Samaya kaslik. Pool and beach access. "
        "Two minutes from Malibu Bay Resort."
    )
    chain = ["Kaslik", "Keserwan"]
    result = check(
        fact("NEAR", "Landmark", "Samaya kaslik", "Furnished Chalet For Rent In Samaya kaslik"),
        fact("NEAR", "Landmark", "Malibu Bay Resort", "Two minutes from Malibu Bay Resort"),
        chunk=chunk,
        chain=chain,
        matcher=matcher,
    )
    # "in Samaya" is IN_PROJECT by the rule; "two minutes from" a project
    # stays refused: the ontology has no NEAR to a project.
    assert [(f.edge, f.target_type, f.target_key, f.rule) for f in result.facts] == [
        ("IN_PROJECT", "Project", "samaya", "project_in")
    ]
    assert reasons(result) == ["landmark_not_in_seed"]


@pytest.mark.parametrize(
    ("evidence", "said"),
    [
        ("located in Malibu Bay Resort", True),
        ("for rent in Down town/Damac Tower", True),
        ("في منتجع هوليداي بيتش زوق مصبح", True),
        ("in Kaslik, 5 minutes from Malibu Bay Resort", False),
        ("Malibu Bay Resort, Kaslik", False),
        ("an apartment in Kaslik with a view of Malibu Bay Resort", False),
    ],
)
def test_in_or_at_a_project_is_read_from_the_words_before_its_name(matcher, evidence, said):
    projects = [entry for entry in matcher.entries if entry.node_type == "Project"]
    assert extract.said_to_be_in(evidence, projects, matcher) is said


def test_a_fact_the_model_gave_rightly_is_not_marked_as_the_rules(matcher):
    chunk = "Office for rent in Forty Four Tower, Dekwaneh."
    result = check(
        fact("IN_PROJECT", "Project", "Forty Four Tower", "Office for rent in Forty Four Tower"),
        chunk=chunk,
        chain=["Dekwaneh", "Metn"],
        matcher=matcher,
    )
    assert [(f.target_key, f.rule) for f in result.facts] == [("forty-four-tower", "")]


def test_the_airport_is_found_when_the_model_drops_the_article(matcher):
    chunk = "The flat is minutes away from the airport."
    result = check(
        fact(name="airport", evidence="minutes away from the airport"),
        chunk=chunk,
        chain=["Brazilia", "Baabda"],
        matcher=matcher,
    )
    assert [f.target_key for f in result.facts] == ["beirut-airport"]


def test_the_second_seed_check_added_its_names(entries, matcher):
    assert len(entries) == 78
    for name, key in [
        ("44 Tower", "forty-four-tower"),
        ("Mariott", "marriott-jnah"),
        ("Fakra Club", "faqra-club"),
        ("siwar resort", "siwar-beach-resort"),
        ("الأمن العام", "general-security"),
        ("بيروت سوكس", "beirut-souks"),
    ]:
        assert key in {entry.key for entry in matcher.by_name(name)}, name


def test_the_price_is_shown_as_the_site_states_it_and_nothing_else():
    from crawler.rag import graph_answer

    yearly = {
        "price_amount": 18000,
        "price_currency": "USD",
        "price_period": "year",
        "price_monthly": 1500,
    }
    # D-123: the computed monthly rent is no longer part of the price.
    assert graph_answer.price_part(yearly, "derived:from year") == "price 18,000 USD per year"
    monthly = {**yearly, "price_amount": 1500, "price_period": "month"}
    assert graph_answer.price_part(monthly, "derived:from month") == "price 1,500 USD per month"
    # iSOLD 600: "$7,000 / month" for 28 m2 in the price field, held out by the price rules.
    held = {"price_amount": 7000, "price_currency": "USD", "price_period": "month"}
    said = graph_answer.price_part(held, "none:stated, not plausible")
    assert said.startswith("price 7,000 USD per month (as the site's price field states it;")
    assert "stated, not plausible" in said
    unknown = {"price_amount": 3200000, "price_currency": "USD", "price_period": "unknown"}
    assert graph_answer.price_part(unknown).startswith("price 3,200,000 USD, no period stated")


def test_the_type_the_question_names_is_kept():
    from crawler.rag import graph_answer

    assert graph_answer.fits_type({"property_type": "office"}, "", ["office"])
    assert not graph_answer.fits_type({"property_type": "shop"}, "Shop for rent", ["office"])
    # Confidence's coarse type: the title says which.
    commercial = {"property_type": "commercial"}
    assert graph_answer.fits_type(commercial, "Office for Rent/Prime Location", ["office"])
    assert graph_answer.fits_type(commercial, "مكتب للإيجار في الأشرفية", ["office"])
    assert not graph_answer.fits_type(commercial, "Shop for rent, Achrafieh", ["office"])
    assert not graph_answer.fits_type({}, "Office for rent", ["office"])


def test_the_job_says_a_fallback_itself():
    from crawler.rag import graph_answer

    english = graph_answer.said_first(False, [("IN_PROJECT", "Samaya", "Kaslik")])
    assert english[0].startswith("No listing is recorded as in Samaya; the listings below are")
    assert "in Kaslik" in english[0]
    near = graph_answer.said_first(False, [("NEAR", "Hotel Dieu", "Achrafieh")])
    assert near[0].startswith("No listing is recorded as near Hotel Dieu")
    arabic = graph_answer.said_first(True, [("NEAR", "مستشفى الروم", "الأشرفية")])
    assert "بالقرب من مستشفى الروم" in arabic[0] and "الأشرفية" in arabic[0]
    assert graph_answer.said_first(False, []) == []


def test_no_listing_of_the_type_asked_for_is_said_by_the_job_alone():
    from crawler.rag import graph_answer

    kinds = ["commercial", "apartment", "commercial", "", "building"]
    english = graph_answer.none_of_the_type(False, ["offices"], kinds)
    assert english.startswith("None of the listings reached is of the type asked for (offices).")
    assert "1 apartment, 1 building, 2 commercial, 1 no type" in english
    arabic = graph_answer.none_of_the_type(True, ["مكاتب"], kinds)
    assert "(مكاتب)" in arabic and "2 commercial" in arabic


def test_a_rules_match_given_as_a_fact_is_asked_again_and_then_said_by_the_job():
    from crawler.rag import graph_answer

    pairs = [(1, 4)]
    fact = "The apartment is listed on more than one site [1][2][4]."
    assert graph_answer.unsaid_pairs(fact, pairs) == [(1, 4)]
    assert "probably the same property" in graph_answer.pair_problems(fact, pairs)[0]
    assert graph_answer.said_last(False, fact, pairs)[0].startswith(
        "Sources [1] and [4] are probably the same property"
    )
    assert "على الأرجح" in graph_answer.said_last(True, fact, pairs)[0]
    doubt = "Sources [1] and [4] are probably the same property [1][4]."
    assert graph_answer.pair_problems(doubt, pairs) == []
    assert graph_answer.said_last(False, doubt, pairs) == []
    # Only one of the two is cited: nothing is claimed about the pair.
    assert graph_answer.pair_problems("A flat at 1,200 USD [1].", pairs) == []


def test_a_probable_pair_is_never_worded_as_a_fact():
    from crawler.rag import graph_answer

    line = graph_answer.fact_line(
        {"edge": "SAME_PROPERTY_AS", "target": "2", "evidence": "isold 1 and pbm 2: both ..."}
    )
    assert line.startswith("PROBABLY_SAME_PROPERTY as source [2]")
    assert "not confirmed" in line


def test_the_graph_prompt_carries_the_notes_and_the_new_rules():
    from crawler.rag import graph_answer, prompts

    prompt = prompts.load(str(ROOT / "prompts"), graph_answer.PROMPT_VERSION)
    assert graph_answer.PROMPT_VERSION == "answer_graph.v3"
    assert "{notes}" in prompt.user and "{question}" in prompt.user
    for words in (
        "monthly rent, computed by the job",
        "Never give the computed figure as a source's price",
        "probably the same property",
        "LOCATED_IN",
        "a shop is not an",
        "doubtful",
    ):
        assert words in prompt.system, words


def test_the_job_states_whether_two_sources_ask_the_same_monthly_rent():
    """D-123: the comparison is the job's note; the sources keep the site's price."""
    from crawler.rag import graph_answer

    def row(n, site, monthly, area=500.0, place="Bourj Hammoud, Metn"):
        return {
            "n": n,
            "site": site,
            "place": place,
            "area": area,
            "monthly": monthly,
            "currency": "USD",
        }

    rows = [
        row(1, "confidence", 5000),
        row(2, "pbm", 5000.0),
        row(3, "pbm", 4000, area=400.0),
        row(4, "isold", 4500),
        row(5, "isold", 5000),
    ]
    notes = graph_answer.rent_notes(rows, [])
    assert notes[0] == (
        "monthly rent, computed by the job from the prices the sites state: "
        "source [1] 5,000 USD and source [2] 5,000 USD: the same"
    )
    assert any("source [1] 5,000 USD and source [4] 4,500 USD: not the same" in n for n in notes)
    # One site is not compared with itself; another area is not the same property.
    assert not any("source [3]" in n for n in notes)
    assert not any("[2] 5,000 USD and source [3]" in n for n in notes)
    # A pair the resolver joined is compared even if a field is missing.
    joined = [row(1, "pbm", 1500, area=None), row(2, "isold", 1500, area=None)]
    assert graph_answer.rent_notes(joined, []) == []
    assert graph_answer.rent_notes(joined, [(2, 1)])[0].endswith(": the same")
    # No monthly rent (held out by the price rules), no note.
    assert graph_answer.rent_notes([row(1, "pbm", None), row(2, "isold", 5000)], []) == []
    many = [row(n, "pbm" if n % 2 else "isold", 1000) for n in range(1, 9)]
    assert len(graph_answer.rent_notes(many, [])) == graph_answer.RENT_NOTES


# --- The optional link layer (P17, D-126) ---------------------------------------------


def test_the_link_layer_is_not_one_of_the_ten_edge_types():
    assert len(ontology.EDGE_TYPES) == 10
    assert set(ontology.LINK_EDGE_TYPES) == {"CO_LISTED"}
    assert not set(ontology.LINK_EDGE_TYPES) & set(ontology.EDGE_TYPES)
    edge = ontology.LINK_EDGE_TYPES["CO_LISTED"]
    assert (edge.source, edge.target, edge.origin) == ("Listing", "Listing", "links")
    ontology.check_edge("CO_LISTED", "Listing", "Listing")
    with pytest.raises(ontology.OntologyError):
        ontology.check_edge("CO_LISTED", "Listing", "Place")
    document = (ROOT / "graph" / "ontology.md").read_text(encoding="utf-8")
    assert edge.definition in document


def test_listings_next_to_each_other_on_a_list_page_are_a_pair():
    from crawler.graph import links

    rows = [
        # page, link id, listing node
        (1, 10, 100),
        (1, 11, 101),
        (1, 12, 101),  # the same listing twice in a row: no pair
        (1, 13, 102),
        (2, 20, 102),  # the first of the next page: not next to 102 of page 1
        (2, 21, 101),
        (3, 30, 100),
        (3, 31, 101),  # the pair of page 1 again
    ]
    assert links.adjacent_pairs(rows) == {
        (100, 101): [1, 3],
        (101, 102): [1, 2],
    }


def test_a_co_listed_fact_says_it_is_not_near_the_thing():
    from crawler.rag import graph_answer

    line = graph_answer.fact_line(
        {"edge": "CO_LISTED", "target": "IN_PROJECT Samaya Beach Resort", "evidence": ""}
    )
    assert "next to a listing with IN_PROJECT Samaya Beach Resort" in line
    assert "not said to be near it or in it" in line


def test_the_node_search_matches_word_starts_not_inside_words():
    wanted = "ndu"
    assert traverse.word_match("NDU", wanted)
    assert traverse.word_match("Notre Dame University (NDU)", wanted)
    assert traverse.word_match("NDU-Louaize campus", wanted)
    assert not traverse.word_match("Industrial warehouse for rent", wanted)
    assert not traverse.word_match("Fanar industrial zone", wanted)
    from crawler.core.places import normalize_alias

    assert traverse.word_match("جامعة اللويزة", normalize_alias("لويزة"))
    assert not traverse.word_match("anything", "")


def test_the_node_search_puts_named_things_before_listings():
    order = traverse.SEARCH_ORDER
    assert order["Landmark"] < order["Project"] < order["Place"] < order["Listing"]
    assert max(order.values()) == order["Listing"]
