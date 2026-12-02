"""Build review/judge_review.html from a run's outcomes (needs Judge A and Judge B on every record).

Usage: <python> scripts/build_judge_review.py [results/hard/repilot/outcomes.jsonl] [--total 18]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cnh.judge_page import build, select


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", default=str(ROOT / "results/hard/repilot/outcomes.jsonl"))
    ap.add_argument("--total", type=int, default=18)
    ap.add_argument("--out", default=str(ROOT / "review/judge_review.html"))
    args = ap.parse_args()
    records = [json.loads(line) for line in Path(args.path).read_text(encoding="utf-8").splitlines() if line.strip()]
    chosen = select(records, args.total)
    page = build(records, source_name=Path(args.path).parent.name, built=datetime.now(UTC).isoformat(timespec="seconds"),
                 total=args.total)
    Path(args.out).write_text(page, encoding="utf-8")
    n_dis = sum(c["disagree"] for c in chosen)
    print(f"{args.out}: {len(chosen)} cards ({n_dis} disagreements, {len(chosen) - n_dis} sampled agreements), "
          f"{len(page) // 1024} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
