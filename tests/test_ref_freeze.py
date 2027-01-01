"""The freeze check: both manifests are well formed, and a missing, changed or extra photo is reported."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import verify_ref_freeze as V  # noqa: E402


@pytest.mark.parametrize("name,prompts", [("simple", "data/prompts_simple.json"), ("complex", "data/multi/prompts_complex.json")])
def test_manifest_covers_every_prompt(name, prompts):
    man = json.loads((ROOT / V.SETS[name][1]).read_text(encoding="utf-8"))
    ids = [p["id"] for p in json.loads((ROOT / prompts).read_text(encoding="utf-8"))]
    assert sorted({f.split("/")[0] for f in man["files"]}) == ids and man["n_prompts"] == len(ids) and man["n_images"] == len(man["files"])


def test_reports_missing_changed_and_extra(tmp_path, capsys):
    sel = tmp_path / "selected/S001"; sel.mkdir(parents=True)
    for n in ("01.jpg", "02.jpg"):
        (sel / n).write_bytes(n.encode())
    files = {f"S001/{n}": {"sha256": hashlib.sha256(n.encode()).hexdigest()} for n in ("01.jpg", "02.jpg")}
    man = tmp_path / "m.json"; man.write_text(json.dumps({"frozen_at": "now", "files": files}), encoding="utf-8")
    args = ["--root", str(tmp_path), "--manifest", str(man)]
    assert V.main(args) == 0
    (sel / "01.jpg").unlink(); (sel / "02.jpg").write_bytes(b"other"); (sel / "03.jpg").write_bytes(b"new")
    assert V.main(args) == 1
    out = capsys.readouterr().out
    assert "missing S001/01.jpg" in out and "changed S001/02.jpg" in out and "extra S001/03.jpg" in out
