from cnh.judge import ACCURACY_PROMPT, judge
from cnh.llm import _daily, parse_json
from cnh.scoring import canonical, contains_answer, gold_in_snippets
from cnh.search import (
    ENDPOINTS,
    Hit,
    _exa_parse,
    _firecrawl_parse,
    _linkup_parse,
    _tavily_parse,
    _tinyfish_parse,
    dedupe,
)


def test_canonical_number_forms():
    assert canonical("$25M") == canonical("25 million US dollars").split(" us")[0] == "25 million"
    assert canonical("US$1.2bn") == "us 1.2 billion"
    assert canonical("2,300 jobs") == "2300 jobs"


def test_contains_answer_whole_words():
    assert contains_answer("Zentrova raises $42M Series B", ["$42 million"])
    assert not contains_answer("Zentrova raises $142M", ["$42 million"])
    assert not contains_answer("Velmora names Anna Lund", ["Anna Lunde"])
    assert contains_answer("Kvarnby, Norrbyggen sell unit", ["kvarnby"])


def test_gold_in_snippets_ranks():
    hits = [Hit("https://a.example/1", "Old round", "raised $9M"), Hit("https://b.example/2", "t", "a $42m round")]
    assert gold_in_snippets(hits, ["$42 million", "$42M"]) == [2]


def test_parsers_and_dedupe():
    tf = _tinyfish_parse({"results": [{"url": "https://www.x.example/a/", "title": "T", "snippet": "a\n\n b"},
                                      {"url": "", "title": "no url"}]})
    assert tf == [Hit("https://www.x.example/a/", "T", "a b")]
    lk = _linkup_parse({"results": [{"type": "image", "url": "https://i.example"},
                                    {"type": "text", "url": "https://x.example/a", "name": "N", "content": "c"}]})
    assert [h.title for h in lk] == ["N"]
    assert len(dedupe(tf + lk)) == 1  # same host+path after www. and trailing slash are dropped
    assert Hit("https://huggingface.co/datasets/x", "", "").leaked()
    assert not Hit("https://example.com/github.com", "", "").leaked()


def test_empty_answer_needs_no_call():
    out = judge("A", "q?", "gold", [], "  ")
    assert out["correct"] is False and out["called"] is False and out["confidence"] == 0


def test_prompt_keeps_their_rule_and_adds_confidence():
    assert ACCURACY_PROMPT.startswith("Score the extracted answer against gold. correct=true only if every gold")
    assert '"confidence": 90' in ACCURACY_PROMPT


def test_llm_helpers():
    assert parse_json('```json\n{"answer": "x"}\n```') == {"answer": "x"}
    assert _daily({"response": {"error": {"details": [{"violations": [{"quotaId": "GenerateRequestsPerDayPerProject"}]}]}}})
    assert not _daily({"response": {"error": {"message": "Rate limit reached ... requests per minute (RPM)"}}})


def test_more_parsers():
    exa = _exa_parse({"results": [{"url": "https://e.example", "title": "T", "highlights": ["a", "b"]},
                                  {"url": "https://f.example", "title": "U", "text": "full text"}]})
    assert [h.snippet for h in exa] == ["a b", "full text"]
    assert _tavily_parse({"results": [{"url": "https://t.example", "title": "T", "content": "c"}]})[0].snippet == "c"
    fc = {"data": {"web": [{"url": "https://w.example", "title": "W", "description": "d"}]}}
    assert _firecrawl_parse(fc)[0].snippet == "d"
    assert _firecrawl_parse({"data": [{"link": "https://l.example", "snippet": "s"}]})[0].url == "https://l.example"
    assert set(ENDPOINTS) == {"tinyfish", "linkup_fast", "exa_lite", "tavily_advanced", "firecrawl"}


def test_cohen_kappa_and_judge_page_selection():
    from cnh.judge_page import select, suggestion
    from cnh.stats import cohen_kappa
    assert cohen_kappa([True, False, True, False], [True, False, True, False]) == 1.0
    assert abs(cohen_kappa([True, True, False, False], [True, False, True, False])) < 1e-9

    def rec(i, a, b, answer="Anna Lund"):
        return {"id": f"x{i}", "endpoint": "e", "answer": answer, "gold": "Anna Lund", "accepted": [],
                "judge_A": {"correct": a, "called": True}, "judge_B": {"correct": b, "called": True}}
    recs = [rec(0, True, False)] + [rec(i, True, True) for i in range(1, 30)] + [rec(30 + i, False, False) for i in range(5)]
    chosen = select(recs, total=10)
    assert len(chosen) == 10 and chosen[0]["disagree"] and sum(c["disagree"] for c in chosen) == 1
    assert suggestion(rec(0, True, True))["verdict"] == "correct"
    assert suggestion(rec(0, True, True, answer="Anna Lunde"))["verdict"] == "incorrect"
