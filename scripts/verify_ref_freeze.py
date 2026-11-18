"""Check that the reference photos on this machine are exactly the frozen set (data/multi/ref_freeze_manifest.json).

    python -X utf8 scripts/verify_ref_freeze.py [--root data/reference_images_complex]

Exit 1 on any missing, changed or extra file in selected/. Run before every job that conditions on references.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(ROOT / "data/reference_images_complex"))
    ap.add_argument("--manifest", default=str(ROOT / "data/multi/ref_freeze_manifest.json"))
    a = ap.parse_args(argv)
    man = json.loads(Path(a.manifest).read_text(encoding="utf-8"))
    sel = Path(a.root) / "selected"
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


if __name__ == "__main__":
    sys.exit(main())
