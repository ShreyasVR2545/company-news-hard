"""Download the Openbenchmarks public company-news set and write data/public/company_news_public.jsonl.

Usage: <python> scripts/fetch_public_set.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cnh import public_set  # noqa: E402

RAW_CACHE = ROOT / "cache" / "hf" / "OB-Company-News" / public_set.HF_REVISION / "eval.jsonl"
OUTPUT = ROOT / "data" / "public" / "company_news_public.jsonl"


def main() -> int:
    content = public_set.download(RAW_CACHE)
    print(f"verified {public_set.HF_FILE} @ {public_set.HF_REVISION[:7]}: blob {public_set.git_blob_sha1(content)}")
    records = public_set.to_records(content)
    public_set.write_jsonl(records, OUTPUT)
    print(f"wrote {len(records)} rows to {OUTPUT.relative_to(ROOT)}")
    for category, count in sorted(public_set.category_counts(records).items(), key=lambda kv: -kv[1]):
        print(f"  {category:<17} {count}")
    print("samples:")
    for record in (records[0], records[33], records[89]):
        print("  " + json.dumps(record, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
