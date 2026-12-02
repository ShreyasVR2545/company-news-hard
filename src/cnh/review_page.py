"""Build the self-contained question review page (BRIEF section 7).

One HTML file, no server and no external scripts: the candidates are embedded as JSON. Decisions autosave to
localStorage and export as review_decisions.json. The page embeds gold answers, so it is git-ignored.
"""

from __future__ import annotations

import html
import json
import re
from datetime import date
from typing import Any

from .candidates import MAX_AGE_DAYS_V2, MIN_AGE_DAYS, WINDOW_START, answers, prescreen, run_window

REJECT_REASONS = ("wrong answer", "ambiguous", "not verifiable", "too easy", "overlaps FinSearch", "date out of window",
                  "other")


def _flexible(answer: str) -> re.Pattern[str]:
    """Match an answer in text while ignoring case, spacing and punctuation between its tokens."""
    tokens = re.findall(r"[A-Za-z0-9]+(?:[.,][0-9]+)*", answer)
    currency = r"(?:US)?[$€£]?\s?" if answer.strip()[:1] in "$€£" or answer.startswith("US$") else ""
    tail = re.search(r"[)\]\"'.%]*$", answer.strip()).group(0)  # keep a closing bracket, e.g. "(TSS)"
    return re.compile(currency + r"[\W_]*".join(re.escape(t) for t in tokens) +
                      (f"(?:{re.escape(tail)})?" if tail else ""), re.IGNORECASE)


def highlight(quote: str, candidates: list[str]) -> tuple[str, bool]:
    """HTML-escaped quote with the first matching answer wrapped in <mark>. Returns (html, found)."""
    for a in sorted(candidates, key=len, reverse=True):
        if not a.strip():
            continue
        m = _flexible(a).search(quote)
        if m and m.group(0):
            s, e = m.span()
            return (html.escape(quote[:s]) + "<mark>" + html.escape(quote[s:e]) + "</mark>" +
                    html.escape(quote[e:])), True
    return html.escape(quote), False


def risk_order(row: dict[str, Any]) -> tuple[int, int, str]:
    """Lowest confidence first, then most risk flags, then id."""
    return (row["confidence"], -len(row["risk_flags"]), row["id"])


def card_data(rows: list[dict[str, Any]], run_date: date, rules: str = "v1") -> list[dict[str, Any]]:
    out = []
    for r in sorted(rows, key=risk_order):
        quote_html, found = highlight(r["evidence_quote"], answers(r))
        sec_html, _ = highlight(r.get("secondary_quote", ""), answers(r))
        out.append({**r, "quote_html": quote_html, "quote_has_answer": found, "secondary_quote_html": sec_html,
                    "prescreen": prescreen(r, run_date, rules)})
    return out


def build(rows: list[dict[str, Any]], *, source_name: str, run_date: date, built: str, rules: str = "v1") -> str:
    window = run_window(rows) if rules == "v2" else None
    payload = {
        "source": source_name, "built": built, "run_date": str(run_date),
        "window_start": str(WINDOW_START), "min_age_days": MIN_AGE_DAYS, "rules": rules,
        "max_age_days": MAX_AGE_DAYS_V2 if rules == "v2" else None,
        "run_window": [str(d) for d in window] if window else None,
        "reject_reasons": list(REJECT_REASONS), "cards": card_data(rows, run_date, rules),
    }
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.replace("__DATA__", data).replace("__STORAGE_KEY__", f"cnh-qreview-{source_name}")


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Question review</title>
<style>
  :root { --bg:#f7f7f5; --fg:#1d1d1b; --muted:#6b6b66; --card:#fff; --line:#deded8; --mark:#ffe58a;
          --ok:#1f7a3a; --bad:#b3261e; --warn:#9a6700; --accent:#2457c5; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#161615; --fg:#ececea; --muted:#9a9a94; --card:#1f1f1e; --line:#34342f; --mark:#6b5600;
            --ok:#5cc27b; --bad:#ff8a80; --warn:#e0b341; --accent:#8fb0ff; } }
  * { box-sizing:border-box; }
  body { margin:0; font:15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; background:var(--bg); color:var(--fg); }
  header { position:sticky; top:0; z-index:2; background:var(--bg); border-bottom:1px solid var(--line); padding:10px 20px;
           display:flex; gap:14px; align-items:center; flex-wrap:wrap; }
  header h1 { font-size:16px; margin:0; }
  .progress { font-variant-numeric:tabular-nums; color:var(--muted); }
  .bar { flex:1; min-width:120px; height:6px; background:var(--line); border-radius:3px; overflow:hidden; }
  .bar > div { height:100%; background:var(--ok); width:0; }
  button, select, input, textarea { font:inherit; color:inherit; }
  button { background:var(--card); border:1px solid var(--line); border-radius:6px; padding:5px 11px; cursor:pointer; }
  button:hover { border-color:var(--muted); }
  main { max-width:900px; margin:0 auto; padding:16px 20px 80px; }
  details.help { background:var(--card); border:1px solid var(--line); border-radius:8px; padding:10px 14px; margin-bottom:14px; }
  details.help summary { cursor:pointer; font-weight:600; }
  .chips { display:flex; flex-wrap:wrap; gap:5px; margin-bottom:14px; }
  .chip { font-size:12px; padding:2px 8px; border-radius:10px; border:1px solid var(--line); cursor:pointer; background:var(--card); }
  .chip.cur { outline:2px solid var(--accent); }
  .chip.accept { border-color:var(--ok); color:var(--ok); } .chip.reject { border-color:var(--bad); color:var(--bad); }
  .chip.edit { border-color:var(--warn); color:var(--warn); }
  .card { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:18px 20px; }
  .meta { display:flex; gap:8px; flex-wrap:wrap; align-items:center; font-size:13px; color:var(--muted); }
  .pill { border:1px solid var(--line); border-radius:10px; padding:1px 8px; }
  .conf { font-weight:700; border-radius:10px; padding:1px 8px; color:#fff; }
  .flag { border-radius:10px; padding:1px 8px; background:color-mix(in srgb, var(--bad) 14%, transparent); color:var(--bad); }
  .q { font-size:20px; font-weight:600; margin:10px 0 6px; }
  .gold { font-size:17px; margin:6px 0; } .gold b { background:var(--mark); padding:0 4px; border-radius:3px; }
  .variants { color:var(--muted); font-size:13px; }
  .evidence { border-left:4px solid var(--accent); padding:8px 12px; margin:14px 0 6px; background:color-mix(in srgb, var(--accent) 6%, transparent); }
  .evidence .quote { font-size:16px; } mark { background:var(--mark); color:inherit; padding:0 2px; }
  .date { margin-top:6px; font-size:13px; }
  .date .written { font-weight:600; font-family:ui-monospace, Consolas, monospace; }
  .redflag { color:#fff; background:var(--bad); border-radius:4px; padding:1px 7px; font-weight:700; margin-left:6px; }
  .okflag { color:var(--ok); margin-left:6px; }
  .open { display:inline-block; margin:8px 0; font-size:16px; font-weight:700; padding:8px 14px; border-radius:8px;
          background:var(--accent); color:#fff; text-decoration:none; }
  .secondary { font-size:14px; margin-top:8px; } .secondary .quote { color:var(--muted); }
  .hint { font-size:13px; color:var(--muted); }
  .tags { font-size:13px; margin:10px 0 0; padding-left:18px; }
  .problems { color:var(--bad); font-size:13px; }
  details.why { margin-top:10px; font-size:13px; } details.why summary { cursor:pointer; color:var(--muted); }
  .actions { display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin-top:16px; padding-top:12px; border-top:1px solid var(--line); }
  .actions .yes { border-color:var(--ok); color:var(--ok); font-weight:700; }
  .actions .no { border-color:var(--bad); color:var(--bad); font-weight:700; }
  .status { margin-left:auto; font-weight:700; }
  .editbox { display:none; margin-top:10px; } .editbox.show { display:block; }
  .editbox input, .editbox textarea { width:100%; padding:6px; border:1px solid var(--line); border-radius:6px; background:var(--bg); }
  kbd { border:1px solid var(--line); border-bottom-width:2px; border-radius:4px; padding:0 5px; font-size:12px; }
</style>
</head>
<body>
<header>
  <h1>Question review</h1>
  <span class="progress" id="progress"></span>
  <div class="bar"><div id="barfill"></div></div>
  <button id="exportBtn" title="Download review_decisions.json">Export JSON</button>
  <button id="importBtn">Import</button>
  <input type="file" id="importFile" accept=".json,application/json" hidden>
</header>
<main>
  <details class="help" open>
    <summary>What to check (click to fold)</summary>
    <p><b>Decide from the source text, not from my proposed answer.</b> Open the source at the quote (<kbd>O</kbd>),
      confirm the quote is on the page, and confirm the date printed on the page.</p>
    <p><b>Accept</b> (<kbd>Y</kbd>) means: the gold answer (with its variants) is fully supported by the source, it is the
      only correct answer to the question as written, the company is unambiguous from the question's descriptors, and
      the publication date is inside the window (15 Sep 2026 to 7 days ago). <b>Reject</b> (<kbd>N</kbd>, then
      <kbd>1</kbd>–<kbd>7</kbd> for the reason) otherwise. <b>Edit</b> (<kbd>E</kbd>) to fix the answer or variants, then
      press <kbd>Enter</kbd> in the box to save it as accepted with edits.</p>
    <p>Next/previous: <kbd>J</kbd>/<kbd>K</kbd>. Cards are ordered riskiest first (lowest confidence, most flags).
      Decisions save in this browser automatically; use <b>Export JSON</b> when done and save the file into
      <code>review/</code>.</p>
  </details>
  <div id="rulesline" class="hint" style="margin-bottom:10px"></div>
  <div class="chips" id="chips"></div>
  <div id="card"></div>
</main>
<script>
"use strict";
const DATA = __DATA__;
const KEY = "__STORAGE_KEY__";
const cards = DATA.cards;
let idx = 0;
let decisions = {};
try { decisions = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { decisions = {}; }

function save() { try { localStorage.setItem(KEY, JSON.stringify(decisions)); } catch (e) { /* storage blocked */ } }
function esc(s) { return String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c])); }
function confColor(c) { return c >= 90 ? "#1f7a3a" : c >= 80 ? "#7a6a00" : c >= 65 ? "#b35c00" : "#b3261e"; }

function dateCheck(iso) {
  const d = new Date(iso + "T00:00:00");
  if (isNaN(d)) return {bad: true, text: "could not read the date"};
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const age = Math.round((today - d) / 86400000);
  const start = new Date(DATA.window_start + "T00:00:00");
  if (d < start) return {bad: true, text: `before ${DATA.window_start}`, age};
  if (age < DATA.min_age_days) return {bad: true, text: `within ${DATA.min_age_days} days of today (${age} days old)`, age};
  if (DATA.max_age_days && age > DATA.max_age_days) return {bad: true, text: `older than ${DATA.max_age_days} days (${age} days old)`, age};
  return {bad: false, text: `${age} days old, inside the window`, age};
}

function rulesLine() {
  if (DATA.rules !== "v2") return "";
  const w = DATA.run_window;
  return `Rules v2 (amendment B): every question must be ${DATA.min_age_days}–${DATA.max_age_days} days old on run day. ` +
    (w && w[0] <= w[1] ? `This set fits run dates <b>${esc(w[0])} to ${esc(w[1])}</b>.` : `<span class="redflag">No run date fits every question</span>`);
}

function strictHtml(c) {
  const s = c.strict || {};
  const parts = [];
  if (s.precision) parts.push(`<li><b>precision (strict)</b>: answer absent from the title and first two sentences of ` +
    (s.precision.sources_checked || []).map(x => `<a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.label || x.url)}</a>`).join(", ") +
    (s.precision.note ? ` — ${esc(s.precision.note)}` : "") + `</li>`);
  if (s.low_coverage) parts.push(`<li><b>low coverage (strict)</b>: newswire ${s.low_coverage.wire_distribution ? "YES" : "no"}; ` +
    `independent outlets found: ${(s.low_coverage.independent_outlets || []).map(esc).join(", ")}` +
    (s.low_coverage.note ? ` — ${esc(s.low_coverage.note)}` : "") + `</li>`);
  if (s.implicit_time) parts.push(`<li><b>implicit time (strict)</b>: older event — ${esc(s.implicit_time.older_event)}</li>`);
  return parts.length ? `<div class="hint" style="margin-top:8px">Drafting-time evidence for the strict tags:</div><ul class="tags">${parts.join("")}</ul>` : "";
}

function statusOf(id) { const d = decisions[id]; return d ? d.decision : ""; }

function render() {
  const done = cards.filter(c => decisions[c.id] && (decisions[c.id].decision !== "reject" || decisions[c.id].reason)).length;
  document.getElementById("rulesline").innerHTML = rulesLine();
  document.getElementById("progress").textContent = `${done} / ${cards.length} decided · card ${idx + 1}`;
  document.getElementById("barfill").style.width = `${100 * done / cards.length}%`;
  document.getElementById("chips").innerHTML = cards.map((c, i) =>
    `<span class="chip ${statusOf(c.id)} ${i === idx ? "cur" : ""}" data-i="${i}">${esc(c.id)}</span>`).join("");
  const c = cards[idx], d = decisions[c.id] || {};
  const dc = dateCheck(c.published_date);
  const flags = c.risk_flags.map(f => `<span class="flag">${esc(f)}</span>`).join(" ");
  const tags = c.hardness_tags.map(t => `<li><b>${esc(t)}</b>: ${esc(c.tag_notes[t] || "")}</li>`).join("");
  const gold = d.edited_gold ?? c.gold_answer;
  const variants = d.edited_variants ?? c.acceptable_variants;
  const reasons = DATA.reject_reasons.map((r, i) =>
    `<option value="${esc(r)}" ${d.reason === r ? "selected" : ""}>${i + 1}. ${esc(r)}</option>`).join("");
  const statusText = {accept: "ACCEPTED", reject: "REJECTED" + (d.reason ? ` (${d.reason})` : " (pick a reason)"),
                      edit: "ACCEPTED WITH EDITS"}[d.decision] || "undecided";
  const statusColor = {accept: "var(--ok)", reject: "var(--bad)", edit: "var(--warn)"}[d.decision] || "var(--muted)";
  document.getElementById("card").innerHTML = `
  <div class="card">
    <div class="meta">
      <span class="pill">${esc(c.id)}</span><span class="pill">${esc(c.category)}</span>
      <span class="conf" style="background:${confColor(c.confidence)}">confidence ${c.confidence}</span>
      ${flags || '<span class="pill">no risk flags</span>'}
    </div>
    <div class="q">${esc(c.question)}</div>
    <div class="gold">Proposed answer: <b>${esc(gold)}</b>${d.edited_gold !== undefined ? ' <span class="flag">edited</span>' : ""}</div>
    <div class="variants">Also accepted: ${variants.length ? variants.map(esc).join(" · ") : "none"}</div>
    ${c.prescreen.length ? `<div class="problems">Pre-screen problems: ${c.prescreen.map(esc).join("; ")}</div>` : ""}

    <div class="evidence">
      <div class="quote">“${c.quote_html}”</div>
      ${c.quote_has_answer ? "" : '<div class="problems">The answer was not found in this quote.</div>'}
      <div class="date">Published, as written on the page: <span class="written">${esc(c.published_as_written)}</span>
        · read as ${esc(c.published_date)}
        ${dc.bad ? `<span class="redflag">DATE: ${esc(dc.text)}</span>` : `<span class="okflag">✓ ${esc(dc.text)}</span>`}</div>
    </div>
    <a class="open" href="${esc(c.text_fragment_url)}" target="_blank" rel="noopener noreferrer">Open source at the quote (O)</a>
    <div class="hint">Find hint: ${esc(c.find_hint)}</div>
    <div class="secondary">Second source: <a href="${esc(c.source_url_secondary || "")}" target="_blank" rel="noopener noreferrer">${esc(c.source_url_secondary || "none")}</a>
      — published as written: <span class="written">${esc(c.secondary_published_as_written || "")}</span>
      ${c.secondary_quote ? `<div class="quote">“${c.secondary_quote_html}”</div>` : ""}</div>
    <ul class="tags">${tags}</ul>
    ${strictHtml(c)}
    <details class="why"><summary>My reasoning and self-consistency check</summary>
      <p>${esc(c.reasoning)}</p><p><b>Re-derivation:</b> ${esc(c.self_consistency)}</p>
      <p>Event date (drafter): ${esc(c.event_date)}</p></details>

    <div class="actions">
      <button class="yes" id="bYes">Accept (Y)</button>
      <button class="no" id="bNo">Reject (N)</button>
      <select id="reason" aria-label="Reject reason"><option value="">reason…</option>${reasons}</select>
      <button id="bEdit">Edit answer (E)</button>
      <button id="bClear">Clear</button>
      <span class="status" style="color:${statusColor}">${esc(statusText)}</span>
    </div>
    <input id="note" placeholder="Optional note" value="${esc(d.note || "")}" style="width:100%;margin-top:8px;padding:6px;border:1px solid var(--line);border-radius:6px;background:var(--bg)">
    <div class="editbox" id="editbox">
      <label>Gold answer <input id="eGold" value="${esc(gold)}"></label>
      <label>Accepted variants, one per line <textarea id="eVar" rows="3">${esc(variants.join("\n"))}</textarea></label>
      <button id="eSave">Save edit (Enter)</button>
    </div>
  </div>`;
  document.getElementById("bYes").onclick = accept;
  document.getElementById("bNo").onclick = reject;
  document.getElementById("bEdit").onclick = openEdit;
  document.getElementById("bClear").onclick = () => { delete decisions[c.id]; save(); render(); };
  document.getElementById("reason").onchange = e => setReason(e.target.value);
  document.getElementById("note").onchange = e => { (decisions[c.id] ||= {decision: ""}).note = e.target.value; stamp(c.id); };
  document.getElementById("eSave").onclick = saveEdit;
  document.querySelectorAll(".chip").forEach(el => el.onclick = () => { idx = +el.dataset.i; render(); });
}

function stamp(id) { decisions[id].decided_at = new Date().toISOString(); save(); }
function cur() { return cards[idx]; }
function nextUndecided() {
  for (let k = 1; k <= cards.length; k++) {
    const j = (idx + k) % cards.length;
    if (!decisions[cards[j].id]) { idx = j; return; }
  }
  idx = Math.min(idx + 1, cards.length - 1);
}
function accept() {
  const id = cur().id, prev = decisions[id] || {};
  decisions[id] = {decision: "accept", note: prev.note || ""}; stamp(id); nextUndecided(); render();
}
function reject() {
  const id = cur().id, prev = decisions[id] || {};
  decisions[id] = {decision: "reject", reason: prev.reason || "", note: prev.note || ""}; stamp(id); render();
  document.getElementById("reason").focus();
}
function setReason(r) {
  const id = cur().id;
  decisions[id] = {...(decisions[id] || {}), decision: "reject", reason: r}; stamp(id);
  if (r) nextUndecided();
  render();
}
function openEdit() { document.getElementById("editbox").classList.add("show"); document.getElementById("eGold").focus(); }
function saveEdit() {
  const id = cur().id, prev = decisions[id] || {};
  const g = document.getElementById("eGold").value.trim();
  const v = document.getElementById("eVar").value.split("\n").map(s => s.trim()).filter(Boolean);
  if (!g) return;
  decisions[id] = {decision: "edit", edited_gold: g, edited_variants: v, note: prev.note || ""}; stamp(id);
  nextUndecided(); render();
}

document.addEventListener("keydown", e => {
  const t = e.target.tagName;
  if (t === "INPUT" || t === "TEXTAREA" || t === "SELECT") {
    if (e.key === "Enter" && (e.target.id === "eGold")) { e.preventDefault(); saveEdit(); }
    if (e.key === "Escape") e.target.blur();
    if (t === "SELECT" && /^[1-9]$/.test(e.key)) {
      const r = DATA.reject_reasons[+e.key - 1]; if (r) { e.preventDefault(); setReason(r); }
    }
    return;
  }
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const k = e.key.toLowerCase();
  if (k === "y") accept();
  else if (k === "n") reject();
  else if (k === "e") { e.preventDefault(); openEdit(); }
  else if (k === "j") { idx = Math.min(idx + 1, cards.length - 1); render(); }
  else if (k === "k") { idx = Math.max(idx - 1, 0); render(); }
  else if (k === "o") window.open(cur().text_fragment_url, "_blank", "noopener");
  else if (/^[1-9]$/.test(k) && statusOf(cur().id) === "reject") {
    const r = DATA.reject_reasons[+k - 1]; if (r) setReason(r);
  }
});

document.getElementById("exportBtn").onclick = () => {
  const out = {page: "question_review", source: DATA.source, built: DATA.built, exported: new Date().toISOString(),
               n_cards: cards.length, decisions};
  const blob = new Blob([JSON.stringify(out, null, 1)], {type: "application/json"});
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = "review_decisions.json";
  document.body.appendChild(a); a.click(); a.remove();
};
document.getElementById("importBtn").onclick = () => document.getElementById("importFile").click();
document.getElementById("importFile").onchange = async e => {
  const f = e.target.files[0]; if (!f) return;
  try {
    const obj = JSON.parse(await f.text());
    const incoming = obj.decisions || obj;
    Object.assign(decisions, incoming); save(); render();
    alert(`Imported ${Object.keys(incoming).length} decisions.`);
  } catch (err) { alert("Could not read that file: " + err); }
};
render();
</script>
</body>
</html>
"""
