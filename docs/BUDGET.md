# Budget and API keys (zero cost)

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

Excluded: Brave (a card is now required even for the free credit) and Cerebras (the no-card tier ended).
Mistral's free Experiment plan needs phone verification and opts inputs into training, so it is a
last-resort backup judge only.

## Planned usage (worst case, 60 hard + 100 public questions)

| Vendor | Search calls | Usage (nominal / worst) | Free quota | Worst share | Min. at rate limit |
| --- | ---: | ---: | ---: | ---: | ---: |
| tinyfish | 177 | 177 / 177 requests/day | 12000 | 1% | 6 |
| exa_lite | 177 | 0.708 / 2.478 USD | 20 | 12% | 0 |
| tavily_advanced | 162 | 324 / 324 credits/month | 1000 | 32% | 2 |
| linkup_fast | 162 | 0.81 / 0.81 USD/month | 20 | 4% | 3 |
| firecrawl | 162 | 324 / 324 credits/month | 1000 | 32% | 16 |

| Role | Calls (upper bound) | Tokens (est.) | Free limit | Days needed at limit |
| --- | ---: | ---: | --- | ---: |
| extractor | 1,005 | 2,686,845 | Gemini API free tier (model chosen at runtime) | unknown until key exists |
| judge A | 1,005 | 753,750 | Groq `gpt-oss-120b`: RPM 30, RPD 1,000, TPM 8,000, TPD 200,000 | 3.8 |
| judge B | 960 | 720,000 | Groq `qwen3.8-27b`: RPM 30, RPD 1,000, TPM 8,000, TPD 200,000 | 3.6 |

The Exa worst case assumes highlights are billed as content ($1 per 1k pages) on top of the $4 per 1k base
price. The judge numbers are upper bounds. Two things lower them, neither of which changes any verdict:
empty answers are scored without a call (as in the harness), and identical (question, answer) pairs are
judged once per judge and cached. The second matters on the public set, where most vendors give the same
answer. The expected judge load is about half the upper bound, so about 2 days per judge, with A and B
running in parallel on separate per-model quotas.

## Schedule

1. **Key day.** One smoke call per key (cached). List models from the Gemini, Groq and OpenRouter `/models`
   endpoints, and read the Gemini free limits in AI Studio.
2. **Pilot day.** 15 questions on TinyFish and Exa (30 searches), 30 extractions + 15 no-search answers,
   Judge A on 45 items. This fits in one day.
3. **Run day A.** All five vendors on all 160 questions inside one window of about 30 minutes (Firecrawl at
   10/min is the slowest). Extraction and judging start the same day.
4. **Days A+1 to A+3.** Extraction and judging finish on the free daily quotas. Every script caches each
   response, stops cleanly on a daily-quota 429, and resumes the next day. Vendors are not called again.

All vendor monthly quotas reset on or after 1 January. The plan uses at most a third of any quota, so a
rerun would still fit in December.
