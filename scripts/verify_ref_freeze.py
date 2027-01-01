"""Check that the reference photos on this machine are exactly the frozen sets (sha256 of every file in selected/).

    python -X utf8 scripts/verify_ref_freeze.py                    # complex set (default, run before every job with references)
    python -X utf8 scripts/verify_ref_freeze.py --set simple       # simple set, data/multi/ref_freeze_manifest_simple.json
    python -X utf8 scripts/verify_ref_freeze.py --set all
    python -X utf8 scripts/verify_ref_freeze.py [--root DIR] [--manifest FILE]    # another copy of one set

Exit 1 on any missing, changed or extra file in selected/. The default stays on the complex set because the machines that
only run complex prompts do not hold the simple photos.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETS = {"complex": ("data/reference_images_complex", "data/multi/ref_freeze_manifest.json"),
        "simple": ("data/reference_images_simple", "data/multi/ref_freeze_manifest_simple.json")}


def check(root: Path, manifest: Path) -> int:
    man = json.loads(manifest.read_text(encoding="utf-8"))
    sel = root / "selected"
    bad = []
    for rel, meta in man["files"].items():
        f = sel / rel
        if not f.is_file():
            bad.append(f"missing {rel}")
        elif hashlib.sha256(f.read_bytes()).hexdigest() != meta["sha256"]:
            bad.append(f"changed {rel}")
    extra = sorted(p.relative_to(sel).as_posix() for p in sel.rglob("*") if p.is_file()) if sel.exists() else []
    bad += [f"extra {r}" for r in extra if r not in man["files"]]
    for b in bad:
        print("REF_FREEZE", b)
    print(f"reference freeze ({man['frozen_at']}): {len(man['files'])} files, {len(bad)} problems")
    return 1 if bad else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=[*SETS, "all"], default="complex")
    ap.add_argument("--root"); ap.add_argument("--manifest")
    a = ap.parse_args(argv)
    if a.set == "all" and (a.root or a.manifest):
        ap.error("--root / --manifest need one set")
    rc = 0
    for name in SETS if a.set == "all" else [a.set]:
        root, man = SETS[name]
        rc |= check(Path(a.root or ROOT / root), Path(a.manifest or ROOT / man))
    return rc


if __name__ == "__main__":
    sys.exit(main())
