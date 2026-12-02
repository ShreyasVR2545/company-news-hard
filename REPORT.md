# Company News Hard: report

Prototype, not a leaderboard. Not affiliated with Openbenchmarks.

## Preregistration

**Frozen 2026-12-02 (GATE 1), before any vendor run on benchmark questions.** Any later change is listed under
"Amendments" with its date and reason. Design rationale is in [docs/DECISIONS.md](docs/DECISIONS.md) (D1.1–D1.3).
The power analysis is in [docs/POWER.md](docs/POWER.md).

### Hypotheses

- **H1.** On the hard split, the top endpoints are no longer saturated, and more endpoint pairs are
  significantly separated than on the public set after Holm correction. S below is the number of the 10
  endpoint pairs separated by an exact two-sided McNemar test with Holm correction at alpha 0.05, within one
  set.
  - **H1a (saturation, headline primary):** holds if the best endpoint's hard-set accuracy has a 95%
    percentile-bootstrap upper bound below 95%.
  - **H1b (separation, primary):** holds if S_hard >= 2.
  - H1 as a whole is supported only if both H1a and H1b hold. Because both must pass, no further
    correction across the two is needed (intersection-union test).
  - **H1b-s1 (secondary):** S_hard > the median of S over 2,000 random size-matched subsets of the 100
    public questions (n = n_hard, drawn without replacement).
  - **H1b-s2 (secondary, conservative):** S_hard > S on all 100 public questions.
  - **H1c (exploratory):** at least one Holm-separated pair among the three endpoints that share their
    Tier 1 (Exa `lite`, Linkup `fast`, Tavily `advanced`).
  - All five results are reported whatever their outcome.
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
3. It has one gold answer plus listed acceptable variants. The question does not contain the gold token
   (their keep-gate).
4. The question contains **no domains, tickers, URLs or other company identifiers** (registry numbers, ISINs,
   LEIs). This follows the plain-name style of most Openbenchmarks questions. When names collide, the company is disambiguated with
   plain descriptors only: sector, country or city, or a product name. A pre-screen script checks this.
5. It carries **at least 2 of the 5 hardness tags**:
   - `low_coverage`: private company, or not listed on a major exchange, or headquartered outside the US. Also,
     at most 3 distinct news domains besides the company and wire copies reported the event when drafted.
   - `disambiguation`: another company has the same or a similar name, or the same company had a similar event
     (an earlier CEO change, round, acquisition or layoff) within the previous 24 months.
   - `precision`: the answer is a detail that is not in the primary source's headline (exact number, full
     title, city, lead investor, effective date), so a near miss is wrong.
   - `recency`: the event is at most 8 weeks old at the search run.
   - `implicit_time`: the question says "latest", "most recent" or "new" without a date, and an older event of
     the same type would give a wrong answer.
6. Quotas over the verified set: each tag on at least 25% of questions, and `low_coverage` on at most 60% (to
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
- **H1a power at n = 80** (exact, docs/POWER.md): 0.99 if the best endpoint's true accuracy is 78%, 0.78 at
  85%, 0.50 at 88%, 0.28 at 90%. The pilot target (60–85%) is set so that H1a is well powered.
- **H1b power at n = 80** (simulation, docs/POWER.md), P(S_hard >= 2): 0.97–1.00 if endpoint accuracies spread
  wide (78/68/60/50/42%), 0.58–0.74 if moderate (78/72/66/60/54%), 0.08–0.10 if narrow (78/75/72/69/66%).
  The ranges cover a shared question-difficulty SD of 1 or 2 on the logit scale.
- **Secondary tests at n = 80:** H1b-s1 (beat the matched public median, which is 0) has power 1.00 / 0.80–0.91 /
  0.21–0.27 under the same three spreads. H1b-s2 must beat their board's spread on the full public set, which
  already separates about 1.3 pairs on average, so it has the least power.
- **Consequence:** H1b is confirmatory only if the pilot suggests at least a moderate spread. Otherwise it is
  reported as **exploratory**, and this is decided and recorded before Phase 4. H1a stays confirmatory if the
  pilot's best score is in the 60–85% target.

### Disclosure

- **Drafting:** candidate questions and gold answers are drafted by Claude (Anthropic) using Claude Code's web
  search and fetch tools. Every gold answer is verified by a human from the source text before use. Claude is
  not used as a judge.
- **Free tiers:** all vendor calls use free tiers, whose service may differ from paid plans.

### Amendments

Amendments 1–3 were made on **2026-12-02**, after GATE 1 and before any pilot question was drafted or any vendor
was run on a benchmark question. See D1.4–D1.6 in docs/DECISIONS.md. Amendment 4 was made the same day, after
the first pilot (see Results) and before any re-pilot question was drafted. See D2.1. Amendment 5 was made the
same day, after the re-pilot questions were drafted and before any vendor was run on them. See D2.2.

1. **No identifiers in questions.** New frozen rule 4: no domains, tickers, URLs or company identifiers; use
   descriptors instead. Reason: most of their questions name the company in plain words (91 of 100; the
   other 9 add a domain in brackets, e.g. "Takt (takt.com)"), and a domain hands the search engine an exact
   match, which would make a disambiguation question easy.
2. **H1 primaries reordered.** H1a (saturation) is now the headline primary. The separation primary H1b now
   requires S_hard >= 2. The earlier primary (beat the matched public median, which is 0, so one pair was
   enough) becomes secondary H1b-s1. Reason: a bar of one separated pair was too low to mean "restores
   separation".
3. **Review page shows source dates.** Each question card shows the publication date exactly as written on the
   source page, next to the quote, with a red flag if it is before 2026-09-15 or within 7 days of the day the
   page is opened. Reason: search-summary dates were wrong once in Phase 1 (a June deal summarised as
   November).
4. **Stricter, checkable hardness (option B), after the saturated first pilot.** Rules v2 apply to the re-pilot and
   the full set; the first 15 pilot questions leave the set as a group and are reported as a standard-difficulty
   reference. The pre-screen checks every item (`scripts/prescreen.py --rules v2`).
   - **Window:** every question is 7–21 days old on the run day (event date and publication date). The
     run must happen on a date when every question fits; the pre-screen prints that range.
   - **Strict tag required:** every question carries a strict `precision` or strict `low_coverage` tag, plus at
     least 2 tags in total.
   - **Strict `precision`:** the answer is absent from the title and first two sentences of every source found
     when drafting. The sources checked are stored with the item.
   - **Strict `low_coverage`:** no newswire distribution, and at most 2 independent outlets found when drafting.
   - **Strict `implicit_time`:** an older event of the same type is at least as widely covered, checked by a plain
     search. The older event is stored with the item.
   - **Re-pilot on all five endpoints** (TinyFish, Linkup `fast`, Exa `lite`, Tavily `advanced`, Firecrawl), 15 new
     questions, plus extraction, Judge A and the no-search baseline. The spread between endpoints it shows
     replaces the assumed spreads in the H1b power simulation. Whether H1b is confirmatory or exploratory is
     decided from that power, and recorded before Phase 4.
   - **What the score measures, stated up front:** with detail questions the main thing that separates endpoints
     is expected to be **snippet style**, that is, whether an endpoint returns query-specific extracts or
     highlights from the page body or generic page descriptions. For every endpoint we report how often the
     detail appears in its snippets (gold in snippets), next to accuracy, and describe its snippet style.
   - **Floor rule, symmetric:** if the best re-pilot score is below 40% the quotas are loosened (less
     `low_coverage` and `precision`), never individual questions; above 90% they are tightened. 40–60% and 85–90%
     go ahead with a recorded note, as before.
   - **Quotas unchanged** (frozen rule 6): each tag on at least 25% of questions, `low_coverage` on at most 60%.
   - **Reason:** in the first pilot the answer was in about 9 of 10 snippets for every tag, so the v1 tag
     definitions did not make questions harder (Results).
5. **Published as a pilot study; the full run becomes a proposal.** The project is written up on 2026-12-02/03
   with the two pilots as its results. The 80-question held-out set and the run planned for 2026-12-22 are not
   carried out; they are described under "Proposed full study". Consequences, fixed before the re-pilot run:
   - **H1 is exploratory.** With about 14 questions no pairwise test has useful power, so H1a and H1b are
     reported descriptively with exact or bootstrap intervals and the sample size stated. H2 (judge agreement)
     is reported on the re-pilot items. H3 is not attempted.
   - **Quota breach accepted for the re-pilot.** The drafted set has `low_coverage` on 12 of 15 questions (cap
     60%) and `implicit_time` on 2 of 15 (minimum 25%). It runs as drafted. Results are also reported split into
     the 3 well-covered questions (strict `precision`, not `low_coverage`) and the 12 lightly covered ones, as a
     descriptive breakdown only, decided before any result was seen.
   - **Run on 2026-12-02**, one day before the window in amendment 4 opens. One question is 6 days old that day
     and is excluded for age (not dropped for quality); the other 14 are 7–21 days old.
   - **Pilot questions are published with answers.** They are pilot items, not held-out items, and no held-out set
     exists. The two judges run on every item; the human judge review covers all A/B disagreements plus a small
     sample of agreements (about 15–20 items, instead of about 30).

## Results

### Pilot 1 (2026-12-02): headline-fact questions saturate

15 human-verified questions under rules v1, run on TinyFish and Linkup `fast` in one window (06:51–06:52 UTC).
Aggregate numbers are in [docs/PILOT.md](docs/PILOT.md); questions stay private.

| Endpoint | Correct | Gold in snippets | Answer-bearing snippets per question (mean, of 10) |
| --- | ---: | ---: | ---: |
| Linkup `fast` | 15/15 | 15/15 | 9.7 |
| TinyFish | 15/15 | 15/15 | 8.1 |
| No search | 0/15 | n/a | n/a |

- **Finding:** questions that name a company and ask for the headline fact of its latest news saturate even when
  the company is small, private or non-US. The answer was in about 9 of 10 snippets for every hardness tag
  (`low_coverage` 8.4, `precision` 9.0, `implicit_time` 9.3), because one search returns the press release and
  its syndicated copies. On these questions an endpoint mostly needs to find the company, which both did.
- **Reading:** exact 95% interval for 15/15 is 78–100%, so the pilot alone does not prove saturation, but the
  snippet density is separate evidence that the questions were easy, not that the endpoints were lucky.
- **Checks:** Judge A agreed with a literal string match on 45/45 answers; the extractor missed no answer that
  was in the snippets (0/30); the no-search baseline answered none.
- **Consequence:** the preregistered adjustment rule (best above 90%) was triggered, and amendment 4 replaced
  the tag definitions.
