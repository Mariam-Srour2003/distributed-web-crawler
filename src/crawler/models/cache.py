"""Cache keys for model results (brief: never embed or extract the same content twice).

A result is reused when the role, the model, the prompt's version and the
content's hash are all the same. The table that stores results comes with
the pipeline in P13; the key is fixed here so every caller builds it the
same way.
"""

import hashlib


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def cache_key(role: str, model_name: str, content_hash: str, prompt_version: str = "") -> str:
    """One key per (role, model, prompt version, content)."""
    parts = "\x1f".join([role, model_name, prompt_version, content_hash])
    return hashlib.sha256(parts.encode("utf-8")).hexdigest()
