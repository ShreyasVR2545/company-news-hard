"""Human vs Judge A vs Judge B agreement on the judge review sample.

Reads review/judge_review_decisions.json (the reviewer's own verdicts) and the run outcomes. Items labelled
"unsure" are left out of the kappa. Writes results/hard/<run>/judge_agreement.json (used by make_figures.py).

Usage: <python> scripts/judge_agreement.py [results/hard/repilot/outcomes.jsonl] [review/judge_review_decisions.json]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cnh.stats import cohen_kappa


def main() -> int:
    outcomes = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "results/hard/repilot/outcomes.jsonl")
    labels = Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "review/judge_review_decisions.json")
    recs = {(r["id"], r["endpoint"]): r for r in map(json.loads, outcomes.read_text(encoding="utf-8").splitlines())}
    decisions = json.loads(labels.read_text(encoding="utf-8"))["decisions"]
    rows = []
    for key, d in decisions.items():
        if d.get("label") not in ("correct", "incorrect"):
            continue
        r = recs[tuple(key.split("|"))]
        rows.append({"Human": d["label"] == "correct", "Judge A": r["judge_A"]["correct"],
                     "Judge B": r["judge_B"]["correct"]})
    raters = ["Human", "Judge A", "Judge B"]
    kappa = [[round(cohen_kappa([x[a] for x in rows], [x[b] for x in rows]), 3) for b in raters] for a in raters]
    agree = [[sum(x[a] == x[b] for x in rows) for b in raters] for a in raters]
    n = [[len(rows)] * 3 for _ in raters]
    all_ab = list(recs.values())
    out = {"raters": raters, "kappa": kappa, "agree": agree, "n": n,
           "labelled": len(decisions), "unsure": sum(d.get("label") == "unsure" for d in decisions.values()),
           "human_correct": sum(x["Human"] for x in rows),
           "ab_all_items": {"n": len(all_ab),
                            "agree": sum(r["judge_A"]["correct"] == r["judge_B"]["correct"] for r in all_ab),
                            "kappa": round(cohen_kappa([r["judge_A"]["correct"] for r in all_ab],
                                                       [r["judge_B"]["correct"] for r in all_ab]), 3)}}
    dest = outcomes.parent / "judge_agreement.json"
    dest.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
