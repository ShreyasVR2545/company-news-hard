"""Call and quota budget for the whole project, checked against free-tier limits.

Limits were read from each provider's own docs on 2026-12-02 (URLs below). Re-run
`scripts/budget.py` whenever the plan changes; it fails loudly if any planned usage
exceeds a free limit.
"""

from __future__ import annotations

from dataclasses import dataclass

CHECKED_ON = "2026-12-02"


@dataclass(frozen=True)
class Plan:
    n_public: int = 100          # Openbenchmarks public set (control)
    n_hard: int = 80             # verified-set cap, set by the power simulation (docs/POWER.md)
    n_pilot: int = 15
    pilot_vendors: tuple[str, ...] = ("tinyfish", "linkup_fast")
    smoke_calls_per_vendor: int = 2
    extract_overhead_tokens: int = 700   # prompt + question + 10 titles/URLs
    baseline_tokens: int = 150           # no-search call: prompt + question
    judge_tokens: int = 750              # system + payload + verdict/rationale/confidence + reasoning


@dataclass(frozen=True)
class Vendor:
    name: str
    endpoint: str
    unit: str            # what the free quota is counted in
    per_call: float      # units consumed per search call
    per_call_worst: float
    quota: float         # free units available for this project
    quota_note: str
    rate_per_min: int
    snippet_tokens: int  # mean snippet tokens per call on the Openbenchmarks board, 1 Dec 2026
    source: str


VENDORS: tuple[Vendor, ...] = (
    Vendor("tinyfish", "GET api.search.tinyfish.ai", "requests/day", 1, 1, 12_000,
           "Hobby plan, resets 00:00 UTC", 30, 641, "https://docs.tinyfish.ai/search-api/reference"),
    # Smoke call on 2026-12-02 billed costDollars.total = 0.004 with highlights on, so no extra content charge.
    Vendor("exa_lite", "POST /search type=lite, highlights", "USD", 0.004, 0.004, 20.0,
           "$10/month Starter + $10 one-time onboarding bonus", 600, 1_572,
           "https://exa.ai/docs/reference/billing"),
    Vendor("tavily_advanced", "POST /search search_depth=advanced", "credits/month", 2, 2, 1_000,
           "Researcher plan", 100, 3_855, "https://docs.tavily.com/documentation/api-credits"),
    Vendor("linkup_fast", "POST /v1/search depth=fast outputType=searchResults", "USD/month", 0.005, 0.005, 20.0,
           "only for accounts made with a professional email", 60, 6_043,
           "https://docs.linkup.so/pages/documentation/platform/pricing"),
    Vendor("firecrawl", "POST /v2/search limit=10", "credits/month", 2, 2, 1_000,
           "Free plan", 10, 679, "https://docs.firecrawl.dev/billing"),
)


@dataclass(frozen=True)
class LlmLimit:
    role: str
    provider: str
    rpm: int | None
    rpd: int | None
    tpm: int | None
    tpd: int | None
    source: str


LLM_LIMITS: tuple[LlmLimit, ...] = (
    # Measured 2026-12-02 from the 429 quota error (GenerateRequestsPerMinutePerProjectPerModel-FreeTier = 15).
    # The daily cap is only reported once hit; the pilot records it.
    LlmLimit("extractor", "Gemini free gemini-3.5-flash-lite (RPM measured; RPD read at first daily 429)",
             15, None, None, None, "scripts/probe_gemini.py"),
    LlmLimit("judge A", "Groq free openai/gpt-oss-120b (user console, 2026-12-02)", 30, 1_000, 8_000, 200_000,
             "https://console.groq.com/docs/rate-limits"),
    LlmLimit("judge B", "Groq free qwen/qwen3.8-27b (user console, 2026-12-02)", 30, 1_000, 8_000, 200_000,
             "https://console.groq.com/docs/rate-limits"),
    LlmLimit("backup", "OpenRouter :free models", 20, 50, None, None,
             "https://openrouter.ai/docs/api/reference/limits"),
)


def search_calls(vendor: Vendor, plan: Plan) -> int:
    pilot = plan.n_pilot if vendor.name in plan.pilot_vendors else 0
    return pilot + plan.n_hard + plan.n_public + plan.smoke_calls_per_vendor


def vendor_rows(plan: Plan) -> list[dict[str, object]]:
    rows = []
    for vendor in VENDORS:
        calls = search_calls(vendor, plan)
        used, worst = calls * vendor.per_call, calls * vendor.per_call_worst
        rows.append({
            "vendor": vendor.name, "endpoint": vendor.endpoint, "calls": calls,
            "usage": used, "usage_worst": worst, "quota": vendor.quota, "unit": vendor.unit,
            "share_worst": worst / vendor.quota, "minutes_at_rate_limit": calls / vendor.rate_per_min,
            "note": vendor.quota_note, "source": vendor.source,
        })
    return rows


def llm_rows(plan: Plan) -> list[dict[str, object]]:
    n_full = plan.n_hard + plan.n_public
    extract_pilot = plan.n_pilot * len(plan.pilot_vendors)
    extract_full = n_full * len(VENDORS)
    baseline = plan.n_pilot + n_full
    snippet_full = sum(v.snippet_tokens + plan.extract_overhead_tokens for v in VENDORS) * n_full
    snippet_pilot = sum(v.snippet_tokens + plan.extract_overhead_tokens
                        for v in VENDORS if v.name in plan.pilot_vendors) * plan.n_pilot
    extractor_tokens = snippet_full + snippet_pilot + baseline * plan.baseline_tokens
    # Upper bounds: every cell judged, no de-duplication of identical (question, answer) pairs,
    # no skipping of empty answers (which are scored incorrect without a call, as in the harness).
    judge_a_calls = extract_pilot + extract_full + baseline
    judge_b_calls = extract_full + n_full
    return [
        {"role": "extractor", "calls": extract_pilot + extract_full + baseline, "tokens": extractor_tokens},
        {"role": "judge A", "calls": judge_a_calls, "tokens": judge_a_calls * plan.judge_tokens},
        {"role": "judge B", "calls": judge_b_calls, "tokens": judge_b_calls * plan.judge_tokens},
    ]


def days_needed(calls: int, tokens: int, limit: LlmLimit) -> float | None:
    bounds = []
    if limit.rpd:
        bounds.append(calls / limit.rpd)
    if limit.tpd:
        bounds.append(tokens / limit.tpd)
    return max(bounds) if bounds else None
