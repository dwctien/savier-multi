"""Sanity check of the staged HPC setup against the paper's SDXL run (simple set, seed 5000).

The paper's outputs were produced by an earlier version of the code (its transcript and units use other field names,
e.g. 'buoc', 'giay', '_loi'), so exact agreement is NOT expected and a mismatch alone does not show a problem with
the HPC setup. Code equivalence is established separately by tests/test_staged.py (staged == run()). This check
reports how close the HPC run lands, in two parts:

  LLM part   the paper's own I0 images are fed to the staged LLM stage (Mistral bf16 on 2 GPUs), so differences come
             from the code version and the hardware, not from the generator.
  Generator  I0 regenerated on HPC (gen0) vs the paper's I0: mean absolute pixel difference.

    # local: build the run dir that reuses the paper's A/I0 (then copy runs/parity/ to the cluster)
    python -X utf8 scripts/parity_paper.py prepare --paper D:/Projects/SAVIER/results/sdxl --out runs/parity/llm_on_paper_I0
    # cluster: python scripts/run_staged.py llm --out runs/parity/llm_on_paper_I0     (and gen0 for runs/parity/gen_sdxl_s5000)
    python -X utf8 scripts/parity_paper.py compare --paper D:/Projects/SAVIER/results/sdxl \
        --llm-run runs/parity/llm_on_paper_I0 --gen-run runs/parity/gen_sdxl_s5000 -o runs/parity/report.md
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IDS = [f"S{i:03d}" for i in range(1, 11)]          # the wiki file shipped in the repo covers S001-S010

# Pass/fail thresholds, registered before the first compare: source _private/decisions.md item (10), 2026-12-20.
# Do not edit after the first compare; a change is a new decision.
G_GOOD, G_OK = 0.10, 0.30          # rA, rI: Tốt <= 0.10, Chấp nhận <= 0.30, else Không qua
G_MIN_S = 10.0                     # prompts with s(p) < 10 leave the ratio statistics and are reported separately
G_BAD_RATIO, G_BAD_COUNT = 0.60, 3  # Không qua if >= 3 prompts have d/s > 0.60
L1_MAX_ACTIONS = 3                 # L1: P1 non-empty, actions <= 3, no _error, Observer >= 1 observation, on every prompt
L2_MIN_NOOP_SAME = 7               # L2: noop equal to the paper on >= 7/10 prompts
L3_MIN_JACCARD = 0.50              # L3: median identity-cue Jaccard >= 0.50 (prompts with both sets empty left out)


def _units(paper: Path) -> dict:
    return {u["prompt_id"]: u for u in json.loads((paper / "savier.json").read_text(encoding="utf-8"))["units"]}


def prepare(a) -> None:
    paper, out = Path(a.paper), Path(a.out)
    units = _units(paper)
    out.mkdir(parents=True, exist_ok=True)
    cfg = {"backend": "sdxl", "seed": 5000, "ids": a.ids.split(","), "prompts": "data/prompts_simple.json",
           "culture_trip": "data/culture_trip", "wiki": "data/wiki_curated/S001_S010.json", "contracts": "data/contracts_v2.json",
           "refs_dir": None, "refs_only_arm": False, "llm": "mistralai/Mistral-Small-3.1-24B-Instruct-2503", "text_only_arm": False,
           "note": "A and I0 copied from the paper run; only the llm stage is run here"}
    (out / "run.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    for pid in cfg["ids"]:
        u, d = units[pid], out / pid
        d.mkdir(exist_ok=True)
        for arm in ("A", "I0"):
            shutil.copy(paper / pid / f"{arm}.png", d / f"{arm}.png")
        s0 = {"prompt_id": pid, "prompt_vi": u.get("prompt_vi", ""), "P0": u["P0"], "P_ct": u["P_ct"], "seed": u["seed"],
              "refs": [], "images": {"A": f"{out.as_posix()}/{pid}/A.png", "I0": f"{out.as_posix()}/{pid}/I0.png"}}
        (d / "stage0.json").write_text(json.dumps(s0, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"prepared {len(cfg['ids'])} prompts in {out} (copy it to the cluster, paths are relative to the repo root)")


def _cues(cards: dict) -> set[str]:
    return {str(c.get("cue_en") or c.get("cue_vi") or "").strip().lower()
            for c in (cards.get("cultural_evidence") or {}).get("identity_cues") or []}


def _jacc(x: set, y: set) -> float | None:
    return None if not (x or y) else len(x & y) / len(x | y)


def _n_obs(report) -> int:
    """Same count as savier.agents.observer logs: items over all list fields."""
    return sum(len(v) for v in (report or {}).values() if isinstance(v, list)) if isinstance(report, dict) else 0


def _median(xs: list[float]) -> float | None:
    xs = sorted(xs)
    if not xs:
        return None
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else (xs[m - 1] + xs[m]) / 2


def _fmt(x, nd=2) -> str:
    return "–" if x is None else f"{x:.{nd}f}"


def llm_part(run: Path, units: dict) -> dict:
    """Per-prompt LLM rows plus L1/L2/L3 of decision (10)."""
    rows = []
    for pid in json.loads((run / "run.json").read_text(encoding="utf-8"))["ids"]:
        f = run / pid / "stage1.json"
        if not f.exists():
            rows.append({"pid": pid, "missing": True, "l1": False}); continue
        s1, u = json.loads(f.read_text(encoding="utf-8")), units[pid]
        n_obs, n_act = _n_obs(s1.get("report_I0")), len(s1.get("actions") or [])
        has_err = "_error" in json.dumps(s1, ensure_ascii=False)
        p1_ok = bool(str(s1.get("P1") or "").strip())
        rows.append({"pid": pid, "missing": False, "p1_same": s1["P1"] == u["P1"], "act_same": s1["actions"] == u["actions"],
                     "noop_paper": u["noop"], "noop_hpc": s1["noop"], "noop_same": u["noop"] == s1["noop"],
                     "jacc": _jacc(_cues(s1["cards"]), _cues(u["cards"])), "p1_ok": p1_ok, "n_act": n_act,
                     "has_err": has_err, "n_obs": n_obs,
                     "l1": p1_ok and n_act <= L1_MAX_ACTIONS and not has_err and n_obs >= 1})
    done = [r for r in rows if not r["missing"]]
    jaccs = [r["jacc"] for r in done if r["jacc"] is not None]
    med_j = _median(jaccs)
    return {"rows": rows, "n": len(rows), "l1_count": sum(r["l1"] for r in rows), "l1": all(r["l1"] for r in rows) and bool(rows),
            "noop_same": sum(r["noop_same"] for r in done), "l2": sum(r["noop_same"] for r in done) >= L2_MIN_NOOP_SAME,
            "jacc_n": len(jaccs), "jacc_median": med_j, "l3": med_j is not None and med_j >= L3_MIN_JACCARD,
            "p1_same": sum(r["p1_same"] for r in done), "act_same": sum(r["act_same"] for r in done)}


def _mad(x: Path, y: Path):
    """Mean absolute pixel difference (0-255) and share of pixels off by > 8; None if the sizes differ."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(x).convert("RGB"), dtype=np.int16)
    b = np.asarray(Image.open(y).convert("RGB"), dtype=np.int16)
    if a.shape != b.shape:
        return None, None
    d = np.abs(a - b)
    return float(d.mean()), float(100 * (d.max(axis=2) > 8).mean())


def _level(r: float | None, n_bad: int, size_diff: bool) -> str:
    if size_diff or n_bad >= G_BAD_COUNT or r is None or r > G_OK:
        return "Không qua"
    return "Tốt" if r <= G_GOOD else "Chấp nhận"


def gen_part(run: Path, paper: Path) -> dict:
    """Per-prompt generator rows plus rA/rI of decision (10)."""
    rows, size_diff = [], False
    for pid in json.loads((run / "run.json").read_text(encoding="utf-8"))["ids"]:
        fa, fi = run / pid / "A.png", run / pid / "I0.png"
        if not (fa.exists() and fi.exists()):
            rows.append({"pid": pid, "missing": True}); continue
        d_i, off8 = _mad(fi, paper / pid / "I0.png")
        d_a, _ = _mad(fa, paper / pid / "A.png")
        s_p, _ = _mad(paper / pid / "A.png", paper / pid / "I0.png")
        sd = d_i is None or d_a is None or s_p is None
        size_diff |= sd
        keep = not sd and s_p >= G_MIN_S
        rows.append({"pid": pid, "missing": False, "dI": d_i, "off8": off8, "dA": d_a, "s": s_p, "size_diff": sd, "kept": keep,
                     "rA": d_a / s_p if keep else None, "rI": d_i / s_p if keep else None})
    kept = [r for r in rows if not r["missing"] and r["kept"]]
    rA, rI = _median([r["rA"] for r in kept]), _median([r["rI"] for r in kept])
    badA = sum(r["rA"] > G_BAD_RATIO for r in kept); badI = sum(r["rI"] > G_BAD_RATIO for r in kept)
    missing = any(r["missing"] for r in rows)
    lvA, lvI = _level(rA, badA, size_diff or missing), _level(rI, badI, size_diff or missing)
    return {"rows": rows, "rA": rA, "rI": rI, "badA": badA, "badI": badI, "size_diff": size_diff, "missing": missing,
            "n_kept": len(kept), "low_s": [r["pid"] for r in rows if not r["missing"] and not r["size_diff"] and not r["kept"]],
            "levelA": lvA, "levelI": lvI, "pass": lvA != "Không qua" and lvI != "Không qua"}


def verdict(g: dict | None, l: dict | None) -> list[str]:
    """Mechanical reading of the action rules in decision (10)."""
    out = []
    if l is not None and not l["l1"]:
        out.append("L1 không đạt → sửa rồi chạy lại llm, không đọc tiếp L2/L3.")
    if g is not None and not g["pass"]:
        what = ("cả rA lẫn rI không qua → nghi diffusers/scheduler/seed/GPU" if g["levelA"] == g["levelI"] == "Không qua"
                else "chỉ rI không qua → nghi đường compel/prompt dài" if g["levelI"] == "Không qua"
                else "chỉ rA không qua")
        out.append(f"G không qua ({what}) → KHÔNG chạy pilot cho tới khi tìm ra nguyên nhân.")
    if g is not None and g["pass"] and l is not None and l["l1"]:
        worse = "Chấp nhận" if "Chấp nhận" in (g["levelA"], g["levelI"]) else "Tốt"
        if l["l2"] and l["l3"]:
            out.append(f"G đạt và L1–L3 đạt → qua, sang pilot; khớp mức {worse}.")
        else:
            failed = " và ".join(k for k, ok in (("L2", l["l2"]), ("L3", l["l3"])) if not ok)
            out.append(f"G đạt (mức {worse}), L1 đạt, {failed} không qua → pilot vẫn được; protocol pilot phải ghi hành vi "
                       "agent ở môi trường này khác paper, báo như giới hạn. Người dùng quyết.")
    if g is None or l is None:
        out.append("Thiếu một phần (LLM hoặc generator) → chưa có kết luận đầy đủ theo (10).")
    return out


def compare(a) -> None:
    paper = Path(a.paper); units = _units(paper)
    md = ["# Kiểm tra khớp với lần chạy paper (SDXL, seed 5000)\n",
          "Kết quả paper sinh bởi phiên bản code trước; khác biệt không tự nó là lỗi. Tương đương code: `tests/test_staged.py`.\n",
          "Ngưỡng: decisions (10), đăng ký 2026-12-20 trước lần compare đầu.\n"]
    l = g = None
    if a.llm_run:
        l = llm_part(Path(a.llm_run), units)
        md += ["\n## Bảng 1 · Phần LLM (I0 của paper → Mistral 2 GPU)\n\n"
               "| prompt | P1 trùng | actions trùng | noop paper → HPC | Jaccard identity cue | P1 không rỗng | số actions | `_error` | "
               "quan sát Observer | L1 |\n|---|---|---|---|---:|---|---:|---|---:|---|\n"]
        for r in l["rows"]:
            if r["missing"]:
                md.append(f"| {r['pid']} | – | – | – | chưa chạy | – | – | – | – | không |\n"); continue
            md.append(f"| {r['pid']} | {'có' if r['p1_same'] else 'không'} | {'có' if r['act_same'] else 'không'} | "
                      f"{r['noop_paper']} → {r['noop_hpc']} | {_fmt(r['jacc'])} | {'có' if r['p1_ok'] else 'không'} | {r['n_act']} | "
                      f"{'có' if r['has_err'] else 'không'} | {r['n_obs']} | {'đạt' if r['l1'] else 'không'} |\n")
        md.append(f"\nP1 trùng {l['p1_same']}/{l['n']} · actions trùng {l['act_same']}/{l['n']} (chỉ báo cáo)\n")
    if a.gen_run:
        g = gen_part(Path(a.gen_run), paper)
        md += ["\n## Bảng 2 · Phần generator (ảnh sinh lại trên HPC so với ảnh paper)\n\n"
               "| prompt | sai khác pixel trung bình (0–255) | pixel lệch > 8 | dA (A_HPC vs A_paper) | s (A vs I0 paper) | dA/s | dI/s | "
               "trong thống kê |\n|---|---:|---:|---:|---:|---:|---:|---|\n"]
        for r in g["rows"]:
            if r["missing"]:
                md.append(f"| {r['pid']} | chưa chạy | | | | | | không |\n"); continue
            if r["size_diff"]:
                md.append(f"| {r['pid']} | kích thước khác | | | | | | không |\n"); continue
            md.append(f"| {r['pid']} | {r['dI']:.2f} | {r['off8']:.1f}% | {r['dA']:.2f} | {r['s']:.2f} | {_fmt(r['rA'])} | "
                      f"{_fmt(r['rI'])} | {'có' if r['kept'] else f's < {G_MIN_S:g}'} |\n")
        if g["low_s"]:
            md.append(f"\nBỏ khỏi thống kê tỉ số vì s < {G_MIN_S:g}: {', '.join(g['low_s'])}\n")
    md += ["\n## Bảng 3 · Tổng hợp theo ngưỡng decisions (10)\n\n| tiêu chí | giá trị | ngưỡng | kết quả |\n|---|---|---|---|\n"]
    if g is not None:
        md.append(f"| rA = median dA/s | {_fmt(g['rA'], 3)} (n = {g['n_kept']}) | Tốt ≤ {G_GOOD}, Chấp nhận ≤ {G_OK} | {g['levelA']} |\n")
        md.append(f"| rI = median dI/s | {_fmt(g['rI'], 3)} (n = {g['n_kept']}) | Tốt ≤ {G_GOOD}, Chấp nhận ≤ {G_OK} | {g['levelI']} |\n")
        md.append(f"| số prompt dA/s > {G_BAD_RATIO} | {g['badA']} | < {G_BAD_COUNT} | {'đạt' if g['badA'] < G_BAD_COUNT else 'không qua'} |\n")
        md.append(f"| số prompt dI/s > {G_BAD_RATIO} | {g['badI']} | < {G_BAD_COUNT} | {'đạt' if g['badI'] < G_BAD_COUNT else 'không qua'} |\n")
        md.append(f"| ảnh khác kích thước | {'có' if g['size_diff'] else 'không'} | không | {'không qua' if g['size_diff'] else 'đạt'} |\n")
    if l is not None:
        md.append(f"| L1 cấu trúc | {l['l1_count']}/{l['n']} | {l['n']}/{l['n']} | {'đạt' if l['l1'] else 'không đạt'} |\n")
        md.append(f"| L2 noop trùng | {l['noop_same']}/{l['n']} | ≥ {L2_MIN_NOOP_SAME}/10 | {'đạt' if l['l2'] else 'không qua'} |\n")
        md.append(f"| L3 median Jaccard identity cue | {_fmt(l['jacc_median'])} (n = {l['jacc_n']}) | ≥ {L3_MIN_JACCARD} | "
                  f"{'đạt' if l['l3'] else 'không qua'} |\n")
    md += ["\n## Kết luận cơ học\n\n"] + [f"- {v}\n" for v in verdict(g, l)]
    text = "".join(md)
    if a.o:
        Path(a.o).write_text(text, encoding="utf-8")
    print(text)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare"); p.add_argument("--paper", required=True); p.add_argument("--out", required=True)
    p.add_argument("--ids", default=",".join(IDS))
    c = sub.add_parser("compare"); c.add_argument("--paper", required=True)
    c.add_argument("--llm-run"); c.add_argument("--gen-run"); c.add_argument("-o")
    a = ap.parse_args(argv)
    (prepare if a.cmd == "prepare" else compare)(a)


if __name__ == "__main__":
    main()
