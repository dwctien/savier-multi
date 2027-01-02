"""P2-design, phần sinh: card, action, prompt, ảnh tham chiếu và ảnh. Thiết kế: research/experiments/P2-design/protocol.md.

Module này KHÔNG đọc contract hay điểm của judge (phần chấm ở savier_m/p2_eval.py). Từ vòng chọn, nó chỉ đọc tên biến thể được chọn
trong select1.json và select2.json.

runs/p2/
  ids.json                         prompt được chạy, prompt bị bỏ và lý do
  culture_trip/                    expansion của từng prompt (C008, C019 là bản chạy lại)
  from_p1/                         I0 và câu trả lời judge lấy lại từ P1-pilot, kèm manifest sha256
  base/{backend}_s{seed}/          A, I0, refs_only, I1 của C008, C019 (run_staged)
  cards/<pid>.json                 một lần cho mỗi prompt
  units/{backend}_s{seed}/<pid>.json   báo cáo I0, điểm cue, action, ba P1
  refs/                            ảnh tham chiếu đã xử lý
  images/{backend}_s{seed}/<pid>/<arm>.png + <arm>.json
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from savier.agents import Transcript
from savier.pipeline import culture_trip_prompt, reference_images
from savier_m import agents_m as A
from savier_m.staged import MAX_ERROR_SHARE, _read, _write, llm_flags, stale_expansions, t5_tokens

SEEDS = {"sdxl": (5000, 5001, 5002), "flux": (5000, 5001)}
T_ARMS = {"T-full": "full", "T-short": "short", "T-none": "none"}
T_DEFAULT = "T-short"
R_ARMS = {"sdxl": ("R-a", "R-b", "R-c"), "flux": ("R-a", "R-b", "R-d")}          # chọn được; R-none chỉ báo cáo
R_DEFAULT = {"sdxl": "R-c", "flux": "R-d"}
CTRIP_CONFIG = {"model": "qwen2.5:14b", "threshold": 40, "search_backend": "wikipedia_only"}     # như 98 file đã có
SIDE = 1024


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def units(ids: list[str], backends=("sdxl", "flux")):
    return [(b, s, pid) for b in backends for s in SEEDS[b] for pid in ids]


def run_ids(out: Path) -> list[str]:
    return _read(Path(out) / "ids.json")["ids"]


# ====================================================================== expansion
def collect_expansions(out: Path, prompts: dict, ids: list[str], old_dir: Path, new_dir: Path, log=print) -> dict:
    """Gộp expansion cũ còn đúng câu và bản chạy lại vào out/culture_trip. Bản chạy lại hỏng thì bỏ MỌI prompt phải chạy lại
    (protocol: làm với các prompt còn lại)."""
    dst = out / "culture_trip"; dst.mkdir(parents=True, exist_ok=True)
    redo, why = stale_expansions(prompts, ids, old_dir), {}
    for pid in redo:
        f = Path(new_dir) / f"{pid}.json"
        if not f.exists(): why[pid] = "không có expansion mới"; continue
        d = _read(f)
        diff = {k: d.get(k) for k, v in CTRIP_CONFIG.items() if d.get(k) != v}
        if stale_expansions(prompts, [pid], new_dir): why[pid] = "expansion mới không ứng với câu hiện tại"
        elif diff: why[pid] = f"cấu hình khác bộ cũ: {diff}"
        elif any(s.get("error") for s in d.get("per_step") or []): why[pid] = "có bước lỗi"
        elif " ".join(str(d.get("refined_prompt", "")).split()) in ("", prompts[pid]["text_en"].strip()): why[pid] = "expansion rỗng"
    dropped = {p: why.get(p, "bỏ cùng prompt kia") for p in redo} if why else {}
    res = {"ids": [p for p in ids if p not in dropped], "rerun": [] if why else redo, "dropped": dropped}
    f = out / "ids.json"
    if f.exists() and _read(f) != res and (out / "cards").exists():
        raise SystemExit(f"{f} would change after the agents have run: {_read(f)} -> {res}")
    for pid in res["ids"]:
        shutil.copyfile((Path(new_dir) if pid in redo else Path(old_dir)) / f"{pid}.json", dst / f"{pid}.json")
    _write(f, res)
    log(f"{len(res['ids'])} prompts · rerun {res['rerun']} · dropped {dropped}")
    return res


def prompts_of(out: Path, prompts: dict, pid: str) -> tuple[str, str]:
    """(P0, P_ct) như savier.pipeline.run()."""
    p0 = prompts[pid]["text_en"].strip(); p_ct = culture_trip_prompt(out / "culture_trip", pid) or p0
    return p0, p_ct if p_ct.startswith(p0) else f"{p0} {p_ct}"


def i0_path(out: Path, backend: str, seed: int, pid: str) -> Path:
    """I0 lấy lại từ P1-pilot, hoặc mới sinh cho prompt đổi câu. Kiểm sha256 của ảnh lấy lại."""
    man = _read(out / "from_p1/manifest.json")["units"].get(f"{backend}|{pid}|{seed}")
    if man is None:
        return out / f"base/{backend}_s{seed}/{pid}/I0.png"
    p = out / f"from_p1/{backend}_s{seed}/{pid}/I0.png"
    if sha(p) != man["sha256"]["I0"]:
        raise ValueError(f"{p}: sha256 differs from the manifest")
    return p


# ====================================================================== llm
def stage_llm(llm, out: Path, prompts: dict, wiki: dict, pages: dict, t5=None, log=print) -> None:
    """Card một lần cho mỗi prompt; báo cáo, điểm cue, action và ba P1 cho từng (prompt, generator, seed)."""
    ids = run_ids(out); (out / "cards").mkdir(exist_ok=True)
    for pid in ids:
        f = out / f"cards/{pid}.json"
        if f.exists(): continue
        log(f"\n===== [cards] {pid} · {prompts[pid]['text_vi']} =====")
        tr = Transcript(); p0, _ = prompts_of(out, prompts, pid)
        cards = A.curator_m(llm, tr, pid, prompts[pid]["text_vi"], p0, prompts[pid]["entities"], wiki.get(pid, []),
                            {e: x.get("url") for e, x in pages[pid].items()}, log)
        _write(f, {"cards": cards, "llm_flags": llm_flags(tr.rows), "transcript": tr.rows})
    for b, s, pid in units(ids):
        f = out / f"units/{b}_s{s}/{pid}.json"; f.parent.mkdir(parents=True, exist_ok=True)
        if f.exists(): continue
        log(f"\n===== [llm] {b} s{s} {pid} =====")
        c = _read(out / f"cards/{pid}.json"); cards = c["cards"]; tr = Transcript()
        p0, p_ct = prompts_of(out, prompts, pid); expansion = p_ct[len(p0):].strip()
        rec = (_read(out / "from_p1/manifest.json")["units"].get(f"{b}|{pid}|{s}") or
               _read(out / f"base/{b}_s{s}/{pid}/stage0.json"))
        if (rec["P0"], rec["P_ct"]) != (p0, p_ct):
            raise ValueError(f"{b} s{s} {pid}: I0 was made from another prompt")
        i0 = str(i0_path(out, b, s, pid))
        report = A.blind_report(llm, tr, pid, i0, log)
        cues = A.score_cues(llm, tr, pid, i0, cards, log)
        gap = A.refiner_m(llm, tr, pid, p0, expansion, cards, report, cues, i0, log)
        p1 = {arm: A.build_P1_m(p0, expansion, gap["repair_actions"], gap["keep_sentences"], gap["drop_phrases"], mode) for arm, mode in T_ARMS.items()}
        texts = [a["text"] for a in gap["repair_actions"]]
        _write(f, {"prompt_id": pid, "backend": b, "seed": s, "P0": p0, "P_ct": p_ct, "P1": p1, "report_I0": report, "cue_scores": cues, "gap": gap,
                   **({"t5": {arm: t5_tokens(t5, x, texts) for arm, x in p1.items()}} if t5 and b == "flux" else {}),
                   "llm_flags": c["llm_flags"] + llm_flags(tr.rows), "transcript": tr.rows})


def load_units(out: Path) -> dict[tuple, dict]:
    return {(b, s, pid): _read(out / f"units/{b}_s{s}/{pid}.json") for b, s, pid in units(run_ids(out))}


def check_llm(out: Path) -> list[str]:
    """Điều kiện kỹ thuật của protocol, kiểm trước khi sinh ảnh."""
    us, bad = load_units(out), []
    err = [f"{b}_s{s}/{p}" for (b, s, p), u in us.items() if any(f["flag"] == "_error" for f in u["llm_flags"])]
    if len(err) > MAX_ERROR_SHARE * len(us):
        bad.append(f"{len(err)}/{len(us)} units have an agent _error: {' '.join(err)}")
    for (b, s, p), u in us.items():
        if b != "flux": continue
        if "t5" not in u: bad.append(f"flux_s{s}/{p}: T5 length was not measured"); continue
        bad += [f"flux_s{s}/{p} {arm}: actions cut {u['t5'][arm]['actions_cut']}" for arm in ("T-short", "T-none") if u["t5"][arm]["actions_cut"]]
    return bad


def llm_report(out: Path, show=("C005", "C039", "C042")) -> str:
    """DỪNG 2: số liệu của chuỗi agent, và card, action, P1 của vài prompt để người đọc."""
    ids, us = run_ids(out), load_units(out)
    cards = {p: _read(out / f"cards/{p}.json")["cards"] for p in ids}; ev = [(p, c) for p in ids for c in cards[p]["evidence"]]
    err = sum(any(f["flag"] == "_error" for f in u["llm_flags"]) for u in us.values())
    L = ["# P2-design, sau bước llm\n", f"- Prompt: {len(ids)} · unit: {len(us)} · unit có `_error`: {err}"]
    L.append(f"- Evidence Card: {len(ev)} · không có đoạn văn: {sum(c['source'] == 'none' for _, c in ev)} · không còn cue nào: {sum(not c['identity_cues'] for _, c in ev)}")
    why = [d["why"] for _, c in ev for d in c["dropped"]]
    L.append(f"- Cue và mô tả phân biệt bị loại: {len(why)}" + "".join(f"\n  - {w}: {why.count(w)}" for w in dict.fromkeys(why)))
    for b in SEEDS:
        sel = [u for (x, _, _), u in us.items() if x == b]; n = [len(u["gap"]["repair_actions"]) for u in sel]
        L.append(f"- {b}: action mỗi unit {sum(n) / len(n):.2f} (0 action: {n.count(0)}) · câu giữ mỗi unit {sum(len(u['gap']['keep_sentences']) for u in sel) / len(sel):.2f}")
    for arm in T_ARMS:
        t = [u["t5"][arm] for u in us.values() if "t5" in u]
        if t: L.append(f"- T5 {arm}: dài nhất {max(x['tokens'] for x in t)} / 512 · action bị cắt {sum(len(x['actions_cut']) for x in t)}")
    L += [f"- KHÔNG ĐẠT: {x}" for x in check_llm(out)]
    for p in (p for p in show if p in ids):
        L.append(f"\n## {p}\n\n```json\n{json.dumps(cards[p], ensure_ascii=False, indent=1)}\n```")
        for b in SEEDS:
            u = us[(b, SEEDS[b][0], p)]
            L.append(f"\n### {p} · {b} · seed {SEEDS[b][0]}\n")
            L += [f"- cue `{c['text']}`: {c['score']}" for c in u["cue_scores"]]
            L += [f"- action ({a['type']}, {a['entity'] or 'cảnh'}, từ {a['from']}): {a['text']}" for a in u["gap"]["repair_actions"]]
            L += [f"\n**{arm}**\n\n```\n{x}\n```" for arm, x in u["P1"].items()]
    return "\n".join(L) + "\n"


# ====================================================================== ảnh tham chiếu
def crop_square(src: Path, box: list[int] | None, dst: Path) -> Path:
    """Cắt theo khung (nếu có) rồi co về vuông SIDE x SIDE. Không sửa ảnh gốc."""
    from PIL import Image
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(src) as im:
            im = im.convert("RGB")
            (im.crop(tuple(box)) if box else im).resize((SIDE, SIDE)).save(dst)
    return dst


def entity_photo(pid: str, entity: str, ref_map: dict) -> str | None:
    """Ảnh có số nhỏ nhất chứa thực thể."""
    return next((f for f in sorted(ref_map[pid]["images"]) if entity in ref_map[pid]["images"][f]), None)


def weakest_entity(entities: list[str], cue_scores: list[dict], has_photo) -> str | None:
    """Thực thể có điểm cue thấp nhất trên I0 (lấy cue thấp nhất của mỗi thực thể; hòa thì theo thứ tự trong prompt).
    Bỏ qua cue không chấm được và thực thể không có ảnh."""
    low = {}
    for c in cue_scores:
        if c["score"] is not None and has_photo(c["entity"]): low[c["entity"]] = min(c["score"], low.get(c["entity"], 99))
    return min((e for e in entities if e in low), key=low.get, default=None)


def refs_for(arm: str, backend: str, pid: str, entities: list[str], cue_scores: list[dict], refs_dir: Path, ref_map: dict, crops: dict, out: Path):
    """(đường dẫn ảnh, square, ghi chú) của một biến thể."""
    sel = Path(refs_dir) / "selected" / pid
    first = reference_images(refs_dir, pid)
    if arm == "R-none": return [], False, ""
    if arm == "R-a": return first[:1] if backend == "flux" else first, False, ""
    if arm == "R-b":
        c = crops[pid]; return [str(crop_square(sel / c["file"], c["box"], out / f"refs/R-b/{pid}.png"))], True, c["file"]
    if arm == "R-c":
        fs = list(dict.fromkeys(f for f in (entity_photo(pid, e, ref_map) for e in entities) if f))
        return [str(crop_square(sel / f, None, out / f"refs/whole/{pid}_{Path(f).stem}.png")) for f in fs], True, " ".join(fs)
    if arm == "R-d":          # FluxGen co cả ảnh về vuông, nên đưa thẳng ảnh gốc
        e = weakest_entity(entities, cue_scores, lambda x: entity_photo(pid, x, ref_map))
        return ([str(sel / entity_photo(pid, e, ref_map))], False, e) if e else (first[:1], False, "không có điểm cue: dùng ảnh đầu")
    raise ValueError(arm)


# ====================================================================== sinh ảnh
def make_image(gen, out: Path, backend: str, seed: int, pid: str, arm: str, prompt: str, refs: list[str], square: bool, note: str = "") -> dict:
    """Một ảnh và file đi kèm. Chạy lại thì bỏ qua; cùng prompt và cùng ảnh tham chiếu trong một unit thì dùng lại ảnh."""
    d = out / f"images/{backend}_s{seed}/{pid}"; d.mkdir(parents=True, exist_ok=True)
    k = {"prompt": prompt, "refs": [sha(r) for r in refs]}
    f = d / f"{arm}.json"
    if f.exists():
        r = _read(f)
        if {x: r[x] for x in k} != k or sha(d / r["image"]) != r["sha256"]:
            raise ValueError(f"{f}: made from another prompt or other references, or the image changed")
        return r
    same = next((r for r in (_read(x) for x in sorted(d.glob("*.json"))) if {x: r[x] for x in k} == k), None)
    if same: image = same["image"]
    else:
        image = f"{arm}.png"; gen.generate(prompt, seed, d / image, refs=refs or None, square=square)
    r = {**k, "ref_files": [Path(x).name for x in refs], "note": note, "image": image, "reused_from": same["arm"] if same else None, "arm": arm, "sha256": sha(d / image)}
    _write(f, r)
    return r


def stage_round(gen, out: Path, backend: str, rnd: int, prompts: dict, refs_dir: Path, ref_map: dict, crops: dict, log=print) -> None:
    ids = run_ids(out)
    if rnd >= 2: text_arm = _read(out / "select1.json")["chosen"]
    if rnd == 3: ref_arm = _read(out / "select2.json")[backend]["chosen"]
    plan = {1: [(t, t, "R-a") for t in T_ARMS],
            2: [(r, text_arm, r) for r in (*R_ARMS[backend], "R-none") if r != "R-a"] if rnd == 2 else [],
            3: [("Z", "P0", ref_arm)] if rnd == 3 else []}[rnd]
    for b, s, pid in units(ids, (backend,)):
        u = _read(out / f"units/{b}_s{s}/{pid}.json")
        for arm, text, ref in plan:
            refs, square, note = refs_for(ref, b, pid, prompts[pid]["entities"], u["cue_scores"], refs_dir, ref_map, crops, out)
            r = make_image(gen, out, b, s, pid, arm, u["P0"] if text == "P0" else u["P1"][text], refs, square, note)
            log(f"[{arm}] {b} s{s} {pid}" + (f" = {r['reused_from']}" if r["reused_from"] else ""))


def image_of(out: Path, backend: str, seed: int, pid: str, arm: str) -> Path:
    """R-a là ảnh vòng 1 của bản được chọn."""
    d = out / f"images/{backend}_s{seed}/{pid}"
    return d / _read(d / f"{_read(out / 'select1.json')['chosen'] if arm == 'R-a' else arm}.json")["image"]
