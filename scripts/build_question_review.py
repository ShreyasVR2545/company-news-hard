"""Build review/question_review.html from a candidates file.

Usage: <python> scripts/build_question_review.py data/hard/candidates_pilot.jsonl [--run-date 2026-12-09] [--rules v2]
The page embeds gold answers and is git-ignored. Open it by double-clicking.
"""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cnh.candidates import RULES, load
from cnh.review_page import build


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("path", type=Path)
    parser.add_argument("--run-date", type=date.fromisoformat,
                        default=datetime.now(UTC).date() + timedelta(days=7))
    parser.add_argument("--rules", choices=RULES, default="v1")
    parser.add_argument("--out", type=Path, default=ROOT / "review" / "question_review.html")
    args = parser.parse_args()
    rows = load(args.path)
    page = build(rows, source_name=args.path.stem, run_date=args.run_date, rules=args.rules,
                 built=datetime.now(UTC).isoformat(timespec="seconds"))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(page, encoding="utf-8", newline="\n")
    print(f"wrote {args.out} ({len(rows)} cards, {len(page) // 1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
