"""When the system says it does not know (decision D-092).

Two signals, either one is enough:

1. **Retrieval**: no chunk is close enough to the question. If the best
   cosine distance is above `rag_max_distance`, the model is not called
   at all. The keyword side does not count here: hybrid keyword
   matching uses OR (see `retrieve`), and words like "rent" match
   almost every listing.
2. **The model**: it is asked to set `found` to false when its sources do
   not hold the answer. A model answer with no valid citation is also
   refused (`citations`).
"""

RETRIEVAL = "retrieval"
MODEL = "model"
NO_VALID_CITATION = "no_valid_citation"


def refuse_before_model(best_distance: float | None, max_distance: float) -> bool:
    """True if retrieval alone shows that the sources cannot hold the answer."""
    return best_distance is None or best_distance > max_distance


def refusal_after_model(found: bool, supported: bool) -> str | None:
    """The reason to refuse a model's answer, or None to show it."""
    if not found:
        return MODEL
    if not supported:
        return NO_VALID_CITATION
    return None
