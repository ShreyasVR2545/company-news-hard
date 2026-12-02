from datetime import date

import pytest

from cnh.candidates import identifier_problems, normalise, prescreen, set_report

RUN = date(2026, 12, 9)


def row(**over):
    base = {
        "id": "t-1",
        "question": "How much did the robotics startup Zentrova raise in its latest funding round?",
        "gold_answer": "$42 million",
        "acceptable_variants": ["$42M", "42 million US dollars"],
        "category": "financing",
        "hardness_tags": ["implicit_time", "disambiguation"],
        "tag_notes": {"implicit_time": "earlier $9M round", "disambiguation": "other companies named Zentrova"},
        "event_date": "2026-11-11",
        "source_url_primary": "https://example.org/zentrova",
        "source_url_secondary": "https://example.net/zentrova",
        "published_as_written": "Nov 11, 2026, 09:00 ET",
        "published_date": "2026-11-11",
        "evidence_quote": "Zentrova today announced a $42 million Series B financing at a $300 million valuation.",
        "text_fragment_url": "https://example.org/zentrova#:~:text=a%20%2442%20million%20Series%20B",
        "find_hint": "first paragraph",
        "reasoning": "x",
        "self_consistency": "agree",
        "confidence": 90,
        "risk_flags": [],
    }
    base.update(over)
    return base


def test_clean_candidate_passes():
    assert prescreen(row(), RUN) == []


@pytest.mark.parametrize("q", [
    "How much did Zentrova (zentrova.com) raise in its latest funding round?",
    "How much did Zentrova, see https://zentrova.example, raise?",
    "Who is the new CFO of Acme (NASDAQ: ACME)?",
    "Who is the new CFO of the company with ticker ACME?",
    "What did Acme (ACME) launch in November 2026?",
    "Which firm acquired Kvarnby (kvarnby.se)?",
])
def test_identifiers_are_flagged(q):
    assert identifier_problems(q)


@pytest.mark.parametrize("q", [
    "How much did the robotics startup Zentrova raise in its latest funding round?",
    "Which company acquired the Swedish facade-scanning firm Kvarnby from Norrbyggen?",
    "How many jobs did the U.S. lender cut in November 2026?",
])
def test_descriptors_are_not_flagged(q):
    assert identifier_problems(q) == []


def test_answer_in_question_is_flagged():
    problems = prescreen(row(question="Did Zentrova raise $42 million in its latest round?"), RUN)
    assert any("contains the answer" in p for p in problems)


def test_date_window():
    assert any("before 2026-09-15" in p for p in prescreen(row(published_date="2026-09-01"), RUN))
    assert any("less than 7 days" in p for p in prescreen(row(published_date="2026-12-05"), RUN))


def test_quote_must_contain_answer_and_be_short():
    assert any("neither" in p for p in prescreen(row(evidence_quote="Zentrova raised a large round."), RUN))
    assert any("words" in p for p in prescreen(row(evidence_quote="$42 million " + "word " * 30), RUN))


def test_single_source_needs_flag():
    assert any("single_source" in p for p in prescreen(row(source_url_secondary=""), RUN))
    assert prescreen(row(source_url_secondary="", risk_flags=["single_source"]), RUN) == []


def test_excluded_terms_and_tag_rules():
    assert any("excluded" in p for p in prescreen(row(question="What revenue did Zentrova report in Q3?"), RUN))
    assert any("implicit_time" in p for p in
               prescreen(row(question="How much did the robotics startup Zentrova raise in November 2026?"), RUN))
    assert any("2 hardness" in p for p in prescreen(row(hardness_tags=["precision"],
                                                        tag_notes={"precision": "x"}), RUN))


def test_normalise_numbers():
    assert normalise("$1,300.5 Million!") == "1300.5 million"
    assert normalise("Société Générale") == "societe generale"


def test_set_report_quota():
    lines = set_report([row(), row(hardness_tags=["low_coverage", "precision"])])
    assert any("implicit_time" in line and "ok" in line for line in lines)
    assert any("recency" in line and "OUT OF QUOTA" in line for line in lines)
