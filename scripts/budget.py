"""Print the call and quota budget as Markdown and fail if any planned usage exceeds a free limit.

Usage: <python> scripts/budget.py [--n-hard 60]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cnh import budget  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-hard", type=int, default=budget.Plan.n_hard)
    args = parser.parse_args()
    plan = budget.Plan(n_hard=args.n_hard)

    print(f"Plan: {plan.n_hard} hard + {plan.n_public} public questions, pilot {plan.n_pilot} on "
          f"{', '.join(plan.pilot_vendors)}; limits checked {budget.CHECKED_ON}.\n")
    print("| Vendor | Search calls | Usage (nominal / worst) | Free quota | Worst share | Min. at rate limit |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    over = []
    for row in budget.vendor_rows(plan):
        print(f"| {row['vendor']} | {row['calls']} | {row['usage']:g} / {row['usage_worst']:g} {row['unit']} "
              f"| {row['quota']:g} | {row['share_worst']:.0%} | {row['minutes_at_rate_limit']:.0f} |")
        if row["share_worst"] > 1:
            over.append(row["vendor"])

    print("\n| Role | Calls (upper bound) | Tokens (est.) | Free limit | Days needed at limit |")
    print("| --- | ---: | ---: | --- | ---: |")
    limits = {limit.role: limit for limit in budget.LLM_LIMITS}
    for row in budget.llm_rows(plan):
        limit = limits[row["role"]]
        days = budget.days_needed(row["calls"], row["tokens"], limit)
        shown = "unknown until key exists" if days is None else f"{days:.1f}"
        caps = ", ".join(f"{name} {value:,}" for name, value in
                         (("RPM", limit.rpm), ("RPD", limit.rpd), ("TPM", limit.tpm), ("TPD", limit.tpd)) if value)
        print(f"| {row['role']} | {row['calls']:,} | {row['tokens']:,} | {limit.provider}"
              f"{': ' + caps if caps else ''} | {shown} |")

    if over:
        print(f"\nOVER FREE LIMIT: {', '.join(over)}. Stop and ask before running.")
        return 1
    print("\nAll search usage fits in free quotas (worst case).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
