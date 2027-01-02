"""Frozen contracts and prompts of ViCuP-C."""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import verify_contract_freeze as F  # noqa: E402


def test_nothing_changed_since_the_freeze():
    assert F.problems() == []


def test_a_change_is_reported_and_line_ends_are_not(tmp_path):
    files = json.loads(F.MANIFEST.read_text(encoding="utf-8"))["files"]
    for f in files:
        (tmp_path / f).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(ROOT / f, tmp_path / f)
    p = tmp_path / "data/multi/prompts_complex.json"; lf = p.read_bytes().replace(b"\r\n", b"\n")
    p.write_bytes(lf.replace(b"\n", b"\r\n")); assert F.problems(tmp_path) == []
    p.write_bytes(lf + b" "); assert F.problems(tmp_path) == ["data/multi/prompts_complex.json: changed after the freeze"]


def test_contract_in_force_follows_the_prompts_and_the_freeze_verifies_nothing():
    m = json.loads(F.MANIFEST.read_text(encoding="utf-8")); cs = F.frozen_contracts()
    prompts = {p["id"]: p for p in json.loads((ROOT / "data/multi/prompts_complex.json").read_text(encoding="utf-8"))}
    assert set(cs) == set(prompts) and len(cs) == 50 and all(cs[p]["prompt_text_en"] == prompts[p]["text_en"] for p in cs)
    assert {p for p, f in m["contract_in_force"].items() if "c008_c019" in f} == {"C008", "C019"}
    new = {p: c["verification"] for p, c in cs.items() if "review_level" in c["verification"]}
    level = lambda x: [v["status"] for v in new.values() if v["review_level"] == x]  # noqa: E731
    assert level("full") == ["verified"] * 8 and level("marked_items") == ["llm_draft"] * 13 and level("none") == ["llm_draft"] * 16
