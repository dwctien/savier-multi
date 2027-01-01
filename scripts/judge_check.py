"""Hand labels for a stratified sample of judge questions, and the agreement between them and the judge (P1-pilot protocol,
"Kiểm judge"), then the confirmation by eye of the entities that got worse ("Xác nhận hồi quy"). No page shows an arm or a score.

    python -X utf8 scripts/judge_check.py sample  --metrics runs/p1/metrics_multi     # -> <metrics>/../judge_check/{sample.json,label.html}
    # open label.html in Edge/Chrome, answer all questions (Y / P / N), export, save as judge_check/labels.json
    python -X utf8 scripts/judge_check.py compare --metrics runs/p1/metrics_multi     # -> judge_check/judge_check.json
    python -X utf8 scripts/judge_check.py pairs-sample  --metrics runs/p1/metrics_multi   # needs complete labels.json -> pairs.html
    # answer (left / right / space), export, save as judge_check/pairs_labels.json
    python -X utf8 scripts/judge_check.py pairs-compare --metrics runs/p1/metrics_multi   # -> pairs_check.json

Sample: 100 cue, 60 relation (binding + spatial), 40 presence, 30 confusable, 10 leak questions, spread evenly over
generator x arm, fixed seed. The page holds the images (JPEG, inlined) and exactly the question the judge got; it holds no arm,
generator, seed, prompt or judge answer. YES is compared with "not YES". The judge is usable when, on the 160 cue + relation
questions, agreement >= 0.80 and Cohen's kappa >= 0.40.
Pairs: per generator at most 30 regressions (entity passes in I0, fails in I1, same seed) and 10 controls (passes in both), mixed;
the I0 image is left or right at random. pairs.json holds the key, so do not open it before the labels are done.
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

from savier_m import contracts as C  # noqa: E402
from savier_m.judge import Y, prompt_for  # noqa: E402

SEED = 20261231
QUOTA = {"cue": 100, "relation": 60, "presence": 40, "confusable": 30, "leak": 10}
PAIR_QUOTA = {"regression": 30, "control": 10}                 # per generator, at most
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


def blind_image(metrics: Path, img: str) -> Path:
    return metrics / "_blind" / Path(img.replace("\\", "/")).name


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
    items = [([blind_image(metrics, q["img"])], prompt_for(q["kind"], q["text"])) for q in rows]
    write_page(out / "label.html", ONE, sid, items)
    _write(out / "sample.json", {"id": sid, "seed": SEED, "notes": notes, "items": [{"key": q["label_key"], "kind": q["kind"]} for q in rows]})
    print(f"{len(rows)} questions -> {out / 'label.html'} ({(out / 'label.html').stat().st_size / 1e6:.0f} MB)")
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


def compare(metrics: Path, labels: Path | None = None, judge: dict[str, float] | None = None) -> dict:
    """Agreement per question kind and the pass/fail of the gate. judge: label key -> score of another judge (default: the answers
    in raw_judge.json). ValueError if the labels are incomplete or belong to another sample."""
    out = folder(metrics); s = _json(out / "sample.json"); lab = _json(labels or out / "labels.json")
    if lab.get("id") != s["id"]:
        raise ValueError(f"labels belong to sample {lab.get('id')}, not {s['id']}")
    ans = {int(k): v for k, v in lab["labels"].items()}
    missing = [i for i in range(len(s["items"])) if ans.get(i) not in Y]
    if missing:
        raise ValueError(f"{len(missing)} of {len(s['items'])} questions have no label")
    if judge is None:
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


# ------------------------------------------------------------------------------------------------ regression pairs
def pair_cases(metrics: Path) -> dict[str, str]:
    """"generator|pid|seed|eid" -> "regression" (passes in I0, fails in I1, same seed) or "control" (passes in both); direct entities."""
    per = _json(Path(metrics) / "metrics_multi.json")["per_image"]; out = {}
    for r in per.values():
        i1 = per.get(f"{r['run']}|{r['pid']}|I1|{r['seed']}")
        if r["arm"] != "I0" or i1 is None:
            continue
        for eid, e in r["entities"].items():
            if e["evaluable"] == "direct" and e["pass"]:
                out[f"{r['run']}|{r['pid']}|{r['seed']}|{eid}"] = "control" if i1["entities"][eid]["pass"] else "regression"
    return out


def draw_pairs(cases: dict[str, str], seed: int = SEED) -> list[dict]:
    """Up to PAIR_QUOTA cases of each kind per generator, random order, I0 on a random side."""
    rng, out = random.Random(f"{seed}|pairs"), []
    for gen in sorted({c.split("|")[0] for c in cases}):
        for kind, n in PAIR_QUOTA.items():
            pool = sorted(c for c, k in cases.items() if k == kind and c.startswith(gen + "|"))
            out += [{"case": c, "kind": kind, "i0": rng.choice(("LEFT", "RIGHT"))} for c in rng.sample(pool, min(n, len(pool)))]
    rng.shuffle(out)
    return out


def cmd_pairs_sample(a) -> int:
    metrics, out = Path(a.metrics), folder(a.metrics)
    try:
        compare(metrics, Path(a.labels) if a.labels else None)
    except (ValueError, FileNotFoundError) as e:
        print("REFUSED: finish the 240 judge questions first:", e); return 2
    if (out / "pairs.json").exists():
        print(f"{out / 'pairs.json'} exists: the sample is drawn once"); return 1
    cs, rows = C.load(a.contracts), draw_pairs(pair_cases(metrics))
    img = {q["key"]: q["img"] for q in _json(metrics / "raw_judge.json")}
    items = []
    for r in rows:
        gen, pid, seed, eid = r["case"].split("|"); e = next(e for e in cs[pid]["entities"] if e["eid"] == eid)
        two = [blind_image(metrics, img[f"{gen}|{pid}|{arm}|{seed}"]) for arm in ("I0", "I1")]
        cues = "".join(f"\n• {c['statement']}" for c in e["required"] if c["scoring"] == "required")     # the cues that decide pass / fail
        items.append((two if r["i0"] == "LEFT" else two[::-1], f"{e['name_vi']}{cues}"))
    sid = hashlib.sha1("\n".join(r["case"] + r["i0"] for r in rows).encode()).hexdigest()[:12]
    write_page(out / "pairs.html", TWO, sid, items)
    _write(out / "pairs.json", {"id": sid, "seed": SEED, "items": rows})
    print(f"page written -> {out / 'pairs.html'}")                 # no counts: they would show how many entities got worse
    return 0


def pairs_compare(metrics: Path, labels: Path | None = None) -> dict:
    """Per generator: share of cases where the hand choice is the I0 image (a tie is not a choice of I0). None when there is no case."""
    out = folder(metrics); s = _json(out / "pairs.json"); lab = _json(labels or out / "pairs_labels.json")
    if lab.get("id") != s["id"]:
        raise ValueError(f"labels belong to sample {lab.get('id')}, not {s['id']}")
    now = pair_cases(metrics)
    if any(now.get(r["case"]) != r["kind"] for r in s["items"]):
        raise ValueError("the scores changed after the pairs were drawn")
    ans = {int(k): v for k, v in lab["labels"].items()}
    missing = [i for i in range(len(s["items"])) if ans.get(i) not in ("LEFT", "RIGHT", "TIE")]
    if missing:
        raise ValueError(f"{len(missing)} of {len(s['items'])} pairs have no label")
    res = {}
    for gen in sorted({k.split("|")[0] for k in _json(Path(metrics) / "metrics_multi.json")["per_image"]}):
        hit = {k: [ans[i] == r["i0"] for i, r in enumerate(s["items"]) if r["kind"] == k and r["case"].startswith(gen + "|")] for k in PAIR_QUOTA}
        res[gen] = {k: {"n": len(v), "i0": sum(v) / len(v) if v else None} for k, v in hit.items()}
    return {"id": s["id"], "generators": res}


def cmd_pairs_compare(a) -> int:
    try:
        r = pairs_compare(Path(a.metrics), Path(a.labels) if a.labels else None)
    except (ValueError, FileNotFoundError) as e:
        print("CANNOT COMPARE:", e); return 2
    _write(folder(a.metrics) / "pairs_check.json", r)
    f = lambda d: "–" if d["i0"] is None else f"{d['i0']:.2f} (n = {d['n']})"  # noqa: E731
    print("| generator | chọn I0 ở ca hồi quy | chọn I0 ở đối chứng |\n|---|---:|---:|")
    for g, d in r["generators"].items():
        print(f"| {g} | {f(d['regression'])} | {f(d['control'])} |")
    return 0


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
.two{display:flex;gap:16px;justify-content:center;width:100%}.two figure{margin:0;flex:0 1 72vh;min-width:0}.two img{width:100%}.two img.full{width:1024px}
.two figcaption{text-align:center;font-weight:600}
section{flex:1 1 320px;max-width:460px}.two+section{max-width:900px}#q{white-space:pre-wrap;font-size:18px;background:#fff;border:1px solid #ddd;border-radius:8px;padding:14px}
button{font:inherit;padding:6px 14px;border:1px solid #bbb;border-radius:8px;background:#fff;cursor:pointer}
.ans button{flex:1;padding:14px 6px}.ans{display:flex;gap:8px;margin:14px 0}.ans button.on{background:#2f6f4f;color:#fff;border-color:#2f6f4f}
small{color:#666}</style></head><body>
<header><b>Chấm tay</b><span id="prog"></span><button id="next0">Câu chưa chấm kế tiếp</button>
<span class="r"><button id="exp">Xuất JSON</button> <button id="impb">Nạp JSON</button><input id="imp" type="file" accept=".json" hidden></span></header>
<main>__MAIN__
<button id="prev">Câu trước</button> <button id="next">Câu sau</button>
<p><small>__HELP__ Chấm xong tự sang câu kế. Bấm vào ảnh để phóng to.
Tiến độ tự lưu trong trình duyệt này; thỉnh thoảng bấm "Xuất JSON" để có bản sao. Xong hết thì lưu file thành <code>__FILE__</code> cạnh trang này.</small></p></section></main>
<script>
const PAGE=__PAGE__;const IMAGES={__IMAGES__};const KEYS=__KEYS__;
const $=s=>document.querySelector(s),KEY="judge_check_"+PAGE.id,N=PAGE.items.length;
let L={};try{L=JSON.parse(localStorage.getItem(KEY))||{}}catch(e){}
let i=0;
const done=()=>Object.keys(L).length;
const open0=from=>{for(let k=0;k<N;k++){const j=(from+k)%N;if(!L[j])return j}return -1};
function save(){try{localStorage.setItem(KEY,JSON.stringify(L))}catch(e){alert("Không tự lưu được, hãy xuất JSON thường xuyên")}}
function show(){if(!N){$("#prog").textContent="Không có câu nào, hãy xuất JSON";return}
 const it=PAGE.items[i];document.querySelectorAll("main img").forEach((m,k)=>{m.src=IMAGES[it.img[k]];m.className=""});$("#q").textContent=it.q;
 $("#prog").textContent=`Câu ${i+1}/${N} · đã chấm ${done()}/${N}`+(done()===N?" · XONG, hãy xuất JSON":"");
 document.querySelectorAll(".ans button").forEach(b=>b.classList.toggle("on",L[i]===b.dataset.a))}
function go(j){i=Math.max(0,Math.min(N-1,j));show()}
function answer(a){if(!N)return;L[i]=a;save();done()===N?show():go(i+1<N?i+1:open0(0))}
document.querySelectorAll(".ans button").forEach(b=>b.onclick=()=>answer(b.dataset.a));
$("#prev").onclick=()=>go(i-1);$("#next").onclick=()=>go(i+1);document.querySelectorAll("main img").forEach(m=>m.onclick=()=>m.classList.toggle("full"));
$("#next0").onclick=()=>{const j=open0(i);if(j>=0)go(j)};
document.addEventListener("click",()=>document.activeElement.blur());   // else the space bar would press the last button again
document.addEventListener("keydown",e=>{if(e.ctrlKey||e.metaKey||e.altKey)return;const k=e.key.toLowerCase(),a=KEYS[k];
 if(!a)return;e.preventDefault();if(e.repeat)return;
 if(a==="prev")go(i-1);else if(a==="next")go(i+1);else answer(a)});
const exported=()=>JSON.stringify({id:PAGE.id,exported_at:new Date().toISOString(),labels:L},null,1);
$("#exp").onclick=()=>{const b=new Blob([exported()],{type:"application/json"});
 const u=document.createElement("a");u.href=URL.createObjectURL(b);u.download="__FILE__";u.click()};
$("#impb").onclick=()=>$("#imp").click();
$("#imp").onchange=async e=>{try{const d=JSON.parse(await e.target.files[0].text());if(d.id!==PAGE.id)alert("File này thuộc mẫu khác");
 else if(!done()||confirm(`Thay ${done()} câu đang có bằng ${Object.keys(d.labels).length} câu trong file?`)){L=d.labels;save();show()}}catch(x){alert("Không đọc được file")}e.target.value=""};
const s=open0(0);go(s<0?0:s);
</script></body></html>
"""

ONE = {"MAIN": """<img alt="ảnh cần chấm"><section><div id="q"></div>
<div class="ans"><button data-a="YES">YES (Y)</button><button data-a="PARTIAL">PARTIAL (P)</button><button data-a="NO">NO (N)</button></div>""",
       "HELP": "Chỉ dựa vào ảnh và câu hỏi. Phím Y / P / N để trả lời, ← → để xem lại và sửa.", "FILE": "labels.json",
       "KEYS": json.dumps({"y": "YES", "p": "PARTIAL", "n": "NO", "arrowleft": "prev", "arrowright": "next"})}
TWO = {"MAIN": """<div class="two"><figure><img alt="ảnh trái"><figcaption>Trái</figcaption></figure><figure><img alt="ảnh phải"><figcaption>Phải</figcaption></figure></div><section><div id="q"></div>
<div class="ans"><button data-a="LEFT">Trái (←)</button><button data-a="TIE">Ngang nhau (phím cách)</button><button data-a="RIGHT">Phải (→)</button></div>""",
       "HELP": "Ảnh nào thể hiện thực thể đúng hơn theo các đặc điểm đã nêu? Phím ← / → / phím cách để trả lời, ↑ ↓ để xem lại và sửa.", "FILE": "pairs_labels.json",
       "KEYS": json.dumps({"arrowleft": "LEFT", "arrowright": "RIGHT", " ": "TIE", "arrowup": "prev", "arrowdown": "next"})}


def write_page(path: Path, layout: dict, sid: str, items: list[tuple[list[Path], str]]) -> None:
    """items: (images shown, text). Images get numbers in an order that says nothing about arms or pairs; metadata is dropped."""
    files = sorted({f for imgs, _ in items for f in imgs}, key=lambda f: hashlib.sha1(f"{sid}|{f.name}".encode()).hexdigest())
    num = {f: f"i{k}" for k, f in enumerate(files)}
    page = {"id": sid, "items": [{"img": [num[f] for f in imgs], "q": q} for imgs, q in items]}
    html = HTML
    for k, v in {**layout, "PAGE": json.dumps(page, ensure_ascii=False).replace("</", "<\\/"),
                 "IMAGES": ",\n".join(f"{json.dumps(n)}:{json.dumps(data_uri(f))}" for f, n in num.items())}.items():
        html = html.replace(f"__{k}__", v)
    path.write_text(html, encoding="utf-8")


COMMANDS = {"sample": cmd_sample, "compare": cmd_compare, "pairs-sample": cmd_pairs_sample, "pairs-compare": cmd_pairs_compare}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in COMMANDS:
        p = sub.add_parser(name); p.add_argument("--metrics", default="runs/p1/metrics_multi", help="output folder of eval_multi.py score")
        if name != "sample":
            p.add_argument("--labels", help="default: judge_check/labels.json next to the metrics folder (pairs-compare: pairs_labels.json)")
        if name == "pairs-sample":
            p.add_argument("--contracts", default=str(ROOT / "data/multi/contracts_v3_dev15.json"))
    a = ap.parse_args(argv)
    return COMMANDS[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
