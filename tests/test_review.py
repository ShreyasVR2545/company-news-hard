import importlib.util
import json
from datetime import date
from pathlib import Path

from test_candidates import row

from cnh.review_page import build, highlight, risk_order

ROOT = Path(__file__).resolve().parents[1]


def _apply_module():
    spec = importlib.util.spec_from_file_location("apply_qr", ROOT / "scripts" / "apply_question_review.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_highlight_marks_answer_and_escapes():
    out, found = highlight("Acme <b>raised</b> $42 million today", ["$42 million"])
    assert found and "<mark>$42 million</mark>" in out and "&lt;b&gt;" in out


def test_highlight_flexible_and_variant():
    out, found = highlight("Velmora has raised $18m.", ["$18 million", "$18m"])
    assert found and "<mark>18m</mark>" in out or "<mark>$18m</mark>" in out
    _, found = highlight("Nothing here", ["Stripe"])
    assert not found


def test_risk_first_order():
    rows = [row(id="a", confidence=90), row(id="b", confidence=60), row(id="c", confidence=60, risk_flags=["x", "y"])]
    assert [r["id"] for r in sorted(rows, key=risk_order)] == ["c", "b", "a"]


def test_page_is_self_contained_and_embeds_data():
    page = build([row(), row(id="t-2", confidence=50)], source_name="t", run_date=date(2026, 12, 9), built="now")
    assert "<script src" not in page and "http-equiv" not in page
    assert '"t-2"' in page and "review_decisions.json" in page and "localStorage" in page
    data = page.split("const DATA = ", 1)[1].split(";\nconst KEY", 1)[0]
    cards = json.loads(data)["cards"]
    assert cards[0]["id"] == "t-2" and cards[0]["prescreen"] == []


def test_script_breakout_is_escaped():
    page = build([row(question="Who led </script><script>alert(1)</script> Acme?")], source_name="t",
                 run_date=date(2026, 12, 9), built="now")
    assert "</script><script>alert" not in page


def test_apply_decisions():
    mod = _apply_module()
    rows = [row(id="a"), row(id="b"), row(id="c")]
    kept, rejected, undecided = mod.apply(rows, {
        "a": {"decision": "accept"},
        "b": {"decision": "edit", "edited_gold": "$99 million", "edited_variants": ["$99M"]},
        "c": {"decision": "reject", "reason": "ambiguous"},
    })
    assert [r["id"] for r in kept] == ["a", "b"] and kept[1]["gold_answer"] == "$99 million"
    assert kept[1]["drafted_gold_answer"] == "$42 million"
    assert rejected == [("c", "ambiguous")] and undecided == []
    _, _, undecided = mod.apply(rows, {"a": {"decision": "reject", "reason": ""}})
    assert undecided == ["a", "b", "c"]


def test_highlight_keeps_percent_sign():
    out, found = highlight("Acme let go about 8% of its staff", ["about 8%"])
    assert found and "<mark>about 8%</mark>" in out
