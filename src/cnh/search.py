"""Search adapters, ported from the Openbenchmarks harness (MIT, github.com/openbenchmarks-labs/OB-Company-News,
commit fe65370): request bodies, response parsing, whitespace collapse, host+path dedupe, the 10-result cap and the
retry policy (4 attempts on 429/500/502/503, 8 s x attempt backoff) are kept as in their code.

The only change is transport: every response goes through cnh.http_cache, so a vendor is never called twice
for the same question.
"""

from __future__ import annotations

import os
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

from cnh.http_cache import is_cached, request

RETRYABLE = {429, 500, 502, 503}
LEAK_HOSTS = ("huggingface.co", "openbenchmarks.com", "github.com")


@dataclass(frozen=True)
class Hit:
    url: str
    title: str
    snippet: str

    def leaked(self) -> bool:
        host = urlparse(self.url).netloc.lower().removeprefix("www.")
        return any(host == h or host.endswith("." + h) for h in LEAK_HOSTS)


def hit(url: Any, title: Any = "", snippet: Any = "") -> Hit | None:
    clean = str(url or "").strip()
    if not clean:
        return None
    return Hit(clean, str(title or "").strip(), re.sub(r"\s+", " ", str(snippet or "")).strip())


def dedupe(rows: list[Hit], limit: int = 10) -> list[Hit]:
    seen: set[str] = set()
    out: list[Hit] = []
    for row in rows:
        parsed = urlparse(row.url)
        key = f"{parsed.netloc.lower().removeprefix('www.')}{parsed.path.rstrip('/')}"
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(row)
        if len(out) == limit:
            break
    return out


Request = tuple[str, str, dict[str, str], dict[str, Any] | None, dict[str, Any] | None, int]


def _tinyfish_build(question: str) -> Request:
    return ("GET", "https://api.search.tinyfish.ai",
            {"X-API-Key": os.environ["TINYFISH_API_KEY"], "Accept": "application/json"},
            None, {"query": question}, 30)


def _tinyfish_parse(payload: Any) -> list[Hit]:
    rows = (payload or {}).get("results") or []
    return [h for r in rows if (h := hit(r.get("url"), r.get("title"), r.get("snippet") or r.get("description")))]


def _linkup_build(depth: str) -> Callable[[str], Request]:
    def build(question: str) -> Request:
        return ("POST", "https://api.linkup.so/v1/search",
                {"Authorization": f"Bearer {os.environ['LINKUP_API_KEY']}", "Content-Type": "application/json"},
                {"q": question, "depth": depth, "outputType": "searchResults", "maxResults": 10}, None,
                60 if depth == "standard" else 45)
    return build


def _linkup_parse(payload: Any) -> list[Hit]:
    rows = (payload or {}).get("results") or []
    return [h for r in rows if r.get("type") != "image"
            if (h := hit(r.get("url"), r.get("name") or r.get("title"), r.get("content") or r.get("snippet")))]


def _exa_build(search_type: str) -> Callable[[str], Request]:
    def build(question: str) -> Request:
        return ("POST", "https://api.exa.ai/search",
                {"x-api-key": os.environ["EXA_API_KEY"], "Content-Type": "application/json"},
                {"query": question, "type": search_type, "numResults": 10, "contents": {"highlights": True}},
                None, 45)
    return build


def _exa_parse(payload: Any) -> list[Hit]:
    out = []
    for r in (payload or {}).get("results") or []:
        if h := hit(r.get("url"), r.get("title"), " ".join(r.get("highlights") or []) or r.get("text")):
            out.append(h)
    return out


def _tavily_build(depth: str) -> Callable[[str], Request]:
    def build(question: str) -> Request:
        return ("POST", "https://api.tavily.com/search",
                {"Authorization": f"Bearer {os.environ['TAVILY_API_KEY']}", "Content-Type": "application/json"},
                {"query": question, "search_depth": depth, "max_results": 10}, None, 45)
    return build


def _tavily_parse(payload: Any) -> list[Hit]:
    rows = (payload or {}).get("results") or []
    return [h for r in rows if (h := hit(r.get("url"), r.get("title"), r.get("content")))]


def _firecrawl_build(question: str) -> Request:
    return ("POST", "https://api.firecrawl.dev/v2/search",
            {"Authorization": f"Bearer {os.environ['FIRECRAWL_API_KEY']}", "Content-Type": "application/json"},
            {"query": question, "limit": 10}, None, 60)


def _firecrawl_parse(payload: Any) -> list[Hit]:
    # Their one-liner evaluates data.get(...) before the isinstance check, so a list payload would raise;
    # this keeps the intended behaviour (dict: "web" or "results"; list: the list itself).
    data = payload.get("data") if isinstance(payload, dict) else payload
    rows = (data.get("web") or data.get("results") or []) if isinstance(data, dict) else (data or [])
    return [h for r in rows
            if (h := hit(r.get("url") or r.get("link"), r.get("title"), r.get("description") or r.get("snippet")))]


@dataclass(frozen=True)
class Endpoint:
    name: str
    build: Callable[[str], Request]
    parse: Callable[[Any], list[Hit]]
    min_interval_s: float  # pacing between uncached calls, under the free rate limit
    snippet_style: str  # what the snippet field is, reported next to gold-in-snippets (amendment 4)


ENDPOINTS: dict[str, Endpoint] = {
    "tinyfish": Endpoint("tinyfish", _tinyfish_build, _tinyfish_parse, 2.5,  # 30/min
                         "search-engine snippet (`snippet`)"),
    "linkup_fast": Endpoint("linkup_fast", _linkup_build("fast"), _linkup_parse, 1.0,
                            "page-content extract (`content`)"),
    "exa_lite": Endpoint("exa_lite", _exa_build("lite"), _exa_parse, 0.5,  # 10 QPS
                         "query-specific highlights (`highlights`, joined)"),
    "tavily_advanced": Endpoint("tavily_advanced", _tavily_build("advanced"), _tavily_parse, 1.0,  # 100/min
                                "query-relevant content extract (`content`)"),
    "firecrawl": Endpoint("firecrawl", _firecrawl_build, _firecrawl_parse, 6.5,  # 10/min
                          "page description (`description`)"),
}

_last_call: dict[str, float] = {}


def search(endpoint: Endpoint, question: str) -> tuple[list[Hit], dict[str, Any]]:
    """One search, verbatim question, cached. Returns (hits, envelope of the last attempt)."""
    method, url, headers, body, params, timeout = endpoint.build(question)
    namespace = f"search/{endpoint.name}"
    envelope: dict[str, Any] = {}
    for attempt in range(4):
        if not is_cached(namespace, method, url, params, body):
            wait = endpoint.min_interval_s - (time.monotonic() - _last_call.get(endpoint.name, 0.0))
            if wait > 0:
                time.sleep(wait)
            _last_call[endpoint.name] = time.monotonic()
        envelope = request(namespace, method, url, headers=headers, params=params, body=body, timeout=timeout)
        if envelope.get("from_cache") or envelope["ok"] or envelope["status"] not in RETRYABLE or attempt == 3:
            break
        time.sleep(8 * (attempt + 1))
    hits = dedupe(endpoint.parse(envelope["response"]), 10) if envelope["ok"] else []
    return hits, envelope
