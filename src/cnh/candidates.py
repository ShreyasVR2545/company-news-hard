"""Candidate hard questions: schema, loading and the frozen pre-screen rules (REPORT.md, hardness criteria).

The pre-screen is the drafter's own check before human review. It never looks at vendor results.
"""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import date, timedelta
from pathlib import Path
from typing import Any

WINDOW_START = date(2026, 9, 15)
MIN_AGE_DAYS = 7
RECENCY_DAYS = 56  # 8 weeks (rules v1)

# Rules v2 = amendment B (2026-12-02, after the saturated pilot): every question is 7-21 days old at the run,
# needs a strict `precision` or strict `low_coverage` tag, and each strict tag carries its drafting-time evidence.
MAX_AGE_DAYS_V2 = 21
MAX_INDEPENDENT_OUTLETS = 2
RULES = ("v1", "v2")

CATEGORIES = ("hires", "financing", "products", "acquirers", "offices", "cuts")
TAGS = ("low_coverage", "disambiguation", "precision", "recency", "implicit_time")
RISK_FLAGS = ("single_source", "sources_disagree", "paywalled", "ambiguous_entity", "date_uncertain",
              "answer_has_variants", "may_change")
REQUIRED = ("id", "question", "gold_answer", "acceptable_variants", "category", "hardness_tags", "tag_notes",
            "event_date", "source_url_primary", "published_as_written", "published_date", "evidence_quote",
            "text_fragment_url", "find_hint", "reasoning", "self_consistency", "confidence", "risk_flags")

# Identifier patterns (frozen rule 4). Domains: a word, a dot, then a known TLD-like suffix, not part of a number.
_URL = re.compile(r"https?://|www\.", re.IGNORECASE)
_DOMAIN = re.compile(r"\b[a-z0-9][a-z0-9-]*\.(?:com|ai|io|co|net|org|inc|app|dev|tech|xyz|so|me|us|uk|de|fr|"
                     r"in|ca|au|jp|cn|sg|eu|se|nl|ch|es|it|health|bio|finance|systems|cloud|global)\b", re.IGNORECASE)
_EXCHANGE = re.compile(r"\b(?:NASDAQ|NYSE|AMEX|LSE|TSX|TSXV|ASX|NSE|BSE|HKEX|SIX|XETRA|OTC|EPA|ETR)\s*:|\bticker\b",
                       re.IGNORECASE)
_PAREN_CAPS = re.compile(r"\(\s*[A-Z]{1,5}(?:\.[A-Z]{1,2})?\s*\)")  # "(ACME)": a ticker or an abbreviation
_ISIN = re.compile(r"\b[A-Z]{2}[A-Z0-9]{9}[0-9]\b")
_LEI = re.compile(r"\b[A-Z0-9]{18}[0-9]{2}\b")
_REGISTRY = re.compile(r"\b(?:CIK|CRN|company (?:no|number)|registration number|EIN)\b", re.IGNORECASE)

# Exclusions that can be checked from text (FinSearch territory, rumours).
_EXCLUDED = re.compile(r"\b(?:reportedly|rumou?r|in talks|sources say|earnings|revenue|EPS|per share|"
                       r"share price|stock price|market cap|IPO|buyback|repurchase|dividend|quarterly results|"
                       r"fiscal)\b", re.IGNORECASE)


def normalise(text: str) -> str:
    """Lowercase, strip accents and punctuation (keeping decimal points inside numbers), collapse spaces."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = text.lower().replace(",", "")
    text = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", text)
    text = re.sub(r"[^a-z0-9. ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def load(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def identifier_problems(question: str) -> list[str]:
    out = []
    if _URL.search(question):
        out.append("question contains a URL")
    if _DOMAIN.search(question):
        out.append(f"question contains a domain ({_DOMAIN.search(question).group(0)})")
    if _EXCHANGE.search(question):
        out.append("question contains a ticker")
    elif _PAREN_CAPS.search(question):
        out.append(f"possible ticker {_PAREN_CAPS.search(question).group(0)}; use a descriptor instead")
    if _ISIN.search(question) or _LEI.search(question) or _REGISTRY.search(question):
        out.append("question contains a registry identifier")
    return out


def answers(row: dict[str, Any]) -> list[str]:
    return [row["gold_answer"], *row.get("acceptable_variants", [])]


def strict_problems(row: dict[str, Any], run_date: date) -> list[str]:
    """Rules v2 checks: the 7-21 day window, a strict precision or low_coverage tag, and recorded evidence.

    The evidence is what the drafter found when drafting (never vendor output):
    - precision: sources_checked = [{url, answer_in_title_or_first_two_sentences: false}, ...]
    - low_coverage: wire_distribution = false, independent_outlets = [<= 2 outlets]
    - implicit_time: older_event (text) and older_event_at_least_as_covered = true
    """
    out: list[str] = []
    tags = row.get("hardness_tags", [])
    strict = row.get("strict") or {}
    lo, hi = run_date - timedelta(days=MAX_AGE_DAYS_V2), run_date - timedelta(days=MIN_AGE_DAYS)
    for key in ("event_date", "published_date"):
        d = date.fromisoformat(row[key])
        if not lo <= d <= hi:
            out.append(f"{key} {d} is outside the 7-21 day window for run date {run_date} ({lo} to {hi})")
    if "recency" not in tags:
        out.append("rules v2: every question is 7-21 days old, so it must carry the recency tag")
    if not {"precision", "low_coverage"} & set(tags):
        out.append("rules v2: needs a strict precision or strict low_coverage tag")
    if "precision" in tags:
        checked = (strict.get("precision") or {}).get("sources_checked") or []
        if not checked:
            out.append("precision tag without sources_checked evidence")
        elif bad := [s.get("url", "?") for s in checked if s.get("answer_in_title_or_first_two_sentences") is not False]:
            out.append(f"precision: answer is in the title or first two sentences of {bad}")
    if "low_coverage" in tags:
        cov = strict.get("low_coverage") or {}
        if cov.get("wire_distribution") is not False:
            out.append("low_coverage needs wire_distribution = false")
        outlets = cov.get("independent_outlets")
        if not isinstance(outlets, list) or not outlets:
            out.append("low_coverage without an independent_outlets list")
        elif len(outlets) > MAX_INDEPENDENT_OUTLETS:
            out.append(f"low_coverage but {len(outlets)} independent outlets (max {MAX_INDEPENDENT_OUTLETS})")
    if "implicit_time" in tags:
        it = strict.get("implicit_time") or {}
        if not it.get("older_event") or it.get("older_event_at_least_as_covered") is not True:
            out.append("implicit_time needs an older_event at least as widely covered")
    return out


def run_window(rows: list[dict[str, Any]]) -> tuple[date, date]:
    """Rules v2: the run dates (inclusive) on which every row is 7-21 days old. Empty if first > last."""
    dates = [date.fromisoformat(r[k]) for r in rows for k in ("event_date", "published_date")]
    return max(dates) + timedelta(days=MIN_AGE_DAYS), min(dates) + timedelta(days=MAX_AGE_DAYS_V2)


def prescreen(row: dict[str, Any], run_date: date, rules: str = "v1") -> list[str]:
    """Problems with one candidate under the frozen rules. Empty list = passes the pre-screen."""
    missing = [k for k in REQUIRED if k not in row or row[k] in (None, "")]
    if missing:
        return [f"missing fields: {', '.join(missing)}"]
    out: list[str] = []
    q = row["question"]
    out += identifier_problems(q)
    if _EXCLUDED.search(q):
        out.append(f"question has an excluded term ({_EXCLUDED.search(q).group(0)})")
    nq = f" {normalise(q)} "
    for a in answers(row):
        na = normalise(a)
        if na and f" {na} " in nq:
            out.append(f"question contains the answer ({a})")
    if row["category"] not in CATEGORIES:
        out.append(f"unknown category {row['category']}")
    tags = row["hardness_tags"]
    if bad := [t for t in tags if t not in TAGS]:
        out.append(f"unknown tags {bad}")
    if len(set(tags)) < 2:
        out.append("fewer than 2 hardness tags")
    if missing_notes := [t for t in tags if t not in row["tag_notes"]]:
        out.append(f"no tag note for {missing_notes}")
    if bad := [f for f in row["risk_flags"] if f not in RISK_FLAGS]:
        out.append(f"unknown risk flags {bad}")
    if not 0 <= row["confidence"] <= 100:
        out.append("confidence outside 0-100")
    published = date.fromisoformat(row["published_date"])
    if published < WINDOW_START:
        out.append(f"published {published} is before {WINDOW_START}")
    if published > run_date - timedelta(days=MIN_AGE_DAYS):
        out.append(f"published {published} is less than {MIN_AGE_DAYS} days before the run date {run_date}")
    if "recency" in tags and published < run_date - timedelta(days=RECENCY_DAYS):
        out.append(f"recency tag but published more than 8 weeks before {run_date}")
    if "implicit_time" in tags and not re.search(r"\b(?:latest|most recent|new|newly)\b", q, re.IGNORECASE):
        out.append("implicit_time tag but the question has no 'latest', 'most recent' or 'new'")
    words = len(row["evidence_quote"].split())
    if words > 30:
        out.append(f"evidence quote has {words} words (max 30)")
    nquote = f" {normalise(row['evidence_quote'])} "
    if not any(normalise(a) and f" {normalise(a)} " in nquote for a in answers(row)):
        out.append("evidence quote contains neither the gold answer nor a listed variant")
    if not row["text_fragment_url"].startswith(row["source_url_primary"].split("#")[0]) or \
            "#:~:text=" not in row["text_fragment_url"]:
        out.append("text_fragment_url is not the primary URL plus #:~:text=")
    if not row.get("source_url_secondary") and "single_source" not in row["risk_flags"]:
        out.append("no secondary source and no single_source flag")
    if rules == "v2":
        out += strict_problems(row, run_date)
    return out


def set_report(rows: list[dict[str, Any]]) -> list[str]:
    """Set-level quota checks (frozen rule 6) and category counts, for information at pilot size."""
    n = len(rows)
    if not n:
        return ["no candidates"]
    lines = []
    for t in TAGS:
        k = sum(t in r["hardness_tags"] for r in rows)
        ok = k / n >= 0.25 and (t != "low_coverage" or k / n <= 0.60)
        lines.append(f"tag {t:<15} {k:>3}/{n} = {k / n:5.0%} {'ok' if ok else 'OUT OF QUOTA'}")
    for c in CATEGORIES:
        lines.append(f"category {c:<10} {sum(r['category'] == c for r in rows):>3}")
    return lines
