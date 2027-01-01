"""Counts for the data table: entities, cues, look-alikes, relations, leaks, scene items and distinct source URLs per contract file.

    python -X utf8 scripts/contract_stats.py data/multi/contracts_v3_dev15.json data/multi/contracts_v3_test35_draft.json
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from savier_m.contracts import load  # noqa: E402


def count(contracts) -> dict[str, int]:
    cs = list(contracts)
    ents = [e for c in cs for e in c["entities"]]
    cues, conf = [r for e in ents for r in e["required"]], [x for e in ents for x in e.get("confusables", [])]
    rel = [r for c in cs for r in c["relations"]]
    return {"prompts": len(cs), "entities": len(ents), "contextual": sum(e["evaluable"] == "contextual" for e in ents),
            "required": sum(r["scoring"] == "required" for r in cues), "conditional": sum(r["scoring"] == "conditional" for r in cues),
            "from_v2": sum("from_v2" in r for r in cues), "unverified": sum(bool(r.get("source_unverified")) for r in cues),
            "confusables": len(conf), "binding": sum(r["group"] == "binding" for r in rel), "spatial": sum(r["group"] == "spatial" for r in rel),
            "leaks": sum(len(c.get("leaks", [])) for c in cs), "scene": sum(len(c.get("scene", [])) for c in cs),
            "urls": len({x["source"] for x in cues + conf if x.get("source", "").startswith("http")})}


if __name__ == "__main__":
    files = {Path(p).stem: list(load(p).values()) for p in sys.argv[1:]}
    rows = {**{k: count(v) for k, v in files.items()}, "total": count(c for v in files.values() for c in v)}
    print("| |", " | ".join(rows), "|\n|---|" + "---:|" * len(rows))
    for k in rows["total"]:
        print(f"| {k} |", " | ".join(str(r[k]) for r in rows.values()), "|")
