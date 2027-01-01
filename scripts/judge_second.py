"""Second judge (Qwen3-VL-8B) on exactly the questions of the hand-labelled sample: same images, same wording, same agreement
computation as scripts/judge_check.py. It checks how robust the main judge is; it does not replace it.

    # CPU, where the pilot results are: images and questions in random order, without arm, generator, seed or prompt
    python -X utf8 scripts/judge_second.py pack -o runs/judge2
    # GPU (scripts/hpc/judge_second.sbatch)
    python -X utf8 scripts/judge_second.py run --bundle runs/judge2 --model <folder of Qwen3-VL-8B-Instruct>
    # CPU, after copying runs/judge2/answers.json back
    python -X utf8 scripts/judge_second.py compare --bundle runs/judge2

Nothing is written into the folder of the pilot.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import judge_check as JC  # noqa: E402
from savier_m.judge import MockJudge, Qwen3VLJudge  # noqa: E402


def pack(metrics: Path, out: Path) -> int:
    s = JC._json(JC.folder(metrics) / "sample.json"); raw = {q["label_key"]: q for q in JC._json(metrics / "raw_judge.json")}
    (out / "img").mkdir(parents=True, exist_ok=True); items = []
    for it in s["items"]:
        q = raw[it["key"]]; src = JC.blind_image(metrics, q["img"])
        if not (out / "img" / src.name).exists():
            shutil.copyfile(src, out / "img" / src.name)
        items.append({"img": src.name, "kind": q["kind"], "text": q["text"]})
    JC._write(out / "items.json", {"id": s["id"], "items": items})
    print(f"{len(items)} questions, {len({i['img'] for i in items})} images -> {out}")
    return 0


def run(bundle: Path, model: str, judge: str) -> int:
    b = JC._json(bundle / "items.json"); info = {"id": b["id"]}
    if judge == "mock":
        j = MockJudge()
    else:
        d = Path(model)                                        # the folder keeps no revision: identify it by its small files
        info["model_sha256"] = {f: hashlib.sha256((d / f).read_bytes()).hexdigest() for f in ("config.json", "model.safetensors.index.json")}
        import torch
        import transformers
        info.update(torch=torch.__version__, transformers=transformers.__version__, gpu=torch.cuda.get_device_name(0))
        j = Qwen3VLJudge(model)
    t0, ans = time.time(), []
    for i, it in enumerate(b["items"]):
        y, text = j(str(bundle / "img" / it["img"]), it["kind"], it["text"], str(i)); ans.append({"y": y, "raw": text})
        if (i + 1) % 40 == 0:
            print(f"{i + 1}/{len(b['items'])} {time.time() - t0:.0f}s", flush=True)
    info.update(judge=Path(j.name).name, seconds=round(time.time() - t0, 1), answers=ans)
    JC._write(bundle / "answers.json", info); print("JUDGE2_DONE", len(ans))
    return 0


def compare(metrics: Path, bundle: Path, labels: Path | None) -> dict:
    s, a = JC._json(JC.folder(metrics) / "sample.json"), JC._json(bundle / "answers.json")
    if a["id"] != s["id"] or len(a["answers"]) != len(s["items"]):
        raise ValueError(f"answers belong to sample {a['id']} ({len(a['answers'])} items), not {s['id']} ({len(s['items'])})")
    r = JC.compare(metrics, labels, {it["key"]: x["y"] for it, x in zip(s["items"], a["answers"])})
    r["judge"] = a["judge"]
    r["unreadable"] = sum(not any(k in x["raw"].upper() for k in JC.Y) for x in a["answers"])     # parse() counts these as PARTIAL
    return r


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack"); p.add_argument("-o", "--out", default="runs/judge2")
    r = sub.add_parser("run"); r.add_argument("--model", default=""); r.add_argument("--judge", choices=["qwen3vl", "mock"], default="qwen3vl")
    c = sub.add_parser("compare"); c.add_argument("--labels", help="default: judge_check/labels.json next to the metrics folder")
    for x in (p, c):
        x.add_argument("--metrics", default="runs/p1/metrics_multi")
    for x in (r, c):
        x.add_argument("--bundle", default="runs/judge2")
    a = ap.parse_args(argv)
    if a.cmd == "pack":
        return pack(Path(a.metrics), Path(a.out))
    if a.cmd == "run":
        return run(Path(a.bundle), a.model, a.judge)
    try:
        res = compare(Path(a.metrics), Path(a.bundle), Path(a.labels) if a.labels else None)
    except (ValueError, FileNotFoundError) as e:
        print("CANNOT COMPARE:", e); return 2
    JC._write(Path(a.bundle) / "judge_check.json", res)
    print(f"Judge: {res['judge']} · {res['unreadable']} câu trả lời không đọc được\n\n{JC.table(res)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
