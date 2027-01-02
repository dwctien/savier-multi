"""Draft contracts, page list and review page for the 35 prompts outside dev15."""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import build_contracts_v3_test35 as B  # noqa: E402
import fetch_wiki_complex as F  # noqa: E402
import merge_review_test35 as M  # noqa: E402
import review_contracts_html as R  # noqa: E402
from savier_m import contracts as C  # noqa: E402
from savier_m.review import changed_items, signature  # noqa: E402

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
    assert len(data["contracts"]) == 35 and data["missing"] == []
    v2 = J("data/contracts_v2.json"); v2 = v2.get("contracts", v2)
    for pid, c in data["contracts"].items():
        assert C.validate(c) == [] and c["verification"]["status"] == "llm_draft" and c["prompt_text_en"] == PROMPTS[pid]["text_en"]
        for e in c["entities"]:
            assert 1 <= sum(r["scoring"] == "required" for r in e["required"]) <= 3, (pid, e["eid"])
            for r in e["required"]:
                assert r["source"] == "prompt" or r["source"].startswith("https://"), (pid, r["id"])
                assert not (r["source"] == "prompt" and r.get("source_unverified")), (pid, r["id"])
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
    assert not any(t in h for h in (dev, new) for t in ("__KEY__", "__TITLE__", "__REVIEW__", "__DATA__", "__WEAK__", "__PREV", "__SIG__", "__BASE__", "__DRIFT_OPTION__"))


# ---- merging a review made while the drafts were still changing
DRAFTS = {n: J(f"data/multi/{n}") for n in M.FILES}
NOW = {p: c for d in DRAFTS.values() for p, c in d["contracts"].items()}
BASE = J("data/multi/contracts_v3_test35_review_base.json")["prompts"]


def _review(**prompts):
    return {"version": 1, "reviewer": "R", "exported_at": "2027-01-03T00:00:00Z",
            "prompts": {p: {"status": "llm_draft", "note": "", "presence": {}, "edits": {}, "added": [], "changes_vi": [], **v} for p, v in prompts.items()}}


def _merged(review):
    out, report = M.merge(copy.deepcopy(DRAFTS), review, BASE)
    return {p: c for d in out.values() for p, c in d["contracts"].items()}, report


def test_prompts_changed_since_the_first_page():
    diff = {p: changed_items(BASE[p], signature(NOW[p])) for p in BASE}
    assert {p for p, d in diff.items() if d} == {"C002", "C004", "C006", "C019"}
    assert diff["C006"] == {"prompt": "changed"} and diff["C019"] == {"tc_small_two_headed": "changed", "tc_stick": "changed"}
    assert diff["C002"] == {"cn_sample_poles": "changed", "kr_on_head_or_neck": "changed"}
    assert diff["C004"] == {"vx_pleated": "changed", "dv_sharp_peaks": "removed"}


def test_old_review_without_record_falls_back_to_the_first_page():
    done, report = _merged(_review(C002={"status": "verified"}, C003={"status": "verified"}))
    assert done["C003"]["verification"]["status"] == "verified" and done["C003"]["verification"]["reviewed_by"] == "R"
    assert done["C002"]["verification"]["status"] == "llm_draft" and set(report) == {"C002"}
    assert set(done["C002"]["verification"]["changed_after_review"]) == {"cn_sample_poles", "kr_on_head_or_neck"}


def test_confirmed_change_is_verified():
    done, report = _merged(_review(C002={"status": "verified", "seen": signature(NOW["C002"])}))
    assert report == {} and done["C002"]["verification"]["status"] == "verified"


def test_edit_of_a_removed_item_is_dropped_and_other_edits_stay():
    done, report = _merged(_review(C004={"edits": {"dv_sharp_peaks": {"importance": 1}, "vx_bright_colours": {"importance": 1}}}))
    assert report["C004"]["dropped_edits"] == ["dv_sharp_peaks"]
    cues = {r["id"]: r for e in done["C004"]["entities"] for r in e["required"]}
    assert cues["vx_bright_colours"]["importance"] == 1 and "dv_sharp_peaks" not in cues


def test_new_prompt_review_and_untouched_prompts():
    done, report = _merged(_review(C050={"status": "verified", "seen": signature(NOW["C050"])}, C049={}))
    assert report == {} and done["C050"]["verification"]["status"] == "verified"
    assert [p for p, c in done.items() if c["verification"]["status"] == "verified"] == ["C050"]
    assert len(done) == 37 and all(C.validate(c) == [] for c in done.values())


def test_merge_command(tmp_path, capsys):
    assert M.main(["--review", str(tmp_path / "none.json")]) == 2
    f = tmp_path / "r.json"; f.write_text(json.dumps(_review(C002={"status": "verified"})), encoding="utf-8")
    assert M.main(["--review", str(f), "--out-dir", str(tmp_path)]) == 0
    assert "cn_sample_poles" in capsys.readouterr().out
    assert len(C.load(tmp_path / "contracts_v3_test35.json")) == 35 and len(C.load(tmp_path / "contracts_v3_c008_c019.json")) == 2


# ---- how far a person has read each contract
FULL = {"C006", "C017", "C019", "C023", "C028", "C031", "C041", "C049"}
MARKED = {"C002", "C004", "C008", "C009", "C011", "C014", "C015", "C026", "C030", "C037", "C046", "C048", "C050"}


def test_only_a_contract_read_in_full_can_be_verified():
    done, _ = _merged(_review(C049={"status": "verified", "seen": signature(NOW["C049"])}, C048={"review_level": "marked_items"}))
    assert {p: done[p]["verification"]["review_level"] for p in ("C049", "C048", "C047")} == {"C049": "full", "C048": "marked_items", "C047": "none"}
    c = copy.deepcopy(done["C049"])
    for level in ("marked_items", "none", "half"):
        c["verification"]["review_level"] = level; assert C.validate(c)


def test_committed_merge_is_current_and_honest(capsys):
    import eval_multi
    review = J("data/multi/contracts_v3_test35_review.json"); out, report = M.merge(copy.deepcopy(DRAFTS), review, BASE)
    assert report == {} and review["reviewer"]
    done = {}
    for name, d in out.items():
        assert d == J(f"data/multi/{M.FILES[name]}"); done.update(d["contracts"])
    level = lambda x: {p for p, c in done.items() if c["verification"]["review_level"] == x}  # noqa: E731
    assert level("full") == FULL == {p for p, c in done.items() if c["verification"]["status"] == "verified"}
    assert level("marked_items") == MARKED and len(level("none")) == 16
    assert all(C.validate(c) == [] for c in done.values())
    for name in M.FILES.values():
        assert eval_multi.main(["validate", "--contracts", str(ROOT / "data/multi" / name), "--require-verified"]) == 1
    assert "NOT READY TO FREEZE" in capsys.readouterr().out


def test_vietnamese_reading_file_is_current():
    import export_contracts_vi as X
    md = X.render(); assert md == X.OUT.read_text(encoding="utf-8")
    assert [x[3:7] for x in md.splitlines() if x.startswith("## C")] == sorted(MARKED) + sorted(set(NOW) - FULL - MARKED)
