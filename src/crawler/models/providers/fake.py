"""A fake provider for tests and CI: deterministic, offline, no key, free.

The vectors and scores come from hashes and shared words, so tests can
check what a pipeline does with them without any real model.
"""

import hashlib
import json
import math
import re
import time
from collections.abc import Callable
from typing import Any

from crawler.models.interface import Completion, Embeddings, Ranking, Usage

WORD = re.compile(r"\w+", re.UNICODE)


def _tokens(text: str) -> list[str]:
    return [word.lower() for word in WORD.findall(text)]


class FakeEmbeddingModel:
    def __init__(self, dimensions: int = 16, seconds_per_call: float = 0.0) -> None:
        self.name = f"fake:embed-{dimensions}"
        self.dimensions = dimensions
        # A pause per call, so a test can kill a worker in the middle of a job.
        self.seconds_per_call = seconds_per_call

    def _vector(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        raw = [(digest[i % len(digest)] - 127.5) / 127.5 for i in range(self.dimensions)]
        norm = math.sqrt(sum(value * value for value in raw)) or 1.0
        return [value / norm for value in raw]

    def embed(self, texts: list[str]) -> Embeddings:
        if self.seconds_per_call:
            time.sleep(self.seconds_per_call)
        tokens = sum(len(_tokens(text)) for text in texts)
        return Embeddings(
            vectors=[self._vector(text) for text in texts],
            usage=Usage(input_tokens=tokens),
        )


class FakeLanguageModel:
    """Answers with a fixed text, or with what `responder` returns.

    With a schema, the answer must be JSON; it is parsed into `data`.
    """

    def __init__(self, responder: Callable[[str, str], str] | None = None) -> None:
        self.name = "fake:llm"
        self._responder = responder or (lambda _system, _prompt: "{}")

    def complete(
        self,
        system: str,
        prompt: str,
        *,
        schema: dict[str, Any] | None = None,
        max_tokens: int = 1024,
    ) -> Completion:
        text = self._responder(system, prompt)
        data = None
        if schema is not None:
            # As the real providers do: an answer that is not a JSON object
            # gives no data, and the caller rejects it.
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                parsed = None
            data = parsed if isinstance(parsed, dict) else None
        usage = Usage(
            input_tokens=len(_tokens(system)) + len(_tokens(prompt)),
            output_tokens=min(len(_tokens(text)), max_tokens),
        )
        return Completion(text=text, data=data, usage=usage)


class FakeReranker:
    """Scores a passage by the share of the query's words it contains."""

    def __init__(self) -> None:
        self.name = "fake:rerank"

    def rerank(self, query: str, passages: list[str]) -> Ranking:
        wanted = set(_tokens(query))
        scores = [
            len(wanted & set(_tokens(passage))) / len(wanted) if wanted else 0.0
            for passage in passages
        ]
        tokens = len(wanted) * len(passages) + sum(len(_tokens(p)) for p in passages)
        return Ranking(scores=scores, usage=Usage(input_tokens=tokens))


# --- The fake answerer of the `answer` job (P14) ------------------------------

SOURCE = re.compile(r"^\[(\d+)\] (.*?)$\n(.*?)(?=^\[\d+\] |\Z)", re.MULTILINE | re.DOTALL)
QUESTION = re.compile(r"^Question: (.*)$", re.MULTILINE)


class FakeModelFailure(RuntimeError):
    """A failure asked for by a test, through a word in the question."""


# The first words of the `retry` part of the answer prompts.
RETRY_MARK = "Correction needed."
# A line of the judge prompt (`judge.v1`) and of no answer prompt.
JUDGE_MARK = "Answer to grade:"
EXPECTED = re.compile(r"^Expected answer: (.*)$", re.MULTILINE)
GRADED = re.compile(r"^Answer to grade: (.*)$", re.MULTILINE | re.DOTALL)


def fake_verdict(prompt: str) -> str:
    """The fake judge: "correct" when the answer shares a number with the
    expected answer, "wrong" when it shares none."""
    expected = EXPECTED.search(prompt)
    graded = GRADED.search(prompt)
    numbers = set(re.findall(r"\d+", expected.group(1) if expected else ""))
    shared = numbers & set(re.findall(r"\d+", graded.group(1) if graded else ""))
    verdict = "correct" if shared else "wrong"
    return json.dumps({"verdict": verdict, "reason": f"fake judge: {len(shared)} shared numbers"})


# The first line of the user part of the extract prompt (`extract.v1`).
EXTRACT_MARK = "Listing text:"
NEAR_NAME = re.compile(r"(?:near|close to|next to) ((?:[A-Z][\w'-]*)(?: [A-Z][\w'-]*){0,3})")
IN_NAME = re.compile(r"in the ((?:[A-Z][\w'-]*)(?: [A-Z][\w'-]*){0,3}) (?:project|tower|resort)")
FAKE_AMENITIES = ("generator", "elevator", "swimming pool", "garden", "parking")


def fake_extraction(prompt: str) -> str:
    """The fake extractor of the `extract` job (P16): rules, no model.

    From the listing text it gives a NEAR fact for a capitalized name
    after "near", "close to" or "next to", an IN_PROJECT fact for
    "in the X project / tower / resort", and a HAS_AMENITY fact for a
    few amenity words. Words in the text drive the tests:

    - `fake-extract-broken`: the answer is not JSON, also when asked again;
    - `fake-extract-broken-once`: not JSON at first, right when asked again;
    - `fake-extract-wrong-endpoint`: a NEAR edge that ends at an Amenity;
    - `fake-extract-invented`: a NEAR edge whose evidence is not in the text.
    """
    listing = prompt.split(EXTRACT_MARK, 1)[1].strip()
    asked_again = RETRY_MARK in prompt
    if "fake-extract-broken" in listing and not (
        "fake-extract-broken-once" in listing and asked_again
    ):
        return '{"facts": [{"edge": "NEAR", "target_type": "Landm'
    facts = []
    for match in NEAR_NAME.finditer(listing):
        facts.append(
            {
                "edge": "NEAR",
                "target_type": "Landmark",
                "name": match.group(1),
                "distance": match.group(0).split(" ")[0],
                "evidence": match.group(0),
            }
        )
    for match in IN_NAME.finditer(listing):
        facts.append(
            {
                "edge": "IN_PROJECT",
                "target_type": "Project",
                "name": match.group(1),
                "distance": "",
                "evidence": match.group(0),
            }
        )
    for amenity in FAKE_AMENITIES:
        if amenity in listing.lower():
            facts.append(
                {
                    "edge": "HAS_AMENITY",
                    "target_type": "Amenity",
                    "name": amenity,
                    "distance": "",
                    "evidence": amenity,
                }
            )
    if "fake-extract-wrong-endpoint" in listing:
        facts.append(
            {
                "edge": "NEAR",
                "target_type": "Amenity",
                "name": "generator",
                "distance": "",
                "evidence": "fake-extract-wrong-endpoint",
            }
        )
    if "fake-extract-invented" in listing:
        facts.append(
            {
                "edge": "NEAR",
                "target_type": "Landmark",
                "name": "Invented University",
                "distance": "",
                "evidence": "a sentence that is not in the listing",
            }
        )
    return json.dumps({"facts": facts}, ensure_ascii=False)


def scripted_answer(_system: str, prompt: str) -> str:
    """Answer like a careful model would, from the numbered sources only.

    It cites the (at most two) sources that share the most words of four
    letters or more with the question, and says "not found" when none
    shares any. Words in the question drive the tests:

    - `fake-fail-always`: every call fails (the job ends dead);
    - `fake-fail-once`: the first call for this prompt fails, then it
      works (a retried job); the mark is a file in the temp directory;
    - `fake-not-found`: the model says the sources do not hold the answer;
    - `fake-bad-citation`: it cites a source number that does not exist;
    - `fake-no-marker`: its text has no [n] marker, even when asked again
      (its list still names a source);
    - `fake-no-marker-once`: no marker at first, markers when asked again;
    - `fake-bad-figure`: it gives a price no source holds, even when asked
      again;
    - `fake-contact`: its answer contains a phone number.
    """
    import tempfile
    from pathlib import Path

    if JUDGE_MARK in prompt:
        return fake_verdict(prompt)
    if EXTRACT_MARK in prompt:
        return fake_extraction(prompt)
    match = QUESTION.search(prompt)
    question = match.group(1) if match else ""
    if "fake-fail-always" in question:
        raise FakeModelFailure("the fake model was asked to fail")
    if "fake-fail-once" in question:
        mark = Path(tempfile.gettempdir()) / (
            "fake-llm-" + hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:24]
        )
        if not mark.exists():
            mark.write_text("failed once", encoding="utf-8")
            raise FakeModelFailure("the fake model fails once for this prompt")
    if "fake-not-found" in question:
        return json.dumps({"found": False, "answer": "The listings do not say.", "citations": []})
    if "fake-bad-citation" in question:
        return json.dumps({"found": True, "answer": "Something [99].", "citations": [99]})
    asked_again = RETRY_MARK in prompt
    if "fake-no-marker" in question and not ("fake-no-marker-once" in question and asked_again):
        return json.dumps({"found": True, "answer": "There is one listing.", "citations": [1]})
    if "fake-bad-figure" in question:
        return json.dumps(
            {"found": True, "answer": "It costs $987,654 per month [1].", "citations": [1]}
        )
    if "fake-contact" in question:
        # Built at run time, so that no phone-like text sits in the code.
        phone = " ".join(["71", "123", "456"])
        return json.dumps(
            {"found": True, "answer": f"See the listing [1]. Call {phone}.", "citations": [1]}
        )
    wanted = {word for word in _tokens(question) if len(word) >= 4}
    scored = []
    for number, head, body in SOURCE.findall(prompt):
        shared = wanted & set(_tokens(head + " " + body))
        if shared:
            scored.append((-len(shared), int(number), head))
    scored.sort()
    cited = [number for _, number, _ in scored[:2]]
    if not cited:
        return json.dumps({"found": False, "answer": "The listings do not say.", "citations": []})
    text = " ".join(f"See the listing [{number}]." for number in cited)
    return json.dumps({"found": True, "answer": text, "citations": cited}, ensure_ascii=False)
