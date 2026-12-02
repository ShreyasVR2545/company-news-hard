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

## Preregistration amendments (2026-12-02, after GATE 1, before any pilot drafting or vendor run)

The human reviewer requested all three. The options are recorded here so the trade-off is visible.

## D1.4 How to disambiguate company names in questions

| Option | Validity | Cost | Effort | Value | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A. **No identifiers**: no domains, tickers, URLs or registry IDs; plain descriptors (sector, country, product) only | 5 | 5 | 4 | 5 | 19 |
| B. Allow a domain in brackets when names collide (as in 9 of their 100 public questions) | 3 | 5 | 5 | 3 | 16 |
| C. Always add a domain | 2 | 5 | 5 | 2 | 14 |

**Choice: A (reviewer decision).** A domain gives a search engine an exact-match key, which removes the very
ambiguity the `disambiguation` tag tests; descriptors keep the question natural. Departure noted: their set
uses a bracketed domain in 9 of 100 questions, so this is stricter than their style. `scripts/prescreen.py` checks it.

## D1.5 Which H1 test is primary

| Option | Validity | Cost | Effort | Value | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A. Keep "S_hard > matched public median" as the primary separation test | 3 | 5 | 5 | 3 | 16 |
| B. **Saturation (best upper bound < 95%) as headline primary, plus S_hard >= 2 as separation primary; matched-median and full-public tests secondary** | 5 | 5 | 5 | 5 | 20 |
| C. Saturation only; all separation tests secondary | 4 | 5 | 5 | 3 | 17 |

**Choice: B (reviewer decision).** The matched public median is 0, so A passed with a single separated pair. B
keeps a real separation bar and is an intersection-union test, so no extra multiplicity correction is needed.

## D1.6 How the review page shows dates

| Option | Validity | Cost | Effort | Value | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A. **Date exactly as written on the source page, next to the quote, with a red flag outside the window** (before 2026-09-15 or within 7 days of the day the page is opened) | 5 | 5 | 4 | 5 | 19 |
| B. Show only the drafter's ISO `event_date` | 3 | 5 | 5 | 2 | 15 |
| C. Fetch dates automatically from page metadata at build time | 4 | 4 | 2 | 4 | 14 |

**Choice: A (reviewer decision).** The reviewer checks the date against the page text, not against the
drafter's reading of it; a summarised date was wrong once in Phase 1. The window flag is computed when the page
is opened, so it stays correct if review happens days after drafting.

## D2.1 How to adjust the design after the saturated pilot (GATE 2, 2026-12-02)

Pilot 1: both endpoints 15/15, gold in about 9 of 10 snippets for every tag (REPORT.md, Results).

| Option | Validity | Cost | Effort | Value | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A. Only rebalance tag quotas (more `low_coverage`, `precision`), the preregistered rule | 2 | 5 | 5 | 2 | 14 |
| B. **Stricter, checkable tag definitions at drafting + a re-pilot of 15 new questions** | 4 | 5 | 3 | 5 | 17 |
| C. Change the search protocol (for example fewer than 10 results) | 2 | 5 | 4 | 1 | 12 |

**Choice: B (reviewer decision, with four changes).** A cannot work because the targeted tags were as easy as the
rest; C breaks comparability with Openbenchmarks. The reviewer added: re-pilot on all five endpoints so the
H1b power uses a measured spread; report gold-in-snippets per endpoint and name snippet style as the construct;
a Phase 3 timeline that keeps every question inside the 7–21 day window on run day; and the symmetric floor rule.
Recorded as amendment 4 in REPORT.md.

## D2.2 Publish as a pilot study (2026-12-02, before the re-pilot run)

Reviewer decision, driven by a submission deadline of 2026-12-02/03: publish the two pilots as a pilot study
instead of waiting for the 2026-12-22 full run.

| Option | Validity | Cost | Effort | Value | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| A. **Pilot study now; full study written up as a proposal** | 3 | 5 | 5 | 4 | 17 |
| B. Wait for the full run on 2026-12-22 | 5 | 5 | 2 | 2 | 14 |
| C. Rush a larger set now, outside the 7–21 day rules | 1 | 5 | 1 | 2 | 9 |

**Choice: A.** H1 becomes exploratory with the sample size stated. The re-pilot quota breach (`low_coverage` 12/15,
`implicit_time` 2/15) is accepted, with a descriptive split of 3 well-covered and 12 lightly covered questions,
decided before results. The run is on 2026-12-02 and excludes the one question under 7 days old. Pilot questions are
published with answers. Recorded as amendment 5 in REPORT.md.

