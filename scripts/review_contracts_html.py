"""Build a local HTML page for reviewing draft v3 contracts.

    python -X utf8 scripts/review_contracts_html.py                 # dev15  -> data/multi/review_contracts_v3.html (gitignored)
    python -X utf8 scripts/review_contracts_html.py --split test35  # test35 + C008/C019 -> data/multi/review_contracts_v3_test35.html

Open the page in Chrome/Edge, review, then "Tải review JSON" and save it as
data/multi/contracts_v3_dev15_review.json. `python -X utf8 scripts/build_contracts_v3.py` applies it.
The test35 page lists the prompts with unverified sources first and exports contracts_v3_test35_review.json; merge it with
scripts/merge_review_test35.py. Its drafts may change while the review is going on: the page stores what the reviewer saw of each
prompt, keeps ticks, edits and notes when it is rebuilt, and marks every item whose content is different now.
The page deliberately shows no reference images: cues must come from sources and cultural knowledge.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from savier_m.review import signature  # noqa: E402

M = ROOT / "data/multi"
# drafts shown on the page, file exported by it, page, browser storage key (one per page, so saved progress never mixes)
SPLITS = {
    "dev15": dict(drafts=["contracts_v3_dev15_draft.json"], review="contracts_v3_dev15_review.json", out="review_contracts_v3.html",
                  key="savier_multi_contract_v3_review_v1", title="dev15", base=None, weak=["C005", "C010", "C019", "C021", "C043", "C044"]),
    "test35": dict(drafts=["contracts_v3_c008_c019_draft.json", "contracts_v3_test35_draft.json"], review="contracts_v3_test35_review.json",
                   out="review_contracts_v3_test35.html", key="savier_multi_contract_v3_review_test35_v1", title="test35 + C008, C019",
                   base="contracts_v3_test35_review_base.json", weak=None),
}

HTML = r"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Duyệt contract v3</title>
<style>
:root{--bg:#f6f6f4;--card:#fff;--ink:#1d1d1b;--mute:#6b6b66;--line:#e2e2dd;--acc:#2f6f4f;--acc-bg:#e3f0e8;--warn:#a5481d;--warn-bg:#fbe9df;--chg:#b58900;--chg-bg:#fff6d6;--del:#b42318}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,"Segoe UI",sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line);padding:8px 16px;display:flex;flex-wrap:wrap;gap:8px;align-items:center}
header h1{font-size:16px;margin:0 8px 0 0}.prog{color:var(--mute);font-variant-numeric:tabular-nums}
button,select,input,textarea{font:inherit}
button,select{padding:4px 9px;border:1px solid var(--line);border-radius:6px;background:var(--card);cursor:pointer}
button.primary{background:var(--acc);color:#fff;border-color:var(--acc)} button.small{font-size:12px;padding:2px 8px}
input[type=text]{padding:4px 7px;border:1px solid var(--line);border-radius:6px}
main{max-width:1150px;margin:0 auto;padding:14px 16px}
details.help{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px 12px;margin-bottom:14px}
details.help summary{cursor:pointer;font-weight:600}details.help li{margin:3px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;margin-bottom:18px}
.card.verified{border-color:var(--acc);box-shadow:0 0 0 1px var(--acc)}
.head{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.pid{font-weight:700;font-size:16px}
.tag{font-size:12px;padding:1px 7px;border-radius:10px;background:#eee}.tag.weak{background:var(--warn-bg);color:var(--warn)}
.tag.ok{background:var(--acc-bg);color:var(--acc)}.tag.v2{background:#e8eefc;color:#2848a8}.tag.ctx{background:#f1e8fb;color:#6b3fa0}
.vi{margin-top:6px;font-size:15px}.en{color:var(--mute)}
.notes{background:var(--chg-bg);border-radius:6px;padding:6px 10px;margin:8px 0;font-size:13px}.notes li{margin:2px 0}
.verify{margin-left:auto;display:flex;gap:6px;align-items:center;font-weight:600}
h3{font-size:14px;margin:14px 0 6px;border-bottom:1px solid var(--line);padding-bottom:3px}
.ent{border-left:3px solid var(--line);padding-left:10px;margin:10px 0 14px}
.ent-title{font-weight:600}.ent-title .carrier{font-weight:400;color:var(--mute);font-size:12px}
.lbl{font-size:12px;color:var(--mute);margin:6px 0 2px}
.row{display:grid;grid-template-columns:1fr 56px 124px 84px 52px;gap:6px;align-items:start;padding:4px 0 4px 6px;border-left:3px solid transparent}
.row.changed{border-left-color:var(--chg);background:var(--chg-bg)}.row.deleted textarea{text-decoration:line-through;color:var(--del)}
.row.deleted{border-left-color:var(--del)}.row.added{border-left-color:var(--acc);background:var(--acc-bg)}
textarea{width:100%;min-height:34px;padding:4px 6px;border:1px solid var(--line);border-radius:5px;resize:vertical}
.meta{font-size:11px;color:var(--mute)}.src a{font-size:12px;color:var(--mute)}
.del{font-size:12px;color:var(--del);display:flex;gap:3px;align-items:center;white-space:nowrap}
.unv{display:flex;gap:3px;align-items:center;font-size:11px;color:var(--warn);margin-top:4px;line-height:1.1}
.deps{font-size:12px;color:var(--mute)}
.diff{background:#fdeceb;border:1px solid var(--del);border-radius:6px;padding:6px 10px;margin:8px 0;font-size:13px}.diff del{color:var(--mute)}.row.drift{outline:2px solid var(--del)}
.note-box textarea{min-height:50px}
#toast{position:fixed;bottom:16px;right:16px;background:var(--ink);color:#fff;padding:8px 12px;border-radius:6px;display:none;z-index:11}
@media (max-width:700px){.row{grid-template-columns:1fr 1fr}.row textarea{grid-column:1/-1}}
</style></head><body>
<header>
 <h1>Duyệt contract v3 · __TITLE__</h1>
 <label>Người duyệt <input type="text" id="reviewer" placeholder="tên của bạn" size="14"></label>
 <span class="prog" id="prog"></span>
 <select id="filter"><option value="all">Tất cả</option><option value="todo">Chưa duyệt</option><option value="weak">Nguồn yếu</option>__DRIFT_OPTION__</select>
 <button class="primary" id="exp">Tải review JSON</button>
 <label style="display:inline-flex"><input type="file" id="imp" accept=".json" style="display:none"><span style="border:1px solid var(--line);border-radius:6px;padding:4px 9px;cursor:pointer">Nạp review JSON</span></label>
</header>
<main>
<details class="help" open><summary>Cách duyệt (bấm để thu gọn)</summary>
<ul>
<li><b>Đọc khung vàng ghi chú trước</b>: đó là những chỗ người soạn kém chắc nhất.</li>
<li><b>Câu kiểm tra tồn tại</b>: không nhắc tên văn hóa; một ảnh đúng phải chắc chắn đạt. Nếu câu này sai, cả thực thể bị 0 điểm.</li>
<li><b>Cue</b>: đặc điểm đúng văn hóa và nhìn thấy được? Mức 3 = thiếu thì không còn là thực thể đó, 2 = đặc trưng thường gặp, 1 = chi tiết phụ.
 Nếu không đúng với mọi biến thể vùng miền thì chọn <i>conditional</i> (chỉ báo cáo, không tính điểm).</li>
<li><b>Look-alike</b>: mô tả không được khớp với chính thực thể đúng, nếu không ảnh đúng bị phạt oan.</li>
<li><b>Quan hệ / rò rỉ / cảnh</b>: đúng như prompt nói, không thêm ý.</li>
<li><b>Ô "chưa có nguồn"</b> (cạnh link nguồn của cue): tick nếu nguồn không xác nhận đặc điểm đó. Cue vẫn tính điểm, nhưng có thêm bản điểm *-sv bỏ các cue này để kiểm độ nhạy.</li>
<li>Mỗi mục chỉ có 4 lựa chọn: giữ, sửa câu, đổi mức/loại, hoặc xóa. Thẻ <span class="tag v2">v2</span> = đã duyệt ở bộ simple, chỉ cần lướt.</li>
<li><b>Không</b> duyệt theo ảnh tham chiếu hay ảnh sinh. Ghi lý do thay đổi vào ô cuối mỗi prompt. Tick "Đã duyệt" khi xong prompt.</li>
<li>Tiến độ tự lưu trong trình duyệt này. Xong thì bấm <b>Tải review JSON</b>, lưu thành <code>data/multi/__REVIEW__</code>.</li>
</ul></details>
<div id="list"></div>
</main><div id="toast"></div>
<script>
const DATA = __DATA__, WEAK = __WEAK__, PREV = __PREV__, PREV_SIG = __PREV_SIG__, SIG = __SIG__, BASE = __BASE__;  // SIG, BASE: null when the drafts do not change
const KEY = "__KEY__";
let st = null;
try { st = JSON.parse(localStorage.getItem(KEY) || "null"); } catch (e) { st = null; }
// the review file on disk wins whenever it changed since this browser last loaded it (e.g. edited outside the page)
let reloaded = false;
// drafts that change under review: progress in this browser wins, the file is only loaded into an empty page
const hasWork = (p) => !!p && (p.status === "verified" || !!p.note || ["presence","edits"].some(k => Object.keys(p[k] || {}).length) || (p.added || []).length > 0);
const keepLocal = !!(SIG && st && (st.reviewer || Object.values(st.prompts || {}).some(hasWork)));
if (keepLocal) st._sig = PREV_SIG;
if (!st || (PREV && st._sig !== PREV_SIG)) { reloaded = !!(st && PREV); st = PREV ? fromReview(PREV) : { reviewer: "", prompts: {} }; st._sig = PREV_SIG; }
const save = () => { stampSeen(); try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (e) {} };
const P = (pid) => st.prompts[pid] || (st.prompts[pid] = { status: "llm_draft", note: "", presence: {}, edits: {}, added: [] });
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function toast(t){const el=document.getElementById("toast");el.textContent=t;el.style.display="block";clearTimeout(toast.t);toast.t=setTimeout(()=>el.style.display="none",2000);}

function fromReview(r){
  const s = { reviewer: r.reviewer || "", prompts: {} };
  for (const [pid, p] of Object.entries(r.prompts || {})) s.prompts[pid] = { status: p.status || "llm_draft", note: p.note || "", presence: p.presence || {}, edits: p.edits || {}, added: p.added || [], ...(p.review_level ? { review_level: p.review_level } : {}), ...(p.seen ? { seen: p.seen } : {}) };
  return s;
}

// what the reviewer saw of a prompt. Work loaded without a record was done on the first page (BASE); work done here is on SIG.
function stampSeen(loading){
  if (!SIG) return;
  for (const pid of Object.keys(SIG)) {
    const p = st.prompts[pid]; if (!p) continue;
    if (!hasWork(p)) delete p.seen; else if (!p.seen) p.seen = (loading && BASE[pid]) || SIG[pid];
  }
}
function confirmSeen(pid){ if (!SIG) return; const p = P(pid); p.seen = SIG[pid]; for (const i of Object.keys(p.edits)) if (!(i in SIG[pid])) delete p.edits[i]; }
function drift(pid){
  const p = st.prompts[pid]; if (!SIG || !p || !p.seen || !hasWork(p)) return {};
  const d = {}, now = SIG[pid];
  for (const i of Object.keys(now)) if (JSON.stringify(now[i]) !== JSON.stringify(p.seen[i])) d[i] = p.seen[i] ? "changed" : "added";
  for (const i of Object.keys(p.seen)) if (!(i in now)) d[i] = "removed";
  return d;
}
function driftBox(pid){
  const p = P(pid), d = drift(pid), ids = Object.keys(d); if (!ids.length) return null;
  const show = (x) => esc(x.slice(1).filter(v => v !== null && v !== false && v !== "").map(v => v === true ? "chưa có nguồn" : v).join(" · "));
  const el = document.createElement("div"); el.className = "diff";
  el.innerHTML = `<b>Nội dung đổi sau khi bạn đã ${p.status === "verified" ? "duyệt" : "sửa"} prompt này (${ids.length} mục):</b><ul>${ids.map(i =>
    `<li><b>${esc(i)}</b> ${{changed:"đổi", added:"mới thêm", removed:"đã bỏ"}[d[i]]}${p.seen[i] ? `<br>trước: <del>${show(p.seen[i])}</del>` : ""}${SIG[pid][i] ? `<br>nay: ${show(SIG[pid][i])}` : ""}${d[i] === "removed" && p.edits[i] ? "<br>Sửa của bạn cho mục này không còn áp dụng." : ""}</li>`).join("")}</ul><button class="small">Đã xem thay đổi</button> Chưa bấm thì lệnh ghép coi prompt này là chưa duyệt.`;
  el.querySelector("button").onclick = () => { confirmSeen(pid); save(); render(); };
  return el;
}

function setEdit(pid, id, field, val, orig){
  const p = P(pid), e = p.edits[id] || (p.edits[id] = {});
  if (val === orig || val === undefined) delete e[field]; else e[field] = val;
  if (!Object.keys(e).length) delete p.edits[id];
  save(); updateProgress();
}

function changeLog(pid){
  const c = DATA.contracts[pid], p = st.prompts[pid]; if (!p) return [];
  const items = {}; c.entities.forEach(e => { e.required.forEach(r => items[r.id] = r); (e.confusables||[]).forEach(x => items[x.id] = x); });
  ["relations","leaks","scene"].forEach(k => (c[k]||[]).forEach(x => items[x.id] = x));
  const log = [];
  for (const [eid, t] of Object.entries(p.presence || {})) log.push(`Sửa câu tồn tại ${eid}: "${t}"`);
  for (const [id, e] of Object.entries(p.edits || {})) {
    const o = items[id]; if (!o) continue;
    if (e.deleted) { log.push(`Xóa ${id}`); continue; }
    if ("statement" in e) log.push(`Sửa câu ${id}: "${e.statement}"`);
    if ("importance" in e) log.push(`Đổi mức ${id}: ${o.importance} → ${e.importance}`);
    if ("scoring" in e) log.push(`Đổi loại ${id}: ${o.scoring} → ${e.scoring}`);
    if ("source_unverified" in e) log.push(e.source_unverified ? `Đánh dấu ${id}: chưa kiểm chứng nguồn` : `Bỏ đánh dấu ${id}: đã có nguồn`);
  }
  for (const a of p.added || []) log.push(`Thêm ${a.type} ${a.id}: "${a.statement}"`);
  return log;
}

function exportObj(){
  const prompts = {};
  for (const pid of Object.keys(DATA.contracts)) {
    const p = st.prompts[pid]; if (!p) continue;
    const added = (p.added || []).filter(a => a.statement && a.statement.trim());
    prompts[pid] = { status: p.status, note: p.note || "", changes_vi: changeLog(pid), presence: p.presence, edits: p.edits, added, ...(p.status === "verified" ? { review_level: "full" } : p.review_level && p.review_level !== "full" ? { review_level: p.review_level } : {}), ...(p.seen ? { seen: p.seen } : {}) };
  }
  return { version: 1, reviewer: st.reviewer, exported_at: new Date().toISOString(), prompts };
}

function updateProgress(){
  const pids = Object.keys(DATA.contracts);
  const v = pids.filter(pid => st.prompts[pid] && st.prompts[pid].status === "verified").length;
  const n = pids.reduce((s, pid) => s + changeLog(pid).length, 0);
  document.getElementById("prog").textContent = `Đã duyệt ${v}/${pids.length} · ${n} thay đổi` + (SIG ? ` · ${pids.filter(x => Object.keys(drift(x)).length).length} prompt đổi nội dung sau khi duyệt` : "");
}

function sel(opts, val){ return `<select>${opts.map(o => `<option${String(o)===String(val)?" selected":""}>${o}</option>`).join("")}</select>`; }

// one editable row; kind decides which controls appear
function row(pid, item, kind, opts = {}){
  const p = P(pid), ed = p.edits[item.id] || {}, d = document.createElement("div");
  d.className = "row" + (drift(pid)[item.id] ? " drift" : "");
  const stmt = ed.statement ?? item.statement;
  const imp = ed.importance ?? item.importance, sc = ed.scoring ?? item.scoring;
  const showImp = kind === "cue" || kind === "relation" || kind === "scene", showSc = kind === "cue";
  d.innerHTML = `<div><textarea>${esc(stmt)}</textarea><div class="meta">${esc(item.id)}${item.from_v2 ? ' <span class="tag v2">v2</span>' : ""}${opts.meta ? " · " + opts.meta : ""}</div></div>
    <div>${showImp ? `<div class="meta">mức</div>${sel([1,2,3], imp)}` : ""}</div>
    <div>${showSc ? `<div class="meta">loại</div>${sel(["required","conditional"], sc)}` : ""}</div>
    <div class="src">${item.source === "prompt" ? '<span class="meta">nguồn: câu prompt</span>' : item.source ? `<a href="${esc(item.source)}" target="_blank" rel="noopener">nguồn ↗</a>` : ""}${kind === "cue" ? `<label class="unv" title="Nguồn chưa xác nhận đặc điểm này"><input type="checkbox"${(ed.source_unverified ?? !!item.source_unverified) ? " checked" : ""}> chưa có nguồn</label>` : ""}</div>
    <label class="del"><input type="checkbox"${ed.deleted ? " checked" : ""}> xóa</label>`;
  const ta = d.querySelector("textarea"), sels = d.querySelectorAll("select"), del = d.querySelector(".del input"), unv = d.querySelector(".unv input");
  if (unv) unv.onchange = () => { setEdit(pid, item.id, "source_unverified", unv.checked, !!item.source_unverified); paint(); };
  const paint = () => { const e = p.edits[item.id] || {}; d.classList.toggle("deleted", !!e.deleted); d.classList.toggle("changed", !e.deleted && Object.keys(e).length > 0); };
  ta.oninput = () => { setEdit(pid, item.id, "statement", ta.value, item.statement); paint(); };
  let si = 0;
  if (showImp) { const s = sels[si++]; s.onchange = () => { setEdit(pid, item.id, "importance", +s.value, item.importance); paint(); }; }
  if (showSc) { const s = sels[si++]; s.onchange = () => { setEdit(pid, item.id, "scoring", s.value, item.scoring); paint(); }; }
  del.onchange = () => { setEdit(pid, item.id, "deleted", del.checked || undefined, undefined); paint(); };
  paint();
  return d;
}

// a reviewer-added row (stored in p.added)
function addedRow(pid, a, c){
  const d = document.createElement("div"); d.className = "row added";
  const ents = c.entities;
  const deps = (a.type === "relation" || a.type === "leak")
    ? `<div class="deps">phụ thuộc: ${ents.map(e => `<label><input type="checkbox" data-eid="${e.eid}"${(a.depends_on||[]).includes(e.eid) ? " checked" : ""}> ${esc(e.name_vi)}</label>`).join(" ")}</div>` : "";
  const extra = a.type === "confusable" ? `<input type="text" placeholder="tên look-alike (ví dụ: kimono)" value="${esc(a.name_en||"")}" data-f="name_en"> <input type="text" placeholder="văn hóa" value="${esc(a.culture||"")}" data-f="culture" size="10">` : "";
  const showImp = a.type === "cue" || a.type === "relation" || a.type === "scene";
  d.innerHTML = `<div><textarea placeholder="Viết câu tiếng Anh, tự đủ nghĩa, nhìn thấy được">${esc(a.statement||"")}</textarea>
      <div class="meta">${esc(a.id)} · thêm mới (${a.type}${a.eid ? " · " + a.eid : ""})${a.type === "cue" ? " · không có nguồn nên tính là chưa kiểm chứng" : ""} ${extra}</div>${deps}</div>
    <div>${showImp ? `<div class="meta">mức</div>${sel([1,2,3], a.importance||2)}` : ""}</div>
    <div>${a.type === "cue" ? `<div class="meta">loại</div>${sel(["required","conditional"], a.scoring||"required")}` : a.type === "relation" ? `<div class="meta">nhóm</div>${sel(["binding","spatial"], a.group||"binding")}` : ""}</div>
    <div></div><button class="small">bỏ</button>`;
  const up = () => { save(); updateProgress(); };
  d.querySelector("textarea").oninput = (ev) => { a.statement = ev.target.value; up(); };
  d.querySelectorAll("input[data-f]").forEach(i => i.oninput = () => { a[i.dataset.f] = i.value; up(); });
  d.querySelectorAll("input[data-eid]").forEach(i => i.onchange = () => { a.depends_on = [...d.querySelectorAll("input[data-eid]:checked")].map(x => x.dataset.eid); up(); });
  const sels = d.querySelectorAll("select"); let si = 0;
  if (showImp) { const s = sels[si++]; s.onchange = () => { a.importance = +s.value; up(); }; }
  if (a.type === "cue") { const s = sels[si++]; s.onchange = () => { a.scoring = s.value; up(); }; }
  if (a.type === "relation") { const s = sels[si++]; s.onchange = () => { a.group = s.value; up(); }; }
  d.querySelector("button").onclick = () => { const p = P(pid); p.added = p.added.filter(x => x !== a); up(); d.remove(); };
  return d;
}

function addButton(pid, c, container, type, eid){
  const b = document.createElement("button"); b.className = "small";
  b.textContent = { cue: "+ thêm cue", confusable: "+ thêm look-alike", relation: "+ thêm quan hệ", leak: "+ thêm rò rỉ", scene: "+ thêm cảnh" }[type];
  b.onclick = () => {
    const p = P(pid); const n = (p.added || []).length + 1;
    const a = { type, id: `${pid.toLowerCase()}_rv_${type}_${n}_${Date.now() % 10000}`, statement: "" };
    if (eid) a.eid = eid;
    if (type === "cue") { a.importance = 2; a.scoring = "required"; }
    if (type === "relation") { a.importance = 2; a.group = "binding"; a.depends_on = []; }
    if (type === "leak") a.depends_on = [];
    if (type === "scene") a.importance = 1;
    p.added.push(a); save(); container.insertBefore(addedRow(pid, a, c), b); updateProgress();
  };
  container.appendChild(b);
}

function section(title){ const h = document.createElement("h3"); h.textContent = title; return h; }

function render(){
  const flt = document.getElementById("filter").value, list = document.getElementById("list");
  list.innerHTML = "";
  for (const [pid, c] of Object.entries(DATA.contracts)) {
    const p = P(pid);
    if (flt === "todo" && p.status === "verified") continue;
    if (flt === "weak" && !WEAK.includes(pid)) continue;
    if (flt === "drift" && !Object.keys(drift(pid)).length) continue;
    const card = document.createElement("div"); card.className = "card" + (p.status === "verified" ? " verified" : "");
    card.innerHTML = `<div class="head"><span class="pid">${pid}</span>${WEAK.includes(pid) ? '<span class="tag weak">nguồn yếu</span>' : ""}
      <span class="tag">${c.entities.length} thực thể</span>
      <label class="verify"><input type="checkbox"${p.status === "verified" ? " checked" : ""}> Đã duyệt xong prompt này</label></div>
      <div class="vi">${esc(c.prompt_text_vi)}</div><div class="en">${esc(c.prompt_text_en)}</div>
      <div class="notes"><b>Ghi chú của người soạn:</b><ul>${c.verification.notes_vi.map(n => `<li>${esc(n)}</li>`).join("")}</ul></div>`;
    card.querySelector(".verify input").onchange = (ev) => {
      if (ev.target.checked && !st.reviewer.trim()) { ev.target.checked = false; toast("Nhập tên người duyệt trước"); return; }
      p.status = ev.target.checked ? "verified" : "llm_draft"; card.classList.toggle("verified", ev.target.checked);
      if (ev.target.checked && Object.keys(drift(pid)).length) { confirmSeen(pid); save(); render(); return; }   // ticking = the current content was read
      save(); updateProgress();
    };
    const db = driftBox(pid); if (db) card.appendChild(db);
    card.appendChild(section("Thực thể"));
    for (const e of c.entities) {
      const box = document.createElement("div"); box.className = "ent";
      box.innerHTML = `<div class="ent-title">${e.eid} · ${esc(e.name_vi)} <span class="carrier">(${esc(e.name_en)} · ${esc(e.kind)} · trong cảnh: ${esc(e.carrier)})</span>
        ${e.evaluable === "contextual" ? '<span class="tag ctx">contextual</span>' : ""}${e.from_v2 ? ` <span class="tag v2">từ ${e.from_v2}</span>` : ""}</div>
        <div class="lbl">Câu kiểm tra tồn tại</div>`;
      const pr = document.createElement("div"); pr.className = "row";
      pr.innerHTML = `<div><textarea>${esc(p.presence[e.eid] ?? e.presence)}</textarea></div><div></div><div></div><div></div><div></div>`;
      const pta = pr.querySelector("textarea");
      const paintPr = () => pr.classList.toggle("changed", e.eid in p.presence);
      pta.oninput = () => { if (pta.value === e.presence) delete p.presence[e.eid]; else p.presence[e.eid] = pta.value; save(); updateProgress(); paintPr(); };
      paintPr(); box.appendChild(pr);
      const cl = document.createElement("div"); cl.innerHTML = '<div class="lbl">Cue nhận diện</div>';
      e.required.forEach(r => cl.appendChild(row(pid, r, "cue")));
      (p.added || []).filter(a => a.type === "cue" && a.eid === e.eid).forEach(a => cl.appendChild(addedRow(pid, a, c)));
      addButton(pid, c, cl, "cue", e.eid); box.appendChild(cl);
      const xl = document.createElement("div"); xl.innerHTML = '<div class="lbl">Look-alike văn hóa khác (YES = xấu)</div>';
      (e.confusables || []).forEach(x => xl.appendChild(row(pid, x, "confusable", { meta: `${esc(x.name_en)} · ${esc(x.culture)}` })));
      (p.added || []).filter(a => a.type === "confusable" && a.eid === e.eid).forEach(a => xl.appendChild(addedRow(pid, a, c)));
      addButton(pid, c, xl, "confusable", e.eid); box.appendChild(xl);
      card.appendChild(box);
    }
    const name = (eid) => (c.entities.find(e => e.eid === eid) || {}).name_vi || eid;
    const deps = (x) => (x.depends_on || []).map(name).join(", ") || "–";
    for (const [key, type, title] of [["relations", "relation", "Quan hệ (binding = ai mặc/cầm/chơi gì · spatial = vị trí)"], ["leaks", "leak", "Rò rỉ thuộc tính (YES = xấu)"], ["scene", "scene", "Chi tiết cảnh không văn hóa"]]) {
      card.appendChild(section(title));
      const wrap = document.createElement("div");
      (c[key] || []).forEach(x => wrap.appendChild(row(pid, x, type, { meta: (x.group ? x.group + " · " : "") + (type !== "scene" ? "phụ thuộc: " + esc(deps(x)) : "") })));
      (p.added || []).filter(a => a.type === type).forEach(a => wrap.appendChild(addedRow(pid, a, c)));
      addButton(pid, c, wrap, type); card.appendChild(wrap);
    }
    const nb = document.createElement("div"); nb.className = "note-box";
    nb.innerHTML = `<h3>Lý do thay đổi / ghi chú của người duyệt</h3><textarea placeholder="Ví dụ: hạ tb_struck_with_stick vì trống bản có thể đánh bằng tay">${esc(p.note)}</textarea>`;
    nb.querySelector("textarea").oninput = (ev) => { p.note = ev.target.value; save(); };
    card.appendChild(nb);
    list.appendChild(card);
  }
  updateProgress();
}

stampSeen(true); save();
const rv = document.getElementById("reviewer"); rv.value = st.reviewer || "";
rv.oninput = () => { st.reviewer = rv.value; save(); };
document.getElementById("filter").onchange = render;
document.getElementById("exp").onclick = () => {
  if (!st.reviewer.trim()) { toast("Nhập tên người duyệt trước"); return; }
  const blob = new Blob([JSON.stringify(exportObj(), null, 1)], { type: "application/json" });
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "__REVIEW__"; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
};
document.getElementById("imp").onchange = async (ev) => {
  const f = ev.target.files[0]; if (!f) return;
  try { st = fromReview(JSON.parse(await f.text())); st._sig = PREV_SIG; stampSeen(true); save(); rv.value = st.reviewer; render(); toast("Đã nạp review"); }
  catch (e) { toast("File JSON không hợp lệ"); }
};
render();
if (keepLocal) toast("Đã giữ tiến độ duyệt trong trình duyệt này");
if (reloaded) toast("Đã nạp bản review mới từ file __REVIEW__");
</script></body></html>
"""


def has_weak(c: dict) -> bool:
    return any(r.get("source_unverified") for e in c["entities"] for r in e["required"])


def page(split: str) -> str:
    cfg = SPLITS[split]
    contracts = {}
    for name in cfg["drafts"]:
        contracts.update(json.loads((M / name).read_text(encoding="utf-8"))["contracts"])
    weak = cfg["weak"]
    if weak is None:                                     # weak sources first, prompt order kept inside each group
        weak = [p for p in sorted(contracts) if has_weak(contracts[p])]
        contracts = {p: contracts[p] for p in weak + [p for p in sorted(contracts) if p not in weak]}
    review = M / cfg["review"]
    prev = json.loads(review.read_text(encoding="utf-8")) if review.exists() else None
    sig = hashlib.sha1(review.read_bytes()).hexdigest()[:12] if prev else ""
    base = json.loads((M / cfg["base"]).read_text(encoding="utf-8"))["prompts"] if cfg["base"] else None
    sigs = {p: signature(c) for p, c in contracts.items()} if base is not None else None
    return (HTML.replace("__TITLE__", cfg["title"]).replace("__KEY__", cfg["key"]).replace("__REVIEW__", cfg["review"])
                .replace("__DRIFT_OPTION__", '<option value="drift">Đổi sau khi duyệt</option>' if sigs else "")
                .replace("__SIG__", json.dumps(sigs, ensure_ascii=False)).replace("__BASE__", json.dumps(base, ensure_ascii=False))
                .replace("__DATA__", json.dumps({"contracts": contracts}, ensure_ascii=False))
                .replace("__WEAK__", json.dumps(weak))
                .replace("__PREV__", json.dumps(prev, ensure_ascii=False))
                .replace("__PREV_SIG__", json.dumps(sig)))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=SPLITS, default="dev15")
    split = ap.parse_args().split
    out = M / SPLITS[split]["out"]
    out.write_text(page(split), encoding="utf-8")
    print("wrote", out, "(prefilled from existing review)" if (M / SPLITS[split]["review"]).exists() else "")


if __name__ == "__main__":
    main()
