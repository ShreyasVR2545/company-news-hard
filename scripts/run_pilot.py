"""Phase 2 pilot: search (TinyFish, Linkup fast) -> extract (Gemini) -> Judge A (Groq), plus the no-search baseline.

Every call is cached, so a rerun costs nothing and resumes after a quota stop. Outputs go to results/hard/pilot/
(git-ignored: they contain gold answers).

Usage: <python> scripts/run_pilot.py [data/hard/verified_pilot.jsonl] [--run-date YYYY-MM-DD]
       [--endpoints tinyfish,linkup_fast,exa_lite,tavily_advanced,firecrawl] [--rules v2] [--out-name repilot]
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
from dotenv import load_dotenv

from cnh import extract as ex
from cnh.candidates import MAX_AGE_DAYS_V2, MIN_AGE_DAYS, answers, load
from cnh.judge import JUDGES, judge
from cnh.llm import GEMINI, GROQ, QuotaExhausted, list_models
from cnh.scoring import gold_in_snippets
from cnh.search import ENDPOINTS, search
from cnh.stats import bootstrap_ci, cohen_kappa, pairwise

DEFAULT_ENDPOINTS = "tinyfish,linkup_fast"
RESULTS = ROOT / "results" / "hard"


def out_of_window(row: dict, run_date: date, rules: str) -> bool:
    """v1: younger than 7 days. v2: outside 7-21 days. Checked on event and publication date."""
    lo = run_date - timedelta(days=MAX_AGE_DAYS_V2) if rules == "v2" else date.min
    hi = run_date - timedelta(days=MIN_AGE_DAYS)
    return any(not lo <= date.fromisoformat(row[k]) <= hi for k in ("event_date", "published_date"))


def confirm_models(judges: list[str]) -> None:
    gemini, groq = set(list_models(GEMINI)), set(list_models(GROQ))
    missing = [m for m in [ex.EXTRACT_MODEL] if m not in gemini] + [JUDGES[j] for j in judges if JUDGES[j] not in groq]
    if missing:
        raise SystemExit(f"model(s) not listed today: {missing}")
    print(f"models confirmed: extractor {ex.EXTRACT_MODEL} (Gemini), judges {[JUDGES[j] for j in judges]} (Groq)")


def stratum(row: dict) -> str:
    """Amendment 5: descriptive split, well-covered (precision-tagged) vs lightly covered (low_coverage)."""
    return "lightly_covered" if "low_coverage" in row["hardness_tags"] else "well_covered"


def main() -> int:
    load_dotenv(ROOT / ".env")
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", default=str(ROOT / "data/hard/verified_pilot.jsonl"))
    ap.add_argument("--run-date", type=date.fromisoformat, default=datetime.now(UTC).date())
    ap.add_argument("--endpoints", default=DEFAULT_ENDPOINTS)
    ap.add_argument("--rules", choices=["v1", "v2"], default="v1")
    ap.add_argument("--out-name", default="pilot")
    ap.add_argument("--judges", default="A", help="A or A,B")
    args = ap.parse_args()
    vendors = args.endpoints.split(",")
    if bad := [v for v in vendors if v not in ENDPOINTS]:
        raise SystemExit(f"unknown endpoints {bad}")
    out_dir = RESULTS / args.out_name

    rows = load(Path(args.path))
    excluded = [r["id"] for r in rows if out_of_window(r, args.run_date, args.rules)]
    rows = [r for r in rows if r["id"] not in excluded]
    print(f"run date {args.run_date}: {len(rows)} questions; excluded as outside the age window ({args.rules}): {excluded or 'none'}")
    judges = args.judges.split(",")
    confirm_models(judges)

    # 1. Search: all endpoints back to back, so they share one time window.
    hits: dict[tuple[str, str], list] = {}
    meta: dict[tuple[str, str], dict] = {}
    window = [datetime.now(UTC).isoformat()]
    for v in vendors:
        for r in rows:
            h, env = search(ENDPOINTS[v], r["question"])
            hits[(r["id"], v)] = h
            meta[(r["id"], v)] = {"status": env.get("status"), "ok": env.get("ok"), "error": env.get("error"),
                                  "searched_at": env.get("started_at"), "from_cache": env.get("from_cache")}
            if not env.get("ok"):
                print(f"  SEARCH FAIL {v} {r['id']}: HTTP {env.get('status')} {str(env.get('response'))[:200]}")
    window.append(datetime.now(UTC).isoformat())
    print("search done; per-vendor hit counts:",
          {v: [len(hits[(r['id'], v)]) for r in rows] for v in vendors})

    # 2-4. Extract, baseline, judge. A daily-quota stop keeps everything cached so far.
    records = []
    try:
        for r in rows:
            forms = answers(r)
            for v in [*vendors, "model_only"]:
                if v == "model_only":
                    h, e = [], ex.model_only(r["question"])
                else:
                    h = hits[(r["id"], v)]
                    e = ex.extract(r["question"], h)
                js = {w: judge(w, r["question"], r["gold_answer"], r["acceptable_variants"], e["answer"]) for w in judges}
                j = js["A"]
                records.append({
                    "id": r["id"], "endpoint": v, "category": r["category"], "tags": r["hardness_tags"],
                    "question": r["question"], "gold": r["gold_answer"], "answer": e["answer"],
                    "cited_url": e["cited_url"], "n_hits": len(h), "gold_ranks": gold_in_snippets(h, forms),
                    "leaked_ranks": [i for i, x in enumerate(h, 1) if x.leaked()],
                    **{f"judge_{w}": js[w] for w in judges}, "stratum": stratum(r),
                    "accepted": r["acceptable_variants"], "evidence_quote": r.get("evidence_quote", ""),
                    "extract_tokens": e["tokens"], "search": meta.get((r["id"], v)),
                    "hits": [{"url": x.url, "title": x.title, "snippet": x.snippet} for x in h],
                })
                agree = "" if len(js) < 2 else (" A=B" if js["A"]["correct"] == js["B"]["correct"] else " A!=B")
                print(f"  {r['id']} {v:<15} {'OK ' if j['correct'] else 'no '} conf={j['confidence']!s:>4}{agree} "
                      f"gold@{records[-1]['gold_ranks'] or '-'} answer={e['answer'][:60]!r}")
    except QuotaExhausted as exc:
        print(f"STOPPED: {exc}")
        return 2

    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "outcomes.jsonl").open("w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    summary = summarise(records, rows, excluded, args.run_date, window, vendors, judges)
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=1, ensure_ascii=False))
    return 0


def summarise(records: list[dict], rows: list[dict], excluded: list[str], run_date: date, window: list[str],
              vendors: list[str], judges: list[str] | None = None) -> dict:
    judges = judges or ["A"]
    ids = [r["id"] for r in rows]
    by = {(rec["id"], rec["endpoint"]): rec for rec in records}
    out: dict = {"run_date": str(run_date), "search_window_utc": window, "n": len(ids), "excluded_for_age": excluded,
                 "extractor": ex.EXTRACT_MODEL, "judge_A": JUDGES["A"], "endpoints": {}}
    vec = {}
    precise = [r["id"] for r in rows if "precision" in r["hardness_tags"]]
    for v in [*vendors, "model_only"]:
        y = np.array([by[(i, v)]["judge_A"]["correct"] for i in ids], dtype=bool)
        vec[v] = y
        lo, hi = bootstrap_ci(y)
        stats = {"correct": int(y.sum()), "accuracy": round(float(y.mean()), 3), "ci95": [round(lo, 3), round(hi, 3)],
                 "empty_answers": sum(not by[(i, v)]["answer"] for i in ids)}
        if v != "model_only":
            g = np.array([bool(by[(i, v)]["gold_ranks"]) for i in ids])
            miss = [i for i, gi, yi in zip(ids, g, y) if gi and not yi]
            stats |= {"gold_in_snippets": int(g.sum()), "extractor_misses_when_gold_present": miss,
                      "extractor_miss_rate": round(len(miss) / max(int(g.sum()), 1), 3),
                      "correct_without_gold_string": [i for i, gi, yi in zip(ids, g, y) if yi and not gi],
                      "leaked_hits": sum(len(by[(i, v)]["leaked_ranks"]) for i in ids),
                      "mean_hits": round(float(np.mean([by[(i, v)]["n_hits"] for i in ids])), 1),
                      "snippet_style": ENDPOINTS[v].snippet_style,
                      "precision_questions": len(precise),
                      "precision_gold_in_snippets": sum(bool(by[(i, v)]["gold_ranks"]) for i in precise),
                      "precision_correct": sum(by[(i, v)]["judge_A"]["correct"] for i in precise)}
        out["endpoints"][v] = stats
    out["pairwise"] = pairwise({v: vec[v] for v in vendors})
    if "B" in judges:
        a = [rec["judge_A"]["correct"] for rec in records]
        b = [rec["judge_B"]["correct"] for rec in records]
        out["judge_agreement_AB"] = {"items": len(a), "agree": sum(x == y for x, y in zip(a, b)),
                                     "kappa": round(cohen_kappa(a, b), 3),
                                     "B_accuracy_by_endpoint": {v: sum(by[(i, v)]["judge_B"]["correct"] for i in ids)
                                                                for v in [*vendors, "model_only"]}}
    strata: dict[str, dict] = {}
    for r in rows:
        st = strata.setdefault(stratum(r), {"n": 0})
        st["n"] += 1
        for v in vendors:
            st[f"{v}_correct"] = st.get(f"{v}_correct", 0) + by[(r["id"], v)]["judge_A"]["correct"]
            st[f"{v}_gold_in_snippets"] = st.get(f"{v}_gold_in_snippets", 0) + bool(by[(r["id"], v)]["gold_ranks"])
    out["by_stratum"] = strata
    out["model_only_correct_ids"] = [i for i, y in zip(ids, vec["model_only"]) if y]
    tag_tab: dict[str, Counter] = defaultdict(Counter)
    cat_tab: dict[str, Counter] = defaultdict(Counter)
    for r in rows:
        for v in vendors:
            ok = by[(r["id"], v)]["judge_A"]["correct"]
            for t in r["hardness_tags"]:
                tag_tab[t][f"{v}_correct"] += ok
                tag_tab[t][f"{v}_n"] += 1
            cat_tab[r["category"]][f"{v}_correct"] += ok
            cat_tab[r["category"]][f"{v}_n"] += 1
    out["by_tag"] = {k: dict(c) for k, c in sorted(tag_tab.items())}
    out["by_category"] = {k: dict(c) for k, c in sorted(cat_tab.items())}
    return out


if __name__ == "__main__":
    raise SystemExit(main())
