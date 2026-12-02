#!/usr/bin/env sh
# Full pipeline for one question set. Every API call is cached under cache/, so reruns are free and resumable.
# Usage: PY=python sh run_all.sh data/pilot/repilot_questions.jsonl myrun 2026-12-02
set -e
PY=${PY:-python}
SET=${1:-data/pilot/repilot_questions.jsonl}
NAME=${2:-repilot}
DATE=${3:-$(date -u +%Y-%m-%d)}

$PY scripts/prescreen.py "$SET" --rules v2 --run-date "$DATE" || true   # reports problems; does not stop the run
$PY scripts/run_pilot.py "$SET" --endpoints tinyfish,linkup_fast,exa_lite,tavily_advanced,firecrawl \
    --rules v2 --judges A,B --out-name "$NAME" --run-date "$DATE"
$PY scripts/build_judge_review.py "results/hard/$NAME/outcomes.jsonl"
echo "Label review/judge_review.html, export review/judge_review_decisions.json, then:"
echo "  $PY scripts/judge_agreement.py results/hard/$NAME/outcomes.jsonl && $PY scripts/power_sim.py && $PY scripts/make_figures.py"
