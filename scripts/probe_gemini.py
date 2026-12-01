"""Probe Gemini free-tier limits without exhausting them.

Mode `one`: one tiny request per model, printing status, rate-limit headers and any quota error details.
Mode `burst`: up to --max requests to one model as fast as allowed, stopping at the first 429, to read the
per-minute quota from the error. Costs at most --max requests of the daily allowance.

Usage: <python> scripts/probe_gemini.py one MODEL [MODEL ...]
       <python> scripts/probe_gemini.py burst MODEL --max 20
Never prints the key. Only questions with no gold answer are sent (a fixed neutral prompt).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dotenv import load_dotenv

from cnh.http_cache import request

BASE = "https://generativelanguage.googleapis.com/v1beta/models"


def call(model: str, n: int) -> dict:
    body = {"contents": [{"parts": [{"text": f"Reply with the single word OK. ({n})"}]}],
            "generationConfig": {"maxOutputTokens": 16}}
    return request("probe_gemini", "POST", f"{BASE}/{model}:generateContent",
                   headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"},
                   body=body, use_cache=False, cache_errors=True)


def quota_details(envelope: dict) -> list[str]:
    out = []
    error = (envelope.get("response") or {}).get("error") if isinstance(envelope.get("response"), dict) else None
    for detail in (error or {}).get("details", []) or []:
        for violation in detail.get("violations", []) or []:
            out.append(f"{violation.get('quotaId')} = {violation.get('quotaValue')}")
        if detail.get("retryDelay"):
            out.append(f"retryDelay {detail['retryDelay']}")
    if error and not out:
        out.append(str(error.get("message", ""))[:300])
    return out


def main() -> int:
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["one", "burst"])
    parser.add_argument("models", nargs="+")
    parser.add_argument("--max", type=int, default=20)
    args = parser.parse_args()
    if args.mode == "one":
        for model in args.models:
            e = call(model, 0)
            usage = (e["response"] or {}).get("usageMetadata") if e["ok"] else None
            print(f"{model:<28} HTTP {e['status']} {e['latency_ms']} ms headers={json.dumps(e['response_headers'])}"
                  f" usage={usage} {quota_details(e)}")
        return 0
    model = args.models[0]
    started = time.time()
    for n in range(1, args.max + 1):
        e = call(model, n)
        print(f"{n:>3} t={time.time() - started:5.1f}s HTTP {e['status']} {quota_details(e)}")
        if e["status"] == 429:
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
