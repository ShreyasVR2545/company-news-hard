"""One cheap call per API key. Prints status only, never key values. Responses are cached in cache/smoke/.

Usage: <python> scripts/smoke_keys.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv

from cnh.http_cache import request

QUERY = "Who is the chief executive of Microsoft?"  # neutral, not a benchmark question


def env(name: str) -> str:
    return os.environ.get(name, "")


def checks() -> list[tuple[str, str, str, dict, object, object]]:
    """(label, method, url, headers, params, body)."""
    return [
        ("tinyfish search", "GET", "https://api.search.tinyfish.ai",
         {"X-API-Key": env("TINYFISH_API_KEY"), "Accept": "application/json"}, {"query": QUERY}, None),
        ("tavily search basic (1 credit)", "POST", "https://api.tavily.com/search",
         {"Authorization": f"Bearer {env('TAVILY_API_KEY')}", "Content-Type": "application/json"}, None,
         {"query": QUERY, "search_depth": "basic", "max_results": 1}),
        ("exa search lite (1 result)", "POST", "https://api.exa.ai/search",
         {"x-api-key": env("EXA_API_KEY"), "Content-Type": "application/json"}, None,
         {"query": QUERY, "type": "lite", "numResults": 1, "contents": {"highlights": True}}),
        ("linkup credit balance", "GET", "https://api.linkup.so/v1/credits/balance",
         {"Authorization": f"Bearer {env('LINKUP_API_KEY')}"}, None, None),
        ("firecrawl search (limit 1)", "POST", "https://api.firecrawl.dev/v2/search",
         {"Authorization": f"Bearer {env('FIRECRAWL_API_KEY')}", "Content-Type": "application/json"}, None,
         {"query": QUERY, "limit": 1}),
        ("gemini list models", "GET", "https://generativelanguage.googleapis.com/v1beta/openai/models",
         {"Authorization": f"Bearer {env('GEMINI_API_KEY')}"}, None, None),
        ("groq list models", "GET", "https://api.groq.com/openai/v1/models",
         {"Authorization": f"Bearer {env('GROQ_API_KEY')}"}, None, None),
    ]


def summary(label: str, response: object) -> str:
    if not isinstance(response, dict):
        return ""
    if "results" in response and isinstance(response["results"], list):
        return f"{len(response['results'])} result(s)"
    if isinstance(response.get("data"), list):
        return f"{len(response['data'])} item(s)"
    if isinstance(response.get("data"), dict):
        return f"data keys: {sorted(response['data'])[:6]}"
    keys = [k for k in response if k != "_raw"]
    return f"keys: {keys[:8]}" if keys else str(response.get("_raw", ""))[:200]


def main() -> int:
    load_dotenv(ROOT / ".env")
    for label, method, url, headers, params, body in checks():
        envelope = request("smoke", method, url, headers=headers, params=params, body=body, timeout=60)
        flag = "OK  " if envelope["ok"] else "FAIL"
        cached = " (cached)" if envelope.get("from_cache") else ""
        detail = summary(label, envelope["response"]) if envelope["ok"] else str(envelope["response"])[:300]
        print(f"{flag} {label:<32} HTTP {envelope['status']} {envelope['latency_ms']} ms{cached} | {detail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
