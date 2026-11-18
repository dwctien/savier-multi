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


def compare(a) -> None:
    paper = Path(a.paper); units = _units(paper)
    md = ["# Kiểm tra khớp với lần chạy paper (SDXL, seed 5000)\n",
          "Kết quả paper sinh bởi phiên bản code trước; khác biệt không tự nó là lỗi. Tương đương code: `tests/test_staged.py`.\n"]
    if a.llm_run:
        run = Path(a.llm_run)
        md += ["\n## Phần LLM (I0 của paper → Mistral 2 GPU)\n\n| prompt | P1 trùng | actions trùng | noop paper → HPC | Jaccard identity cue |\n|---|---|---|---|---:|\n"]
        same_p1 = same_act = n = 0
        for pid in json.loads((run / "run.json").read_text(encoding="utf-8"))["ids"]:
            f = run / pid / "stage1.json"
            if not f.exists():
                md.append(f"| {pid} | – | – | – | chưa chạy |\n"); continue
            s1, u = json.loads(f.read_text(encoding="utf-8")), units[pid]
            p1, act = s1["P1"] == u["P1"], s1["actions"] == u["actions"]
            j = _jacc(_cues(s1["cards"]), _cues(u["cards"]))
            n += 1; same_p1 += p1; same_act += act
            md.append(f"| {pid} | {'có' if p1 else 'không'} | {'có' if act else 'không'} | {u['noop']} → {s1['noop']} | "
                      f"{'–' if j is None else f'{j:.2f}'} |\n")
        md.append(f"\nP1 trùng {same_p1}/{n} · actions trùng {same_act}/{n}\n")
    if a.gen_run:
        import numpy as np
        from PIL import Image
        run = Path(a.gen_run)
        md += ["\n## Phần generator (I0 sinh lại trên HPC so với I0 của paper)\n\n| prompt | sai khác pixel trung bình (0–255) | pixel lệch > 8 |\n|---|---:|---:|\n"]
        for pid in json.loads((run / "run.json").read_text(encoding="utf-8"))["ids"]:
            f = run / pid / "I0.png"
            if not f.exists():
                md.append(f"| {pid} | chưa chạy | |\n"); continue
            x = np.asarray(Image.open(f).convert("RGB"), dtype=np.int16)
            y = np.asarray(Image.open(paper / pid / "I0.png").convert("RGB"), dtype=np.int16)
            dlt = np.abs(x - y) if x.shape == y.shape else None
            md.append(f"| {pid} | {'kích thước khác' if dlt is None else f'{dlt.mean():.2f}'} | "
                      f"{'' if dlt is None else f'{100 * (dlt.max(axis=2) > 8).mean():.1f}%'} |\n")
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
