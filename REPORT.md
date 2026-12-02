# Company News Hard: a pilot study

Pilot study, 2026-12-02. Prototype, not a leaderboard. Not affiliated with Openbenchmarks.

**Main finding: single-call, snippet-only company-news search saturates even with harder question designs, and
snippet style is the only separator we observed.**

## Summary for the Openbenchmarks team

**Problem.** On the public Company News set, the top endpoints score 99–100%, so the board can no longer rank
them. We tried to build a harder split that keeps the same protocol: one search per question, the question sent
verbatim, 10 results, titles and snippets only, and the same extraction and accuracy prompts.

**What we built.** An open pipeline with all five search endpoints, a fixed extractor, two judges from different
model families, a disk cache for every call, and two keyboard-driven human review pages (questions and judge
verdicts). We also froze a preregistration and ran two pilots of human-verified questions at zero cost.

**The two pilots in 3 numbers**

| | |
| ---: | --- |
| **100%** | best endpoint's score in both pilots: 15/15 in pilot 1 (both endpoints tested) and 14/14 in the re-pilot (3 of 5 endpoints) |
| **97%** | of searches had the answer somewhere in the 10 snippets (97 of 100) |
| **0 of 29** | questions answered by the extractor model without search, so the answers are not memorised |

The re-pilot used stricter rules: each answer is a detail outside the headline, or the event had at most two
outlets, and every event was 7–21 days old. Even so, the best three endpoints scored 14/14 (exact 95% interval
77–100%). The only endpoint below the ceiling was Firecrawl (11/14). Its page descriptions lacked the detail on
exactly the three questions it missed. No pair of endpoints is significantly different after Holm correction.

**Why it saturates.** A question that names a little-known company makes almost every search result relevant.
Few pages mention that company, so the results are its press release, the copies of it, and the one or two
trade articles, and each of them carries the detail. Low coverage, which we expected to make questions hard,
makes them easy once the company is named: there is no other news for the search to confuse it with. Harder
wording does not change this, because the protocol rewards finding the company's page, and every endpoint does.

**What would restore headroom (v2 proposals)**

1. **Entity-discovery questions that do not name the company.** For example: "Which UK AI and data consultancy
   appointed a new chief executive in November 2026?" The endpoint has to find the event from its attributes,
   which is where index coverage and ranking differ. Gold is the company name, so the same accuracy rule
   applies.
2. **Stale-index "latest" traps.** Ask for the latest event of a type for a company that has had an older,
   more widely covered event of the same type, and run 7–21 days after the newer one. An endpoint with a
   stale or popularity-weighted index returns the older event. Pilot 1 tried this with headline facts; it
   needs companies whose older event clearly outranks the new one, checked at drafting.
3. **Snippet-efficiency metrics next to accuracy.** For each endpoint, report the rank of the first snippet
   that contains the answer and the snippet text an extractor reads to reach it. These already separate
   endpoints that tie on accuracy. In the re-pilot (exploratory, not preregistered), TinyFish reached the
   answer after a median of about 250 characters of snippet text, against about 2,200 for Tavily. Tavily
   returns about 14,700 characters per search and TinyFish about 2,400. Graded credit for near misses, such as
   the right month but the wrong day, is a related option the human reviewer raised.

**How you can use this today.** The pipeline runs any question set against all five endpoints, from cache, at
no cost. The 29 pilot questions are published with answers and sources as a format reference. The two review
pages make human verification fast: about 30–45 seconds per question and about 10 minutes for 18 judge items.

**Offer.** We would like to build and test the v2 held-out set with you: about 80 questions of the three
types above, verified by a human, run on your current endpoints, and kept out of this repository so it does
not leak into search indexes or training data.

## Results

All numbers below come from scripts in this repository: per-question outcomes in [results/pilot/](results/pilot/)
and the questions in [data/pilot/](data/pilot/). Judge A defines the score. Intervals are 95% percentile
bootstrap intervals (10,000 resamples over questions) as preregistered. Exact Clopper-Pearson intervals are given
next to them, because a bootstrap interval collapses to a point at 100%.

![Accuracy per endpoint in both pilots](figures/fig_accuracy.png)

### Pilot 1 (rules v1): headline-fact questions saturate

15 human-verified questions under rules v1, run on TinyFish and Linkup `fast` in one window (2026-12-02,
06:51–06:52 UTC). The questions were about recent events at small, private or non-US companies and asked for
the main fact of the news.

| Endpoint | Correct | Bootstrap CI | Exact CI | Answer in snippets | Answer-bearing snippets (mean, of 10) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Linkup `fast` | 15/15 | 100–100% | 78–100% | 15/15 | 9.7 |
| TinyFish | 15/15 | 100–100% | 78–100% | 15/15 | 8.1 |
| No search | 0/15 | 0–0% | 0–22% | n/a | n/a |

- **Reported result:** headline-fact questions saturate even for low-coverage companies. The answer was in
  about 9 of 10 snippets for every hardness tag (`low_coverage` 8.4, `precision` 9.0, `implicit_time` 9.3),
  because one search returns the press release and its syndicated copies.
- Exact McNemar between the two endpoints: no discordant pairs, p = 1.
- Judge A agreed with a literal string match on 45 of 45 answers. The extractor missed no answer that was in
  the snippets (0 of 30).
- The preregistered adjustment rule (best above 90%) was triggered. Amendment 4 introduced stricter, checkable
  rules and a re-pilot on all five endpoints.

### Re-pilot (rules v2): detail questions also saturate

15 questions drafted under rules v2. The human reviewer accepted all of them. One (a startup funding question)
was 6 days old on the run date and was **excluded for age, not dropped for quality** (amendment 5). That leaves
14 questions. Searches ran on 2026-12-02, 10:03–10:07 UTC, all five endpoints back to back.

| Endpoint | Snippet style | Correct | Bootstrap CI | Exact CI | Answer in snippets |
| --- | --- | ---: | ---: | ---: | ---: |
| Linkup `fast` | page-content extract | 14/14 | 100–100% | 77–100% | 14/14 |
| Exa `lite` | query-specific highlights | 14/14 | 100–100% | 77–100% | 14/14 |
| Tavily `advanced` | query-relevant content extract | 14/14 | 100–100% | 77–100% | 14/14 |
| TinyFish | search-engine snippet | 13/14 | 79–100% | 66–100% | 14/14 |
| Firecrawl | page description | 11/14 | 57–100% | 49–95% | 11/14 |
| No search | n/a | 0/14 | 0–0% | 0–23% | n/a |

![Answer in snippets vs accuracy, by snippet style](figures/fig_snippets.png)

**Snippet style is what was measured, and the only thing that separated endpoints.** Amendment 4 named it in
advance as the likely separator for detail questions.
- Firecrawl returns a short page description per result, not text chosen for the query. On 3 of 14 questions
  no description carried the detail (an exact closure date, an effective date, a service name), and Firecrawl
  missed exactly those 3.
- The four endpoints that return page text or query-relevant extracts had the answer in their snippets on every
  question.
- TinyFish's one miss is an extraction error, not a search failure. On the product question the answer was in
  its snippet at rank 9, and the extractor picked the name of a product mentioned higher up.

**Pairwise tests.** Exact two-sided McNemar on all 10 pairs:

| Pair | Only first correct | Only second correct | p | p (Holm) |
| --- | ---: | ---: | ---: | ---: |
| Linkup, Exa or Tavily vs Firecrawl | 3 | 0 | 0.25 | 1.00 |
| TinyFish vs Firecrawl | 2 | 0 | 0.50 | 1.00 |
| Linkup, Exa or Tavily vs TinyFish | 1 | 0 | 1.00 | 1.00 |
| Linkup, Exa and Tavily with each other | 0 | 0 | 1.00 | 1.00 |

No pair is separated, uncorrected or Holm-corrected, so all five endpoints form one tier. With at most 3
discordant pairs, a McNemar test could not reach p < 0.05 here even uncorrected.

**Coverage strata (descriptive, fixed before results in amendment 5).** The 3 well-covered questions (strict
`precision`) and the 11 lightly covered ones (strict `low_coverage`) look the same. On the well-covered ones,
the top four endpoints scored 3/3 and Firecrawl 2/3. On the lightly covered ones, Linkup, Exa and Tavily scored
11/11, TinyFish 10/11 and Firecrawl 9/11. The answer was in the snippets of every endpoint other than Firecrawl
for all 14 questions.

**Snippet efficiency (exploratory, added after the results, not preregistered).** These numbers come from the
same cached searches and are computed in `scripts/export_pilot.py`.

| Endpoint | Answer at rank 1 | Mean rank of first answer | Median snippet characters to the first answer | Median snippet characters per search |
| --- | ---: | ---: | ---: | ---: |
| TinyFish | 12/14 | 1.71 | 254 | 2,370 |
| Firecrawl | 10/11 | 1.09 | 420 | 2,457 |
| Linkup `fast` | 14/14 | 1.00 | 1,006 | 9,466 |
| Exa `lite` | 14/14 | 1.00 | 1,152 | 5,733 |
| Tavily `advanced` | 9/14 | 1.43 | 2,190 | 14,720 |

Endpoints that tie on accuracy differ several-fold in how much text an agent must read to reach the answer.
That difference matters for cost and latency in agent pipelines, and it is a candidate v2 metric.

### Hypotheses, reported as exploratory (n = 14)

Amendment 5 made H1 exploratory before the re-pilot ran. All results are reported, as preregistered.

| Hypothesis | Result on the re-pilot (n = 14) | Holds? |
| --- | --- | --- |
| H1a: best endpoint's 95% bootstrap upper bound below 95% | 3 endpoints at 14/14, upper bound 100% | No |
| H1b: at least 2 Holm-separated pairs | 0 pairs | No |
| H1b-s1 and H1b-s2: more pairs than the public set | Not run: the public set was not re-run (no Phase 4); 0 pairs cannot exceed any public count | No |
| H1c: a separated pair among Exa, Linkup and Tavily | All three at 14/14, no discordant pairs | No |
| H2: judges agree with each other and with a human | See below | Yes, on easy items |
| H3: graded confidence separates the top pair sooner | Not attempted (amendment 5); the top pair has no discordant answers | n/a |

Power (docs/POWER.md, now including the spread measured in the re-pilot, 100/100/100/93/79%): at n = 80 such a
spread would give 2 or more Holm-separated pairs with probability 0.91–0.96. Those separations would only set
Firecrawl (and possibly TinyFish) apart from a tied top three. H1a would still fail, because the top three are
at the ceiling.

### Judge agreement (H2)

![Judge agreement](figures/fig_judges.png)

| Comparison | Items | Agree | Cohen's kappa |
| --- | ---: | ---: | ---: |
| Judge A vs Judge B, all re-pilot answers | 84 | 84 | 1.00 |
| Human vs Judge A, labelled sample | 18 | 18 | 1.00 |
| Human vs Judge B, labelled sample | 18 | 18 | 1.00 |

- **Judges:** Judge A is `openai/gpt-oss-120b` and Judge B is `qwen/qwen3.8-27b`, both on Groq. Both judges
  also matched a literal check of gold or an accepted variant on every answer.
- **The labelled sample:** the A/B disagreements were empty, so the 18 items were filled in a fixed priority
  order (`src/cnh/judge_page.py`). It covers all 3 wrong answers from search endpoints, 6 correct answers worded
  differently from gold (for example "Dec. 30", "Apave" for "Apave Group", "Lockton, Inc."), and 9 random
  agreements. The human labelled each answer independently: 12 correct, 6 incorrect, none unsure.
- **Reading:** kappa 1.00 reflects easy items, not a proven judge. The answers were either exact matches, simple
  format variants or clearly different entities. H2's "concentrated disagreements" clause cannot be assessed
  with zero disagreements. Because the sample over-represents wrong and reworded answers, the human comparison is
  reported unweighted.
- **Hardest case:** the hardest call was a closure date answered as "December 2026" against gold "December 30,
  2026". The judges and the human all marked it incorrect. The reviewer noted that a wrong month should score
  worse than a correct month without the day; this supports graded credit in v2.

### Objections a vendor could raise

- **"14 questions cannot rank anyone."** Agreed. This pilot claims saturation, not a ranking. Saturation is
  supported by two independent pieces of evidence: accuracy, and the answer appearing in about 5–9 of 10
  snippets per question, which does not depend on the extractor or the judge.
- **"Firecrawl's misses are the extractor's fault."** No. On all three misses the answer was absent from every
  Firecrawl snippet, so no extractor could have found it. Firecrawl's full page content (not used, per protocol)
  might well contain it.
- **"Free-tier service differs from paid."** Possible. All calls used free tiers, and paid plans may rank or
  extract differently.
- **"The questions were drafted by an LLM with web search, so they favour pages that LLM search finds."**
  Possible. A drafting search engine finds the same well-indexed pages, which biases toward findable events.
  Entity-discovery questions reduce this, because the drafter starts from the event, not the company.

## Limitations

- **Small n.** 15 and 14 questions. Exact intervals at the ceiling still reach down to 77–78%. Everything here
  is exploratory and descriptive.
- **Free-tier extractor and judges.** `gemini-3.5-flash-lite` and two open-weight judges on Groq, not the
  models Openbenchmarks uses. On these items the extractor missed only one answer that was in the snippets.
- **Kappa 1.00 reflects easy items.** The judges were never tested on hard cases such as partial answers,
  parent vs subsidiary, or hedged answers.
- **BridgePro's soft answer.** The product question's gold is the phrase "Procurement as a Service", which
  reads more like a description than a name. Two of the four wrong answers from search endpoints are on this
  question. Without it, TinyFish, Linkup, Exa and Tavily all score 13/13 and Firecrawl 11/13.
- **Quota breach in the re-pilot.** `low_coverage` was on 11 of 14 questions (cap 60%) and `implicit_time` on 2
  of 14 (minimum 25%). This was accepted before results (amendment 5). Under the strict rules, well-covered
  events whose detail is missing from every source's lead were rare: 3 of about 10 checked.
- **One run, one day.** Search results change. Re-running the cached pipeline reproduces these numbers
  exactly, but a fresh run would not.
- **Run one day early.** The re-pilot ran one day before the 7–21 day window opened for the full set. The one
  question too young that day was excluded (amendment 5).
- **Drafting by Claude.** Candidates and gold answers were drafted by Claude (Anthropic) and verified by a human
  from the source text. Claude was never used as a judge.

## Proposed full study

What a confirmatory version would need, given these pilots:

1. **A v2 question mix.** About 80 held-out questions: roughly 40 entity-discovery questions, 20 stale-index
   "latest" traps and 20 rules-v2 detail questions as a saturation control. The six categories stay.
2. **Pilot the v2 types first.** 15 questions of each new type on all five endpoints. Proceed if the best
   endpoint scores 60–85%, using the same symmetric adjustment rule.
3. **Amend the `low_coverage` cap.** The 60% cap is not workable under strict v2 rules, because strict
   `precision` on well-covered events is rare. Proposal: drop the cap for detail questions and require
   reporting by coverage stratum. Entity-discovery questions are mostly about low-coverage companies by design,
   which is why they can be hard.
4. **Metrics.** Accuracy (Judge A), answer in snippets, rank of the first answer and snippet characters to the
   answer, all preregistered this time. Graded credit for near misses is a secondary metric.
5. **Statistics.** Exact McNemar with Holm, as here. With the measured spread, n = 80 gives 2 or more separated
   pairs with probability 0.91–0.96, but only if the new types break the ceiling (docs/POWER.md).
6. **Timeline (about 4 weeks).**
   - Week 1: v2 type pilot.
   - Weeks 2–3: draft in three batches, each reviewed within a day, every event 7–21 days old on run day.
   - Week 4: re-check the "latest" traps 48 hours before the run, then run, judge review and report.
   - The held-out set stays private and is shared with Openbenchmarks on request.

## Method

- **Protocol:** as preregistered below. The search adapters are ported from the Openbenchmarks harness (MIT,
  commit fe65370) with byte-identical request bodies and parsing.
  - Every call is cached in `cache/` (not published), so every step can be resumed and re-run at no cost.
  - Extractor: `gemini-3.5-flash-lite` with their extraction prompt verbatim.
  - Judges: their accuracy prompt verbatim, plus a 0–100 confidence.
- **Question workflow:**
  - Claude drafts each question with a source quote, a text-fragment link, the evidence for each strict tag and
    a calibrated confidence.
  - A pre-screen script checks the frozen rules.
  - The human reviewer decides each question from the source text on the question review page.
  - Judge verdicts are checked on the judge review page.
- **Cost:** zero; all calls used free tiers. The re-pilot used 70 searches, 84 Gemini calls (about 167K input
  tokens), and 35 calls per judge on Groq (identical question and answer pairs are judged once). Pilot 1 used
  30 searches, 45 Gemini calls and 44 Groq calls.

## Preregistration and amendments log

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
