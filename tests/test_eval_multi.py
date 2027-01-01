"""CPU tests for contract v3 and the entity-level metrics (no GPU, no real judge)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from savier_m import contracts as C  # noqa: E402
from savier_m import metrics as M  # noqa: E402

CONTRACTS = ROOT / "data/multi/contracts_v3_dev15.json"


@pytest.fixture(scope="module")
def cs():
    return C.load(CONTRACTS)


def all_yes(c, v=1.0):
    return {q["qid"]: v for q in C.questions(c)}


def test_dev15_contracts_valid(cs):
    dev = (ROOT / "data/multi/dev15.txt").read_text(encoding="utf-8").split()
    assert sorted(cs) == sorted(dev)
    for c in cs.values():
        assert C.validate(c) == [], C.validate(c)
        assert c["verification"]["status"] == "verified" and c["verification"]["reviewed_by"]


def test_entities_match_prompts(cs):
    prompts = {p["id"]: p for p in json.loads((ROOT / "research/experiments/P1-pilot/inputs/multi/prompts_complex.json").read_text(encoding="utf-8"))}
    for pid, c in cs.items():
        assert [e["name_vi"] for e in c["entities"]] == prompts[pid]["entities"]


def test_question_ids_unique(cs):
    for c in cs.values():
        ids = [q["qid"] for q in C.questions(c)]
        assert len(ids) == len(set(ids))


def test_perfect_image(cs):
    c = cs["C008"]
    y = all_yes(c)
    for q in C.questions(c):           # a perfect image shows no look-alike and no leak
        if q["kind"] in ("confusable", "leak"):
            y[q["qid"]] = 0.0
    s = M.score_image(c, y)
    assert s["E-VCFS"] == 100 and s["ESR"] == 100 and s["AllEnt"] == 100
    assert s["BIND"] == 100 and s["REL"] == 100 and s["LEAK"] == 0 and s["CCR"] == 0
    assert s["E-ctx"] == 100           # hội Lim is contextual and reported apart


def test_presence_gate_zeroes_entity_and_relations(cs):
    c = cs["C019"]
    y = all_yes(c)
    y["e3.presence"] = 0.0             # no lute at all -> its cues, relations and leaks are void
    s = M.score_image(c, y)
    assert s["entities"]["e3"]["E"] == 0 and not s["entities"]["e3"]["pass"]
    assert s["ESR"] == pytest.approx(100 * 5 / 6)
    assert s["AllEnt"] == 0
    # c019_r_man_lute (importance 3) depends on e3 -> 0; other binding relations stay 1
    bind = [r for r in c["relations"] if r["group"] == "binding"]
    expected = 100 * sum(r["importance"] for r in bind if "e3" not in r["depends_on"]) / sum(r["importance"] for r in bind)
    assert s["BIND"] == pytest.approx(expected)
    # leak "woman plays the lute" cannot happen when there is no lute
    leaks = {x["id"]: x for x in c["leaks"]}
    assert "c019_l_woman_lute" in leaks
    assert s["LEAK"] == pytest.approx(100 * 1 / 2)   # only the clapper leak (answered YES) counts


def test_conditional_cues_do_not_change_evcfs(cs):
    c = cs["C001"]
    y = all_yes(c)
    base = M.score_image(c, y)["E-VCFS"]
    for e in c["entities"]:
        for r in e["required"]:
            if r["scoring"] == "conditional":
                y[r["id"]] = 0.0
    s = M.score_image(c, y)
    assert s["E-VCFS"] == base and s["E-cond"] == 0


def test_reg_fix(cs):
    c = cs["C038"]
    a = M.score_image(c, all_yes(c))
    yb = all_yes(c)
    yb["ad_side_slits"] = yb["ad_over_trousers"] = 0.0     # ao dai drops below tau in arm b
    b = M.score_image(c, yb)
    d = M.reg_fix(a, b)
    assert d["lost"] == ["e1"] and d["REG"] == 50 and d["FIX"] is None
    assert M.reg_fix(b, a)["won"] == ["e1"]


def test_score_cli_with_mock_judge(tmp_path, cs):
    from PIL import Image
    sys.path.insert(0, str(ROOT / "scripts"))
    import eval_multi
    items = []
    for pid in ("C008", "C033"):
        for arm in ("I0", "I1"):
            for seed in (1, 2):
                p = tmp_path / f"{pid}_{arm}_{seed}.png"
                Image.new("RGB", (16, 16), (seed * 40, 0, 0)).save(p)
                items.append({"run": "SDXL", "pid": pid, "arm": arm, "seed": seed, "image": str(p)})
    (tmp_path / "images.json").write_text(json.dumps(items), encoding="utf-8")
    out = tmp_path / "out"
    rc = eval_multi.main(["score", "--contracts", str(CONTRACTS), "--images", str(tmp_path / "images.json"),
                          "-o", str(out), "--judge", "mock", "--pair", "I0:I1"])
    assert rc == 0
    res = json.loads((out / "metrics_multi.json").read_text(encoding="utf-8"))
    n_q = sum(len(C.questions(cs[p])) for p in ("C008", "C033")) * 4
    assert res["config"]["n_questions"] == n_q == res["config"]["judge_calls"]
    assert set(res["summary"]) == {"SDXL|I0", "SDXL|I1"}
    assert res["summary"]["SDXL|I0"]["E-VCFS"]["n"] == 2          # bootstrap over 2 prompts, seeds averaged
    assert "SDXL|I0->I1" in res["pairs"]
    # blind copies carry no arm / seed in the file name
    for q in json.loads((out / "raw_judge.json").read_text(encoding="utf-8")):
        name = Path(q["img"]).name
        assert "I0" not in name and "I1" not in name and "C0" not in name


@pytest.fixture(scope="module")
def draft():
    return C.load(ROOT / "data/multi/contracts_v3_dev15_draft.json")


def test_apply_review(draft):
    cs = draft
    from savier_m.review import apply_review
    review = {"reviewer": "tester", "prompts": {"C005": {
        "status": "verified", "changes_vi": ["x"], "note": "n",
        "presence": {"e3": "There is a small drum."},
        "edits": {"tb_struck_with_stick": {"importance": 1, "scoring": "conditional"},
                  "tb_taiko": {"deleted": True},
                  "dn_round_body": {"statement": "A round flat soundbox."}},
        "added": [{"type": "cue", "eid": "e3", "id": "c005_rv_cue_1", "statement": "Two drum heads.", "importance": 2, "scoring": "required"},
                  {"type": "relation", "id": "c005_rv_rel_1", "statement": "Seated musicians.", "group": "spatial", "depends_on": ["e1"], "importance": 1}]}}}
    out = apply_review(cs, review)
    c = out["C005"]
    assert C.validate(c) == []
    e3 = next(e for e in c["entities"] if e["eid"] == "e3")
    cue = {r["id"]: r for r in e3["required"]}
    assert e3["presence"] == "There is a small drum."
    assert cue["tb_struck_with_stick"]["scoring"] == "conditional" and cue["tb_struck_with_stick"]["importance"] == 1
    assert "tb_taiko" not in {x["id"] for x in e3["confusables"]}
    assert cue["c005_rv_cue_1"]["source"] == "reviewer:tester" and cue["c005_rv_cue_1"]["added_by_reviewer"]
    assert c["verification"]["status"] == "verified" and c["verification"]["reviewed_by"] == "tester"
    assert cs["C005"]["verification"]["status"] == "llm_draft"     # draft untouched
    with pytest.raises(ValueError):
        apply_review(cs, {"prompts": {"C005": {"edits": {"no_such_id": {"deleted": True}}}}})
    with pytest.raises(ValueError):
        apply_review(cs, {"prompts": {"C005": {"edits": {"tb_taiko": {"importance": 2}}}}})   # not editable for confusable


def test_source_verified_variant(cs):
    c = cs["C044"]
    y = all_yes(c)
    s = M.score_image(c, y)
    # quạt mo has only unverified required cues -> left out of *-sv, kept in the main metric
    e3 = s["entities"]["e3"]
    assert e3["E"] == 1 and e3["E_sv"] is None and e3["pass_sv"] is None
    assert s["n_ent"] == 4 and s["n_ent_sv"] == 3
    y["qm_paddle_shape"] = y["qm_spathe_material"] = 0.0     # failing unverified cues hurt only the main metric
    s2 = M.score_image(c, y)
    assert s2["ESR"] == 75 and s2["ESR-sv"] == 100 and s2["AllEnt"] == 0 and s2["AllEnt-sv"] == 100


def test_review_can_flag_and_reviewer_cue_defaults_unverified(draft):
    cs = draft
    from savier_m.review import apply_review
    out = apply_review(cs, {"reviewer": "t", "prompts": {"C033": {
        "edits": {"pb_clear_broth": {"source_unverified": True}},
        "added": [{"type": "cue", "eid": "e2", "id": "c033_rv_cue_1", "statement": "Lime wedges.", "importance": 1, "scoring": "required"}]}}})
    cues = {r["id"]: r for e in out["C033"]["entities"] for r in e["required"]}
    assert cues["pb_clear_broth"]["source_unverified"] is True
    assert cues["c033_rv_cue_1"]["source_unverified"] is True
    assert C.validate(out["C033"]) == []
