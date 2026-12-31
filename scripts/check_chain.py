"""Pass conditions of the technical chain test (scripts/vast/chain.sh). Mechanical checks only, no quality score.

    python -X utf8 scripts/check_chain.py --run runs/smoke/chain_sdxl_s1234 --run runs/smoke/chain_flux_s1234 \
        --times runs/smoke/chain_times.tsv --gpu-csv <csv> --log <log> -o runs/smoke/chain_report.md --grid runs/smoke/chain_grid.png

Passes when, for every prompt of every run: all arms have their own image, no agent call returned _error, the Observer gave at
least one observation, and a no-op unit has I1 equal to refs_only (mean absolute pixel difference <= 1); and the log holds no Traceback.
Calls flagged _truncated are listed but do not fail the test. Stage times, seconds per image and peak GPU memory are reported
when the files are given. Exit 1 if a condition fails.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from parity_paper import _mad, _median, _n_obs  # noqa: E402

NOOP_MAX_MAD = 1.0


def _json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def check_unit(run: Path, pid: str, text_only: bool) -> dict:
    """One prompt of one run: list of problems, plus the facts for the report."""
    d, problems = run / pid, []
    s1 = _json(d / "stage1.json") if (d / "stage1.json").exists() else None
    unit = _json(d / "unit.json") if (d / "unit.json").exists() else None
    noop = bool(s1 and s1["noop"])
    arms = ["A", "I0", "refs_only", "I1"] + (["I1_text_only"] if text_only and not noop else [])
    for arm in arms:                                     # own file per arm: I1 must not fall back to I0 when there are references
        named = Path((unit or {}).get("images", {}).get(arm, "")).name
        if named != f"{arm}.png" or not (d / f"{arm}.png").is_file():
            problems.append(f"missing image {arm}")
    if s1 is None:
        return {"pid": pid, "noop": None, "n_obs": 0, "truncated": [], "mad": None, "problems": problems + ["no stage1.json"]}
    call = lambda f: f"{f['agent']}/{f['step']}"  # noqa: E731
    problems += [f"_error in {call(f)}: {f['detail']}" for f in s1["llm_flags"] if f["flag"] == "_error"]
    n_obs, mad = _n_obs(s1["report_I0"]), None
    if n_obs < 1:
        problems.append("Observer gave no observation")
    if noop and (d / "I1.png").is_file() and (d / "refs_only.png").is_file():
        mad, _ = _mad(d / "I1.png", d / "refs_only.png")
        if mad is None or mad > NOOP_MAX_MAD:
            problems.append(f"no-op but I1 differs from refs_only (MAD {mad})")
    return {"pid": pid, "noop": noop, "n_obs": n_obs, "truncated": [call(f) for f in s1["llm_flags"] if f["flag"] == "_truncated"],
            "mad": mad, "problems": problems}


def seconds_per_image(run: Path, ids: list[str]) -> float | None:
    """Median gap between consecutive gen0 images inside a prompt (file times, so only meaningful on the machine that made them)."""
    gaps = []
    for pid in ids:
        t = [(run / pid / f"{a}.png").stat().st_mtime for a in ("A", "I0", "refs_only") if (run / pid / f"{a}.png").exists()]
        gaps += [b - a for a, b in zip(t, t[1:])]
    return _median(gaps)


def gpu_samples(csv: Path) -> list[tuple[float, int]]:
    """(epoch seconds, MiB used) from nvidia-smi --query-gpu=timestamp,utilization.gpu,memory.used; broken lines are skipped."""
    out = []
    for line in csv.read_text(encoding="utf-8", errors="replace").splitlines():
        c = [x.strip() for x in line.split(",")]
        try:
            out.append((datetime.strptime(c[0], "%Y/%m/%d %H:%M:%S.%f").timestamp(), int(c[2].split()[0])))
        except (ValueError, IndexError):
            continue
    return out


def grid(runs: list[tuple[Path, list[str]]], out: Path, cell: int = 384) -> None:
    from PIL import Image, ImageDraw
    arms = ["A", "I0", "refs_only", "I1"]
    rows = [(run, pid) for run, ids in runs for pid in ids]
    im = Image.new("RGB", (len(arms) * cell, len(rows) * (cell + 18)), "white"); dr = ImageDraw.Draw(im)
    for r, (run, pid) in enumerate(rows):
        for c, arm in enumerate(arms):
            x, y, f = c * cell, r * (cell + 18), run / pid / f"{arm}.png"
            dr.text((x + 3, y + 3), f"{run.name} {pid} {arm}", fill=(20, 20, 20))
            if f.is_file():
                t = Image.open(f).convert("RGB"); t.thumbnail((cell, cell)); im.paste(t, (x, y + 18))
    im.save(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="append", required=True)
    ap.add_argument("--times"); ap.add_argument("--gpu-csv"); ap.add_argument("--log")
    ap.add_argument("-o", "--out", required=True); ap.add_argument("--grid")
    a = ap.parse_args(argv)
    md, bad, runs = ["# Chain test\n"], [], []
    md.append("\n| run | prompt | no-op | observations | _truncated | MAD I1 vs refs_only (no-op) | problems |\n|---|---|---|---:|---|---:|---|\n")
    for run in map(Path, a.run):
        cfg = _json(run / "run.json"); runs.append((run, cfg["ids"]))
        for pid in cfg["ids"]:
            u = check_unit(run, pid, bool(cfg.get("text_only_arm")))
            bad += [f"{run.name}/{pid}: {p}" for p in u["problems"]]
            md.append(f"| {run.name} | {pid} | {u['noop']} | {u['n_obs']} | {', '.join(u['truncated']) or '–'} | "
                      f"{'–' if u['mad'] is None else format(u['mad'], '.2f')} | {'; '.join(u['problems']) or '–'} |\n")
    if a.log and "Traceback (most recent call last)" in Path(a.log).read_text(encoding="utf-8", errors="replace"):
        bad.append("Traceback in the log")
    if a.times:
        gpu = gpu_samples(Path(a.gpu_csv)) if a.gpu_csv else []
        md.append("\n| stage | seconds (model load included) | peak GPU MiB |\n|---|---:|---:|\n")
        for line in Path(a.times).read_text(encoding="utf-8").splitlines():
            label, t0, t1 = line.split("\t")
            mem = [m for t, m in gpu if int(t0) <= t <= int(t1)]
            md.append(f"| {label} | {int(t1) - int(t0)} | {max(mem) if mem else '–'} |\n")
    md.append("\n")
    for run, ids in runs:
        s = seconds_per_image(run, ids)
        md.append(f"- {run.name}: {'–' if s is None else format(s, '.1f')} s per gen0 image (median)\n")
    md.append("\n**Result: " + ("PASS**\n" if not bad else "FAIL**\n" + "".join(f"- {b}\n" for b in bad)))
    Path(a.out).write_text("".join(md), encoding="utf-8")
    if a.grid:
        grid(runs, Path(a.grid))
    print("".join(md))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
