"""P2-design trên dev15 (research/experiments/P2-design/protocol.md). Chuỗi đầy đủ: scripts/vast/p2.sh.

    python -X utf8 scripts/run_p2.py prepare                      # CPU, máy có runs/p1: chép I0 và câu trả lời judge của prompt không đổi câu
    python -X utf8 scripts/run_p2.py expansions                   # gộp expansion, quyết định prompt nào được chạy
    python -X utf8 scripts/run_p2.py llm                          # GPU: SAVIER-naive cho prompt đổi câu, rồi SAVIER-M; nạp Mistral một lần
    python -X utf8 scripts/run_p2.py check-llm                    # exit 1 nếu không đạt điều kiện kỹ thuật; ghi runs/p2/stop2.md
    python -X utf8 scripts/run_p2.py gen --round 1 --backend sdxl # GPU
    python -X utf8 scripts/run_p2.py eval --round 1               # GPU, judge
    python -X utf8 scripts/run_p2.py select --round 1             # quy tắc của protocol; vòng 2 exit 3 nếu ảnh không giúp
    python -X utf8 scripts/run_p2.py report

Contract chỉ được đọc ở prepare, eval, select, report.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from run_staged import env_info, record  # noqa: E402
from savier.pipeline import load_prompts  # noqa: E402
from savier_m import p2, staged  # noqa: E402

LLM = "mistralai/Mistral-Small-3.1-24B-Instruct-2503"
FLUX = "black-forest-labs/FLUX.1-dev"
REFS = ROOT / "data/reference_images_complex"
ROUND_ARMS = {1: ("A", "I0", "refs_only", "I1", "T-full", "T-short", "T-none"), 2: ("R-b", "R-c", "R-d", "R-none"), 3: ("Z",)}


def data(name: str): return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))
def dev15() -> list[str]: return (ROOT / "data/multi/dev15.txt").read_text(encoding="utf-8").split()


def contracts():
    from verify_contract_freeze import frozen_contracts
    return frozen_contracts(dev15())


def log_stage(out: Path, stage: str, **extra) -> None:
    f = out / "run.json"
    if not f.exists(): staged._write(f, {"stages": []})
    record(out, stage, extra)


def make_llm():
    from savier.llm import MistralVL
    return MistralVL(LLM, device="auto", cast_pixels=True)               # như P1-pilot


def make_t5():
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(FLUX, subfolder="tokenizer_2")


def make_gen(backend: str):
    from savier_m.generators_m import FluxGenM, SDXLGenM
    return SDXLGenM() if backend == "sdxl" else FluxGenM(offload=True)   # như P1-pilot


def make_judge():
    from savier_m.judge import QwenJudge
    return QwenJudge()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prepare", "expansions", "llm", "check-llm", "gen", "eval", "select", "report"])
    ap.add_argument("--out", type=Path, default=ROOT / "runs/p2")
    ap.add_argument("--p1", type=Path, default=ROOT / "runs/p1")
    ap.add_argument("--new-expansions", type=Path, default=None, help="mặc định <out>/ctrip_new")
    ap.add_argument("--round", type=int, choices=[1, 2, 3]); ap.add_argument("--backend", choices=["sdxl", "flux"])
    ap.add_argument("--allow", action="store_true", help="chỉ khi người phụ trách cho phép: báo điều kiện không đạt mà không dừng")
    a = ap.parse_args(argv); out = a.out; prompts = load_prompts(ROOT / "data/multi/prompts_complex.json")
    if a.cmd in ("gen", "eval", "select") and not a.round or a.cmd == "gen" and not a.backend:
        ap.error("missing --round or --backend")

    if a.cmd == "prepare":
        from savier_m import p2_eval
        ids = [p for p in dev15() if p not in staged.stale_expansions(prompts, dev15(), ROOT / "data/culture_trip")]
        p2_eval.prepare(a.p1, out, prompts, contracts(), ids, ROOT / "data/culture_trip")
    elif a.cmd == "expansions":
        p2.collect_expansions(out, prompts, dev15(), ROOT / "data/culture_trip", a.new_expansions or out / "ctrip_new")
    elif a.cmd == "llm":
        llm, wiki = make_llm(), data("wiki_curated/complex_dev15.json")
        for o in sorted((out / "base").glob("*_s*")):                     # SAVIER gốc, không đổi, cho prompt đổi câu
            staged.stage_llm(llm, prompts, staged._read(o / "run.json")["ids"], wiki, o)
            record(o, "llm", {"llm_cast_pixels": True})
        p2.stage_llm(llm, out, prompts, wiki, data("multi/wiki_pages_dev15.json")["pages"], t5=make_t5())
        log_stage(out, "llm", model=LLM, llm_cast_pixels=True)
    elif a.cmd == "check-llm":
        (out / "stop2.md").write_text(p2.llm_report(out), encoding="utf-8")
        bad = p2.check_llm(out); print((out / "stop2.md").read_text(encoding="utf-8").split("\n## ")[0])
        if bad and not a.allow: print("STOP: điều kiện kỹ thuật của protocol không đạt"); return 1
    elif a.cmd == "gen":
        gen = make_gen(a.backend)
        p2.stage_round(gen, out, a.backend, a.round, prompts, REFS, data("multi/ref_entity_map.json")["prompts"], data("multi/ref_crops_dev15.json")["prompts"])
        log_stage(out, f"gen{a.round}", backend=a.backend, guidance=getattr(gen, "guidance", None), ip_scale=getattr(gen, "ip_scale", None))
    else:
        from savier_m import p2_eval as E
        cs = contracts(); means = lambda arms: (lambda r: {b: {x: E.mean_over_prompts(r, x, b) for x in arms} for b in p2.SEEDS})(E.score(out, cs, arms))  # noqa: E731
        if a.cmd == "eval":
            E.judge_images(make_judge, out, cs, ROUND_ARMS[a.round]); log_stage(out, f"eval{a.round}")
        elif a.cmd == "select" and a.round == 1:
            r = E.select_text(means(list(p2.T_ARMS))); staged._write(out / "select1.json", r); print(r["why"])
        elif a.cmd == "select" and a.round == 2:
            r = E.select_refs(means(["R-a", "R-b", "R-c", "R-d", "R-none"])); staged._write(out / "select2.json", r)
            for b, x in r.items(): print(f"{b}: {x['why']}" + (f"; {x['note']}" if x["note"] else ""))
            if any(x["stop"] for x in r.values()) and not a.allow: print("STOP: R-none không thấp hơn bản được chọn, bàn trước khi đi tiếp"); return 3
        elif a.cmd == "select": ap.error("round 3 has no selection, use report")
        else:
            (out / "report.md").write_text(E.report(out, cs), encoding="utf-8"); print((out / "report.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
