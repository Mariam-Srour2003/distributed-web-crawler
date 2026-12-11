"""Hybrid search and cited answers (P14), with the fake model only."""

import json
from pathlib import Path

import pytest

from crawler.core.settings import Settings
from crawler.models.providers.fake import FakeModelFailure, scripted_answer
from crawler.models.registry import embedding_model, embedding_model_name, language_model
from crawler.rag import prompts, refusal
from crawler.rag.answer import SCHEMA, BadModelAnswer, parse_answer, review_answer, source_block
from crawler.rag.citations import check_citations
from crawler.rag.context import pick_balanced
from crawler.rag.figures import check_figures, digits, figures_in, sentences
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
    checked = check_citations("Badaro office for $1,200 [2]. Also one in Hamra [1][2].", 3)
    assert checked.cited == [2, 1]
    assert checked.dropped == []
    assert checked.supported
    assert checked.text == "Badaro office for $1,200 [2]. Also one in Hamra [1][2]."


def test_a_citation_to_a_source_that_was_not_retrieved_is_dropped() -> None:
    checked = check_citations("A flat in Jounieh [1]. A villa [7].", 3)
    assert checked.cited == [1]
    assert checked.dropped == [7]
    assert checked.text == "A flat in Jounieh [1]. A villa."


def test_an_answer_with_no_valid_citation_is_not_supported() -> None:
    checked = check_citations("Something [9].", 3)
    assert not checked.supported
    assert check_citations("No marker at all.", 3).supported is False
    assert check_citations("Zero is not a source [0].", 3).cited == []


def test_a_text_without_markers_is_not_supported_whatever_the_list_says() -> None:
    # Seen on lr-dev (entry #76): an Arabic answer with no marker; its
    # list named all 8 sources, and the page showed them all as cited.
    checked = check_citations("إيجار المكتب في جل الديب 500$ شهريًا.", 8)
    assert checked.cited == []
    assert not checked.supported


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


def test_an_answer_that_only_says_the_sources_lack_it_is_a_refusal():
    """U03 came back with found true; it is a refusal all the same (entry #82)."""
    from crawler.rag import refusal

    said = (
        "The listings do not provide information about the owner's identity or phone number [1][2]."
    )
    assert refusal.says_only_not_found(said)
    assert refusal.refusal_after_model(True, True, said) == refusal.SAID_NOT_FOUND
    assert refusal.says_only_not_found("The listings do not mention the owner's name [1][3].")
    assert refusal.says_only_not_found("لا تذكر المصادر اسم المالك [1].")
    # One sentence that gives something keeps the answer.
    mixed = "The rent is 1,200 USD a month [1]. The listing does not mention the floor [1]."
    assert not refusal.says_only_not_found(mixed)
    assert refusal.refusal_after_model(True, True, mixed) is None
    assert not refusal.says_only_not_found("The flat is 250 m² with 3 bedrooms [2].")
    assert not refusal.says_only_not_found("")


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


# --- the figure check (D-096) -------------------------------------------------

BADARO = {
    2: "Office for rent in Badaro, 130 m², US$15,600 /Monthly.",
    4: "Office for rent in Badaro, 170 m2, US$18,000 /Yearly.",
}


def test_digits_ignore_separators_and_the_script() -> None:
    assert digits("2,000") == digits("2000") == digits("2.000") == digits("٢٠٠٠") == "2000"
    assert digits("١٬٣٠٠") == "1300"


def test_figures_are_prices_sizes_or_long_numbers_not_markers_or_counts() -> None:
    found = [value for _, value in figures_in("A 2-bedroom flat, 75 m², for 900$ [3], floor 12.")]
    assert found == ["75", "900"]
    assert [v for _, v in figures_in("Rent: $1,300 a month and 1 parking space [1].")] == ["1300"]
    assert [v for _, v in figures_in("مساحته ٧٥ متر مربع وسعره 500$ [1].")] == ["75", "500"]


def test_markers_after_the_full_stop_belong_to_the_sentence_before() -> None:
    assert sentences("It costs $500. [1] Another one costs $600 [2].") == [
        "It costs $500.[1]",
        "Another one costs $600 [2].",
    ]


def test_a_figure_its_cited_source_does_not_hold_is_reported() -> None:
    # Seen on lr-dev (question 8 of P14): $15,000 for a listing at $18,000.
    text = (
        "On PBM, an office is 130 m² for $15,600/month [2], another is 170 m² for $15,000/year [4]."
    )
    missing = check_figures(text, BADARO)
    assert [item.figure for item in missing] == ["15,000"]
    assert missing[0].cited == [2, 4]


def test_each_figure_is_checked_against_its_own_markers() -> None:
    # P14, question 8: one sentence, three offices; 15,000 was in [6], not in [4].
    sources = {**BADARO, 6: "Office for rent in Badaro, 175 m², US$15,000 /Yearly."}
    text = "Another is 170 m² for $15,000/year [4], and another is 175 m² for $15,000/year [6]."
    assert [(item.figure, item.cited) for item in check_figures(text, sources)] == [("15,000", [4])]
    # The P14 Faqra answer put the marker before the figure.
    assert check_figures("The chalet in source [2] costs US$15,600 a month.", BADARO) == []
    # A group of markers covers the figures before it.
    assert check_figures("An office of 130 m² for US$15,600 [2][4].", BADARO) == []
    assert check_figures("The Badaro office [2] costs US$15,600 a month.", BADARO) == []


def test_a_figure_must_be_in_a_source_cited_in_its_own_sentence() -> None:
    text = "The first office costs $18,000 a year [2]. The second is 130 m² [4]."
    assert [item.figure for item in check_figures(text, BADARO)] == ["18,000", "130"]
    # Markers of another sentence never count.
    assert [i.figure for i in check_figures("It is 170 m2. It costs $18,000 [4].", BADARO)] == [
        "170"
    ]


def test_arabic_digits_and_separators_match_the_source() -> None:
    text = "الإيجار ١٥٬٦٠٠ دولار شهريًا [2]."
    assert check_figures(text, BADARO) == []


def test_a_figure_in_a_sentence_without_a_marker_is_unsupported() -> None:
    missing = check_figures("The office costs $15,600 [2]. It is 170 m2.", BADARO)
    assert [(item.figure, item.cited) for item in missing] == [("170", [])]


# --- the review of a model answer (D-095, D-096) -------------------------------


def test_an_answer_without_markers_has_a_problem_to_name() -> None:
    # Entry #76: "كم إيجار مكتب في جل الديب؟" got an answer with no marker.
    review = review_answer("إيجار المكتب في جل الديب 500$ شهريًا.", {1: "مكتب 500$"})
    assert not review.checked.supported
    assert review.problems and "marker" in review.problems[0]


def test_a_good_answer_has_no_problem() -> None:
    review = review_answer("An office of 130 m² for US$15,600 a month [2].", BADARO)
    assert review.checked.cited == [2]
    assert review.problems == []


def test_contact_details_in_an_answer_are_removed_and_counted() -> None:
    phone = " ".join(["71", "123", "456"])
    review = review_answer(f"See the listing [2]. Call {phone}.", BADARO)
    assert phone not in review.text
    assert review.contacts_removed == 1


def test_the_answer_prompt_has_a_retry_part_with_its_placeholders() -> None:
    prompt = prompts.load("prompts", "answer_rag.v2")
    assert "{previous}" in prompt.retry and "{problems}" in prompt.retry
    assert "{previous}" not in prompt.user
    filled = prompt.fill_retry(previous="x [1].", problems="- none")
    assert filled.startswith("Correction needed.")


def _hit(n, site="pbm"):
    from crawler.rag.retrieve import Hit

    return Hit(
        property=f"{site}:{n}",
        document_id=n,
        site_key=site,
        chunk_id=n * 10,
        rrf_score=1.0 / n,
        keyword_position=None,
        keyword_rank=None,
        vector_position=n,
        vector_distance=0.3,
    )


def test_the_reranker_reorders_the_first_candidates_and_keeps_the_rest():
    from crawler.rag import rerank

    hits = [_hit(n) for n in range(1, 6)]
    out = rerank.reorder(hits, [0.1, 0.9, 0.5])
    assert [h.document_id for h in out] == [2, 3, 1, 4, 5]
    # Equal scores keep the fused order.
    assert [h.document_id for h in rerank.reorder(hits, [0.5, 0.5])] == [1, 2, 3, 4, 5]
    assert rerank.reorder([], []) == []


def test_reranking_is_off_by_default_and_the_fake_one_scores_words():
    from crawler.core.settings import Settings
    from crawler.models.providers.rerank_service import RerankServiceModel
    from crawler.models.registry import reranker

    assert Settings().reranker_provider == "none"
    assert reranker(Settings()) is None
    fake = reranker(Settings(reranker_provider="fake"))
    scores = fake.rerank("office in Badaro", ["an office in Badaro", "a chalet in Faqra"]).scores
    assert scores[0] > scores[1]
    real = reranker(Settings(reranker_provider="bge-reranker"))
    assert isinstance(real, RerankServiceModel)
    assert real.name == "bge-reranker:BAAI/bge-reranker-v2-m3"


def test_the_reranker_client_reads_one_score_per_passage():
    import httpx
    import pytest

    from crawler.models.providers.rerank_service import RerankServiceError, RerankServiceModel

    def answer(request):
        import json

        body = json.loads(request.content)
        assert request.url.path == "/rerank"
        return httpx.Response(200, json={"scores": [0.2] * len(body["passages"]), "tokens": 9})

    client = httpx.Client(base_url="http://reranker", transport=httpx.MockTransport(answer))
    model = RerankServiceModel("http://reranker", "m", client=client)
    ranking = model.rerank("شقة قرب الجامعة", ["أ", "ب"])
    assert ranking.scores == [0.2, 0.2]
    assert ranking.usage.input_tokens == 9
    assert model.rerank("q", []).scores == []

    wrong = httpx.Client(
        base_url="http://reranker",
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json={"scores": [1.0]})),
    )
    with pytest.raises(RerankServiceError):
        RerankServiceModel("http://reranker", "m", client=wrong).rerank("q", ["a", "b"])
    failing = httpx.Client(
        base_url="http://reranker",
        transport=httpx.MockTransport(lambda r: httpx.Response(503)),
    )
    with pytest.raises(RerankServiceError):
        RerankServiceModel("http://reranker", "m", client=failing).rerank("q", ["a"])


def test_the_reranker_is_part_of_a_run_key_only_when_it_is_on():
    from crawler.core.settings import Settings
    from crawler.evaluation import runner

    off = runner.run_config(Settings(), "large")
    assert "reranker" not in off
    on = runner.run_config(Settings(reranker_provider="bge-reranker"), "large")
    assert on["reranker"] == "bge-reranker:BAAI/bge-reranker-v2-m3"
    assert runner.run_key(on) != runner.run_key(off)


def test_the_link_layer_is_part_of_a_graph_run_key_only_when_it_is_on():
    from crawler.core.settings import Settings
    from crawler.evaluation import runner

    off = runner.run_config(Settings(), "large", "graph")
    assert "graph_link_edges" not in off
    on = runner.run_config(Settings(graph_link_edges=True), "large", "graph")
    assert on["graph_link_edges"] is True
    assert runner.run_key(on) != runner.run_key(off)
    assert "graph_link_edges" not in runner.run_config(Settings(graph_link_edges=True), "large")
