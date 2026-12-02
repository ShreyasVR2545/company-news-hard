"""Extraction-free metric: is the gold answer (or an accepted variant) present in the titles or snippets?

Normalisation (preregistered): case, accents, punctuation and number formats ("$25M" = "25 million",
"1,300" = "1300", "1.2bn" = "1.2 billion"). Matching is on whole words, so "25 million" does not match
"125 million".
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from cnh.candidates import normalise
from cnh.search import Hit

_SCALE = [(re.compile(r"\b(\d+(?:\.\d+)?) ?(?:m|mn|mln|mio|million)\b"), r"\1 million"),
          (re.compile(r"\b(\d+(?:\.\d+)?) ?(?:b|bn|bln|billion)\b"), r"\1 billion"),
          (re.compile(r"\b(\d+(?:\.\d+)?) ?(?:k|thousand)\b"), r"\1 thousand")]


def canonical(text: str) -> str:
    out = normalise(text)
    for pattern, repl in _SCALE:
        out = pattern.sub(repl, out)
    return out


def contains_answer(text: str, answers: Iterable[str]) -> bool:
    hay = f" {canonical(text)} "
    return any((needle := canonical(a)) and f" {needle} " in hay for a in answers)


def gold_in_snippets(hits: list[Hit], answers: Iterable[str]) -> list[int]:
    """1-based ranks of hits whose title or snippet contains any answer form."""
    forms = list(answers)
    return [i for i, h in enumerate(hits[:10], 1) if contains_answer(f"{h.title} {h.snippet}", forms)]
