"""Entity-level evaluation for complex (multi-entity) prompts with contract v3.

    # 1. check contracts (CPU, no judge)
    python -X utf8 scripts/eval_multi.py validate --contracts data/multi/contracts_v3_dev15.json

    # 2. score images (GPU for the Qwen judge)
    python -X utf8 scripts/eval_multi.py score --contracts data/multi/contracts_v3_dev15.json \
        --images runs/pilot/images.json --pair I0:I1 -o runs/pilot/metrics_multi

images.json: [{"run": "SDXL", "pid": "C008", "arm": "I0", "seed": 5000, "image": "path/to.png"}, ...]

Protocol (same as scripts/eval_metrics.py, so the two can be compared):
  - contracts are frozen before generation and used only here;
  - the judge sees one image + one statement, never the prompt, the arm or the original file name
    (images are copied to hashed names first); question order is shuffled with a fixed seed;
  - per (run, arm): average over seeds inside a prompt first, then bootstrap over prompts.
Metric definitions: savier_m/metrics.py.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import shutil
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from savier_m import contracts as C  # noqa: E402
from savier_m import metrics as M  # noqa: E402

METRICS = ("E-VCFS", "ESR", "AllEnt", "BIND", "REL", "LEAK", "CCR", "SCENE", "E-ctx", "E-cond",
           "E-VCFS-sv", "ESR-sv", "AllEnt-sv")
LOWER_BETTER = {"LEAK", "CCR"}


def cmd_validate(a) -> int:
    cs = C.load(a.contracts)
    bad = 0
    for pid, c in cs.items():
        errs = C.validate(c)
        bad += len(errs)
        for e in errs:
            print("ERR", e)
    nq = sum(len(C.questions(c)) for c in cs.values())
    ne = sum(len(c["entities"]) for c in cs.values())
    draft = sorted(pid for pid, c in cs.items() if c["verification"]["status"] != "verified")
    unv = [(pid, r["id"]) for pid, c in cs.items() for e in c["entities"] for r in e["required"]
           if r.get("source_unverified") and r["scoring"] == "required"]
    no_sv = [f"{pid}/{e['name_vi']}" for pid, c in cs.items() for e in c["entities"] if e["evaluable"] == "direct"
             and not any(r["scoring"] == "required" and not r.get("source_unverified") for r in e["required"])]
    print(f"{len(cs)} contracts · {ne} entities · {nq} questions for one image per prompt · {bad} errors")
    print(f"verified {len(cs) - len(draft)}/{len(cs)}" + (f" · still draft: {' '.join(draft)}" if draft else ""))
    print(f"{len(unv)} scored cues flagged source_unverified · {len(no_sv)} direct entities left out of the *-sv metrics"
          + (f": {', '.join(no_sv)}" if no_sv else ""))
    if a.require_verified and draft:
        print("NOT READY TO FREEZE: every contract must be verified")
        return 1
    return 1 if bad else 0


def make_judge(a):
    if a.judge == "qwen":
        from savier_m.judge import QwenJudge
        return QwenJudge(a.judge_model)
    if a.judge == "labels":
        from savier_m.judge import LabelJudge
        return LabelJudge(a.labels)
    from savier_m.judge import MockJudge
    return MockJudge(a.seed)


def cmd_score(a) -> int:
    cs = C.load(a.contracts)
    items = json.loads(Path(a.images).read_text(encoding="utf-8"))
    items = [it for it in items if it["pid"] in cs]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    blind = out / "_blind"; blind.mkdir(exist_ok=True)

    # blind copies: the judge never sees run / arm / seed in the file name
    for it in items:
        key = f"{it['run']}|{it['pid']}|{it['arm']}|{it.get('seed', 0)}"
        h = hashlib.sha1(key.encode()).hexdigest()[:12]
        src = Path(it["image"])
        dst = blind / f"{h}{src.suffix or '.png'}"
        if not dst.exists():
            shutil.copy(src, dst)
        it.update({"key": key, "blind": str(dst), "hash": h})

    qs = []
    for it in items:
        for q in C.questions(cs[it["pid"]]):
            qs.append({**q, "key": it["key"], "img": it["blind"], "label_key": f"{it['hash']}|{q['qid']}"})
    random.Random(a.seed).shuffle(qs)
    judge = make_judge(a)
    print(f"{len(items)} images · {len(qs)} questions · judge {judge.name}", flush=True)
    t0 = time.time()
    for k, q in enumerate(qs):
        q["y"], q["raw"] = judge(q["img"], q["kind"], q["text"], key=q["label_key"])
        if k % 200 == 0:
            print(f"  {k}/{len(qs)} · {time.time() - t0:.0f}s", flush=True)
    (out / "raw_judge.json").write_text(json.dumps(qs, ensure_ascii=False, indent=1), encoding="utf-8")

    ans: dict[str, dict] = defaultdict(dict)
    for q in qs:
        ans[q["key"]][q["qid"]] = q["y"]
    per = {}
    for it in items:
        per[it["key"]] = {"run": it["run"], "pid": it["pid"], "arm": it["arm"], "seed": it.get("seed", 0),
                          **M.score_image(cs[it["pid"]], ans[it["key"]], tau=a.tau)}

    # aggregate: mean over seeds within (run, arm, pid), then bootstrap over prompts
    groups: dict[tuple, dict] = defaultdict(lambda: defaultdict(list))
    for r in per.values():
        g = groups[(r["run"], r["arm"])]
        for m in METRICS:
            g[(r["pid"], m)].append(r[m])
    summary = {}
    for (run, arm), g in groups.items():
        pids = sorted({p for p, _ in g})
        row = {}
        for m in METRICS:
            vals = []
            for p in pids:
                v = [x for x in g[(p, m)] if x is not None]
                vals.append(sum(v) / len(v) if v else None)
            row[m] = M.bootstrap(vals)
        summary[f"{run}|{arm}"] = row

    pairs = {}
    for spec in a.pair or []:
        x, y_ = spec.split(":")
        by = defaultdict(dict)
        for r in per.values():
            by[(r["run"], r["pid"], r["seed"])][r["arm"]] = r
        for run in sorted({r["run"] for r in per.values()}):
            regs, fixes, lost, won = defaultdict(list), defaultdict(list), [], []
            for (rr, pid, seed), arms in by.items():
                if rr != run or x not in arms or y_ not in arms:
                    continue
                d = M.reg_fix(arms[x], arms[y_])
                regs[pid].append(d["REG"]); fixes[pid].append(d["FIX"])
                lost += [f"{pid}/{seed}/{e}" for e in d["lost"]]; won += [f"{pid}/{seed}/{e}" for e in d["won"]]
            mean = lambda v: (sum(z for z in v if z is not None) / len([z for z in v if z is not None])) if any(z is not None for z in v) else None  # noqa: E731
            pairs[f"{run}|{x}->{y_}"] = {"REG": M.bootstrap([mean(v) for v in regs.values()]),
                                         "FIX": M.bootstrap([mean(v) for v in fixes.values()]),
                                         "lost": lost, "won": won}

    cfg = {"contracts": a.contracts, "judge": judge.name, "judge_calls": judge.calls, "tau": a.tau, "seed": a.seed,
           "n_images": len(items), "n_questions": len(qs)}
    (out / "metrics_multi.json").write_text(json.dumps({"config": cfg, "summary": summary, "pairs": pairs, "per_image": per},
                                                       ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    f = lambda b: "–" if b is None else f"{b['mean']:.1f} [{b['lo']:.1f}, {b['hi']:.1f}]"  # noqa: E731
    md = [f"# Entity-level metrics (contract v3)\n\nJudge `{judge.name}` · contracts `{a.contracts}` · tau {a.tau} · "
          f"bootstrap over prompts (seeds averaged first). ↓ = lower is better.\n\n",
          "| run · arm | " + " | ".join(m + (" ↓" if m in LOWER_BETTER else "") for m in METRICS) + " |\n",
          "|---|" + "---:|" * len(METRICS) + "\n"]
    for k, row in summary.items():
        md.append(f"| {k.replace('|', ' · ')} | " + " | ".join(f(row[m]) for m in METRICS) + " |\n")
    if pairs:
        md.append("\n| run · pair | REG ↓ | FIX |\n|---|---:|---:|\n")
        for k, d in pairs.items():
            md.append(f"| {k.replace('|', ' · ')} | {f(d['REG'])} | {f(d['FIX'])} |\n")
    (out / "metrics_multi.md").write_text("".join(md), encoding="utf-8")
    print(f"tables written to {out} (not shown: --quiet-tables)" if a.quiet_tables else "".join(md))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate"); v.add_argument("--contracts", default="data/multi/contracts_v3_dev15.json")
    v.add_argument("--require-verified", action="store_true", help="fail unless every contract is verified (use before freezing)")
    s = sub.add_parser("score")
    s.add_argument("--contracts", default="data/multi/contracts_v3_dev15.json")
    s.add_argument("--images", required=True, help="JSON list of {run, pid, arm, seed, image}")
    s.add_argument("-o", "--out", required=True)
    s.add_argument("--judge", choices=["qwen", "labels", "mock"], default="qwen")
    s.add_argument("--judge-model", default="Qwen/Qwen2.5-VL-7B-Instruct")
    s.add_argument("--labels", help="labels.json for --judge labels; keys '<blind hash>|<qid>'")
    s.add_argument("--pair", action="append", help="arm pair for REG/FIX, e.g. I0:I1 (repeatable)")
    s.add_argument("--tau", type=float, default=M.TAU, help="entity pass threshold on E_e")
    s.add_argument("--seed", type=int, default=7)
    s.add_argument("--quiet-tables", action="store_true",
                   help="write the result tables to files only (the judge is checked by hand before anyone sees them)")
    a = ap.parse_args(argv)
    return cmd_validate(a) if a.cmd == "validate" else cmd_score(a)


if __name__ == "__main__":
    raise SystemExit(main())
