"""Hand labels for a stratified sample of judge questions, and the agreement between them and the judge (P1-pilot protocol,
"Kiểm judge"). Nothing here shows a result per arm.

    python -X utf8 scripts/judge_check.py sample  --metrics runs/p1/metrics_multi     # -> <metrics>/../judge_check/{sample.json,label.html}
    # open label.html in Edge/Chrome, answer all questions (Y / P / N), export, save as judge_check/labels.json
    python -X utf8 scripts/judge_check.py compare --metrics runs/p1/metrics_multi     # -> judge_check/judge_check.json

Sample: 100 cue, 60 relation (binding + spatial), 40 presence, 30 confusable, 10 leak questions, spread evenly over
generator x arm, fixed seed. The page holds the images (JPEG, inlined) and exactly the question the judge got; it holds no arm,
generator, seed, prompt or judge answer. YES is compared with "not YES". The judge is usable when, on the 160 cue + relation
questions, agreement >= 0.80 and Cohen's kappa >= 0.40.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from savier_m.judge import Y, prompt_for  # noqa: E402

SEED = 20261231
QUOTA = {"cue": 100, "relation": 60, "presence": 40, "confusable": 30, "leak": 10}
GATE_KINDS = ("cue", "relation")
MIN_AGREE, MIN_KAPPA = 0.80, 0.40          # registered in the protocol before any pilot image exists


def _json(p: Path):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def _write(p: Path, d) -> None:
    Path(p).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def folder(metrics: Path) -> Path:
    return Path(metrics).parent / "judge_check"


def draw(raw: list[dict], quota: dict[str, int] = QUOTA, seed: int = SEED) -> tuple[list[dict], list[str]]:
    """Stratified sample of raw_judge rows: equal shares per (generator, arm) inside each kind. A cell that is too small gives
    all it has and the rest comes from the other cells of the same kind. Returns (rows in random order, notes)."""
    rng, out, notes = random.Random(seed), [], []
    cells: dict[str, dict] = defaultdict(lambda: defaultdict(list))
    for q in sorted(raw, key=lambda q: q["label_key"]):
        run, _, arm, _ = q["key"].split("|")
        cells[q["kind"]][(run, arm)].append(q)
    for kind, n in quota.items():
        by = cells[kind]; names = sorted(by); rng.shuffle(names)
        take, rest = [], []
        for i, c in enumerate(names):
            k = n // len(names) + (i < n % len(names))
            rows = rng.sample(by[c], len(by[c])); take += rows[:k]; rest += rows[k:]
        short = n - len(take)
        if short > 0:
            rng.shuffle(rest); take += rest[:short]
            notes.append(f"{kind}: {short} questions moved to other generator x arm cells" if len(take) == n
                         else f"{kind}: only {len(take)} of {n} questions exist, all taken")
        out += take
    rng.shuffle(out)
    return out, notes


def data_uri(img: Path) -> str:
    from PIL import Image
    buf = io.BytesIO(); Image.open(img).convert("RGB").save(buf, "JPEG", quality=92)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def cmd_sample(a) -> int:
    metrics, out = Path(a.metrics), folder(a.metrics)
    if (out / "sample.json").exists():
        print(f"{out / 'sample.json'} exists: the sample is drawn once"); return 1
    rows, notes = draw(_json(metrics / "raw_judge.json"))
    out.mkdir(parents=True, exist_ok=True)
    sid = hashlib.sha1("\n".join(q["label_key"] for q in rows).encode()).hexdigest()[:12]
    images = {q["label_key"].split("|")[0]: metrics / "_blind" / Path(q["img"].replace("\\", "/")).name for q in rows}
    # the opaque number is the only link between the page and sample.json
    page = {"id": sid, "items": [{"img": q["label_key"].split("|")[0], "q": prompt_for(q["kind"], q["text"])} for q in rows]}
    img_js = ",\n".join(f"{json.dumps(h)}:{json.dumps(data_uri(f))}" for h, f in images.items())
    html = HTML.replace("__PAGE__", json.dumps(page, ensure_ascii=False).replace("</", "<\\/")).replace("__IMAGES__", img_js)
    (out / "label.html").write_text(html, encoding="utf-8")
    _write(out / "sample.json", {"id": sid, "seed": SEED, "notes": notes, "items": [{"key": q["label_key"], "kind": q["kind"]} for q in rows]})
    print(f"{len(rows)} questions on {len(images)} images -> {out / 'label.html'} ({(out / 'label.html').stat().st_size / 1e6:.0f} MB)")
    for n in notes:
        print("NOTE", n)
    return 0


def agreement(pairs: list[tuple[bool, bool]]) -> dict:
    """pairs of (hand says YES, judge says YES). kappa is None when chance agreement is 1 (one constant answer)."""
    n = len(pairs)
    if not n:
        return {"n": 0, "agree": None, "kappa": None}
    po = sum(h == j for h, j in pairs) / n
    ph, pj = sum(h for h, _ in pairs) / n, sum(j for _, j in pairs) / n
    pe = ph * pj + (1 - ph) * (1 - pj)
    return {"n": n, "agree": po, "kappa": None if pe == 1 else (po - pe) / (1 - pe),
            "hand_yes": ph, "judge_yes": pj}


def compare(metrics: Path, labels: Path | None = None) -> dict:
    """Agreement per question kind and the pass/fail of the gate. ValueError if the labels are incomplete or belong to another sample."""
    out = folder(metrics); s = _json(out / "sample.json"); lab = _json(labels or out / "labels.json")
    if lab.get("id") != s["id"]:
        raise ValueError(f"labels belong to sample {lab.get('id')}, not {s['id']}")
    ans = {int(k): v for k, v in lab["labels"].items()}
    missing = [i for i in range(len(s["items"])) if ans.get(i) not in Y]
    if missing:
        raise ValueError(f"{len(missing)} of {len(s['items'])} questions have no label")
    judge = {q["label_key"]: q["y"] for q in _json(Path(metrics) / "raw_judge.json")}
    by = defaultdict(list)
    for i, it in enumerate(s["items"]):
        by[it["kind"]].append((ans[i] == "YES", judge[it["key"]] == Y["YES"]))
    gate = agreement([p for k in GATE_KINDS for p in by[k]])
    ok = gate["kappa"] is not None and gate["agree"] >= MIN_AGREE and gate["kappa"] >= MIN_KAPPA
    return {"id": s["id"], "pass": ok, "gate": gate, "kinds": {k: agreement(by[k]) for k in QUOTA}, "notes": s["notes"],
            "min_agree": MIN_AGREE, "min_kappa": MIN_KAPPA}


def table(r: dict) -> str:
    f = lambda x: "–" if x is None else f"{x:.2f}"  # noqa: E731
    row = lambda name, d: f"| {name} | {d['n']} | {f(d['agree'])} | {f(d['kappa'])} | {f(d.get('hand_yes'))} | {f(d.get('judge_yes'))} |\n"  # noqa: E731
    return ("| loại câu | n | tỉ lệ khớp | κ | tay YES | judge YES |\n|---|---:|---:|---:|---:|---:|\n" + "".join(row(k, d) for k, d in r["kinds"].items())
            + row("**cue + quan hệ (cổng)**", r["gate"]) + "".join(f"\n- {n}" for n in r["notes"])
            + f"\nJudge **{'DÙNG ĐƯỢC' if r['pass'] else 'KHÔNG ĐẠT'}** (cần khớp ≥ {r['min_agree']:.2f} và κ ≥ {r['min_kappa']:.2f}).\n")


def cmd_compare(a) -> int:
    try:
        r = compare(Path(a.metrics), Path(a.labels) if a.labels else None)
    except (ValueError, FileNotFoundError) as e:
        print("CANNOT COMPARE:", e); return 2
    _write(folder(a.metrics) / "judge_check.json", r); print(table(r))
    return 0 if r["pass"] else 1


HTML = r"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Chấm tay</title><style>
*{box-sizing:border-box}body{margin:0;background:#f6f6f4;color:#1d1d1b;font:16px/1.5 system-ui,"Segoe UI",sans-serif}
header{display:flex;flex-wrap:wrap;gap:10px;align-items:center;background:#fff;border-bottom:1px solid #ddd;padding:8px 16px}
#prog{font-variant-numeric:tabular-nums;font-weight:600}header span.r{margin-left:auto}
main{display:flex;flex-wrap:wrap;gap:20px;padding:16px;justify-content:center}
img{width:min(80vh,100%);max-width:1024px;height:auto;object-fit:contain;background:#eee;cursor:zoom-in}
img.full{width:1024px;max-width:none;cursor:zoom-out}
section{flex:1 1 320px;max-width:460px}#q{white-space:pre-wrap;font-size:18px;background:#fff;border:1px solid #ddd;border-radius:8px;padding:14px}
button{font:inherit;padding:6px 14px;border:1px solid #bbb;border-radius:8px;background:#fff;cursor:pointer}
.ans button{flex:1;padding:14px 6px}.ans{display:flex;gap:8px;margin:14px 0}.ans button.on{background:#2f6f4f;color:#fff;border-color:#2f6f4f}
small{color:#666}</style></head><body>
<header><b>Chấm tay judge</b><span id="prog"></span><button id="next0">Câu chưa chấm kế tiếp</button>
<span class="r"><button id="exp">Xuất JSON</button> <label><button id="impb">Nạp JSON</button><input id="imp" type="file" accept=".json" hidden></label></span></header>
<main><img id="im" alt="ảnh cần chấm"><section><div id="q"></div>
<div class="ans"><button data-a="YES">YES (Y)</button><button data-a="PARTIAL">PARTIAL (P)</button><button data-a="NO">NO (N)</button></div>
<button id="prev">← Trước</button> <button id="next">Sau →</button>
<p><small>Chỉ dựa vào ảnh và câu hỏi. Chấm xong tự sang câu kế; ← → để xem lại và sửa. Bấm vào ảnh để phóng to.
Tiến độ tự lưu trong trình duyệt này; thỉnh thoảng bấm "Xuất JSON" để có bản sao. Xong hết thì lưu file thành <code>labels.json</code> cạnh trang này.</small></p></section></main>
<script>
const PAGE=__PAGE__;const IMAGES={__IMAGES__};
const $=s=>document.querySelector(s),KEY="judge_check_"+PAGE.id,N=PAGE.items.length;
let L={};try{L=JSON.parse(localStorage.getItem(KEY))||{}}catch(e){}
let i=0;
const done=()=>Object.keys(L).length;
const open0=from=>{for(let k=0;k<N;k++){const j=(from+k)%N;if(!L[j])return j}return -1};
function save(){try{localStorage.setItem(KEY,JSON.stringify(L))}catch(e){alert("Không tự lưu được, hãy xuất JSON thường xuyên")}}
function show(){const it=PAGE.items[i];$("#im").src=IMAGES[it.img];$("#im").className="";$("#q").textContent=it.q;
 $("#prog").textContent=`Câu ${i+1}/${N} · đã chấm ${done()}/${N}`;
 document.querySelectorAll(".ans button").forEach(b=>b.classList.toggle("on",L[i]===b.dataset.a))}
function go(j){i=Math.max(0,Math.min(N-1,j));show()}
function answer(a){L[i]=a;save();if(done()===N){show();$("#prog").textContent+=" · XONG, hãy xuất JSON"}else go(i+1<N?i+1:open0(0))}
document.querySelectorAll(".ans button").forEach(b=>b.onclick=()=>answer(b.dataset.a));
$("#prev").onclick=()=>go(i-1);$("#next").onclick=()=>go(i+1);$("#im").onclick=()=>$("#im").classList.toggle("full");
$("#next0").onclick=()=>{const j=open0(i);if(j>=0)go(j)};
document.addEventListener("keydown",e=>{if(e.ctrlKey||e.metaKey||e.altKey||e.repeat)return;const a={y:"YES",p:"PARTIAL",n:"NO"}[e.key.toLowerCase()];
 if(a)answer(a);else if(e.key==="ArrowLeft")go(i-1);else if(e.key==="ArrowRight")go(i+1)});
$("#exp").onclick=()=>{const b=new Blob([JSON.stringify({id:PAGE.id,exported_at:new Date().toISOString(),labels:L},null,1)],{type:"application/json"});
 const u=document.createElement("a");u.href=URL.createObjectURL(b);u.download="labels.json";u.click()};
$("#impb").onclick=()=>$("#imp").click();
$("#imp").onchange=async e=>{try{const d=JSON.parse(await e.target.files[0].text());if(d.id!==PAGE.id)return alert("File này thuộc mẫu khác");L=d.labels;save();show()}catch(x){alert("Không đọc được file")}e.target.value=""};
const s=open0(0);go(s<0?0:s);
</script></body></html>
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("sample", "compare"):
        p = sub.add_parser(name); p.add_argument("--metrics", default="runs/p1/metrics_multi", help="output folder of eval_multi.py score")
        if name == "compare":
            p.add_argument("--labels", help="default: judge_check/labels.json next to the metrics folder")
    a = ap.parse_args(argv)
    return {"sample": cmd_sample, "compare": cmd_compare}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
