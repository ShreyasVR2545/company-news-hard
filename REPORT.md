# Company News Hard: report

Prototype, not a leaderboard. Not affiliated with Openbenchmarks.

## Preregistration

**Frozen 2026-12-02 (GATE 1), before any vendor run on benchmark questions.** Any later change is listed under
"Amendments" with its date and reason. Design rationale is in [docs/DECISIONS.md](docs/DECISIONS.md) (D1.1–D1.3).
The power analysis is in [docs/POWER.md](docs/POWER.md).

### Hypotheses

- **H1.** On the hard split, the top endpoints are no longer saturated, and more endpoint pairs are
  significantly separated than on the public set after Holm correction.
  - **H1a (saturation):** holds if the best endpoint's hard-set accuracy has a 95% bootstrap upper bound
    below 95%.
  - **H1b (separation, primary):** holds if S_hard > the median of S over 2,000 random size-matched subsets
    of the 100 public questions. S is the number of the 10 endpoint pairs separated by an exact two-sided
    McNemar test with Holm correction at alpha 0.05, within each set. Subsets have n = n_hard and are drawn
    without replacement.
  - **H1b (secondary, conservative):** S_hard > S on all 100 public questions.
  - **H1c (exploratory):** at least one Holm-separated pair among the three endpoints that share their
    Tier 1 (Exa `lite`, Linkup `fast`, Tavily `advanced`).
- **H2.** Two judges from different model families agree with each other and with a human on most items, and
  their disagreements concentrate in identifiable categories. "Most items" means raw agreement of at least 90%
  between Judge A and Judge B on all judged items, and at least 85% between each judge and the human on the
  labelled sample. The human comparison is weighted to undo the sample's oversampling of disagreements.
  Cohen's kappa is also reported. "Concentrated" means at least 60% of disagreements fall into at most 2 of
  these causes: answer-format variant, partial answer, wrong entity or near miss, hedged or multiple answers,
  gold error, other.
- **H3 (stretch).** A graded judge confidence separates the top pair with fewer questions than binary
  pass/fail. For n in {10, 20, 30, all}, we draw 2,000 bootstrap subsets and compare two rates. The binary
  rate is how often exact McNemar on Judge A verdicts gives p < 0.05. The graded rate is how often a paired
  sign-flip permutation test on per-question mean confidence that the answer is correct (A and B averaged,
  0–100) gives p < 0.05. The top pair is the two most accurate endpoints on the full hard set.

### Protocol (fixed)

- **Endpoints:** TinyFish; Exa `lite` with highlights; Tavily `advanced`; Linkup `fast` with `searchResults`;
  Firecrawl `/v2/search`. Request bodies and parsing are ported from the Openbenchmarks harness. Each question
  is sent once, verbatim, with at most 10 results, titles, URLs and snippets only, no query rewrite and no page
  fetch. All endpoints run on both sets inside one time window.
- **Extractor:** `gemini-3.5-flash-lite` with the Openbenchmarks extraction prompt verbatim. The no-search
  baseline is the same model with their `model_only` prompt. Gold answers never go to Gemini.
- **Judges:** Judge A `openai/gpt-oss-120b` and Judge B `qwen/qwen3.8-27b`, both on Groq. Each gets their
  accuracy rule plus a short rationale and a 0–100 confidence that the answer is correct. Inputs are question,
  gold answer, accepted variants and extracted answer only, with no snippets. Empty answers are scored
  incorrect without a call. Identical (question, answer) pairs are judged once per judge. Judge A defines the
  headline score; Judge B and "both correct" are sensitivity analyses.
- **Extraction-free metric:** "gold in snippets" means the gold answer or an accepted variant appears, after
  normalisation (case, punctuation, number formats), in any of the 10 titles or snippets. It is reported next
  to accuracy for every endpoint.
- **Leakage flag:** results from huggingface.co, openbenchmarks.com and github.com are flagged. Scores are
  reported with and without them; "without" means extracting again from the remaining hits.

### Frozen hardness criteria (the hard split)

Every question must meet all of these:

1. It is about one company event in one of the six categories, first publicly reported between
   **2026-09-15** and **7 days before the search run**. Questions younger than 7 days at run time are excluded
   automatically. Within 48 hours before the Phase 4 run, every `implicit_time` question is re-checked for a
  newer event of the same type. Any change goes to the human reviewer and is listed as an amendment.
2. The full gold answer appears in one document, either a primary source (newsroom, press wire, regulator) or
   a reputable outlet. A second independent source confirms it, or the question carries a `single_source`
   flag. At least one source is free to read in English.
3. It has one gold answer plus listed acceptable variants. The company is named unambiguously, with a domain or
   location added when names collide. The question does not contain the gold token (their keep-gate).
4. It carries **at least 2 of the 5 hardness tags**:
   - `low_coverage`: private company, or not listed on a major exchange, or headquartered outside the US. Also,
     at most 3 distinct news domains besides the company and wire copies reported the event when drafted.
   - `disambiguation`: another company has the same or a similar name, or the same company had a similar event
     (an earlier CEO change, round, acquisition or layoff) within the previous 24 months.
   - `precision`: the answer is a detail that is not in the primary source's headline (exact number, full
     title, city, lead investor, effective date), so a near miss is wrong.
   - `recency`: the event is at most 8 weeks old at the search run.
   - `implicit_time`: the question says "latest", "most recent" or "new" without a date, and an older event of
     the same type would give a wrong answer.
5. Quotas over the verified set: each tag on at least 25% of questions, and `low_coverage` on at most 60% (to
   avoid a floor effect).

**Exclusions:**
- FinSearch territory: filing or earnings figures, ratios, prices, public-market offerings or buybacks.
- Multi-document answers.
- Opinions, forecasts, rumours and unconfirmed reports ("reportedly").
- Facts with no primary or reputable source.
- Answers that exist only behind a paywall or only in a non-English source.
- Answers likely to change before the run (`may_change`), unless the question pins the date.
- Questions the no-search baseline answers correctly. These are dropped and the count is reported; this is a
  contamination filter that never looks at vendor results.

**Selection rule:** no question is kept, dropped or edited because of any vendor's result. The only reasons to
drop a question are the human review reasons, the 7-day age rule and the no-search filter.

### Category mix (target for 80 verified questions)

| Hires | Financing | Product launches | Acquirers | New offices | Headcount cuts |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | 16 | 14 | 14 | 10 | 10 |

This mirrors their six categories, rebalanced so that each has at least 10 questions for a per-category view.
Their public set has only 3 new-office and 2 headcount questions.

### Pilot and target difficulty

- **Pilot:** 15 verified questions, run on TinyFish and Linkup `fast`, plus extraction, Judge A and the
  no-search baseline. Linkup returns the longest snippets (about 6K tokens), so it stress-tests the extractor.
- **Target:** the better of the two vendors scores 60–85%.
- **Adjustment rule:** if the best score is above 90% or below 40%, the design changes at the level of tag
  quotas (more or less `low_coverage` and `precision`), never for individual questions. With n = 15 the 95% CI
  is about ±22 points, so scores of 85–90% or 40–60% go ahead with a recorded note.
- **Pilot questions:** they stay in the final set unless a design change excludes them, in which case they
  leave as a group and are reported.

### Statistics

- Accuracy per endpoint per set, with 95% percentile bootstrap CIs (10,000 resamples over questions).
- Every pair gets an exact two-sided McNemar test per set, reported uncorrected and Holm-corrected (10 pairs
  per set). Tiers are built top-down from the leader as on the Openbenchmarks board, which uses uncorrected
  tests; we report both versions.
- **Primary analysis:** all hits, Judge A verdicts. Without-flagged-hits, Judge B and both-correct are
  sensitivity analyses. Per-tag and per-category results are descriptive only, with no tests.

### Planned size and power

- **Planned size:** 80 verified hard questions, the review-time cap. About 95 candidates will be drafted,
  including the pilot 15.
- **Power at n = 80** (simulation in docs/POWER.md): H1b-primary power is 1.00 if endpoint accuracies spread
  wide (78/68/60/50/42%) and 0.80–0.91 if moderate (78/72/66/60/54%). If they are narrow (78/75/72/69/66%),
  power is only 0.21–0.27 at any size up to 80.
- **Consequence:** H1b is confirmatory only if the pilot suggests at least a moderate spread. Otherwise it is
  reported as **exploratory**, and this is decided and recorded before Phase 4.
- **Conservative check:** on the full public set, their board's spread already separates about 1.3 pairs on
  average, so the secondary H1b (beat the full public set) has lower power: P(at least 2 pairs) is 0.58–0.74
  at n = 80 under the moderate spread.

### Disclosure

- **Drafting:** candidate questions and gold answers are drafted by Claude (Anthropic) using Claude Code's web
  search and fetch tools. Every gold answer is verified by a human from the source text before use. Claude is
  not used as a judge.
- **Free tiers:** all vendor calls use free tiers, whose service may differ from paid plans.

### Amendments

None yet.
