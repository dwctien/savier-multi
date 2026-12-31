"""scripts/check_chain.py on synthetic run dirs: each pass condition of the chain test fails on its own."""
import json
import sys
from datetime import datetime
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_chain  # noqa: E402

ARMS = {"A": 10, "I0": 60, "refs_only": 110, "I1": 160}


def _run(root: Path, name="chain_sdxl_s1234", noop=(), text_only=False) -> Path:
    run = root / name
    for pid in ("C008", "C042"):
        d = run / pid; d.mkdir(parents=True)
        for arm, v in ARMS.items():
            Image.new("RGB", (16, 16), (ARMS["refs_only"] if arm == "I1" and pid in noop else v,) * 3).save(d / f"{arm}.png")
        s1 = {"noop": pid in noop, "report_I0": {"main_subjects": ["a boat"]}, "llm_flags": []}
        (d / "stage1.json").write_text(json.dumps(s1), encoding="utf-8")
        (d / "unit.json").write_text(json.dumps({"images": {a: f"x/{pid}/{a}.png" for a in ARMS}}), encoding="utf-8")
    (run / "run.json").write_text(json.dumps({"ids": ["C008", "C042"], "text_only_arm": text_only}), encoding="utf-8")
    return run


def _edit(f: Path, **kw):
    f.write_text(json.dumps({**json.loads(f.read_text(encoding="utf-8")), **kw}), encoding="utf-8")


def _check(run, *extra):
    out = run.parent / "report.md"
    return check_chain.main(["--run", str(run), "-o", str(out), *map(str, extra)]), out.read_text(encoding="utf-8")


def test_good_chain_passes_and_truncated_is_only_reported(tmp_path):
    run = _run(tmp_path, noop=("C042",))
    _edit(run / "C008/stage1.json", llm_flags=[{"agent": "C", "step": "evidence_card", "flag": "_truncated", "detail": "True"}])
    t = 1_800_000_000
    stamp = lambda s: datetime.fromtimestamp(t + s).strftime("%Y/%m/%d %H:%M:%S.000")  # noqa: E731
    csv, times, log = tmp_path / "gpu.csv", tmp_path / "times.tsv", tmp_path / "log"
    csv.write_text(f"timestamp, utilization.gpu [%], memory.used [MiB]\n{stamp(5)}, 90 %, 12000 MiB\n{stamp(15)}, 90 %, 50000 MiB\n2026/", encoding="utf-8")
    times.write_text(f"gen0_sdxl\t{t}\t{t + 10}\nllm\t{t + 11}\t{t + 20}\n", encoding="utf-8"); log.write_text("fine", encoding="utf-8")
    rc, md = _check(run, "--times", times, "--gpu-csv", csv, "--log", log, "--grid", tmp_path / "grid.png")
    assert rc == 0 and "PASS" in md and "C/evidence_card" in md
    assert "| gen0_sdxl | 10 | 12000 |" in md and "| llm | 9 | 50000 |" in md
    assert (tmp_path / "grid.png").exists()


@pytest.mark.parametrize("breakage,expected", [
    (lambda r: (r / "C008/refs_only.png").unlink(), "missing image refs_only"),
    (lambda r: _edit(r / "C042/unit.json", images={**{a: f"{a}.png" for a in ARMS}, "I1": "I0.png"}), "missing image I1"),
    (lambda r: (r / "C008/stage1.json").unlink(), "no stage1.json"),
    (lambda r: _edit(r / "C008/stage1.json", llm_flags=[{"agent": "O", "step": "I0", "flag": "_error", "detail": "boom"}]), "_error in O/I0"),
    (lambda r: _edit(r / "C008/stage1.json", report_I0={"main_subjects": []}), "Observer gave no observation"),
    (lambda r: _edit(r / "C008/stage1.json", noop=True), "no-op but I1 differs"),
    (lambda r: _edit(r / "run.json", text_only_arm=True), "missing image I1_text_only"),
])
def test_each_condition_fails_alone(tmp_path, breakage, expected):
    run = _run(tmp_path); breakage(run)
    rc, md = _check(run)
    assert rc == 1 and "FAIL" in md and expected in md


def _with_prompt_ids(run):
    for pid in ("C008", "C042"):
        _edit(run / pid / "unit.json", prompt_id=pid)
    return run


def test_judge_format_reports_only_a_count(tmp_path, monkeypatch):
    import savier_m.judge
    run = _with_prompt_ids(_run(tmp_path))
    rc, md = _check(run, "--judge", "mock")
    assert rc == 0 and "expected format: 10/10" in md
    assert not any(w in md for w in ("YES", "PARTIAL", " NO "))
    monkeypatch.setattr(savier_m.judge.MockJudge, "__call__", lambda self, *a, **k: (0.5, "Maybe"))
    rc, md = _check(run, "--judge", "mock")
    assert rc == 1 and "judge format 0/10" in md and "Maybe" not in md


def test_traceback_in_log_fails(tmp_path):
    log = tmp_path / "log"; log.write_text("x\nTraceback (most recent call last):\n", encoding="utf-8")
    rc, md = _check(_run(tmp_path), "--log", log)
    assert rc == 1 and "Traceback in the log" in md
