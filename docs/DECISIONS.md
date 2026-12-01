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

## D1.1 What makes a question "hard" (Phase 1, 2026-12-02)

All three options keep the Openbenchmarks protocol (one call, 10 results, snippets only) and combine axes.

| Option | Validity | Cost | Effort | Value | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A. **Coverage-first**: small, private or non-US companies + events 2–8 weeks old; ask the headline fact | 4 | 5 | 4 | 4 | 17 |
| B. **Precision-first**: medium-coverage companies; ask a secondary detail (exact figure, full title, city, lead investor) + "latest" phrasing with an older same-type event | 4 | 5 | 3 | 4 | 16 |
| C. **Stratified multi-axis**: every question carries at least 2 of 5 tagged axes (low coverage, disambiguation, precision, recency, implicit time), with per-axis quotas and the six categories balanced | 5 | 5 | 3 | 5 | 18 |

**Choice: C.** No single mechanism decides the score, which avoids a floor effect (A alone risks near-zero
scores) and a single-vendor skew (B alone mostly rewards snippet length). The tags give a per-axis breakdown, so
Openbenchmarks can see which kind of hardness separates providers. That is worth the extra tagging effort.

## D1.2 Which Gemini model extracts

| Option | Validity | Cost | Effort | Value | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A. `gemini-3.8-flash` (strongest; 5 RPM measured, ~50% 503s on 2026-12-02) | 5 | 5 | 2 | 4 | 16 |
| B. `gemini-3.5-flash-lite` (15 RPM measured, no errors in 16 calls) | 4 | 5 | 5 | 4 | 18 |
| C. `gemma-4-31b-it` (open weights; mostly 503 on 2026-12-02) | 3 | 5 | 2 | 3 | 13 |

**Choice: B, pinned by full model ID.** It is the only candidate that can finish about 1,100 calls on the free
tier. It is weaker than their `gpt-5.6-terra`, so the extraction-free "gold in snippets" metric is reported next
to accuracy. The pilot checks how often the extractor misses gold that is present in the snippets. If that miss
rate is above 15%, we switch to A before Phase 4, and decide that on the miss rate only, never on vendor ranking.

## D1.3 Which judge defines the headline score

| Option | Validity | Cost | Effort | Value | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A. Judge A (`gpt-oss-120b`) alone, fixed in advance; B and "both agree" as sensitivity analyses | 4 | 5 | 5 | 4 | 18 |
| B. Correct only if both judges say correct | 4 | 5 | 4 | 3 | 16 |
| C. Choose the judge with the best human agreement after Phase 5 | 3 | 5 | 4 | 3 | 15 |

**Choice: A.** It mirrors their single-judge protocol and is fixed before any results exist. C would choose the
judge after seeing the data.
