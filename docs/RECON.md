# Recon: how Openbenchmarks' Company News benchmark works

Read on 2026-12-02 from the [live board](https://openbenchmarks.com/company-news) (last measured
1 Dec 2026), [How it works](https://openbenchmarks.com/how-it-works), the
[public dataset](https://huggingface.co/datasets/openbenchmarks/OB-Company-News) and the
[harness](https://github.com/openbenchmarks-labs/OB-Company-News) (MIT, commit `fe65370`).
All credit for the benchmark design belongs to Openbenchmarks. This project is not affiliated with them.

## Summary

1. **Harness.** `openbenchmarks-labs/OB-Company-News` (the older name `factual-lookup-company-news-search`
   no longer resolves). Python CLI `python -m harness run | evaluate | build-snapshot | verify`.
2. **Search.** Each endpoint gets the question verbatim in one HTTP request, at most 10 results. There is no
   query rewrite and no page fetch. Parallel is the exception: the extract model writes its objective.
   Adapters map each vendor's response to `{url, title, snippet}`, then dedupe on host+path and cap at 10.
3. **Snippet field per vendor.** Exa joins `highlights`. Tavily and Linkup use `content`. Firecrawl uses
   `description`. TinyFish uses `snippet`. Whitespace is collapsed.
4. **HTTP.** Up to 4 attempts on 429/500/502/503, with 8 s × attempt backoff. The raw envelope, latency and
   status are saved for every (question, endpoint) cell. Runs resume per cell.
5. **Extraction.** `gpt-5.6-terra` (reasoning medium), structured output. It reads only the question and up
   to 10 `{url, title, snippet}`. The prompt says: answer only from the snippets; answer empty if the fact is
   absent; answer about the exact entity named; use a press-release dateline only when no event date is
   stated. With no hits, the answer is empty and no LLM call is made.
6. **Judge.** `claude-opus-5` on Amazon Bedrock, temperature 0, a different family from the extractor. An
   answer is correct only if it contains every gold "cell". Synonyms and equivalent numeric forms are allowed.
   A parent, subsidiary or product family is wrong unless it is listed in `accepted_answers`. The judge uses
   no outside knowledge. Output is `{correct, cells_hit, note}`. An empty answer is marked incorrect without
   a judge call.
7. **Other metrics.** A recall judge marks which snippets contain the gold (AR@1/5/10). Source recall@5,
   latency, snippet tokens and list-price $/1k correct are computed per endpoint.
8. **Baselines.** `model_only` (no search, forced best guess) scores 11.7% on the private set. Since 2 Dec
   2026 there is also a `gpt-5.6-terra` + OpenAI `web_search` arm (one search call, graded as written),
   which scores 99.0%. A Firecrawl agent is graded as written.
9. **Tiers.** These are computed site-side, not in the harness. Since 21 Nov 2026: exact McNemar on
   per-question outcomes, p < 0.05, **uncorrected**. Tiers are built top-down from the leader. Tier 1 is
   15 of 25 endpoints at 98.7–100.0%. The How-it-works page still shows 98.3–99.7%, so the two pages are
   slightly out of sync. A version that can no longer separate providers is retired.
10. **Adapters available (14 tools + baseline).** brave (web, llm), context, exa (lite), firecrawl (search,
    agent), keenable, linkup (fast, standard), nimble, parallel, perplexity, seltz, serp, tavily (basic,
    advanced), tinyfish, you, model_only. All five free-tier vendors we plan to use have adapters.

## Public set profile

- 100 rows with `question` and `answer` only. There are no source URLs or categories. Most events are from
  August 2026, a few from June. `OB-News-Websearch` redirects to `OB-Company-News`.
- License: the site footer and `llms.txt` say "Data CC-BY-4.0". The HF dataset card has no license field.
- Our heuristic categories (`src/cnh/public_set.py`): hires 31, financing 22, product launches 22,
  acquirers 20, new offices 3, headcount cuts 2.
- Their board numbers are on the private 300 questions, so our public-set scores are not comparable to
  them in absolute terms. The public set is only a within-project control.

## Overlap with OB-FinSearch

OB-FinSearch ([data](https://huggingface.co/datasets/openbenchmarks/OB-FinSearch),
[harness](https://github.com/openbenchmarks-labs/OB-FinSearch)) covers four kinds of question: figures from
filings, earnings calls, Call Reports and macro series (historical lookup, 2 searches); comparisons across
3 or more documents (multi-hop, 6 searches); live stock and coin prices; and same-day filings.

1. **Exclude FinSearch's territory.** No financial-statement figure, ratio, price, guidance or
   capital-markets transaction read from a filing (no IPO pricing, offerings or buybacks). No question
   needing more than one document.
2. **Stay inside Company News.** Keep to its six single-event types, each answerable from one press
   release or article. "Financing" means the announced size of a private funding round.
3. **Enforce it twice.** At drafting, a keyword screen (filing, 10-K/10-Q/8-K, earnings, quarter, ticker,
   price) plus a single-source check. At review, an "overlaps FinSearch" reject reason. We also avoid the
   entities in FinSearch's public sample.
