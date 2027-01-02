"""Second judge (Qwen3-VL-8B) on exactly the questions of the hand-labelled sample: same images, same wording, same agreement
computation as scripts/judge_check.py. It checks how robust the main judge is; it does not replace it.

    # CPU, where the pilot results are: images and questions in random order, without arm, generator, seed or prompt
    python -X utf8 scripts/judge_second.py pack -o runs/judge2
    # GPU (scripts/hpc/judge_second.sbatch)
    python -X utf8 scripts/judge_second.py run --bundle runs/judge2 --model <folder of Qwen3-VL-8B-Instruct>
    # CPU, after copying runs/judge2/answers.json back
    python -X utf8 scripts/judge_second.py compare --bundle runs/judge2

All questions of the pilot (robustness of the differences between arms; the main judge stays the main judge):

    python -X utf8 scripts/judge_second.py pack-all -o runs/judge2_all                       # items.json with the sha256 of every image
    # GPU (scripts/hpc/judge_second_all.sbatch); images may lie in several folders; a second start continues where the first one stopped
    python -X utf8 scripts/judge_second.py run-all --bundle runs/judge2_all --images runs/judge2/img runs/judge2_all/img --model <folder>
    python -X utf8 scripts/judge_second.py rebuild --bundle runs/judge2_all --out runs/p1_judge2   # metrics_multi/ as eval_multi.py writes it
    python -X utf8 scripts/judge_second.py robust --main runs/p1/analysis --second runs/p1_judge2/analysis -o runs/p1_judge2/two_judges

Nothing is written into the folder of the pilot.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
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


# ------------------------------------------------------------------------------------------------ all questions of the pilot
def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _items_id(items: list[dict]) -> str:
    return hashlib.sha256(json.dumps(items, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]


def pack_all(metrics: Path, out: Path) -> int:
    """Every question in the (already shuffled) order of raw_judge.json. Images are not copied: items.json lists their sha256."""
    items, sha = [], {}
    for q in JC._json(metrics / "raw_judge.json"):
        src = JC.blind_image(metrics, q["img"])
        if src.name not in sha:
            sha[src.name] = _sha(src)
        items.append({"img": src.name, "kind": q["kind"], "text": q["text"]})
    out.mkdir(parents=True, exist_ok=True)
    JC._write(out / "items.json", {"id": _items_id(items), "images": sha, "items": items})
    print(f"{len(items)} questions, {len(sha)} images -> {out}")
    return 0


def find_images(sha: dict[str, str], folders: list[Path]) -> dict[str, Path]:
    """File of every image, with the right content. ValueError lists what is missing or different."""
    got, bad = {}, []
    for name, h in sha.items():
        p = next((d / name for d in folders if (d / name).is_file()), None)
        if p is None:
            bad.append(f"{name}: missing")
        elif _sha(p) != h:
            bad.append(f"{name}: wrong sha256 in {p.parent}")
        else:
            got[name] = p
    if bad:
        raise ValueError(f"{len(bad)} of {len(sha)} images not usable: " + "; ".join(bad[:5]))
    return got


def read_answers(f: Path) -> tuple[dict | None, dict[int, dict]]:
    """(header, answers by index) of answers.jsonl. A last line cut off by an interruption is dropped, also from the file."""
    if not f.exists():
        return None, {}
    data = f.read_bytes(); whole = data[:data.rfind(b"\n") + 1]
    if len(whole) != len(data):
        f.write_bytes(whole)
    lines = [json.loads(x) for x in whole.decode("utf-8").splitlines()]
    return (lines[0] if lines else None), {x["i"]: x for x in lines[1:]}


def run_all(bundle: Path, folders: list[Path], model: str, judge: str, limit: int | None = None) -> int:
    b = JC._json(bundle / "items.json"); f = bundle / "answers.jsonl"
    if _items_id(b["items"]) != b["id"]:
        raise ValueError("items.json was changed after packing")
    files = find_images(b["images"], folders)                  # before the model is loaded
    head = {"id": b["id"], "judge": Path(model).name if judge != "mock" else "mock"}
    if judge != "mock":
        head["model_sha256"] = {x: _sha(Path(model) / x) for x in ("config.json", "model.safetensors.index.json")}
        import torch
        import transformers
        head.update(torch=torch.__version__, transformers=transformers.__version__)
    old, done = read_answers(f)
    if old is not None and old != head:
        raise ValueError(f"{f} was started with another set-up: {old}")
    todo = [i for i in range(len(b["items"])) if i not in done][:limit]
    print(f"{len(done)} answers present, {len(todo)} to do", flush=True)
    if todo:
        j = MockJudge() if judge == "mock" else Qwen3VLJudge(model)
        t0 = time.time()
        with f.open("a", encoding="utf-8", newline="\n") as h:
            if old is None:
                h.write(json.dumps(head) + "\n")
            for n, i in enumerate(todo, 1):
                it = b["items"][i]; y, text = j(str(files[it["img"]]), it["kind"], it["text"], f"{it['img']}")
                h.write(json.dumps({"i": i, "y": y, "raw": text}, ensure_ascii=False) + "\n"); h.flush()
                if n % 200 == 0:
                    print(f"{n}/{len(todo)} {time.time() - t0:.0f}s", flush=True)
    n = len(read_answers(f)[1]); print("JUDGE2_ALL_DONE" if n == len(b["items"]) else "JUDGE2_ALL_INCOMPLETE", n)
    return 0


def rebuild(metrics: Path, bundle: Path, out: Path, contracts: str) -> int:
    """Score the answers with eval_multi.py itself (labels instead of a model): same contracts, tau, pairs and averaging as the main judge.
    Then the hand-labelled sample is put next to it, where analyze_pilot.py looks for it. Prints no score."""
    import eval_multi
    if out.resolve() == metrics.parent.resolve():
        raise ValueError("--out is the folder of the pilot")
    b = JC._json(bundle / "items.json"); head, ans = read_answers(bundle / "answers.jsonl"); raw = JC._json(metrics / "raw_judge.json")
    if head is None or head["id"] != b["id"] or len(ans) != len(b["items"]):
        raise ValueError(f"{len(ans)} of {len(b['items'])} answers, or answers of another bundle")
    if [(JC.blind_image(metrics, q["img"]).name, q["kind"], q["text"]) for q in raw] != [(i["img"], i["kind"], i["text"]) for i in b["items"]]:
        raise ValueError("the bundle does not match raw_judge.json")
    m = out / "metrics_multi"; (m / "_blind").mkdir(parents=True, exist_ok=True)
    for name in b["images"]:                                   # links: eval_multi.py copies only what is not there
        if not (m / "_blind" / name).exists():
            try:
                os.link(metrics / "_blind" / name, m / "_blind" / name)
            except OSError:                                    # another drive
                shutil.copyfile(metrics / "_blind" / name, m / "_blind" / name)
    lab = out / f"{head['judge']}.json"; JC._write(lab, {q["label_key"]: ans[i]["y"] for i, q in enumerate(raw)})
    old = JC._json(metrics / "metrics_multi.json"); cfg = old["config"]; file = {q["key"]: JC.blind_image(metrics, q["img"]).name for q in raw}
    # same order of images as in the first scoring: the bootstrap of the pairs depends on it
    JC._write(out / "images.json", [{**{k: r[k] for k in ("run", "pid", "arm", "seed")}, "image": file[key]} for key, r in old["per_image"].items()])
    pairs = list(dict.fromkeys(k.split("|")[1].replace("->", ":") for k in old["pairs"]))
    rc = eval_multi.main(["score", "--contracts", contracts, "--images", str(out / "images.json"), "-o", str(m), "--judge", "labels", "--labels", str(lab),
                          "--tau", str(cfg["tau"]), "--seed", str(cfg["seed"]), "--quiet-tables", *[x for p in pairs for x in ("--pair", p)]])
    if JC._json(m / "metrics_multi.json")["per_image"].keys() != old["per_image"].keys():
        raise ValueError("other images than the main judge")
    (out / "judge_check").mkdir(exist_ok=True)
    for x in ("sample.json", "labels.json"):
        if (JC.folder(metrics) / x).exists():
            shutil.copyfile(JC.folder(metrics) / x, out / "judge_check" / x)
    return rc


LOW_TRUST = {"CCR"}                                            # too little agreement with the hand labels: shown, never concluded from


def verdict(metric: str, a: dict | None, b: dict | None) -> str:
    """Rule written before the numbers existed (P1-pilot/analysis.md): robust = both judges have the same sign and the 95% interval
    of the MAIN judge (a) excludes 0."""
    if a is None or b is None:
        return "–"
    if metric in LOW_TRUST:
        return "không kết luận"
    if a["mean"] * b["mean"] <= 0:
        return "khác chiều" if a["mean"] * b["mean"] < 0 else "không vững (có hiệu bằng 0)"
    return "**vững**" if a["lo"] > 0 or a["hi"] < 0 else "cùng chiều, KTC chứa 0"


def robust(main_: Path, second: Path) -> tuple[str, dict]:
    a, b = (JC._json(d / "analysis_tables.json")["deltas"] for d in (main_, second))
    if a.keys() != b.keys() or any(a[k].keys() != b[k].keys() for k in a):
        raise ValueError("the two analyses have different rows")
    f = lambda x: "–" if x is None else f"{x['mean']:.1f} [{x['lo']:.1f}, {x['hi']:.1f}]"  # noqa: E731
    js, md = {}, ["# P1-pilot: hiệu ghép cặp giữa các nhánh, hai judge cạnh nhau\n\nJudge chính Qwen2.5-VL-7B, judge thứ hai Qwen3-VL-8B; **cả hai trượt cổng** "
                  "kiểm judge. Hiệu [KTC 95%], bootstrap theo prompt.\n\n**Vững** = hai judge cùng chiều và KTC 95% của judge chính không chứa 0 (quy tắc viết "
                  "trước khi có số). Không hiệu chỉnh đa so sánh.\nREG, FIX là tỉ lệ nên không âm: không xét \"vững\". CCR: độ tin cậy thấp (κ 0,13 và 0,04, n = 30), không kết luận.\n"]
    for g in dict.fromkeys(k.split("|")[0] for k in a):
        md.append(f"\n## {g}\n\n| hiệu | số đo | judge chính | judge thứ hai | |\n|---|---|---:|---:|---|\n"); rows = [k for k in a if k.split("|")[0] == g]
        for c in a[rows[0]]:
            for k in rows:
                m = k.split("|")[1]; x, y = a[k][c], b[k][c]
                v = "–" if m.startswith(("REG", "FIX")) else verdict(m, x, y)
                js[f"{k}|{c}"] = {"main": x, "second": y, "verdict": v.strip("*")}
                md.append(f"| {c} | {m} | {f(x)} | {f(y)} | {v} |\n")
    return "".join(md), js


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pack"); p.add_argument("-o", "--out", default="runs/judge2")
    r = sub.add_parser("run"); r.add_argument("--model", default=""); r.add_argument("--judge", choices=["qwen3vl", "mock"], default="qwen3vl")
    c = sub.add_parser("compare"); c.add_argument("--labels", help="default: judge_check/labels.json next to the metrics folder")
    for x in (p, c):
        x.add_argument("--metrics", default="runs/p1/metrics_multi")
    for x in (r, c):
        x.add_argument("--bundle", default="runs/judge2")
    pa = sub.add_parser("pack-all"); pa.add_argument("-o", "--out", default="runs/judge2_all")
    ra = sub.add_parser("run-all"); ra.add_argument("--images", nargs="+", required=True); ra.add_argument("--model", default="")
    ra.add_argument("--judge", choices=["qwen3vl", "mock"], default="qwen3vl"); ra.add_argument("--limit", type=int)
    rb = sub.add_parser("rebuild"); rb.add_argument("--out", default="runs/p1_judge2")
    rb.add_argument("--contracts", default="data/multi/contracts_v3_dev15.json")
    ro = sub.add_parser("robust"); ro.add_argument("--main", default="runs/p1/analysis"); ro.add_argument("--second", default="runs/p1_judge2/analysis")
    ro.add_argument("-o", "--out", default="runs/p1_judge2/two_judges")
    for x in (pa, rb):
        x.add_argument("--metrics", default="runs/p1/metrics_multi")
    for x in (ra, rb):
        x.add_argument("--bundle", default="runs/judge2_all")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "pack-all":
            return pack_all(Path(a.metrics), Path(a.out))
        if a.cmd == "run-all":
            return run_all(Path(a.bundle), [Path(x) for x in a.images], a.model, a.judge, a.limit)
        if a.cmd == "rebuild":
            return rebuild(Path(a.metrics), Path(a.bundle), Path(a.out), a.contracts)
        if a.cmd == "robust":
            md, js = robust(Path(a.main), Path(a.second)); out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
            out.with_suffix(".md").write_text(md, encoding="utf-8"); JC._write(out.with_suffix(".json"), js); print(f"-> {out}.md"); return 0
    except ValueError as e:
        print("FAIL:", e); return 2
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
