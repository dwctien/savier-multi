"""T5 length log of FLUX prompts: real count without truncation, and which repair actions lie past token 512."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import run_staged  # noqa: E402
from savier.agents import build_P1  # noqa: E402
from savier.pipeline import load_prompts  # noqa: E402
from savier_m import staged  # noqa: E402

ACTIONS = ["a red boat", "two paper lamps.", "a wide palm hat"]


def words(text, truncation, add_special_tokens):         # one token per word
    assert truncation is False
    return {"input_ids": text.split() + (["</s>"] if add_special_tokens else [])}


def _p1(n_before_first_action):
    """P1 whose first action starts right after n words."""
    fixed = len(build_P1("", "", ACTIONS, {}, []).split("1. a red boat")[0].split())
    p_ct = " ".join(["w"] * (n_before_first_action - fixed))
    return build_P1(p_ct, "w", ACTIONS, {}, [])


def test_short_prompt_has_nothing_cut():
    t = staged.t5_tokens(words, _p1(100), ACTIONS)
    assert t == {"tokens": 100 + 4 + 4 + 5 + 1, "limit": 512, "n_actions": 3, "actions_cut": [], "actions_lost": []}


def test_boundary_is_511_words_plus_end_token():
    # words 505-508, 509-512, 513-517: the first action fits, the second is cut after word 511, the third is never read
    assert {k: v for k, v in staged.t5_tokens(words, _p1(504), ACTIONS).items() if k.startswith("actions")} == {"actions_cut": [1, 2], "actions_lost": [2]}
    # everything ends exactly at word 511
    t = staged.t5_tokens(words, _p1(511 - 13), ACTIONS)
    assert t["tokens"] == 512 and t["actions_cut"] == []


def test_action_text_repeated_in_the_expansion_is_not_mistaken():
    p1 = build_P1("Steps: 1. a red boat. " + "w " * 600, "Steps:", ["a red boat"], {}, [])
    assert staged.t5_tokens(words, p1, ["a red boat"])["actions_lost"] == [0]


def test_units_carry_the_count_only_for_flux(tmp_path, monkeypatch):
    monkeypatch.setattr("savier_m.staged.contact_sheet", lambda *a, **k: None)
    pipe = SimpleNamespace(tokenizer_2=words)
    assert run_staged.t5_tokenizer("flux", SimpleNamespace(pipe=pipe)) is words
    assert run_staged.t5_tokenizer("sdxl", SimpleNamespace(pipe=pipe)) is None
    prompts, quiet = load_prompts(ROOT / "data/multi/prompts_complex.json"), lambda *a, **k: None
    gen = SimpleNamespace(generate=lambda prompt, seed, out, refs=None: str(out))
    for t5 in (words, None):
        out = tmp_path / str(t5 is None)
        staged.stage_gen0(gen, prompts, ["C042"], ROOT / "data/culture_trip", out, log=quiet, t5=t5)
        s0 = json.loads((out / "C042/stage0.json").read_text(encoding="utf-8"))
        p1 = build_P1(s0["P_ct"], s0["P0"], ACTIONS, {}, [])
        (out / "C042/stage1.json").write_text(json.dumps({"P1": p1, "cards": {}, "report_I0": {}, "gap": {}, "actions": ACTIONS, "noop": False}), encoding="utf-8")
        u = staged.stage_gen1(gen, ["C042"], out, log=quiet, t5=t5)["units"][0]
        assert ("t5" in s0) == ("t5" in u) == (t5 is not None)
        if t5:
            assert s0["t5"]["P_ct"] == u["t5"]["P_ct"] and u["t5"]["P1"]["n_actions"] == 3
            assert u["t5"]["P1"]["tokens"] > u["t5"]["P_ct"]["tokens"]
