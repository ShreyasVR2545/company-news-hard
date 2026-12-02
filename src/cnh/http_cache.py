"""Disk-cached HTTP calls. Every response is written once to cache/ and reused on later runs.

The cache key is a hash of (namespace, method, url, params, body). Headers are not part of the key
and secrets in headers are never written to disk.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[2]
CACHE_DIR = ROOT / "cache"
SECRET_PARTS = ("authorization", "key", "token", "secret", "password")
KEEP_RESPONSE_HEADERS = ("retry-after", "x-ratelimit", "x-goog", "ratelimit")


def redact(headers: dict[str, str]) -> dict[str, str]:
    return {k: "***" if any(p in k.lower() for p in SECRET_PARTS) else v for k, v in headers.items()}


def cache_key(namespace: str, method: str, url: str, params: Any, body: Any) -> str:
    blob = json.dumps([namespace, method.upper(), url, params, body], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:24]


def cache_path(namespace: str, key: str) -> Path:
    return CACHE_DIR / namespace / f"{key}.json"


def is_cached(namespace: str, method: str, url: str, params: Any = None, body: Any = None) -> bool:
    return cache_path(namespace, cache_key(namespace, method, url, params, body)).exists()


def request(namespace: str, method: str, url: str, *, headers: dict[str, str], params: Any = None,
            body: Any = None, timeout: int = 60, use_cache: bool = True, cache_errors: bool = False
            ) -> dict[str, Any]:
    """Send one request (no retries here; callers decide), or return the cached envelope.

    Only successful (2xx) responses are cached unless cache_errors=True, so a transient failure
    is retried on the next run instead of being frozen.
    """
    key = cache_key(namespace, method, url, params, body)
    path = cache_path(namespace, key)
    if use_cache and path.exists():
        envelope = json.loads(path.read_text(encoding="utf-8"))
        envelope["from_cache"] = True
        return envelope
    started = time.perf_counter()
    started_at = datetime.now(UTC).isoformat()
    status: int | None = None
    payload: Any = None
    resp_headers: dict[str, str] = {}
    error = ""
    try:
        response = requests.request(method, url, headers=headers, params=params, json=body, timeout=timeout)
        status = response.status_code
        resp_headers = {k: v for k, v in response.headers.items()
                        if any(k.lower().startswith(p) for p in KEEP_RESPONSE_HEADERS)}
        try:
            payload = response.json()
        except ValueError:
            payload = {"_raw": response.text[:8000]}
        if not response.ok:
            error = f"HTTP {status}"
    except requests.RequestException as exc:
        error = f"{type(exc).__name__}: {exc}"
    envelope = {
        "namespace": namespace, "key": key, "method": method.upper(), "url": url,
        "request_headers": redact(headers), "params": params, "body": body,
        "status": status, "ok": bool(status and 200 <= status < 300), "error": error,
        "response_headers": resp_headers, "response": payload,
        "latency_ms": round((time.perf_counter() - started) * 1000), "started_at": started_at,
        "from_cache": False,
    }
    if envelope["ok"] or cache_errors:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(envelope, ensure_ascii=False, indent=1), encoding="utf-8")
    return envelope
