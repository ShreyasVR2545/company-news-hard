"""Answer extraction and the no-search baseline.

Both prompts are copied word for word from the Openbenchmarks harness (MIT, judge/extraction.py, commit fe65370).
The extractor sees only the question and up to 10 {url, title, snippet}; it never sees a gold answer.
"""

from __future__ import annotations

import json
from typing import Any

from cnh.llm import GEMINI, chat, content, parse_json, usage
from cnh.search import Hit

EXTRACT_MODEL = "gemini-3.5-flash-lite"  # D1.2; confirmed against Gemini /models at run time
REASONING_EFFORT = "medium"  # their extractor runs at reasoning effort "medium"

EXTRACT_PROMPT = (
    "Answer only from the provided search snippets. No extra research. "
    "If the snippets do not contain the fact, answer empty. Do not use outside knowledge. "
    "Read all results before answering empty. "
    "Answer the exact entity the question names (the same person, product or company unit), not a related one. "
    "If the results clearly imply the answer, give it. "
    "When results disagree, prefer the one that matches every detail in the question. "
    "Never answer from outside knowledge. "
    "For questions about when something launched, became available or was announced, use the date in the press "
    "release dateline (e.g. 'DALLAS, Aug. 5, 2026') only when the results don't state the date of the event "
    "itself; never use listing, version, URL or crawl dates. "
    "Resolve relative dates such as 'this year' or 'next month' from the article's own date."
)

MODEL_ONLY_PROMPT = (
    "You have no search results, no browsing and no tools. Answer the question from what you already know. "
    "Reply with the shortest answer that fully answers it: the name, amount, date, place or product asked "
    "for, with no explanation and no hedging. If you are not sure, still give your single most likely "
    "specific answer. Leave the answer empty only if you cannot name anything specific."
)

_EXTRACT_SCHEMA = {"type": "object", "properties": {"answer": {"type": "string"}, "cited_url": {"type": "string"}},
                   "required": ["answer", "cited_url"]}
_ANSWER_SCHEMA = {"type": "object", "properties": {"answer": {"type": "string"}}, "required": ["answer"]}


def _body(system: str, payload: dict[str, Any], schema: dict[str, Any], name: str) -> dict[str, Any]:
    return {
        "model": EXTRACT_MODEL,
        "reasoning_effort": REASONING_EFFORT,
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
        "response_format": {"type": "json_schema", "json_schema": {"name": name, "schema": schema}},
        "max_tokens": 4000,
    }


def extract(question: str, hits: list[Hit]) -> dict[str, Any]:
    """{answer, cited_url, tokens, called}. No hits means an empty answer and no call, as in the harness."""
    if not hits:
        return {"answer": "", "cited_url": "", "tokens": {"input_tokens": 0, "output_tokens": 0}, "called": False}
    packed = [{"url": h.url, "title": h.title, "snippet": h.snippet} for h in hits[:10]]
    env = chat(GEMINI, "extract", _body(EXTRACT_PROMPT, {"question": question, "results": packed},
                                         _EXTRACT_SCHEMA, "extract"))
    parsed = parse_json(content(env))
    return {"answer": str(parsed.get("answer") or "").strip(), "cited_url": str(parsed.get("cited_url") or ""),
            "tokens": usage(env), "called": True}


def model_only(question: str) -> dict[str, Any]:
    env = chat(GEMINI, "model_only", _body(MODEL_ONLY_PROMPT, {"question": question}, _ANSWER_SCHEMA, "answer"))
    parsed = parse_json(content(env))
    return {"answer": str(parsed.get("answer") or "").strip(), "cited_url": "", "tokens": usage(env),
            "called": True}
