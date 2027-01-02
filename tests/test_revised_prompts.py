"""C008 and C019 after the rewrite to four entities: prompts, photo map, pages and draft contracts agree; stale expansions are refused."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from savier.pipeline import load_prompts  # noqa: E402
from savier_m import contracts as C  # noqa: E402
from savier_m import staged  # noqa: E402

J = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))  # noqa: E731
PROMPTS = load_prompts(ROOT / "data/multi/prompts_complex.json")


def test_two_to_four_entities_and_every_file_follows_the_prompt():
    assert {len(p["entities"]) for p in PROMPTS.values()} == {2, 3, 4}
    refs, pages, text = J("data/multi/ref_entity_map.json")["prompts"], J("data/multi/wiki_pages_dev15.json")["pages"], J("data/wiki_curated/complex_dev15.json")
    for pid, p in PROMPTS.items():
        assert refs[pid]["entities"] == p["entities"] == list(refs[pid]["entity_images"])
    for pid in pages:
        assert list(pages[pid]) == PROMPTS[pid]["entities"]
        assert [x["url"] for x in text[pid]] == list(dict.fromkeys(v["url"] for v in pages[pid].values() if v["url"]))


def test_fetch_script_lists_the_same_pages():
    import fetch_wiki_complex as F
    assert all(list(v) == PROMPTS[k]["entities"] for k, v in F.PAGES.items())


def test_draft_contracts():
    import build_contracts_v3_revised as B
    data = J("data/multi/contracts_v3_c008_c019_draft.json"); assert data == B.build()
    old = {q["qid"]: q["text"] for pid in ("C008", "C019") for q in C.questions(C.load(B.FROZEN)[pid]) if q["kind"] != "presence"}
    for pid, c in data["contracts"].items():
        assert C.validate(c) == [] and c["verification"]["status"] == "llm_draft"
        assert [e["name_vi"] for e in c["entities"]] == PROMPTS[pid]["entities"] and c["prompt_text_en"] == PROMPTS[pid]["text_en"]
        new = {q["qid"]: q["text"] for q in C.questions(c) if q["kind"] != "presence"}
        assert {k: v for k, v in new.items() if old.get(k) != v}.keys() <= {"c008_s_boat_lake"}
        assert not any(w in t.lower() for t in new.values() for w in ("dragon", "festiv", "headband"))


def test_stale_expansions_are_refused(tmp_path):
    ct = ROOT / "data/culture_trip"
    pending = [p for p in ("C006", "C008", "C019") if J(f"data/culture_trip/{p}.json").get("status") == "pending_rerun"]
    assert staged.stale_expansions(PROMPTS, list(PROMPTS), ct) == pending
    simple = load_prompts(ROOT / "data/prompts_simple.json"); assert staged.stale_expansions(simple, list(simple), ct) == []
    (tmp_path / "C001.json").write_text(json.dumps({"prompt_en": "Another wording.", "refined_prompt": "Another wording. More."}), encoding="utf-8")
    assert staged.stale_expansions(PROMPTS, ["C001", "C005"], tmp_path) == ["C001"]
    import run_staged
    with pytest.raises(SystemExit, match="rerun them first: C001"):
        run_staged.main(["gen0", "--out", str(tmp_path / "o"), "--backend", "sdxl", "--ids", "C001", "--prompts", str(ROOT / "data/multi/prompts_complex.json"),
                         "--contracts", "none", "--culture-trip", str(tmp_path)])
    assert not (tmp_path / "o/run.json").exists()
