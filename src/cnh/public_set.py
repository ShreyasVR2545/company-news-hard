"""Load the Openbenchmarks public company-news set (100 questions) from Hugging Face.

Source: https://huggingface.co/datasets/openbenchmarks/OB-Company-News
(the same repository is also served as openbenchmarks/OB-News-Websearch).
Data by Openbenchmarks, CC-BY-4.0 (https://openbenchmarks.com/how-it-works).

The download is pinned to one revision and checked against the git blob id that the
Hugging Face API reports for the file, so the local copy is byte-identical to that revision.
"""

from __future__ import annotations

import hashlib
import json
import re
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

HF_REPO = "openbenchmarks/OB-Company-News"
HF_REVISION = "cc30689f26647d28a673bbaa7b2f18dd2630e70d"  # main as of 2026-12-02
HF_FILE = "data/eval.jsonl"
DATASET_URL = f"https://huggingface.co/datasets/{HF_REPO}"
API_TREE_URL = f"https://huggingface.co/api/datasets/{HF_REPO}/tree/{HF_REVISION}/data"
RAW_URL = f"https://huggingface.co/datasets/{HF_REPO}/resolve/{HF_REVISION}/{HF_FILE}"

# Openbenchmarks' six categories, plus "other" for questions that fit none of them.
CATEGORIES = ("hires", "financing", "product_launches", "acquirers", "new_offices", "headcount_cuts", "other")

# First matching rule wins, so the order matters (e.g. "equity offering" is financing, not a product).
_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("headcount_cuts", re.compile(r"\blay(?:ing)? off\b|\blayoffs?\b|\bemployees\b", re.IGNORECASE)),
    ("financing", re.compile(r"\braise\b|\bfunding\b|\bfinancing\b|private[- ]placement|equity offering", re.IGNORECASE)),
    ("acquirers", re.compile(r"\bacqui(?:r|sition)|\btakeover\b", re.IGNORECASE)),
    ("new_offices", re.compile(r"^where did\b.*\bopen\b", re.IGNORECASE)),
    ("hires", re.compile(r"\bCEO\b|\bchief\b|\bappoint|\belected\b|\bnamed\b|\bpromoted\b|board of directors"
                         r"|\bpresident\b|\bdirector\b", re.IGNORECASE)),
    ("product_launches", re.compile(r"\blaunch|\bunveil|generally available|\boffering\b|\bproduct\b|\bannounce",
                                    re.IGNORECASE)),
)


def classify(question: str) -> str:
    """Heuristic category from the question wording. Openbenchmarks does not publish per-row categories."""
    for category, pattern in _RULES:
        if pattern.search(question):
            return category
    return "other"


def git_blob_sha1(content: bytes) -> str:
    """The id git (and the Hugging Face tree API) gives a file: sha1 of 'blob <size>\\0' + content."""
    return hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest()


def _get(url: str, timeout: int = 60) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "company-news-hard/0.1"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def expected_blob_id() -> str:
    tree = json.loads(_get(API_TREE_URL))
    for entry in tree:
        if entry.get("path") == HF_FILE:
            return str(entry["oid"])
    raise RuntimeError(f"{HF_FILE} not listed at revision {HF_REVISION}")


def download(raw_cache: Path) -> bytes:
    """Return the pinned file's bytes, from the local cache when it is there and still verifies."""
    expected = expected_blob_id()
    if raw_cache.exists():
        cached = raw_cache.read_bytes()
        if git_blob_sha1(cached) == expected:
            return cached
    content = _get(RAW_URL)
    actual = git_blob_sha1(content)
    if actual != expected:
        raise RuntimeError(f"blob id mismatch for {HF_FILE}: expected {expected}, got {actual}")
    raw_cache.parent.mkdir(parents=True, exist_ok=True)
    raw_cache.write_bytes(content)
    return content


def to_records(content: bytes) -> list[dict[str, Any]]:
    rows = [json.loads(line) for line in content.decode("utf-8").splitlines() if line.strip()]
    records = []
    for index, row in enumerate(rows, 1):
        records.append({
            "id": f"pub-{index:03d}",
            "question": row["question"],
            "answer": row["answer"],
            "category_heuristic": classify(row["question"]),
            "source": f"{HF_REPO}@{HF_REVISION[:7]}",
        })
    return records


def write_jsonl(records: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def category_counts(records: list[dict[str, Any]]) -> Counter[str]:
    return Counter(record["category_heuristic"] for record in records)
