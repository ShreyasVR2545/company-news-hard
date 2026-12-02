"""Publish the two pilots: questions with answers and sources, per-question outcomes and summaries.

Pilot questions are pilot items, not held-out items (amendment 5), so they are published with answers. Raw vendor
snippets are not published (vendor terms); the outcomes keep the rank of the first snippet containing the answer
and the snippet characters an extractor reads before reaching it.

Usage: <python> scripts/export_pilot.py
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

QUESTION_FIELDS = ("id", "category", "question", "gold_answer", "acceptable_variants", "hardness_tags", "tag_notes",
                   "strict", "event_date", "published_date", "source_url_primary", "source_url_secondary",
                   "evidence_quote", "secondary_quote", "confidence", "risk_flags")
RUNS = {"pilot1": ("data/hard/verified_pilot.jsonl", "results/hard/pilot"),
        "repilot": ("data/hard/verified_repilot.jsonl", "results/hard/repilot")}


def chars_to_answer(rec: dict) -> int | None:
    """Snippet characters (title + snippet, in rank order) up to and including the first answer-bearing result."""
    if not rec["gold_ranks"]:
        return None
    first = rec["gold_ranks"][0]
    return sum(len(h["title"]) + len(h["snippet"]) for h in rec["hits"][:first])


def main() -> int:
    efficiency = {}
    for name, (qpath, rdir) in RUNS.items():
        rows = [json.loads(x) for x in (ROOT / qpath).read_text(encoding="utf-8").splitlines() if x.strip()]
        with (ROOT / f"data/pilot/{name}_questions.jsonl").open("w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                out = {k: r.get(k) for k in QUESTION_FIELDS if k in r}
                out["human_review"] = (r.get("human_review") or {}).get("decision", "accept")
                f.write(json.dumps(out, ensure_ascii=False) + "\n")
        recs = [json.loads(x) for x in (ROOT / rdir / "outcomes.jsonl").read_text(encoding="utf-8").splitlines()]
        cols = ["id", "endpoint", "answer", "judge_A_correct", "judge_A_confidence", "judge_B_correct",
                "judge_B_confidence", "n_hits", "answer_in_snippets", "first_answer_rank", "answer_bearing_snippets",
                "snippet_chars_to_answer", "snippet_chars_total", "cited_url"]
        with (ROOT / f"results/pilot/{name}_outcomes.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(cols)
            for r in recs:
                b = r.get("judge_B") or {}
                w.writerow([r["id"], r["endpoint"], r["answer"], r["judge_A"]["correct"], r["judge_A"]["confidence"],
                            b.get("correct", ""), b.get("confidence", ""), r["n_hits"], bool(r["gold_ranks"]),
                            r["gold_ranks"][0] if r["gold_ranks"] else "", len(r["gold_ranks"]), chars_to_answer(r) or "",
                            sum(len(h["title"]) + len(h["snippet"]) for h in r["hits"]), r["cited_url"] or ""])
        summary = json.loads((ROOT / rdir / "summary.json").read_text(encoding="utf-8"))
        (ROOT / f"results/pilot/{name}_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False) + "\n",
                                                                 encoding="utf-8")
        eff = {}
        for ep in dict.fromkeys(r["endpoint"] for r in recs):
            if ep == "model_only":
                continue
            sub = [r for r in recs if r["endpoint"] == ep]
            ranks = [r["gold_ranks"][0] for r in sub if r["gold_ranks"]]
            chars = [c for r in sub if (c := chars_to_answer(r)) is not None]
            eff[ep] = {"answer_in_snippets": f"{len(ranks)}/{len(sub)}",
                       "rank1": sum(x == 1 for x in ranks), "mean_first_rank": round(float(np.mean(ranks)), 2),
                       "median_chars_to_answer": int(np.median(chars)),
                       "median_chars_total": int(np.median([sum(len(h['title']) + len(h['snippet']) for h in r['hits'])
                                                            for r in sub])),
                       "mean_answer_bearing": round(float(np.mean([len(r["gold_ranks"]) for r in sub])), 1)}
        efficiency[name] = eff
        searched = sorted(r["search"]["searched_at"] for r in recs if r.get("search") and r["search"].get("searched_at"))
        print(name, len(rows), "questions,", len(recs), "outcomes; searches", searched[0], "to", searched[-1])
    (ROOT / "results/pilot/snippet_efficiency.json").write_text(json.dumps(efficiency, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(efficiency, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
