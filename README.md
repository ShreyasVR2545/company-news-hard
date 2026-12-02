# company-news-hard

A pilot study of whether a harder question set can restore separation between web search APIs on the
[Openbenchmarks Company News benchmark](https://openbenchmarks.com/company-news). It keeps their protocol (one
search call, the question verbatim, 10 results, snippets only) and adds a two-judge reliability check. Everything
runs on free tiers.

**Finding: single-call, snippet-only company-news search saturates even with harder question designs. Snippet
style is the only separator we observed.** Two pilots of human-verified questions (15 headline-fact questions,
then 14 detail questions about recent, lightly covered events) left the best endpoints at 100%. The answer was in
the 10 snippets in 97 of 100 searches. Naming a little-known company makes almost every result relevant. Full
write-up, CIs, tests and the preregistration are in [REPORT.md](REPORT.md).

Prototype, not a leaderboard. Not affiliated with Openbenchmarks.

![Accuracy per endpoint in both pilots](figures/fig_accuracy.png)

| Re-pilot, n = 14 | Snippet style | Correct | Exact 95% CI | Answer in snippets |
| --- | --- | ---: | ---: | ---: |
| Linkup `fast` | page-content extract | 14/14 | 77–100% | 14/14 |
| Exa `lite` | query-specific highlights | 14/14 | 77–100% | 14/14 |
| Tavily `advanced` | query-relevant content extract | 14/14 | 77–100% | 14/14 |
| TinyFish | search-engine snippet | 13/14 | 66–100% | 14/14 |
| Firecrawl | page description | 11/14 | 49–95% | 11/14 |
| No search (extractor alone) | n/a | 0/14 | 0–23% | n/a |

- No pair is separated by exact McNemar, uncorrected or Holm-corrected.
- Two judges from different model families, `gpt-oss-120b` and `qwen3.8-27b`, agreed on all 84 answers. A human
  agreed with both on an 18-item sample. That reflects easy items, not a proven judge.

## How this relates to Openbenchmarks

- **Protocol:** the search adapters, extraction prompt, no-search prompt and accuracy rule are ported from their
  [harness](https://github.com/openbenchmarks-labs/OB-Company-News) (MIT, commit fe65370), with byte-identical
  request bodies and parsing.
- **Public set:** their 100 public questions
  ([dataset](https://huggingface.co/datasets/openbenchmarks/OB-Company-News), CC-BY-4.0) are in
  [data/public/](data/public/), with attribution, as the planned control set.
- **What differs:** the extractor (`gemini-3.5-flash-lite`) and the two judges are free-tier models, not
  theirs. See [docs/RECON.md](docs/RECON.md) for what we learned about their benchmark.

## What is public and what is held out

- **Public:** all 29 pilot questions, with gold answers, sources and evidence quotes, in
  [data/pilot/](data/pilot/), plus per-question outcomes and summaries in [results/pilot/](results/pilot/).
  They are pilot items, not held-out items, so they are published with answers.
- **Not published:** raw vendor responses (snippets), because of vendor terms; the cache; and the review pages
  and decision files.
- **Held out:** there is no held-out set yet. The proposed v2 set (about 80 questions; see "Proposed full
  study" in REPORT.md) would stay private and be shared with Openbenchmarks on request.

## Quickstart

```bash
git clone https://github.com/ShreyasVR2545/company-news-hard
cd company-news-hard
python -m pip install -e ".[dev]"
cp .env.example .env          # add free-tier keys; never add a payment method
python -m pytest -q           # offline tests, no keys needed
```

Run a question set (the format is the same as `data/pilot/*.jsonl`) through all five endpoints, the extractor
and both judges:

```bash
python scripts/run_pilot.py data/pilot/repilot_questions.jsonl \
  --endpoints tinyfish,linkup_fast,exa_lite,tavily_advanced,firecrawl \
  --rules v2 --judges A,B --out-name myrun --run-date 2026-12-02
python scripts/build_judge_review.py results/hard/myrun/outcomes.jsonl   # human judge review page
```

- **Caching:** every API call is cached under `cache/`, so a rerun costs nothing and resumes after a quota stop.
  A fresh run searches the live web, so its results will differ from ours.
- **Other scripts:**
  - `scripts/prescreen.py` checks the frozen question rules.
  - `scripts/build_question_review.py` builds the question review page.
  - `scripts/power_sim.py` runs the power simulation.
  - `scripts/make_figures.py` makes the figures.
  - `scripts/export_pilot.py` writes the public files.
  - `run_all.sh` lists the full sequence.

## Repo layout

```
src/cnh/        search adapters, extractor, judges, scoring, statistics, power, review page builders
scripts/        command-line entry points (prescreen, review pages, run, agreement, power, figures, export)
data/public/    Openbenchmarks' 100 public questions (CC-BY-4.0, attributed)
data/pilot/     the 29 pilot questions with answers and sources
results/pilot/  per-question outcomes and summaries for both pilots
figures/        report figures
docs/           design decisions (DECISIONS.md), power (POWER.md), budget, recon, pilot 1 notes
tests/          pytest tests for scoring, statistics, parsers, pre-screen and review pages
REPORT.md       the pilot study, with the preregistration and amendments log
```

## Method in brief

- **Preregistration:** frozen before any vendor run on benchmark questions. Every later change is a dated
  amendment in REPORT.md, and the design decisions are scored in [docs/DECISIONS.md](docs/DECISIONS.md).
- **Questions:**
  - Drafted by Claude (Anthropic) with a source quote and a text-fragment link.
  - Checked by a pre-screen script.
  - Verified by a human from the source text on a keyboard-driven review page.
- **Rules v2:** each event is 7–21 days old on the run day. Each answer either sits outside the title and first
  two sentences of every source, or comes from an event covered by at most two outlets with no wire copy.
- **Scoring:** Judge A's verdict under the Openbenchmarks accuracy rule. Judge B and a human-labelled sample
  check reliability. "Answer in snippets" is an extraction-free metric reported for every endpoint.
- **Statistics:** percentile bootstrap and exact Clopper-Pearson intervals, and exact McNemar with Holm
  correction over the 10 endpoint pairs.

## Limitations

- **Small samples:** 15 and 14 questions, so every result is exploratory.
- **Free-tier models:** the extractor and judges, and the vendors' free tiers, may behave differently from paid
  service.
- **Easy judge items:** perfect judge agreement reflects easy items.
- **Soft gold answer:** one product question has a descriptive gold answer ("Procurement as a Service").
- **One run:** results come from a single day's search.

See REPORT.md for the full list and for what a confirmatory study would need: entity-discovery questions,
stale-index "latest" traps and snippet-efficiency metrics.

## License and citation

- Code: MIT ([LICENSE](LICENSE)).
- Data: files under `data/` are licensed separately from the code, under CC-BY-4.0. The public set in
  [data/public/](data/public/README.md) is Openbenchmarks' (CC-BY-4.0, attributed there); the pilot questions in
  [data/pilot/](data/pilot/README.md) are ours. See also [data/hard/README.md](data/hard/README.md).

```bibtex
@misc{company_news_hard_2026,
  title  = {Company News Hard: a pilot study of saturation in snippet-only company-news search},
  author = {Shreyas Venkata Ramanan},
  year   = {2026},
  url    = {https://github.com/ShreyasVR2545/company-news-hard}
}
```
