"""The three behaviours synced from SAVIER a29636d: salvage of cut-off JSON, clause-level phrase deletion in P1, and the no-op
rule (references are still applied when the Refiner proposes nothing)."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from savier.agents import build_P1, loi_cu_phap  # noqa: E402
from savier.llm import JSONExtractError, extract_json, repair_truncated  # noqa: E402
from savier.pipeline import load_prompts, run  # noqa: E402
from savier_m import staged  # noqa: E402

QUIET = lambda *a, **k: None  # noqa: E731
CARD = {"cultural_evidence": {"identity_cues": [
    {"cue_vi": "áo tứ thân", "cue_en": "four-panel \"tứ thân\" dress", "quote_vi": "Áo {tứ thân} gồm bốn vạt, [xem ảnh]", "source_url": "u1"},
    {"cue_vi": "nón ba tầm", "cue_en": "wide flat palm hat", "quote_vi": "Nón \\ ba tầm rộng", "source_url": "u2"}],
    "conditional_cues": [], "insufficient_evidence": ["a", "b"]}}


# ---------------------------------------------------------------- JSON cut off at the token cap
@pytest.mark.parametrize("indent", [None, 1])
def test_cut_json_never_raises_and_is_flagged(indent):
    text = json.dumps(CARD, ensure_ascii=False, indent=indent)
    salvaged = 0
    for cut in range(len(text)):
        out = repair_truncated(text[:cut])
        assert out is None or (isinstance(out, dict) and out)
        try:
            d = extract_json(text[:cut])
        except JSONExtractError:
            assert out is None
            continue
        assert d["_truncated"] is True
        cues = d["cultural_evidence"]["identity_cues"]
        assert cues == CARD["cultural_evidence"]["identity_cues"][:len(cues)] and cues       # complete elements, unchanged
        salvaged += 1
    assert salvaged > len(text) / 3


@pytest.mark.parametrize("text", [json.dumps(CARD, ensure_ascii=False), "```json\n" + json.dumps(CARD) + "\n```",
                                  "Here it is: " + json.dumps(CARD) + " done", '{"a": [1, 2,],}'])
def test_valid_json_is_not_flagged(text):
    assert "_truncated" not in extract_json(text)


@pytest.mark.parametrize("text", ["", "no json", "{", '{"a": ["x", "y'])
def test_nothing_to_salvage(text):
    assert repair_truncated(text) is None
    with pytest.raises(JSONExtractError):
        extract_json(text)


# ---------------------------------------------------------------- P1
P0 = "A girl with a hat, known as nón ba tầm, and a dress."          # P0 itself holds connectives and must stay verbatim


@pytest.mark.parametrize("expansion,drop", [
    ("She wears a robe known as a qipao, with red silk trim.", "qipao"),
    ("She stands with a paper umbrella, and a fan.", "paper umbrella"),
    ("The scene has lanterns, such as red palace lanterns, and boats.", "red palace lanterns"),
    ("The girl, wearing a garment called cheongsam, is smiling.", "cheongsam"),
    ("A boat (dragon style) stands near the lake.", "dragon style"),
    ("A robe called \"qipao\", red, hangs near the lake.", "qipao"),
])
def test_dropping_a_phrase_leaves_no_broken_clause(expansion, drop):
    p1 = build_P1(f"{P0} {expansion}", P0, ["a wide palm hat"], {}, [drop])
    head = p1.split("\n\n")[0]
    assert p1.startswith(P0 + " ") and drop not in p1
    assert loi_cu_phap(head[len(P0):]) == []


def test_without_actions_P1_is_P_ct():
    p_ct = f"{P0} She wears a robe known as a qipao."
    assert build_P1(p_ct, P0, [], {"supporting_objects": ["a boat"]}, ["qipao"]) == p_ct


# ---------------------------------------------------------------- no-op rule, run() and the staged pipeline alike
class SilentLLM:
    """Every call answers, the Refiner proposes nothing. The gap analysis reply is marked as salvaged."""

    def complete_json(self, system, user, schema, images=None, max_new_tokens=None):
        if "repair_actions" in schema["properties"]:
            return {"repair_actions": [], "drop_phrases": [], "_truncated": True}
        if "main_subjects" in schema["properties"]:
            raise RuntimeError("no valid JSON after 3 attempts")
        return {}


class RecordingGen:
    def __init__(self): self.calls = []

    def generate(self, prompt, seed, out_path, refs=None):
        self.calls.append((Path(out_path).name, prompt, seed, [Path(r).name for r in refs or []]))
        Path(out_path).write_bytes(repr(self.calls[-1][1:]).encode())
        return str(out_path)


@pytest.fixture(autouse=True)
def no_grid(monkeypatch):
    monkeypatch.setattr("savier.pipeline.contact_sheet", lambda *a, **k: None)
    monkeypatch.setattr("savier_m.staged.contact_sheet", lambda *a, **k: None)


@pytest.mark.parametrize("with_refs", [True, False])
def test_noop_keeps_the_references(tmp_path, with_refs):
    prompts, ids, ct = load_prompts(ROOT / "data/multi/prompts_complex.json"), ["C042"], ROOT / "data/culture_trip"
    refs = None
    if with_refs:
        refs = tmp_path / "refs"; (refs / "selected/C042").mkdir(parents=True)
        for n in ("01.jpg", "02.jpg"): (refs / "selected/C042" / n).write_bytes(b"x")
    g_run, g_staged, out = RecordingGen(), RecordingGen(), tmp_path / "staged"
    u_run = run(SilentLLM(), g_run, prompts, ids, {}, ct, tmp_path / "run", refs_dir=refs, seed=7, log=QUIET)["units"][0]
    staged.stage_gen0(g_staged, prompts, ids, ct, out, seed=7, refs_dir=refs, log=QUIET)
    staged.stage_llm(SilentLLM(), prompts, ids, {}, out, log=QUIET)
    u_st = staged.stage_gen1(g_staged, ids, out, refs_dir=refs, log=QUIET)["units"][0]
    assert g_run.calls == g_staged.calls
    for u in (u_run, u_st):
        assert u["noop"] is True and u["P1"] == u["P_ct"]
        assert Path(u["images"]["I1"]).name == ("I1.png" if with_refs else "I0.png")
    if with_refs:
        assert g_run.calls[-1] == ("I1.png", u_run["P_ct"], 7, ["01.jpg", "02.jpg"])
    else:
        assert [c[0] for c in g_run.calls] == ["A.png", "I0.png"]


def test_stage1_lists_salvaged_and_failed_calls(tmp_path):
    prompts, ids = load_prompts(ROOT / "data/multi/prompts_complex.json"), ["C042"]
    staged.stage_gen0(RecordingGen(), prompts, ids, ROOT / "data/culture_trip", tmp_path, log=QUIET)
    staged.stage_llm(SilentLLM(), prompts, ids, {}, tmp_path, log=QUIET)
    flags = json.loads((tmp_path / "C042/stage1.json").read_text(encoding="utf-8"))["llm_flags"]
    assert [(f["agent"], f["step"], f["flag"]) for f in flags] == [("O", "I0", "_error"), ("R", "gap_analysis", "_truncated")]
    assert "no valid JSON" in flags[0]["detail"]
