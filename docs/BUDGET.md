# Budget and API keys (zero cost)

> Superseded by amendment 5 (2 Dec 2026): published as a pilot study; this timeline applies only to the proposed full study.

Limits were read from each provider's own docs on 2026-12-02. Regenerate the tables with
`<python> scripts/budget.py --n-hard <N>`; the script exits non-zero if planned usage exceeds a free quota.

## Keys

| Key | Sign up | Free allowance (no card) | Notes |
| --- | --- | --- | --- |
| `TINYFISH_API_KEY` | <https://agent.tinyfish.ai> | Hobby: 12,000 searches/day, 30/min | Keep wallet spending disabled and add no funds, so overage returns 429, never a charge. |
| `TAVILY_API_KEY` | <https://app.tavily.com> | 1,000 credits/month; `advanced` = 2 credits | Free plan rate limit 100/min. |
| `EXA_API_KEY` | <https://dashboard.exa.ai> | $10/month + $10 one-time onboarding bonus | Starter plan, "no payment method required"; 10 QPS. Complete onboarding to get the bonus. |
| `LINKUP_API_KEY` | <https://app.linkup.so> | $20/month, but only for accounts made with a professional email | A personal Gmail may get no credit. A work or university address should qualify. |
| `FIRECRAWL_API_KEY` | <https://www.firecrawl.dev> | 1,000 credits/month; search = 2 credits per 10 results | 10 searches/min. Pay-as-you-go cannot be enabled on the free plan. |
| `GEMINI_API_KEY` | <https://aistudio.google.com/apikey> | Per-model free limits, shown at <https://aistudio.google.com/rate-limit> | Do **not** link a billing account (that moves the project to paid Tier 1). The free tier may use inputs to improve products, so it only ever sees questions and snippets, never gold answers. |
| `GROQ_API_KEY` | <https://console.groq.com/keys> | Per model: 30 RPM, 1K RPD, 8K TPM, 200K TPD (docs table) | The exact limits for your org are at <https://console.groq.com/settings/limits>. |
| `OPENROUTER_API_KEY` (optional) | <https://openrouter.ai/keys> | `:free` models: 20/min, 50/day | Backup only. Do not buy credits. |

Smoke test on 2026-12-02 (`scripts/smoke_keys.py`): all seven keys returned HTTP 200.

Excluded: Brave (a card is now required even for the free credit) and Cerebras (the no-card tier ended).
Mistral's free Experiment plan needs phone verification and opts inputs into training, so it is a
last-resort backup judge only.

## Planned usage (worst case, 80 hard + 100 public questions)

| Vendor | Search calls | Usage (nominal / worst) | Free quota | Worst share | Min. at rate limit |
| --- | ---: | ---: | ---: | ---: | ---: |
| tinyfish | 197 | 197 / 197 requests/day | 12000 | 2% | 7 |
| exa_lite | 182 | 0.728 / 0.728 USD | 20 | 4% | 0 |
| tavily_advanced | 182 | 364 / 364 credits/month | 1000 | 36% | 2 |
| linkup_fast | 197 | 0.985 / 0.985 USD/month | 20 | 5% | 3 |
| firecrawl | 182 | 364 / 364 credits/month | 1000 | 36% | 18 |

| Role | Calls (upper bound) | Tokens (est.) | Free limit | Days needed at limit |
| --- | ---: | ---: | --- | ---: |
| extractor | 1,125 | 3,082,710 | Gemini free gemini-3.5-flash-lite (RPM measured; RPD read at first daily 429): RPM 15 | RPD unknown until the first daily 429 |
| judge A | 1,125 | 843,750 | Groq free openai/gpt-oss-120b (user console, 2026-12-02): RPM 30, RPD 1,000, TPM 8,000, TPD 200,000 | 4.2 |
| judge B | 1,080 | 810,000 | Groq free qwen/qwen3.8-27b (user console, 2026-12-02): RPM 30, RPD 1,000, TPM 8,000, TPD 200,000 | 4.0 |

Measured on 2026-12-02: Exa bills $0.004 per `lite` call with highlights; Linkup shows a $20 balance;
`gemini-3.5-flash-lite` allows 15 requests per minute (its daily cap is recorded at the first daily 429). The judge numbers are upper bounds. Two things lower them, neither of which changes any verdict:
empty answers are scored without a call (as in the harness), and identical (question, answer) pairs are
judged once per judge and cached. The second matters on the public set, where most vendors give the same
answer. The expected judge load is about half the upper bound, so about 2 to 2.5 days per judge, with A and B
running in parallel on separate per-model quotas.

## Schedule

1. **Key day (done, 2026-12-02).** One smoke call per key (cached); model lists confirmed.
2. **Pilot 1 (done, 2026-12-02).** 15 questions on TinyFish and Linkup `fast` (30 searches), 30 extractions + 15
   no-search answers, Judge A on 44 calls. Result: saturated (REPORT.md, Results).
3. **Re-pilot (amendment 4).** 15 new questions on all five endpoints: 75 searches (TinyFish 15, Linkup 15 at
   about $0.075, Exa 15 at about $0.06, Tavily `advanced` 30 credits, Firecrawl 30 credits), 75 extractions + 15
   no-search answers, Judge A on at most 90 items. Under 4% of any monthly quota. Valid run dates for the drafted
   set: **2026-12-03 to 2026-12-07** (every question 7–21 days old).
4. **Phase 3 timeline (only if the re-pilot lands in range).** The 7–21 day rule means every question must come
   from one 14-day news window that ends 7 days before the run day R. Proposed R = **Tuesday 2026-12-22**, so the
   event window is **2026-12-01 to 2026-12-15**. A later R runs into the holiday news drought and the January
   quota reset.

   | When | Step |
   | --- | --- |
   | Dec 8 (R−14) to Dec 11 | Draft batch 1 (about 35 candidates, events Dec 1–8) |
   | by Dec 12 | Reviewer: batch 1 (about 25 min) |
   | Dec 12 to Dec 15 | Draft batch 2 (about 35, events Dec 5–12) |
   | by Dec 16 | Reviewer: batch 2 |
   | Dec 16 to Dec 18 | Draft batch 3 (about 25, events Dec 9–15) |
   | by Dec 19 | Reviewer: batch 3; apply decisions; stratified public/held-out split |
   | Dec 20 to Dec 21 (R−2 to R−1) | Re-check every `implicit_time` question for a newer event; changes go to the reviewer |
   | Dec 22 (R) | All five endpoints on the hard set and the 100 public questions in one window |
   | Dec 22 to Dec 25 | Extraction and both judges on the free daily quotas (vendors not called again) |

   Every question is then 7–21 days old on Dec 22 (events Dec 1–15). Drafting is the bottleneck: in this session
   about 45% of researched candidates survived verification, so about 95 candidates means about 200 researched.
   If the re-pilot needs another adjustment, R moves to about 2027-01-26 (events 2027-01-05 to 2027-01-19).
5. **Run day R onwards.** Every script caches each response, stops cleanly on a daily-quota 429 and resumes the
   next day. Vendors are not called again.

All vendor monthly quotas reset on or after 1 January. Pilot 1, the re-pilot and the full run together use well
under half of any December quota.
