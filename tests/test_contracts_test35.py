"""Draft contracts, page list and review page for the 35 prompts outside dev15."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import build_contracts_v3_test35 as B  # noqa: E402
import fetch_wiki_complex as F  # noqa: E402
import review_contracts_html as R  # noqa: E402
from savier_m import contracts as C  # noqa: E402

J = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))  # noqa: E731
PROMPTS = {p["id"]: p for p in J("data/multi/prompts_complex.json")}
DEV = set((ROOT / "data/multi/dev15.txt").read_text(encoding="utf-8").split())


def test_pages_cover_the_35_prompts():
    pages, text = J("data/multi/wiki_pages_test35.json")["pages"], J("data/wiki_curated/complex_test35.json")
    assert list(pages) == list(text) == list(F.PAGES_TEST35) == [p for p in PROMPTS if p not in DEV] and len(pages) == 35
    for pid, ents in pages.items():
        assert list(ents) == PROMPTS[pid]["entities"] and text[pid]
        assert [x["url"] for x in text[pid]] == list(dict.fromkeys(v["url"] for v in ents.values() if v["url"]))
        assert all(v["url"] or v["reason"] for v in ents.values())


def test_draft_is_valid_and_current():
    data = J("data/multi/contracts_v3_test35_draft.json"); assert data == B.build()
    assert len(data["contracts"]) + len(data["missing"]) == 35
    v2 = J("data/contracts_v2.json"); v2 = v2.get("contracts", v2)
    for pid, c in data["contracts"].items():
        assert C.validate(c) == [] and c["verification"]["status"] == "llm_draft" and c["prompt_text_en"] == PROMPTS[pid]["text_en"]
        for e in c["entities"]:
            assert 1 <= sum(r["scoring"] == "required" for r in e["required"]) <= 3, (pid, e["eid"])
            ids = {r["id"] for r in v2[e["from_v2"]]["required"]} if e["from_v2"] else set()
            assert {r["from_v2"] for r in e["required"] if "from_v2" in r} <= ids, (pid, e["eid"])


def test_ids_are_unique_across_all_contract_files():
    seen = {}
    for f in ("contracts_v3_dev15.json", "contracts_v3_test35_draft.json"):
        for pid, c in C.load(ROOT / "data/multi" / f).items():
            for q in C.questions(c):
                if q["kind"] in ("cue", "relation", "leak", "scene"):
                    assert seen.setdefault(q["qid"], pid) == pid, (q["qid"], pid, seen[q["qid"]])


def test_review_pages_do_not_share_progress_or_files():
    dev, new = R.page("dev15"), R.page("test35")
    assert "savier_multi_contract_v3_review_v1" in dev and "contracts_v3_dev15_review.json" in dev and "test35" not in dev
    assert "savier_multi_contract_v3_review_test35_v1" in new and "contracts_v3_test35_review.json" in new and "dev15_review" not in new
    assert '"C008"' in new and '"C019"' in new and '"C004"' in new
    assert not any(t in h for h in (dev, new) for t in ("__KEY__", "__TITLE__", "__REVIEW__", "__DATA__", "__WEAK__", "__PREV"))
