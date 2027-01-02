"""P2-design, phần chấm và chọn. Chỉ module này đọc contract; phần sinh (savier_m/p2.py) không import nó.

Quy tắc chọn là hàm thuần (select_text, select_refs, decide) để test được trên số giả.
"""
from __future__ import annotations

import json
import random
import shutil
from pathlib import Path

from savier_m import contracts as C
from savier_m import metrics as M
from savier_m import p2
from savier_m.staged import _read, _write

MARGIN = 3.0
EPS = 1e-9                           # hiệu đúng 3 điểm vẫn tính là "từ 3 điểm" dù số thực làm tròn
OLD_ARMS = ("A", "I0", "refs_only", "I1")
SHOWN = ("S", "E-VCFS", "RFS", "ESR", "AllEnt", "BIND", "REL", "SCENE", "LEAK", "CCR", "presence")


# ====================================================================== lấy lại từ P1-pilot
def prepare(p1: Path, out: Path, prompts: dict, contracts: dict, ids: list[str], ct_dir: Path, log=print) -> dict:
    """Chép I0 và câu trả lời judge của các prompt không đổi câu. Chỉ đọc p1. Từ chối nếu prompt, expansion hay câu hỏi đã khác."""
    rows = json.loads((p1 / "metrics_multi/raw_judge.json").read_text(encoding="utf-8"))
    judge = _read(p1 / "metrics_multi/metrics_multi.json")["config"]["judge"]
    ans: dict[str, dict] = {}
    for r in rows: ans.setdefault(r["key"], {})[r["qid"]] = (r["kind"], r["text"], r["y"])
    man, answers = {}, {}
    for b, s, pid in p2.units(ids):
        u = _read(p1 / f"{b}_s{s}/{pid}/unit.json")
        f = Path(ct_dir) / f"{pid}.json"; p_ct = " ".join(_read(f)["refined_prompt"].split()); p0 = prompts[pid]["text_en"].strip()
        if (u["P0"], u["P_ct"]) != (p0, p_ct if p_ct.startswith(p0) else f"{p0} {p_ct}"):
            raise ValueError(f"{b} s{s} {pid}: prompt or expansion differs from P1-pilot")
        h = {}
        for arm in OLD_ARMS:
            got = ans[f"{b}|{pid}|{arm}|{s}"]; want = {q["qid"]: (q["kind"], q["text"]) for q in C.questions(contracts[pid])}
            if {q: v[:2] for q, v in got.items()} != want:
                raise ValueError(f"{b} s{s} {pid} {arm}: questions differ from the frozen contract")
            answers[f"{b}|{pid}|{arm}|{s}"] = {q: v[2] for q, v in got.items()}
            h[arm] = p2.sha(p1 / f"{b}_s{s}/{pid}/{arm}.png")
        dst = out / f"from_p1/{b}_s{s}/{pid}/I0.png"; dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists(): shutil.copyfile(p1 / f"{b}_s{s}/{pid}/I0.png", dst)
        if p2.sha(dst) != h["I0"]: raise ValueError(f"{dst}: bad copy")
        man[f"{b}|{pid}|{s}"] = {"P0": u["P0"], "P_ct": u["P_ct"], "sha256": h}
    _write(out / "from_p1/answers.json", answers)
    res = {"judge": judge, "answers_sha256": p2.sha(out / "from_p1/answers.json"), "units": man}
    _write(out / "from_p1/manifest.json", res)
    log(f"{len(man)} I0 images and {sum(map(len, answers.values()))} answers of {len(answers)} images taken from {p1.name}")
    return res


# ====================================================================== chấm
def image_paths(out: Path, arms) -> list[tuple[str, str, int, str, Path]]:
    """(arm, backend, seed, pid, ảnh). Bốn nhánh cũ: chỉ các prompt sinh lại (ảnh của prompt khác đã có câu trả lời)."""
    ids = _read(out / "ids.json"); rows = []
    for b, s, pid in p2.units(ids["ids"]):
        for arm in arms:
            if arm in OLD_ARMS:
                if pid in ids["rerun"]: rows.append((arm, b, s, pid, out / f"base/{b}_s{s}/{pid}/{arm}.png"))
            elif arm in (*p2.R_ARMS[b], "R-none", "Z", *p2.T_ARMS): rows.append((arm, b, s, pid, p2.image_of(out, b, s, pid, arm)))
    return rows


def _answers(out: Path) -> dict:
    f = out / "answers.jsonl"; d = {}
    for line in f.read_text(encoding="utf-8").splitlines() if f.exists() else []:
        try: r = json.loads(line)
        except json.JSONDecodeError: continue                     # dòng cuối bị cắt khi máy dừng
        d[(r["sha"], r["kind"], r["text"])] = r["y"]
    return d


def judge_images(make_judge, out: Path, contracts: dict, arms, log=print) -> int:
    """Hỏi mọi câu chưa có câu trả lời; ghi từng dòng nên chạy tiếp được. Judge chỉ nhận ảnh và một câu. make_judge chỉ được gọi khi còn câu."""
    have, todo = _answers(out), {}
    for _, _, _, pid, img in image_paths(out, arms):
        h = p2.sha(img)
        for q in C.questions(contracts[pid]):
            if (h, q["kind"], q["text"]) not in have: todo[(h, q["kind"], q["text"])] = str(img)
    log(f"{len(todo)} questions to ask")
    if not todo: return 0
    todo = sorted(todo.items()); random.Random(7).shuffle(todo)
    judge = make_judge(); want = _read(out / "from_p1/manifest.json")["judge"]
    if judge.name != want: raise ValueError(f"judge {judge.name}, but the reused answers are from {want}")
    f = out / "answers.jsonl"
    if f.exists() and not f.read_bytes().endswith(b"\n"):
        with f.open("a", encoding="utf-8") as w: w.write("\n")
    with f.open("a", encoding="utf-8", newline="\n") as w:
        for i, ((h, kind, text), img) in enumerate(todo):
            y, raw = judge(img, kind, text, key=f"{h[:12]}|{text}")
            w.write(json.dumps({"sha": h, "kind": kind, "text": text, "y": y, "raw": raw}, ensure_ascii=False) + "\n"); w.flush()
            if i % 200 == 0: log(f"  {i}/{len(todo)}")
    return len(todo)


def score(out: Path, contracts: dict, arms) -> dict[tuple, dict]:
    """(arm, backend, seed, pid) -> chỉ số của ảnh."""
    have, ids, res = _answers(out), _read(out / "ids.json"), {}
    for arm, b, s, pid, img in image_paths(out, arms):
        h = p2.sha(img)
        res[(arm, b, s, pid)] = {q["qid"]: have[(h, q["kind"], q["text"])] for q in C.questions(contracts[pid])}
    old = [a for a in arms if a in OLD_ARMS]
    if old:
        if p2.sha(out / "from_p1/answers.json") != _read(out / "from_p1/manifest.json")["answers_sha256"]: raise ValueError("from_p1/answers.json changed")
        prev = _read(out / "from_p1/answers.json")
        res.update({(a, b, s, pid): prev[f"{b}|{pid}|{a}|{s}"] for a in old for b, s, pid in p2.units([p for p in ids["ids"] if p not in ids["rerun"]])})
    for k, y in res.items():
        m = M.score_image(contracts[k[3]], y)
        if m["S"] is None: raise ValueError(f"{k}: no S (contract without relations or direct entities)")
        pres = [e["presence"] for e in m["entities"].values()]
        res[k] = {**m, "presence": 100 * sum(pres) / len(pres)}
    return res


def mean_over_prompts(rows: dict[tuple, dict], arm: str, backend: str, metric: str = "S") -> float | None:
    """Trung bình qua seed trong prompt, rồi qua prompt."""
    by: dict[str, list] = {}
    for (a, b, _, pid), m in rows.items():
        if (a, b) == (arm, backend) and m[metric] is not None: by.setdefault(pid, []).append(m[metric])
    return sum(sum(v) / len(v) for v in by.values()) / len(by) if by else None


# ====================================================================== quy tắc chọn (đăng ký trước)
def _pick(s: dict[str, float], default: str) -> dict:
    """Bản cao nhất chỉ thắng nếu hơn bản mặc định từ 3 điểm. s theo thứ tự của bảng trong protocol; hòa ở đầu bảng thì lấy bản đứng trước."""
    best = max(s.values()); top = [a for a in s if s[a] >= best - EPS]
    gain = best - s[default]
    chosen = top[0] if gain >= MARGIN - EPS else default
    why = (f"{chosen} hơn {default} {gain:.2f} điểm (từ {MARGIN:g})" if chosen != default else
           f"{default} cao nhất" if default in top else f"{top[0]} chỉ hơn {default} {gain:.2f} điểm (dưới {MARGIN:g}): giữ mặc định")
    return {"chosen": chosen, "why": why + (f"; hòa: {', '.join(top)}" if len(top) > 1 else ""), "S": s}


def select_text(s: dict[str, dict[str, float]]) -> dict:
    """Vòng 1. s[generator][bản] -> S; lấy trung bình của hai generator."""
    return {**_pick({a: (s["sdxl"][a] + s["flux"][a]) / 2 for a in p2.T_ARMS}, p2.T_DEFAULT), "S_by_backend": s}


def select_refs(s: dict[str, dict[str, float]]) -> dict:
    """Vòng 2, riêng từng generator. R-none không được chọn, chỉ để ghi chú."""
    out = {}
    for b in p2.R_ARMS:
        r = _pick({a: s[b][a] for a in p2.R_ARMS[b]}, p2.R_DEFAULT[b])
        r["R-none"] = s[b]["R-none"]; r["stop"] = s[b]["R-none"] >= r["S"][r["chosen"]] - EPS
        r["note"] = "ảnh không giúp ở generator này" if r["stop"] else ""
        out[b] = r
    return out


def decide(delta: dict[str, float]) -> str:
    """Vòng 3, delta = S(SAVIER-M) − S(Z)."""
    lo, hi = sorted(delta.values())
    if hi >= MARGIN - EPS and lo > -MARGIN + EPS: return "Đi tiếp"
    return "Dừng để bàn" if hi <= EPS else "Không rõ"


# ====================================================================== báo cáo
def report(out: Path, contracts: dict) -> str:
    s1, s2, ids = _read(out / "select1.json"), _read(out / "select2.json"), _read(out / "ids.json")
    arms = [*OLD_ARMS, *p2.T_ARMS, "R-a", "R-b", "R-c", "R-d", "R-none", "Z"]
    rows = score(out, contracts, arms); us = p2.load_units(out)
    f = lambda x: "–" if x is None else f"{x:.1f}"  # noqa: E731
    L = ["# P2-design: kết quả\n", f"Prompt: {len(ids['ids'])}" + (f", bỏ {ids['dropped']}" if ids["dropped"] else "") +
         ". Trung bình qua seed trong prompt, rồi qua prompt. Đây là thí nghiệm chọn thiết kế, số của bản được chọn hơi lạc quan.\n"]
    delta, table = {}, {}
    for b in p2.SEEDS:
        final = s2[b]["chosen"]
        L += [f"\n## {b}\n", "| nhánh | " + " | ".join(SHOWN) + " |", "|---|" + "---:|" * len(SHOWN)]
        for a in arms:
            v = {m: mean_over_prompts(rows, a, b, m) for m in SHOWN}
            if v["S"] is None: continue
            table[f"{b}|{a}"] = v
            tag = " (được chọn ở vòng 1)" if a == s1["chosen"] else " (SAVIER-M)" if a == final else ""
            L.append(f"| {a}{tag} | " + " | ".join(f(v[m]) for m in SHOWN) + " |")
        delta[b] = table[f"{b}|{final}"]["S"] - table[f"{b}|Z"]["S"]
    L += ["\nLEAK và CCR: thấp hơn là tốt hơn; CCR có độ tin cậy thấp.\n", "## Action bị cắt ở FLUX (T5 512)\n"]
    for a in p2.T_ARMS:
        t = [u["t5"][a] for (b, _, _), u in us.items() if b == "flux"]
        L.append(f"- {a}: {sum(len(x['actions_cut']) for x in t)}/{sum(x['n_actions'] for x in t)}")
    verdict = decide(delta)
    L += ["\n## Lựa chọn\n", f"- Vòng 1: **{s1['chosen']}**. {s1['why']}"]
    L += [f"- Vòng 2, {b}: **{s2[b]['chosen']}**. {s2[b]['why']}" + (f". {s2[b]['note']}" if s2[b]["note"] else "") for b in p2.SEEDS]
    L.append(f"- Vòng 3: Δ = {', '.join(f'{b} {d:+.2f}' for b, d in delta.items())} → **{verdict}**")
    _write(out / "report.json", {"table": table, "delta": delta, "verdict": verdict, "select1": s1, "select2": s2})
    return "\n".join(L) + "\n"
