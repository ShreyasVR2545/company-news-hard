"""OpenAI-compatible chat calls (Gemini, Groq), disk-cached and paced under the free limits.

A per-minute 429 waits and retries. A daily-quota 429 raises QuotaExhausted so a script can stop cleanly and
resume the next day from the cache.
"""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass
from typing import Any

from cnh.http_cache import is_cached, request


class QuotaExhausted(RuntimeError):
    pass


@dataclass(frozen=True)
class Provider:
    name: str
    base_url: str
    key_env: str
    min_interval_s: float


GEMINI = Provider("gemini", "https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY", 4.5)
GROQ = Provider("groq", "https://api.groq.com/openai/v1", "GROQ_API_KEY", 2.5)

_last: dict[str, float] = {}


def list_models(provider: Provider) -> list[str]:
    env = request(f"models/{provider.name}", "GET", f"{provider.base_url}/models",
                  headers={"Authorization": f"Bearer {os.environ[provider.key_env]}"}, use_cache=False)
    if not env["ok"]:
        raise RuntimeError(f"{provider.name} /models failed: HTTP {env['status']}")
    return [m["id"].removeprefix("models/") for m in env["response"].get("data", [])]


def _daily(envelope: dict[str, Any]) -> bool:
    text = json.dumps(envelope.get("response"), ensure_ascii=False).lower()
    return "perday" in text or "per day" in text or "requests_per_day" in text or "(rpd)" in text or "(tpd)" in text


def _retry_after(envelope: dict[str, Any]) -> float:
    headers = {k.lower(): v for k, v in (envelope.get("response_headers") or {}).items()}
    try:
        return min(float(headers.get("retry-after", "")), 90.0)
    except ValueError:
        pass
    m = re.search(r"try again in (?:(\d+)m)?([\d.]+)s", json.dumps(envelope.get("response")))
    if m:
        return min(int(m.group(1) or 0) * 60 + float(m.group(2)) + 1, 90.0)
    return 20.0


def chat(provider: Provider, namespace: str, body: dict[str, Any], *, timeout: int = 180,
         max_attempts: int = 6) -> dict[str, Any]:
    """POST /chat/completions with caching. Returns the successful envelope or raises."""
    url = f"{provider.base_url}/chat/completions"
    headers = {"Authorization": f"Bearer {os.environ[provider.key_env]}", "Content-Type": "application/json"}
    last: dict[str, Any] = {}
    for attempt in range(max_attempts):
        if not is_cached(namespace, "POST", url, None, body):
            wait = provider.min_interval_s - (time.monotonic() - _last.get(provider.name, 0.0))
            if wait > 0:
                time.sleep(wait)
            _last[provider.name] = time.monotonic()
        last = request(namespace, "POST", url, headers=headers, body=body, timeout=timeout)
        if last["ok"]:
            return last
        if last["status"] == 429:
            if _daily(last):
                raise QuotaExhausted(f"{provider.name}: daily quota reached; rerun tomorrow (cache keeps progress)")
            time.sleep(_retry_after(last))
        elif last["status"] in (500, 502, 503, 504) or last["status"] is None:
            time.sleep(min(5 * 2 ** attempt, 60))
        else:
            break
    raise RuntimeError(f"{provider.name} call failed: HTTP {last.get('status')} {str(last.get('response'))[:300]}")


def content(envelope: dict[str, Any]) -> str:
    return (envelope["response"]["choices"][0]["message"].get("content") or "").strip()


def usage(envelope: dict[str, Any]) -> dict[str, int]:
    u = envelope["response"].get("usage") or {}
    return {"input_tokens": int(u.get("prompt_tokens") or 0), "output_tokens": int(u.get("completion_tokens") or 0)}


def parse_json(text: str) -> dict[str, Any]:
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError(f"no JSON object in model output: {text[:200]}")
    return json.loads(text[start:end + 1])
