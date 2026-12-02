"""Accuracy judges on Groq.

The rule text is the Openbenchmarks Company News accuracy prompt word for word (MIT, judge/judging.py, commit
fe65370). The only addition, required by our brief, is a 0-100 `confidence` that the answer is correct; their
`note` field is the short rationale. Judges see question, gold, accepted variants and the extracted answer only,
never snippets. Empty answers are incorrect without a call. Identical (question, answer) pairs hit the cache.
"""

from __future__ import annotations

import json
from typing import Any

from cnh.llm import GROQ, chat, content, parse_json, usage

JUDGES = {"A": "openai/gpt-oss-120b", "B": "qwen/qwen3.8-27b"}  # D0.2; confirmed against Groq /models at run time

RULE = (
    "Score the extracted answer against gold. correct=true only if every gold cell is present in the answer. "
    "Synonyms and equivalent numeric forms are allowed. Count as correct an answer that states the same fact in "
    "another form: a year the question implies, or a street address without city/ZIP. A parent company, "
    "subsidiary, sibling business or broader product family is a different entity, not another form of the same "
    "fact, so it is incorrect unless it is in accepted_answers. If accepted_answers is given, the answer is also "
    "correct when it states any accepted answer. Do not use outside knowledge or the search snippets."
)

FORMAT = """

### RESPONSE FORMAT (CRITICAL)

Return ONLY a valid JSON object (no markdown, no explanation) with this exact structure:

{
  "correct": true,
  "cells_hit": 0,
  "note": "short reason",
  "confidence": 90
}

correct must be a boolean. cells_hit is how many gold cells are present in the answer. note is a short string.
confidence is an integer from 0 to 100: your probability that the answer is correct.
"""

ACCURACY_PROMPT = RULE + FORMAT


def _payload(question: str, gold: str, accepted: list[str], answer: str) -> dict[str, Any]:
    payload: dict[str, Any] = {"question": question, "expected_answer": gold,
                               "cells": [{"label": "answer", "value": gold}], "answer": answer}
    if accepted:
        payload["accepted_answers"] = accepted
    return payload


def judge(which: str, question: str, gold: str, accepted: list[str], answer: str) -> dict[str, Any]:
    if not answer.strip():
        return {"correct": False, "cells_hit": 0, "note": "empty answer", "confidence": 0, "called": False,
                "tokens": {"input_tokens": 0, "output_tokens": 0}}
    model = JUDGES[which]
    body: dict[str, Any] = {
        "model": model,
        "messages": [{"role": "system", "content": ACCURACY_PROMPT},
                     {"role": "user", "content": json.dumps(_payload(question, gold, accepted, answer),
                                                            ensure_ascii=False)}],
        "temperature": 0,
        "max_completion_tokens": 1024,
        "response_format": {"type": "json_object"},
    }
    if model.startswith("openai/gpt-oss"):
        body["reasoning_effort"] = "low"  # their judge runs with thinking disabled; "low" is the closest setting
    elif model.startswith("qwen/"):
        body["reasoning_effort"] = "none"  # Qwen can switch thinking off entirely, as their judge does
    env = chat(GROQ, f"judge_{which}", body)
    parsed = parse_json(content(env))
    correct = parsed.get("correct")
    if not isinstance(correct, bool):
        raise TypeError(f"judge {which} returned non-boolean correct: {parsed!r}")
    try:
        confidence = max(0, min(100, round(float(parsed.get("confidence")))))
    except (TypeError, ValueError):
        confidence = None
    return {"correct": correct, "cells_hit": int(parsed.get("cells_hit") or 0), "note": str(parsed.get("note", "")),
            "confidence": confidence, "called": True, "tokens": usage(env)}
