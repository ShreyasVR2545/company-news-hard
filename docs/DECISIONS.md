# Decisions

Each decision lists three options, scored 1 to 5 on validity, cost (5 = cheapest), effort (5 = least) and
value to Openbenchmarks. Then it states the choice and the reason in two lines.

## D0.1 Which search endpoints to run (Phase 0, 2026-12-02)

| Option | Validity | Cost | Effort | Value | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A. Five board configs with no-card free tiers: TinyFish, Exa `lite`, Tavily `advanced`, Linkup `fast`, Firecrawl `search` | 5 | 4 | 5 | 5 | 19 |
| B. Cheapest variants (Tavily `basic`, Linkup `standard`) | 3 | 5 | 5 | 3 | 16 |
| C. Six endpoints: A plus Tavily `basic` | 5 | 3 | 4 | 4 | 16 |

**Choice: A.** All five are exact configurations from their board, and all have harness adapters. Three are
in their Tier 1 (Exa, Linkup, Tavily) and two are not (TinyFish 94.0%, Firecrawl 91.7%), so the hard split
can show whether it separates endpoints that their set cannot. Brave is excluded because it now requires a
card. C stays as a cheap add-on if the LLM quotas allow it.

## D0.2 Which free LLM plays which role

| Option | Validity | Cost | Effort | Value | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A. Extractor = Gemini (free tier); Judge A = Groq `gpt-oss-120b` (OpenAI open weights); Judge B = Groq `qwen3.8-27b` (Alibaba) | 5 | 5 | 4 | 5 | 19 |
| B. Extractor = Groq `gpt-oss-120b`; judges = Gemini + Qwen | 3 | 5 | 3 | 3 | 14 |
| C. Extractor = Gemini; Judge A = another Gemini model; Judge B = Groq | 2 | 5 | 4 | 3 | 14 |

**Choice: A.** It uses three model families. Gemini can handle the 3–7K-token extraction prompts (Groq's 8K
TPM cannot). Gold answers go only to the judges, never to the Gemini free tier, whose terms allow Google to
use the inputs. Model IDs are confirmed against each provider's `/models` list at runtime, never hardcoded
blind. C is rejected because a same-family judge invites self-preference and would send gold to Gemini.

## D0.3 How to reuse the Openbenchmarks harness

| Option | Validity | Cost | Effort | Value | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A. Port only the request builders, parsers, dedupe and retry policy into `src/cnh/search/`, with MIT attribution, behind our own disk cache | 5 | 5 | 4 | 5 | 19 |
| B. Import their harness from `reference/` | 3 | 5 | 4 | 3 | 15 |
| C. Rewrite the adapters from vendor docs | 2 | 5 | 2 | 2 | 11 |

**Choice: A.** Byte-identical request bodies and parsing keep the search step comparable. B is not
reproducible for others (`reference/` is git-ignored) and is hardwired to OpenAI and Bedrock. C risks
protocol drift.

## D0.4 Publishing their public set in this repo

| Option | Validity | Cost | Effort | Value | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A. Commit `data/public/company_news_public.jsonl` with attribution, a pinned HF revision and a blob-id check | 5 | 5 | 5 | 5 | 20 |
| B. Commit only the loader and download at run time | 5 | 5 | 4 | 3 | 17 |
| C. Commit a copy with no pin | 3 | 5 | 5 | 3 | 16 |

**Choice: A.** The site footer states data is CC-BY-4.0, so redistribution with credit is allowed, and
pinning makes the control set reproducible. One caveat is recorded: the HF card itself has no license field.
