"""Hybrid search and cited answers (P14), with the fake model only."""

import json
from pathlib import Path

import pytest

from crawler.core.settings import Settings
from crawler.models.providers.fake import FakeModelFailure, scripted_answer
from crawler.models.registry import embedding_model, embedding_model_name, language_model
from crawler.rag import prompts, refusal
from crawler.rag.answer import SCHEMA, BadModelAnswer, parse_answer, source_block
from crawler.rag.citations import check_citations
from crawler.rag.context import pick_balanced
from crawler.rag.fusion import rrf
from crawler.rag.query import normalize
from crawler.rag.retrieve import KEYWORDS, VECTORS, KeywordHit, VectorHit, fuse, keyword_terms

ROOT = Path(__file__).resolve().parents[2]

# --- fusion ---------------------------------------------------------------


def test_rrf_adds_one_over_k_plus_position_from_each_ranking() -> None:
    fused = rrf({"a": ["x", "y", "z"], "b": ["y", "w"]}, k=60)
    scores = {item.key: item.score for item in fused}
    assert scores["y"] == pytest.approx(1 / 62 + 1 / 61)
    assert scores["x"] == pytest.approx(1 / 61)
    assert scores["w"] == pytest.approx(1 / 62)
    assert fused[0].key == "y"
    assert fused[0].positions == {"a": 2, "b": 1}


def test_rrf_uses_positions_only_so_raw_scores_need_no_scaling() -> None:
    # Two rankings of the same keys in the same order fuse to that order,
    # whatever their own scores were.
    fused = rrf({"a": ["p", "q", "r"], "b": ["p", "q", "r"]})
    assert [item.key for item in fused] == ["p", "q", "r"]


def test_rrf_counts_a_key_repeated_in_one_ranking_once() -> None:
    fused = rrf({"a": ["x", "x", "y"]}, k=60)
    assert fused[0].score == pytest.approx(1 / 61)
    assert fused[0].positions == {"a": 1}


def test_rrf_ties_are_broken_by_the_best_single_position_then_the_key() -> None:
    fused = rrf({"a": ["m", "n"], "b": ["n", "m"]})
    assert fused[0].score == pytest.approx(fused[1].score)
    assert [item.key for item in fused] == ["m", "n"]


def test_a_hit_found_by_both_sides_beats_one_found_by_a_single_side() -> None:
    fused = rrf({"a": ["only-a", "both"], "b": ["only-b", "both"]})
    assert fused[0].key == "both"


def keyword(prop: str, doc: int, site: str = "s1", rank: float = 0.5) -> KeywordHit:
    return KeywordHit(prop, doc, site, rank)


def vector(prop: str, doc: int, chunk: int, distance: float, site: str = "s1") -> VectorHit:
    return VectorHit(prop, doc, site, chunk, distance)


def test_fuse_keeps_both_sides_scores_for_every_hit() -> None:
    keywords = [keyword("p1", 1, rank=0.9), keyword("p2", 2, rank=0.4)]
    vectors = [vector("p2", 2, 20, 0.2), vector("p3", 3, 30, 0.3), vector("p1", 1, 10, 0.6)]
    hits = {hit.property: hit for hit in fuse(keywords, vectors, candidates=2, k=60)}
    assert hits["p2"].keyword_position == 2 and hits["p2"].vector_position == 1
    assert hits["p2"].keyword_rank == 0.4 and hits["p2"].vector_distance == 0.2
    # p1 is beyond the vector side's top 2: no vector position, but its
    # closest chunk still represents it, with its distance.
    assert hits["p1"].vector_position is None
    assert hits["p1"].chunk_id == 10 and hits["p1"].vector_distance == 0.6
    assert hits["p3"].keyword_position is None and hits["p3"].keyword_rank is None
    assert set(hits) == {"p1", "p2", "p3"}


def test_fuse_without_a_vector_is_the_keyword_ranking() -> None:
    hits = fuse([keyword("p1", 1), keyword("p2", 2)], [], candidates=50, k=60)
    assert [hit.property for hit in hits] == ["p1", "p2"]
    assert all(hit.chunk_id is None and hit.vector_position is None for hit in hits)


def test_one_hit_per_property() -> None:
    # The vector side already keeps one chunk per property; a property
    # that both sides find is one fused hit.
    hits = fuse([keyword("p1", 1)], [vector("p1", 9, 90, 0.1)], candidates=50, k=60)
    assert len(hits) == 1
    assert hits[0].document_id == 9  # the document of the closest chunk


def test_the_keyword_side_joins_words_with_or_and_sends_arabic_to_simple() -> None:
    english, simple = keyword_terms("Furnished studio near LAU or Byblos, 2 rooms")
    assert english == "Furnished or studio or near or LAU or Byblos or 2 or rooms"
    assert simple == "2"
    english, simple = keyword_terms("شقة للإيجار في الأشرفية")
    assert english == ""
    assert simple == "شقة or للإيجار or الأشرفية"
    assert keyword_terms("?!") == ("", "")


def test_the_two_ranking_names_are_the_ones_the_api_shows() -> None:
    assert (KEYWORDS, VECTORS) == ("keywords", "vectors")


# --- sources balanced across sites ----------------------------------------


def site_of(item: tuple[str, int]) -> str:
    return item[0]


def test_one_site_cannot_fill_every_place_when_another_has_hits() -> None:
    items = [("a", i) for i in range(10)] + [("b", 100), ("b", 101)]
    picked = pick_balanced(items, site_of, n=8, max_share=0.5)
    assert len(picked) == 8
    assert sum(1 for item in picked if item[0] == "b") == 2
    assert picked[:6] == [("a", i) for i in range(6)]


def test_balance_keeps_the_rank_order() -> None:
    items = [("a", 1), ("a", 2), ("a", 3), ("b", 4), ("a", 5), ("b", 6)]
    picked = pick_balanced(items, site_of, n=4, max_share=0.5)
    assert picked == [("a", 1), ("a", 2), ("b", 4), ("b", 6)]


def test_a_single_site_may_fill_every_place() -> None:
    items = [("a", i) for i in range(10)]
    assert pick_balanced(items, site_of, n=8, max_share=0.5) == items[:8]


def test_three_sites_share_the_places() -> None:
    items = [("a", i) for i in range(6)] + [("b", i) for i in range(6)] + [("c", 0)]
    picked = pick_balanced(items, site_of, n=6, max_share=0.5)
    counts = {site: sum(1 for item in picked if item[0] == site) for site in "abc"}
    assert counts == {"a": 3, "b": 2, "c": 1}


def test_a_small_share_still_gives_each_site_one_place() -> None:
    items = [("a", 1), ("a", 2), ("b", 3)]
    assert pick_balanced(items, site_of, n=2, max_share=0.1) == [("a", 1), ("b", 3)]


# --- the citation check -----------------------------------------------------


def test_valid_citations_are_kept_in_order_of_first_use() -> None:
    checked = check_citations("Badaro office for $1,200 [2]. Also one in Hamra [1][2].", [2, 1], 3)
    assert checked.cited == [2, 1]
    assert checked.dropped == []
    assert checked.supported
    assert checked.text == "Badaro office for $1,200 [2]. Also one in Hamra [1][2]."


def test_a_citation_to_a_source_that_was_not_retrieved_is_dropped() -> None:
    checked = check_citations("A flat in Jounieh [1]. A villa [7].", [1, 7], 3)
    assert checked.cited == [1]
    assert checked.dropped == [7]
    assert checked.text == "A flat in Jounieh [1]. A villa."


def test_an_answer_with_no_valid_citation_is_not_supported() -> None:
    checked = check_citations("Something [9].", [9], 3)
    assert not checked.supported
    assert check_citations("No marker at all.", [], 3).supported is False
    assert check_citations("Zero is not a source [0].", [0], 3).cited == []


def test_a_text_without_markers_falls_back_to_the_listed_citations() -> None:
    checked = check_citations("The rent is $800 per month.", [3], 3)
    assert checked.cited == [3]


def test_numbers_only_listed_are_ignored_when_the_text_has_markers() -> None:
    # Seen on lr-dev: the list also named an office for sale the text never used.
    checked = check_citations("An office for $1,100 [3].", [3, 7, 8], 8)
    assert checked.cited == [3]
    assert checked.dropped == []


# --- refusals ---------------------------------------------------------------


def test_retrieval_refuses_when_nothing_is_close_enough() -> None:
    assert refusal.refuse_before_model(0.62, max_distance=0.45)
    assert not refusal.refuse_before_model(0.30, max_distance=0.45)
    assert not refusal.refuse_before_model(0.45, max_distance=0.45)
    assert refusal.refuse_before_model(None, max_distance=0.45)


def test_the_model_refuses_or_an_unsupported_answer_is_refused() -> None:
    assert refusal.refusal_after_model(found=False, supported=False) == refusal.MODEL
    assert refusal.refusal_after_model(found=False, supported=True) == refusal.MODEL
    assert refusal.refusal_after_model(found=True, supported=False) == refusal.NO_VALID_CITATION
    assert refusal.refusal_after_model(found=True, supported=True) is None


# --- the model's answer -----------------------------------------------------


def test_the_answer_json_must_fit_the_schema() -> None:
    assert parse_answer({"found": True, "answer": " Yes [1] ", "citations": [1, 2.0]}) == (
        True,
        "Yes [1]",
        [1, 2],
    )
    for bad in (None, [], {"found": "yes", "answer": "x", "citations": []}, {"found": True}):
        with pytest.raises(BadModelAnswer):
            parse_answer(bad)
    assert set(SCHEMA["required"]) == {"found", "answer", "citations"}


def sources_prompt(question: str) -> str:
    prompt = prompts.load(str(ROOT / "prompts"), "answer_rag.v1")
    blocks = [
        source_block(
            1,
            {
                "site_key": "testsite",
                "title": "Office in Badaro",
                "heading_path": "Details",
                "text": "An office of 120 m2 in Badaro, $1,500 per month.",
            },
        ),
        source_block(
            2,
            {
                "site_key": "testsite2",
                "title": "Studio in Blat",
                "heading_path": "",
                "text": "A furnished studio near LAU Byblos.",
            },
        ),
    ]
    return prompt.fill(question=question, sources="\n\n".join(blocks))


def fake_json(question: str) -> dict:
    return json.loads(scripted_answer("", sources_prompt(question)))


def test_the_fake_model_cites_the_sources_that_share_the_question_s_words() -> None:
    assert fake_json("office in Badaro?") == {
        "found": True,
        "answer": "See the listing [1].",
        "citations": [1],
    }
    both = fake_json("studio near Byblos and office in Badaro")
    assert sorted(both["citations"]) == [1, 2]


def test_the_fake_model_says_not_found_when_no_source_shares_a_word() -> None:
    assert fake_json("helicopter landing pads")["found"] is False
    assert fake_json("fake-not-found office in Badaro")["found"] is False
    assert fake_json("fake-bad-citation")["citations"] == [99]


def test_the_fake_model_can_fail_always_or_once(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("tempfile.tempdir", str(tmp_path))
    with pytest.raises(FakeModelFailure):
        scripted_answer("", sources_prompt("fake-fail-always office"))
    prompt = sources_prompt("fake-fail-once office in Badaro")
    with pytest.raises(FakeModelFailure):
        scripted_answer("", prompt)
    assert json.loads(scripted_answer("", prompt))["citations"] == [1]


def test_the_registry_s_fake_llm_answers_from_sources() -> None:
    model = language_model(Settings(llm_provider="fake"))
    completion = model.complete("system", sources_prompt("office in Badaro"), schema=SCHEMA)
    assert completion.data is not None and completion.data["citations"] == [1]


# --- prompts as files -------------------------------------------------------


def test_every_prompt_file_has_a_system_and_a_user_part() -> None:
    files = sorted((ROOT / "prompts").glob("*.v*.md"))
    assert files, "no prompt files"
    for path in files:
        prompt = prompts.load(str(ROOT / "prompts"), path.stem)
        assert prompt.version == path.stem
        assert prompt.system and prompt.user


def test_the_answer_prompt_has_its_placeholders_and_rules() -> None:
    prompt = prompts.load(str(ROOT / "prompts"), "answer_rag.v1")
    assert "{question}" in prompt.user and "{sources}" in prompt.user
    assert "found" in prompt.system and "square brackets" in prompt.system
    assert "# answer_rag.v1" not in prompt.system  # the note for people is not sent


def test_filling_a_prompt_leaves_other_braces_alone() -> None:
    prompt = prompts.parse("t.v1", "note\n## system\nS\n## user\nQ: {question} {x}")
    assert prompt.fill(question="{a}") == "Q: {a} {x}"
    with pytest.raises(ValueError):
        prompts.parse("t.v1", "## user\nno system part")


# --- query vectors ------------------------------------------------------------


def test_a_query_is_normalized_before_its_vector_is_looked_up() -> None:
    assert normalize("  furnished   studio\n near LAU ") == "furnished studio near LAU"


def test_the_api_knows_the_model_name_without_building_the_model() -> None:
    for settings in (
        Settings(embedding_provider="fake", embedding_dimensions=1024),
        Settings(embedding_provider="ollama", embedding_model="bge-m3"),
    ):
        assert embedding_model_name(settings) == embedding_model(settings).name


# --- every site close enough gets candidates ---------------------------------


def test_each_site_s_closest_hits_join_the_vector_candidates_at_their_true_place() -> None:
    from crawler.rag.retrieve import vector_candidates

    vectors = [vector(f"a{i}", i, i, 0.10 + i / 100, site="a") for i in range(5)]
    vectors += [vector("b1", 50, 50, 0.20, site="b"), vector("b2", 51, 51, 0.21, site="b")]
    vectors += [vector("c1", 60, 60, 0.50, site="c")]
    chosen = vector_candidates(vectors, candidates=3, per_site=1, max_distance=0.38)
    # The top 3 (all site a), then site b's closest at its true position 6;
    # site c is beyond the refusal distance and stays out.
    assert chosen == [(1, "a0"), (2, "a1"), (3, "a2"), (6, "b1")]
    assert vector_candidates(vectors, candidates=3, per_site=0, max_distance=0.38) == chosen[:3]


def test_a_site_already_in_the_top_gets_no_extra_places() -> None:
    from crawler.rag.retrieve import vector_candidates

    vectors = [
        vector("a0", 1, 1, 0.1, site="a"),
        vector("b0", 2, 2, 0.11, site="b"),
        vector("a1", 3, 3, 0.12, site="a"),
        vector("b1", 4, 4, 0.13, site="b"),
    ]
    assert vector_candidates(vectors, candidates=2, per_site=1, max_distance=0.38) == [
        (1, "a0"),
        (2, "b0"),
    ]


def test_with_the_floor_one_site_no_longer_fills_every_source() -> None:
    vectors = [vector(f"a{i}", i, i, 0.1 + i / 1000, site="a") for i in range(60)]
    vectors.append(vector("b0", 100, 100, 0.3, site="b"))
    hits = fuse([], vectors, candidates=50, k=60, per_site=3, max_distance=0.38)
    assert hits[-1].property == "b0" and hits[-1].vector_position == 61
    picked = pick_balanced(hits, lambda hit: hit.site_key, n=8, max_share=0.5)
    assert {hit.site_key for hit in picked} == {"a", "b"}


def test_rrf_at_uses_the_given_positions() -> None:
    from crawler.rag.fusion import rrf_at

    fused = rrf_at({"v": [(1, "x"), (61, "y")]}, k=60)
    assert fused[1].score == pytest.approx(1 / 121)
    assert fused[1].positions == {"v": 61}
