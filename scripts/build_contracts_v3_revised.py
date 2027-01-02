"""Draft contracts for C008 and C019 after their prompts were shortened to four entities (2027-01-01).

    python -X utf8 scripts/build_contracts_v3_revised.py      # -> data/multi/contracts_v3_c008_c019_draft.json

Starts from the frozen dev15 contracts (which stay as they are and belong to the OLD wording, used by P1-pilot), drops what
the new prompts no longer mention and merges `áo the` + `khăn xếp` into one entity, as C039 already has it. No cue is new.
The only new item is one scene statement in C008 (the boat on the lake): the boat is setting now, not an entity.
The result is an unreviewed draft: it goes through the review page like every other contract.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from build_contracts_v3 import EN  # noqa: E402
from savier_m.contracts import load, validate  # noqa: E402

FROZEN = ROOT / "data/multi/contracts_v3_dev15.json"
OUT = ROOT / "data/multi/contracts_v3_c008_c019_draft.json"


def keep(c: dict, eids: dict[str, str], drop: set[str]) -> dict:
    """Entities in `eids` (old id -> new id), and every relation / leak whose id is not in `drop`, with the new entity ids."""
    c = copy.deepcopy(c)
    c["entities"] = [{**e, "eid": eids[e["eid"]]} for e in c["entities"] if e["eid"] in eids]
    known = {x["id"] for k in ("relations", "leaks") for x in c[k]}
    assert drop <= known, drop - known
    for k in ("relations", "leaks"):
        c[k] = [{**x, "depends_on": sorted({eids[d] for d in x["depends_on"] if d in eids})} for x in c[k] if x["id"] not in drop]
    for lst in [e["required"] for e in c["entities"]] + [c["relations"]]:
        for x in lst:
            x.pop("reviewed_edit", None)                 # the edit is part of this draft now
    return c


def finish(c: dict, prompt: dict, notes: list[str]) -> dict:
    c.update(prompt_text_en=prompt["text_en"], prompt_text_vi=prompt["text_vi"])
    c["verification"] = {"status": "llm_draft", "drafted_by": "claude-opus-5-6", "reviewed_by": None, "notes_vi": notes, "changes_vi": []}
    return c


def c008(old: dict, prompt: dict) -> dict:
    c = keep(old, {"e2": "e1", "e3": "e2", "e4": "e3", "e5": "e4", "e6": "e4"}, {"c008_r_on_boat", "c008_r_boat_lake"})
    tunic, cloth = c["entities"][3], c["entities"].pop(4)
    tunic.update(name_vi="áo the khăn xếp", name_en="men's long tunic and folded headcloth",
                 required=tunic["required"] + cloth["required"], confusables=tunic["confusables"] + cloth["confusables"])
    c["scene"] = [{"id": "c008_s_boat_lake", "statement": "The singers are on a boat on a lake.", "importance": 2}]
    return finish(c, prompt, [
        "Lấy từ contract C008 đã duyệt của câu cũ. Bỏ hội Lim, thuyền rồng và hai quan hệ về thuyền rồng; thuyền trong câu mới chỉ là bối cảnh.",
        "Gộp áo the và khăn xếp thành một thực thể như C039: giữ đủ ba cue và hai confusable. Presence chỉ hỏi áo dài của nam.",
        "Mục mới duy nhất: c008_s_boat_lake (câu mới nói 'on a boat on a lake'). Không hỏi thuyền rồng. Cần duyệt.",
    ])


def c019(old: dict, prompt: dict) -> dict:
    c = keep(old, {"e1": "e1", "e2": "e2", "e3": "e3", "e4": "e4"}, {"c019_r_woman_tunic", "c019_r_woman_headband"})
    for r in c["entities"][3]["required"]:               # the English page describes the drum and its stick (read 2027-01-02)
        assert r["id"] in ("tc_small_two_headed", "tc_stick")
        r["source"] = EN("Trống chầu"); r.pop("source_unverified", None)
    return finish(c, prompt, [
        "Lấy từ contract C019 đã duyệt của câu cũ. Bỏ áo dài the, khăn vấn và hai quan hệ gán chúng cho đào nương.",
        "Leak c019_l_woman_lute không còn phụ thuộc áo dài the, chỉ còn phụ thuộc đàn đáy.",
        "Hai cue trống chầu lấy nguồn từ trang en.wikipedia 'Trống chầu': 'a small double-headed drum, beaten with a long wooden stick' (người duyệt chốt 2027-01-02). Trang không nói trống đặt trước mặt người đánh.",
        "Hộp đàn hình thang: trong bản nháp vẫn ghi chưa có nguồn; người duyệt đã đối chiếu trang Đàn đáy, xem file review.",
    ])


def build() -> dict:
    old = load(FROZEN)
    prompts = {p["id"]: p for p in json.loads((ROOT / "data/multi/prompts_complex.json").read_text(encoding="utf-8"))}
    out = {"C008": c008(old["C008"], prompts["C008"]), "C019": c019(old["C019"], prompts["C019"])}
    for pid, c in out.items():
        assert [e["name_vi"] for e in c["entities"]] == prompts[pid]["entities"], pid
    return {"contract_version": "3.0", "split": "dev15-revised",
            "note": "DRAFT cho câu mới của C008 và C019. Chỉ dùng để đánh giá. Contract của câu cũ vẫn ở contracts_v3_dev15.json.",
            "contracts": out}


if __name__ == "__main__":
    data = build()
    errs = [e for c in data["contracts"].values() for e in validate(c)]
    for e in errs:
        print("ERR", e)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", OUT.name, f"· {len(errs)} errors")
    raise SystemExit(1 if errs else 0)
