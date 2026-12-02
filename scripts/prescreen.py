"""Pre-screen drafted candidates against the frozen hardness rules before human review.

Usage: <python> scripts/prescreen.py data/hard/candidates_pilot.jsonl [--run-date 2026-12-09] [--rules v2]

Prints each candidate's problems and the set-level quota table, and writes the problems to
data/hard/drafts/prescreen_<file stem>.json (git-ignored) for the review page builder.
--run-date is the planned search-run date (default: today + 7 days); the 7-day age rule is checked against it.
Exit code 1 if any candidate fails.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cnh.candidates import RULES, load, prescreen, run_window, set_report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--run-date", type=date.fromisoformat, default=datetime.now(UTC).date() + timedelta(days=7))
    parser.add_argument("--rules", choices=RULES, default="v1", help="v2 = amendment B (7-21 day window, strict tags)")
    args = parser.parse_args()
    rows = load(args.path)
    results = {r["id"]: prescreen(r, args.run_date, args.rules) for r in rows}
    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        print("DUPLICATE IDS")
        return 1
    print(f"{len(rows)} candidates, run date {args.run_date}, rules {args.rules}")
    if args.rules == "v2":
        first, last = run_window(rows)
        print(f"valid run dates for this set: {first} to {last}" if first <= last else "NO run date fits every row")
    for r in rows:
        problems = results[r["id"]]
        print(f"{'PASS' if not problems else 'FAIL'} {r['id']} [{r['category']}] {r['question']}")
        for p in problems:
            print(f"     - {p}")
    print()
    print("\n".join(set_report(rows)))
    out = ROOT / "data" / "hard" / "drafts" / f"prescreen_{args.path.stem}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"run_date": str(args.run_date), "rules": args.rules, "problems": results}, indent=1), encoding="utf-8")
    return 1 if any(results.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
