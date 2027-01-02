"""Merge the exported review into the drafts of the test35 page (35 prompts + C008 and C019).

    python -X utf8 scripts/merge_review_test35.py [--review data/multi/contracts_v3_test35_review.json]

Writes data/multi/contracts_v3_test35.json and data/multi/contracts_v3_c008_c019.json (= draft + review). The drafts are not
touched and nothing is frozen here. Items whose content changed after the prompt was ticked are printed; such a prompt is
written as llm_draft until the reviewer confirms the change on the page ("Đã xem thay đổi") and exports again.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from savier_m.contracts import REVIEW_LEVELS, validate  # noqa: E402
from savier_m.review import apply_review, reconcile  # noqa: E402

M = ROOT / "data/multi"
FILES = {"contracts_v3_c008_c019_draft.json": "contracts_v3_c008_c019.json", "contracts_v3_test35_draft.json": "contracts_v3_test35.json"}
BASE = M / "contracts_v3_test35_review_base.json"


def merge(drafts: dict[str, dict], review: dict, base: dict) -> tuple[dict[str, dict], dict]:
    """drafts: file name -> draft file content. Returns the same files with the review applied, and the report."""
    contracts = {p: c for d in drafts.values() for p, c in d["contracts"].items()}
    review, report = reconcile(contracts, review, base)
    for r in review["prompts"].values():                     # ticked on the page = read in full
        if r.get("status") == "verified":
            r.setdefault("review_level", "full")
    done = apply_review(contracts, review)
    for c in done.values():
        c["verification"].setdefault("review_level", "none")
    for pid, r in report.items():
        done[pid]["verification"]["changed_after_review"] = r["changed"]
    out = {}
    for name, d in drafts.items():
        cs = {p: done[p] for p in d["contracts"]}
        n = sum(c["verification"]["status"] == "verified" for c in cs.values())
        out[name] = {**d, "contracts": cs, "note": f"Bản nháp + review của {review.get('reviewer')} ({review.get('exported_at')}); "
                                                   f"{n}/{len(cs)} prompt đã duyệt (verified). Mức duyệt từng prompt: verification.review_level. Chưa đóng băng. Chỉ dùng để đánh giá."}
    return out, report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", type=Path, default=M / "contracts_v3_test35_review.json")
    ap.add_argument("--out-dir", type=Path, default=M)
    a = ap.parse_args(argv)
    if not a.review.exists():
        print(f"no review file: {a.review}"); return 2
    J = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
    merged, report = merge({n: J(M / n) for n in FILES}, J(a.review), J(BASE)["prompts"])
    for pid, r in report.items():
        print(f"{pid}: changed after review (ticked: {r['status_on_page'] == 'verified'})")
        for iid, what in r["changed"].items():
            print(f"   {what:8} {iid}")
        for iid in r["dropped_edits"]:
            print(f"   your edit of {iid} no longer applies, the draft dropped the item")
    errs = [e for d in merged.values() for c in d["contracts"].values() for e in validate(c)]
    for e in errs:
        print("ERR", e)
    if errs:
        return 1
    for name, d in merged.items():
        (a.out_dir / FILES[name]).write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        cs = d["contracts"].values()
        print("wrote", FILES[name], f"· verified {sum(c['verification']['status'] == 'verified' for c in cs)}/{len(cs)}")
    for level in REVIEW_LEVELS:
        print(f"{level:13}", " ".join(sorted(p for d in merged.values() for p, c in d["contracts"].items() if c["verification"]["review_level"] == level)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
