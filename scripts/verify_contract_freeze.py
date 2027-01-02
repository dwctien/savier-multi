"""The contracts and prompts of ViCuP-C are frozen: compare them with data/multi/contract_freeze_manifest.json.

    python -X utf8 scripts/verify_contract_freeze.py

Frozen is not the same as read: verification.status / review_level say how far a person has read each contract.
sha256 is taken over the text with LF line ends, so a checkout on Windows gives the same value.
A later change needs a new version with a reason, before any image of test35 exists (docs/contract_v3.md).
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from savier_m.contracts import load  # noqa: E402

MANIFEST = ROOT / "data/multi/contract_freeze_manifest.json"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def problems(root: Path = ROOT, manifest: Path = MANIFEST) -> list[str]:
    out = []
    for name, h in json.loads(manifest.read_text(encoding="utf-8"))["files"].items():
        p = root / name
        if not p.exists():
            out.append(f"{name}: missing")
        elif sha(p) != h:
            out.append(f"{name}: changed after the freeze")
    return out


def frozen_contracts(ids: list[str] | None = None, root: Path = ROOT, manifest: Path = MANIFEST) -> dict[str, dict]:
    """The contract in force of every prompt (C008 and C019: the file for the new sentences). Evaluation only. Refuses changed files."""
    bad = problems(root, manifest)
    if bad:
        raise ValueError("; ".join(bad))
    use = json.loads(manifest.read_text(encoding="utf-8"))["contract_in_force"]; files = {f: load(root / f) for f in set(use.values())}
    return {p: files[use[p]][p] for p in (ids or sorted(use))}


if __name__ == "__main__":
    bad = problems()
    for b in bad:
        print("FAIL", b)
    print(f"contract freeze: {len(json.loads(MANIFEST.read_text(encoding='utf-8'))['files'])} files, {len(bad)} problems")
    raise SystemExit(1 if bad else 0)
