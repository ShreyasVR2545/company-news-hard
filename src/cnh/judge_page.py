"""Build the self-contained judge review page (BRIEF section 7).

Cards: every item where Judge A and Judge B disagree, plus a seeded random sample of agreements. Each card shows
the question, gold, the extracted answer, the snippets that support it (answer span highlighted), both judges side
by side, and a rule-based pre-assessment labelled "suggestion, check it" that is never pre-selected. The page
embeds gold answers, so it is git-ignored.
"""

from __future__ import annotations

import json
import random
from typing import Any

from .review_page import highlight
from .scoring import contains_answer


def suggestion(rec: dict[str, Any]) -> dict[str, str]:
    forms = [rec["gold"], *rec.get("accepted", [])]
    if not rec["answer"].strip():
        return {"verdict": "incorrect", "reason": "empty answer"}
    if contains_answer(rec["answer"], forms):
        return {"verdict": "correct", "reason": "gold or an accepted variant appears verbatim in the answer"}
    return {"verdict": "incorrect", "reason": "no gold form appears verbatim; check for an equivalent form"}


def support(rec: dict[str, Any], limit: int = 3) -> list[dict[str, Any]]:
    """Snippets containing the gold or the extracted answer, best first, with the span marked."""
    forms = [rec["gold"], *rec.get("accepted", [])]
    out = []
    for rank, h in enumerate(rec["hits"], 1):
        text = f"{h['title']} | {h['snippet']}"
        marked, found = highlight(text, forms)
        kind = "gold"
        if not found and rec["answer"].strip():
            marked, found = highlight(text, [rec["answer"]])
            kind = "answer"
        if found:
            out.append({"rank": rank, "url": h["url"], "html": marked, "kind": kind,
                        "cited": h["url"] == rec.get("cited_url")})
    out.sort(key=lambda s: (s["kind"] != "gold", not s["cited"], s["rank"]))
    return out[:limit]


def _norm(text: str) -> str:
    return " ".join(text.lower().replace(",", " ").replace(".", " ").split())


def select(records: list[dict[str, Any]], total: int = 18, seed: int = 0) -> list[dict[str, Any]]:
    """Fill up to `total` in priority order: (1) all A/B disagreements; (2) agreements where the judges differ
    from a literal gold match; (3) answers judged incorrect from a search endpoint; (4) answers judged correct but
    worded differently from gold, one per question; (5) a seeded random fill of the remaining agreements."""
    judged = [r for r in records if r["judge_A"].get("called") or r["judge_B"].get("called")]
    groups: list[tuple[str, list[dict[str, Any]]]] = [
        ("judges disagree", [r for r in judged if r["judge_A"]["correct"] != r["judge_B"]["correct"]])]
    agree = [r for r in judged if r["judge_A"]["correct"] == r["judge_B"]["correct"]]
    groups.append(("judges differ from a literal gold match",
                   [r for r in agree if (suggestion(r)["verdict"] == "correct") != r["judge_A"]["correct"]]))
    groups.append(("search endpoint answer judged incorrect",
                   [r for r in agree if not r["judge_A"]["correct"] and r["endpoint"] != "model_only"]))
    seen_ids: set[str] = set()
    reworded = []
    for r in agree:
        if r["judge_A"]["correct"] and _norm(r["answer"]) != _norm(r["gold"]) and r["id"] not in seen_ids:
            seen_ids.add(r["id"])
            reworded.append(r)
    groups.append(("judged correct, worded differently from gold", reworded))
    chosen: list[dict[str, Any]] = []
    keys: set[tuple[str, str]] = set()
    for why, rows in groups:
        for r in rows:
            if len(chosen) < total and (r["id"], r["endpoint"]) not in keys:
                keys.add((r["id"], r["endpoint"]))
                chosen.append({**r, "disagree": why == "judges disagree", "why": why})
    rest = [r for r in agree if (r["id"], r["endpoint"]) not in keys]
    rng = random.Random(seed)
    for r in rng.sample(rest, max(0, min(len(rest), total - len(chosen)))):
        chosen.append({**r, "disagree": False, "why": "random sample of agreements"})
    return chosen


def build(records: list[dict[str, Any]], *, source_name: str, built: str, total: int = 18) -> str:
    cards = []
    for r in select(records, total):
        cards.append({
            "key": f"{r['id']}|{r['endpoint']}", "id": r["id"], "endpoint": r["endpoint"], "question": r["question"],
            "gold": r["gold"], "accepted": r.get("accepted", []), "answer": r["answer"],
            "cited_url": r.get("cited_url"), "disagree": r["disagree"], "why": r["why"], "support": support(r),
            "A": {k: r["judge_A"].get(k) for k in ("correct", "confidence", "note")},
            "B": {k: r["judge_B"].get(k) for k in ("correct", "confidence", "note")},
            "suggestion": suggestion(r),
        })
    payload = {"source": source_name, "built": built, "cards": cards}
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.replace("__DATA__", data).replace("__STORAGE_KEY__", f"cnh-jreview-{source_name}")


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Judge review</title>
<style>
  :root { --bg:#f7f7f5; --fg:#1d1d1b; --muted:#6b6b66; --card:#fff; --line:#deded8; --mark:#ffe58a;
          --ok:#1f7a3a; --bad:#b3261e; --warn:#9a6700; --accent:#2457c5; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#161615; --fg:#ececea; --muted:#9a9a94; --card:#1f1f1e; --line:#34342f; --mark:#6b5600;
            --ok:#5cc27b; --bad:#ff8a80; --warn:#e0b341; --accent:#8fb0ff; } }
  * { box-sizing:border-box; }
  body { margin:0; font:15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; background:var(--bg); color:var(--fg); }
  header { position:sticky; top:0; background:var(--bg); border-bottom:1px solid var(--line); padding:10px 20px;
           display:flex; gap:12px; align-items:center; flex-wrap:wrap; }
  header h1 { font-size:16px; margin:0; } .progress { color:var(--muted); font-variant-numeric:tabular-nums; }
  button { font:inherit; color:inherit; background:var(--card); border:1px solid var(--line); border-radius:6px;
           padding:5px 11px; cursor:pointer; }
  main { max-width:900px; margin:0 auto; padding:16px 20px 80px; }
  details.help { background:var(--card); border:1px solid var(--line); border-radius:8px; padding:10px 14px; margin-bottom:14px; }
  .chips { display:flex; flex-wrap:wrap; gap:5px; margin-bottom:14px; }
  .chip { font-size:12px; padding:2px 8px; border-radius:10px; border:1px solid var(--line); cursor:pointer; background:var(--card); }
  .chip.cur { outline:2px solid var(--accent); } .chip.correct { color:var(--ok); border-color:var(--ok); }
  .chip.incorrect { color:var(--bad); border-color:var(--bad); } .chip.unsure { color:var(--warn); border-color:var(--warn); }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:18px 20px; }
  .meta { font-size:13px; color:var(--muted); display:flex; gap:8px; flex-wrap:wrap; }
  .dis { color:#fff; background:var(--bad); border-radius:4px; padding:0 7px; font-weight:700; }
  .q { font-size:19px; font-weight:600; margin:10px 0 6px; }
  .gold b, .ans b { background:var(--mark); padding:0 4px; border-radius:3px; }
  .ans { font-size:17px; margin:8px 0; } .muted { color:var(--muted); font-size:13px; }
  .snip { border-left:3px solid var(--accent); padding:6px 10px; margin:8px 0; font-size:14px; }
  .snip a { font-size:12px; color:var(--muted); word-break:break-all; }
  mark { background:var(--mark); color:inherit; padding:0 2px; }
  .nosup { color:#fff; background:var(--bad); border-radius:4px; padding:2px 8px; display:inline-block; margin:8px 0; }
  .judges { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin:12px 0; }
  .judge { border:1px solid var(--line); border-radius:8px; padding:8px 12px; }
  .v-true { color:var(--ok); font-weight:700; } .v-false { color:var(--bad); font-weight:700; }
  .sugg { border:1px dashed var(--warn); border-radius:8px; padding:8px 12px; font-size:14px; }
  .actions { display:flex; gap:8px; margin-top:14px; flex-wrap:wrap; }
  .actions button.sel { outline:3px solid var(--accent); font-weight:700; }
  textarea { width:100%; margin-top:8px; font:inherit; color:inherit; background:var(--bg); border:1px solid var(--line); border-radius:6px; }
</style>
</head>
<body>
<header>
  <h1>Judge review</h1><span class="progress" id="progress"></span>
  <button id="export">Export JSON</button>
  <label><button id="importBtn">Import</button><input type="file" id="import" accept=".json" hidden></label>
</header>
<main>
  <details class="help" open><summary>What to check</summary>
    <p>Decide whether the <b>extracted answer</b> is correct against the <b>gold answer</b> under the benchmark's rule:
    every part of gold must be present; synonyms and equivalent numbers count; a parent, subsidiary or sibling entity
    does not. Judge the answer, not the snippets. The dashed box is a rule-based <b>suggestion, check it</b>; nothing
    is pre-selected.</p>
    <p>Keys: <b>C</b> correct, <b>I</b> incorrect, <b>U</b> unsure, <b>J</b>/<b>K</b> next/previous. Decisions autosave;
    press Export when done and save the file into <code>review/</code>.</p>
  </details>
  <div class="chips" id="chips"></div>
  <div id="card"></div>
</main>
<script>
const DATA = __DATA__;
const KEY = "__STORAGE_KEY__";
let state = {};
try { state = JSON.parse(localStorage.getItem(KEY) || "{}"); } catch (e) { state = {}; }
let cur = 0;
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function save() { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} }
function verdict(v) { return v === true ? '<span class="v-true">correct</span>' : v === false ? '<span class="v-false">incorrect</span>' : "n/a"; }
function judgeBox(name, j) {
  return `<div class="judge"><b>${name}</b>: ${verdict(j.correct)} <span class="muted">confidence ${j.confidence ?? "n/a"}</span>
    <div class="muted">${esc(j.note)}</div></div>`;
}
function render() {
  const n = DATA.cards.length, done = DATA.cards.filter(c => state[c.key]?.label).length;
  document.getElementById("progress").textContent = `${done}/${n} labelled, card ${cur + 1}`;
  document.getElementById("chips").innerHTML = DATA.cards.map((c, i) =>
    `<span class="chip ${state[c.key]?.label || ""} ${i === cur ? "cur" : ""}" data-i="${i}">${i + 1}${c.disagree ? "*" : ""}</span>`).join("");
  const c = DATA.cards[cur], s = state[c.key] || {};
  const sup = c.support.length ? c.support.map(x => `<div class="snip">${x.html}<br><a href="${esc(x.url)}" target="_blank" rel="noopener">#${x.rank} ${esc(x.url)}${x.cited ? " (cited by extractor)" : ""}</a>${x.kind === "answer" ? ' <span class="muted">(matches the extracted answer, not gold)</span>' : ""}</div>`).join("")
    : '<span class="nosup">no supporting snippet</span>';
  document.getElementById("card").innerHTML = `<div class="card">
    <div class="meta"><span>${esc(c.id)}</span><span>${esc(c.endpoint)}</span>${c.disagree ? '<span class="dis">judges disagree</span>' : "<span>judges agree</span>"}<span>why shown: ${esc(c.why)}</span></div>
    <div class="q">${esc(c.question)}</div>
    <div class="gold">Gold: <b>${esc(c.gold)}</b> ${c.accepted.length ? `<span class="muted">accepted: ${c.accepted.map(esc).join(" | ")}</span>` : ""}</div>
    <div class="ans">Extracted answer: <b>${esc(c.answer) || "<i>(empty)</i>"}</b></div>
    <div class="muted">Snippets the extractor saw that contain gold or the answer:</div>${sup}
    <div class="judges">${judgeBox("Judge A", c.A)}${judgeBox("Judge B", c.B)}</div>
    <div class="sugg"><b>Suggestion, check it:</b> ${esc(c.suggestion.verdict)} (${esc(c.suggestion.reason)})</div>
    <div class="actions">
      <button data-l="correct" class="${s.label === "correct" ? "sel" : ""}">Correct (C)</button>
      <button data-l="incorrect" class="${s.label === "incorrect" ? "sel" : ""}">Incorrect (I)</button>
      <button data-l="unsure" class="${s.label === "unsure" ? "sel" : ""}">Unsure (U)</button>
    </div>
    <textarea id="note" rows="2" placeholder="Optional note">${esc(s.note || "")}</textarea></div>`;
  document.querySelectorAll(".actions button").forEach(b => b.onclick = () => label(b.dataset.l));
  document.getElementById("note").oninput = e => { state[c.key] = {...(state[c.key] || {}), note: e.target.value}; save(); };
  document.querySelectorAll(".chip").forEach(ch => ch.onclick = () => { cur = +ch.dataset.i; render(); });
}
function label(l) {
  const c = DATA.cards[cur];
  state[c.key] = {...(state[c.key] || {}), label: l, decided_at: new Date().toISOString()};
  save(); if (cur < DATA.cards.length - 1) cur++; render();
}
document.addEventListener("keydown", e => {
  if (e.target.tagName === "TEXTAREA" || e.ctrlKey || e.metaKey || e.altKey) return;
  const k = e.key.toLowerCase();
  if (k === "c") label("correct"); else if (k === "i") label("incorrect"); else if (k === "u") label("unsure");
  else if (k === "j") { cur = Math.min(cur + 1, DATA.cards.length - 1); render(); }
  else if (k === "k") { cur = Math.max(cur - 1, 0); render(); }
});
document.getElementById("export").onclick = () => {
  const out = {page: "judge_review", source: DATA.source, built: DATA.built, exported: new Date().toISOString(),
               n_cards: DATA.cards.length, decisions: state};
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], {type: "application/json"}));
  a.download = "judge_review_decisions.json"; a.click();
};
document.getElementById("importBtn").onclick = () => document.getElementById("import").click();
document.getElementById("import").onchange = e => {
  const f = e.target.files[0]; if (!f) return;
  f.text().then(t => { try { state = JSON.parse(t).decisions || {}; save(); render(); } catch (err) { alert("Could not read that file"); } });
};
render();
</script>
</body>
</html>
"""
