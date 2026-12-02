"""Apply exported question-review decisions to a candidates file.

Usage: <python> scripts/apply_question_review.py data/hard/candidates_pilot.jsonl review/review_decisions.json
         [--out data/hard/verified_pilot.jsonl]

Accepted and edited candidates go to --out (git-ignored) with review metadata; rejected ones are listed with
their reasons. Undecided candidates stop the script, so nothing is used before the human has decided it.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cnh.candidates import load


def apply(rows: list[dict], decisions: dict[str, dict]) -> tuple[list[dict], list[tuple[str, str]], list[str]]:
    kept, rejected, undecided = [], [], []
    for r in rows:
        d = decisions.get(r["id"])
        if not d or d.get("decision") not in ("accept", "edit", "reject") or \
                (d["decision"] == "reject" and not d.get("reason")):
            undecided.append(r["id"])
            continue
        if d["decision"] == "reject":
            rejected.append((r["id"], d["reason"] + (f" ({d['note']})" if d.get("note") else "")))
            continue
        out = dict(r)
        if d["decision"] == "edit":
            out["drafted_gold_answer"] = r["gold_answer"]
            out["gold_answer"] = d["edited_gold"]
            out["acceptable_variants"] = d.get("edited_variants", [])
        out["human_review"] = {"decision": d["decision"], "note": d.get("note", ""),
                               "decided_at": d.get("decided_at", "")}
        kept.append(out)
    return kept, rejected, undecided


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("candidates", type=Path)
    parser.add_argument("decisions", type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "data" / "hard" / "verified_pilot.jsonl")
    args = parser.parse_args()
    exported = json.loads(args.decisions.read_text(encoding="utf-8"))
    kept, rejected, undecided = apply(load(args.candidates), exported.get("decisions", exported))
    if undecided:
        print(f"{len(undecided)} candidates are undecided (or rejected without a reason): {', '.join(undecided)}")
        return 1
    args.out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8",
                        newline="\n")
    print(f"kept {len(kept)} -> {args.out}")
    for rid, reason in rejected:
        print(f"rejected {rid}: {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
