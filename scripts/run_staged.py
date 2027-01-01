"""Staged SAVIER for GPUs with 40 GB (see savier_m/staged.py). Each stage is a separate Slurm job.

    # 1 GPU: A, I0 (+ refs-only arm); writes <out>/run.json with the whole run config
    # (add --sdxl-variant fp16 on the HPC, where only the fp16 SDXL files are downloaded)
    python -X utf8 scripts/run_staged.py gen0 --out runs/p1/sdxl_s5000 --backend sdxl --seed 5000 \
        --ids-file data/multi/dev15.txt --prompts data/multi/prompts_complex.json \
        --wiki data/wiki_curated/complex_dev15.json --contracts none --refs-dir data/reference_images_complex --refs-only-arm

    # 2 GPUs: Mistral bf16 split with device_map="auto"; several run dirs share one model load
    python -X utf8 scripts/run_staged.py llm --out runs/p1/sdxl_s5000 --out runs/p1/flux_s5000

    # 1 GPU: I1
    python -X utf8 scripts/run_staged.py gen1 --out runs/p1/sdxl_s5000

    # CPU: image list for scripts/eval_multi.py
    python -X utf8 scripts/run_staged.py manifest --out runs/p1/sdxl_s5000 --out runs/p1/flux_s5000 -o runs/p1/images.json

    # CPU: exit 1 when more than 20% of the units have a failed agent call (P1-pilot stop rule, between llm and gen1)
    python -X utf8 scripts/run_staged.py check-errors --out runs/p1/sdxl_s5000 --out runs/p1/flux_s5000

Contracts: `--contracts none` is required for complex prompts (v3 contracts are evaluation-only); the simple set may
pass contracts_v2 as in the paper (keyword anchors for cutting Wikipedia passages).
"""
from __future__ import annotations

import argparse
import json
import platform
import socket
import subprocess
import sys
import time
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from savier.pipeline import load_prompts  # noqa: E402
from savier_m import staged  # noqa: E402


def env_info() -> dict:
    info = {"host": socket.gethostname(), "python": platform.python_version(), "time": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    try:
        info["commit"] = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        info["git_dirty"] = bool(subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain", "--untracked-files=no"],
                                                capture_output=True, text=True).stdout.strip())
    except OSError:
        pass
    try:
        import torch
        info.update(torch=torch.__version__, cuda=torch.version.cuda,
                    gpus=[torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())])
        import diffusers, transformers  # noqa: E401
        info.update(diffusers=diffusers.__version__, transformers=transformers.__version__)
    except Exception as exc:  # noqa: BLE001
        info["torch_error"] = repr(exc)
    try:
        info["compel"] = version("compel")                   # metadata only, no import
    except PackageNotFoundError:
        info["compel"] = None
    return info


def load_contracts(spec: str, ids: list[str]):
    if spec.lower() == "none":
        return None
    c = json.loads(Path(spec).read_text(encoding="utf-8"))
    if "contracts" in c or any(str(v.get("contract_version", "")).startswith("3") for v in c.values() if isinstance(v, dict)):
        sys.exit("refusing contract v3 at inference: v3 contracts are evaluation-only")
    if any(i.startswith("C") for i in ids):
        sys.exit("complex prompts (C*) must run with --contracts none")
    return c


def make_gen(backend: str, device: str, sdxl_variant: str | None = None):
    if backend == "flux":
        if sdxl_variant:
            sys.exit("--sdxl-variant applies to the sdxl backend only")
        from savier.generators import FluxGen
        return FluxGen(device=device, offload=True)          # as in run_savier.py
    from savier.generators import SDXLGen
    return SDXLGen(device=device, variant=sdxl_variant) if sdxl_variant else SDXLGen(device=device)


def t5_tokenizer(backend: str, gen):
    """The T5 tokenizer of the loaded FLUX pipeline, to log prompt lengths. None for SDXL (its tokenizer_2 is a CLIP one)."""
    return getattr(getattr(gen, "pipe", None), "tokenizer_2", None) if backend == "flux" else None


def record(out: Path, stage: str, extra: dict | None = None) -> None:
    cfg = json.loads((out / "run.json").read_text(encoding="utf-8"))
    cfg.setdefault("stages", []).append({"stage": stage, **env_info(), **(extra or {})})
    (out / "run.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")


def cmd_gen0(a) -> None:
    out = Path(a.out[0]); out.mkdir(parents=True, exist_ok=True)
    ids = [x.strip() for x in (Path(a.ids_file).read_text(encoding="utf-8").split() if a.ids_file else a.ids.split(",")) if x.strip()]
    load_contracts(a.contracts, ids)                         # fail early, before any GPU work
    prompts = load_prompts(a.prompts)
    stale = staged.stale_expansions(prompts, ids, a.culture_trip)
    if stale:
        sys.exit(f"Culture-TRIP expansions do not match the prompts, rerun them first: {', '.join(stale)}")
    cfg = {"backend": a.backend, "seed": a.seed, "ids": ids, "prompts": a.prompts, "culture_trip": a.culture_trip,
           "wiki": a.wiki, "contracts": a.contracts, "refs_dir": a.refs_dir, "refs_only_arm": a.refs_only_arm,
           "llm": a.llm, "text_only_arm": a.text_only_arm}
    if a.sdxl_variant:                                       # key absent = paper weights (keeps old run.json valid)
        cfg["sdxl_variant"] = a.sdxl_variant
    cf = out / "run.json"
    if cf.exists():
        old = json.loads(cf.read_text(encoding="utf-8"))
        diff = {k: (old.get(k), cfg.get(k)) for k in set(cfg) | ({"sdxl_variant"} & set(old)) if old.get(k) != cfg.get(k)}
        if diff:
            sys.exit(f"{cf} exists with a different config: {diff}")
    else:
        cf.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    gen = make_gen(a.backend, a.device, a.sdxl_variant)
    staged.stage_gen0(gen, prompts, ids, a.culture_trip, out, seed=a.seed, refs_dir=a.refs_dir, refs_only_arm=a.refs_only_arm,
                       t5=t5_tokenizer(a.backend, gen))
    record(out, "gen0", {"guidance": getattr(gen, "guidance", None)})      # the value the generator really used
    print("GEN0_DONE")


def cmd_llm(a) -> None:
    from savier.llm import MistralVL
    outs = [Path(o) for o in a.out]
    cfgs = [json.loads((o / "run.json").read_text(encoding="utf-8")) for o in outs]
    if len({c["llm"] for c in cfgs}) != 1:
        sys.exit("all run dirs of one llm job must use the same LLM")
    llm = MistralVL(cfgs[0]["llm"], device=a.llm_device, cast_pixels=a.llm_cast_pixels)   # "auto" = split over all GPUs
    print("llm device map:", sorted({str(v) for v in getattr(getattr(llm, "model", None), "hf_device_map", {}).values()}), flush=True)
    for o, c in zip(outs, cfgs):
        prompts = load_prompts(c["prompts"])
        wiki = json.loads(Path(c["wiki"]).read_text(encoding="utf-8"))
        staged.stage_llm(llm, prompts, c["ids"], wiki, o, contracts=load_contracts(c["contracts"], c["ids"]))
        record(o, "llm", {"llm_device": a.llm_device, "llm_cast_pixels": a.llm_cast_pixels, "llm_calls_total": llm.calls, "llm_seconds_total": round(getattr(llm, "seconds", 0))})
    print("LLM_DONE")


def cmd_gen1(a) -> None:
    out = Path(a.out[0])
    c = json.loads((out / "run.json").read_text(encoding="utf-8"))
    gen = make_gen(c["backend"], a.device, c.get("sdxl_variant"))   # gen1 always uses the weights gen0 used
    staged.stage_gen1(gen, c["ids"], out, refs_dir=c["refs_dir"], text_only_arm=c["text_only_arm"],
                       t5=t5_tokenizer(c["backend"], gen))
    record(out, "gen1", {"guidance": getattr(gen, "guidance", None)})
    print("GEN1_DONE")


def cmd_manifest(a) -> None:
    items = []
    for o in map(Path, a.out):
        c = json.loads((o / "run.json").read_text(encoding="utf-8"))
        for pid in c["ids"]:
            u = json.loads((o / pid / "unit.json").read_text(encoding="utf-8"))
            for arm, img in u["images"].items():
                items.append({"run": c["backend"], "pid": pid, "arm": arm, "seed": c["seed"], "image": str(Path(img).resolve())})
    Path(a.o).write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(items)} images -> {a.o}")


def cmd_check_errors(a) -> None:
    """Stop rule after the llm stage: exit 1 when more than 20% of all units have a failed agent call."""
    bad, n = [], 0
    for o in map(Path, a.out):
        for pid in json.loads((o / "run.json").read_text(encoding="utf-8"))["ids"]:
            n += 1
            if staged.has_error(json.loads((o / pid / "stage1.json").read_text(encoding="utf-8"))):
                bad.append(f"{o.name}/{pid}")
    print(f"units with an agent _error: {len(bad)}/{n}" + (f" ({', '.join(bad)})" if bad else ""))
    if len(bad) > staged.MAX_ERROR_SHARE * n:
        if not a.allow:
            sys.exit(f"STOP: more than {100 * staged.MAX_ERROR_SHARE:.0f}% of the units have an agent _error")
        print("over the limit, continuing because it was allowed explicitly")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    g0 = sub.add_parser("gen0")
    g0.add_argument("--out", action="append", required=True)
    g0.add_argument("--backend", choices=["sdxl", "flux"], required=True)
    g0.add_argument("--seed", type=int, default=5000)
    g0.add_argument("--ids"); g0.add_argument("--ids-file")
    g0.add_argument("--prompts", default=str(ROOT / "data/prompts_simple.json"))
    g0.add_argument("--culture-trip", default=str(ROOT / "data/culture_trip"))
    g0.add_argument("--wiki", default=str(ROOT / "data/wiki_curated/S001_S010.json"))
    g0.add_argument("--contracts", default=str(ROOT / "data/contracts_v2.json"))
    g0.add_argument("--refs-dir", default=None)
    g0.add_argument("--refs-only-arm", action="store_true")
    g0.add_argument("--text-only-arm", action="store_true")
    g0.add_argument("--llm", default="mistralai/Mistral-Small-3.1-24B-Instruct-2503")
    g0.add_argument("--device", default="cuda:0")
    g0.add_argument("--sdxl-variant", choices=["fp16"], default=None,
                    help="load SDXL's fp16 weight files instead of casting the fp32 ones (HPC disk); stored in run.json")
    l = sub.add_parser("llm"); l.add_argument("--out", action="append", required=True); l.add_argument("--llm-device", default="auto")
    l.add_argument("--llm-cast-pixels", action="store_true",
                   help="cast pixel_values to the model dtype (needed with transformers 4.x, harmless otherwise; off = paper code path)")
    g1 = sub.add_parser("gen1"); g1.add_argument("--out", action="append", required=True); g1.add_argument("--device", default="cuda:0")
    m = sub.add_parser("manifest"); m.add_argument("--out", action="append", required=True); m.add_argument("-o", required=True)
    e = sub.add_parser("check-errors"); e.add_argument("--out", action="append", required=True)
    e.add_argument("--allow", action="store_true", help="report only, do not stop")
    a = ap.parse_args(argv)
    if a.cmd == "gen0" and not (a.ids or a.ids_file):
        ap.error("gen0 needs --ids or --ids-file")
    {"gen0": cmd_gen0, "llm": cmd_llm, "gen1": cmd_gen1, "manifest": cmd_manifest, "check-errors": cmd_check_errors}[a.cmd](a)


if __name__ == "__main__":
    main()
