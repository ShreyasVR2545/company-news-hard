# Pilot results (Phase 2, 2026-12-02)

Pilot 1 summary. Since amendment 5 (pilot study) the questions are published with answers in
[data/pilot/](../data/pilot/), with per-question outcomes in [results/pilot/](../results/pilot/). The re-pilot
is reported in [REPORT.md](../REPORT.md).

## Setup

- 15 questions, all verified by the human reviewer (15 accepted, 0 rejected, 0 edited). None was younger than
  the 7-day minimum on the run date, so none was excluded.
- Search: TinyFish and Linkup `fast`, both inside one window (06:51 to 06:52 UTC). Extractor
  `gemini-3.5-flash-lite` (reasoning effort `medium`). Judge A `openai/gpt-oss-120b` on Groq (temperature 0,
  reasoning effort `low`). No-search baseline: the same Gemini model with the `model_only` prompt.
- Cost: zero. 30 searches, 45 Gemini calls (about 65K input tokens), 44 Groq calls (about 21K tokens).

## Results

| Endpoint | Correct | Accuracy | Gold in snippets | Mean answer-bearing snippets (of 10) | Gold at rank 1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Linkup `fast` | 15/15 | 100% | 15/15 | 9.7 | 12/15 |
| TinyFish | 15/15 | 100% | 15/15 | 8.1 | 12/15 |
| No search | 0/15 | 0% | n/a | n/a | n/a |

- Exact 95% interval for 15/15 (Clopper-Pearson): 78–100%. Exact McNemar between the two vendors: p = 1.
- Extractor miss rate when gold is in the snippets: 0/30. Under D1.2 the extractor stays `gemini-3.5-flash-lite`.
- Judge A agreed with a literal string match of gold or an accepted variant on 45/45 answers.
- No-search baseline: 0/15 correct (one empty answer), so the contamination filter drops nothing.
- Leakage-flagged hits (huggingface.co, openbenchmarks.com, github.com): 0.

Answer-bearing snippets per hardness tag (both vendors pooled, 30 cells):

| Tag | Cells | Mean answer-bearing snippets | Minimum |
| --- | ---: | ---: | ---: |
| disambiguation | 28 | 9.1 | 3 |
| implicit_time | 14 | 9.3 | 8 |
| low_coverage | 8 | 8.4 | 2 |
| precision | 8 | 9.0 | 3 |
| recency | 24 | 9.0 | 2 |

## Reading

The best vendor scored above 90%, so the preregistered adjustment rule is triggered. No tag lowered snippet density
in a useful way: even `low_coverage` and `precision` questions had the answer in about 8 to 9 of 10 snippets. A
question that names the company and asks for the headline fact of its main recent news returns the press release
and its syndicated copies, whatever the tag. The reviewer chose option B with changes (D2.1, REPORT.md amendment 4):
stricter, checkable tags and a re-pilot of 15 new questions on all five endpoints.
