"""scripts/analyze_pilot.py and scripts/judge_check.py: hand-computed numbers on toy scores, then the whole chain
(eval_multi score -> hand-label sample -> compare -> analysis) on fake run dirs with the mock judge."""
import json
import re
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import analyze_pilot as P  # noqa: E402
import eval_multi  # noqa: E402
import judge_check as J  # noqa: E402
from savier_m import contracts as C  # noqa: E402
from savier_m import metrics as M  # noqa: E402

CONTRACTS = ROOT / "data/multi/contracts_v3_dev15.json"


# ---------------------------------------------------------------------------------------------- toy data
def _contract(pid, n=2):
    cue = lambda e: {"id": f"{e}_c", "statement": "s", "importance": 1, "scoring": "required"}  # noqa: E731
    return {"prompt_id": pid, "entities": [{"eid": f"e{i}", "name_vi": f"n{i}", "evaluable": "direct", "presence": "p", "required": [cue(f"e{i}")]} for i in range(n)],
            "relations": [{"id": "b1", "group": "binding", "statement": "s", "importance": 3, "depends_on": ["e0"]},
                          {"id": "b2", "group": "binding", "statement": "s", "importance": 1, "depends_on": ["e0", "e1"]}],
            "leaks": [{"id": "l1", "statement": "s", "depends_on": ["e1"]}], "scene": []}


def _toy(answers, noop=(), refs=("a.jpg",), text=("e0",), errors=(), gens=("sdxl",)):
    """answers: {(pid, seed, arm): {qid: y}}; every question not given is answered 1 (presence, cues, relations) or 0 (leaks)."""
    pids = sorted({k[0] for k in answers}); cs = {p: _contract(p) for p in pids}
    base = {"e0.presence": 1, "e1.presence": 1, "e0_c": 1, "e1_c": 1, "b1": 1, "b2": 1, "l1": 0}
    score, ans, unit = {}, {}, {}
    for g in gens:
        for (p, s, arm), given in answers.items():
            ans[(g, p, s, arm)] = {**base, **given}; score[(g, p, s, arm)] = M.score_image(cs[p], ans[(g, p, s, arm)])
            unit[(g, p, s)] = {"noop": (p, s) in noop, "error": (p, s) in errors, "truncated": False, "refs": list(refs), "t5_over": None, "cut": False, "lost": False}
    groups = {p: {f"e{i}": {"name": f"n{i}", "url": None, "chars": 0, "text": f"e{i}" in text, "images": ["a.jpg"] if i == 0 else []} for i in range(2)} for p in pids}
    return P.Pilot(cs, score, ans, unit, groups)


def test_paired_difference_averages_seeds_then_prompts():
    # P1: seed 0 gains 50 (one entity of two), seed 1 gains 0 -> 25. P2: only seed 0, loses 100. Mean over prompts = -37.5
    d = _toy({("P1", 0, "I1"): {}, ("P1", 0, "I0"): {"e1_c": 0}, ("P1", 1, "I1"): {}, ("P1", 1, "I0"): {},
              ("P2", 0, "I1"): {"e0_c": 0, "e1_c": 0}, ("P2", 0, "I0"): {}})
    b = P.View(d, "sdxl").delta("I1", "I0", "E-VCFS")
    assert (b["mean"], b["n"], b["lo"], b["hi"]) == (-37.5, 2, -100, 25)


def test_bind_cond_drops_questions_whose_entity_is_missing_in_either_arm():
    # e1 absent in I0 only: b2 leaves BOTH arms, only b1 is compared; the leak check on e1 leaves too
    d = _toy({("P1", 0, "refs_only"): {"b1": 0.5, "b2": 0, "l1": 1}, ("P1", 0, "I0"): {"e1.presence": 0}})
    v = P.View(d, "sdxl")
    assert v.cond("P1", 0, "refs_only", "I0", "BIND") == (50, 100, 1, 2)
    assert v.cond("P1", 0, "refs_only", "I0", "LEAK") is None and v.cond_delta("refs_only", "I0", "LEAK") is None
    b = v.cond_delta("refs_only", "I0", "BIND")
    assert (b["mean"], b["kept"], b["asked"]) == (-50, 1, 2)
    # PARTIAL presence counts as present; importance 3 and 1 weigh the two questions
    d = _toy({("P1", 0, "refs_only"): {"b1": 0}, ("P1", 0, "I0"): {"e1.presence": 0.5}})
    assert P.View(d, "sdxl").cond("P1", 0, "refs_only", "I0", "BIND") == (25, 100, 2, 2)


def test_noop_text_only_arm_equals_i0():
    d = _toy({("P1", 0, "I0"): {"e0_c": 0}, ("P1", 0, "I1"): {}}, noop={("P1", 0)})
    v = P.View(d, "sdxl")
    assert v.level("I1_text_only", "E-VCFS")["mean"] == 50 and v.delta("I1_text_only", "I0", "E-VCFS")["mean"] == 0
    assert v.cond_delta("I1_text_only", "I0", "BIND")["mean"] == 0


def test_reg_fix_and_reg_seed():
    # I0 passes: seed 0 {e0, e1}, seed 1 {e0}, seed 2 {}. Ordered pairs with something to lose:
    # 0>1 50, 0>2 100, 1>0 0, 1>2 100 -> 62.5 (seed 2 has nothing to lose)
    d = _toy({("P1", 0, "I0"): {}, ("P1", 1, "I0"): {"e1_c": 0}, ("P1", 2, "I0"): {"e0_c": 0, "e1_c": 0},
              ("P1", 0, "I1"): {"e0_c": 0}, ("P1", 1, "I1"): {}, ("P1", 2, "I1"): {"e0_c": 0}})
    v = P.View(d, "sdxl")
    assert v.reg_seed() == {"P1": 62.5}
    assert v.reg("I0", "I1") == {"P1": 25}                       # seed 0: 50, seed 1: 0, seed 2: undefined
    assert v.fix("I0", "I1") == {"P1": 75}                       # seed 1: 100, seed 2: 50
    r = M.reg_fix(d.score[("sdxl", "P1", 0, "I0")], d.score[("sdxl", "P1", 0, "I1")])
    assert r["REG"] == 50                                        # same definition as eval_multi.py


def test_h1_is_computed_inside_prompts_with_both_groups():
    # P1: text entity +100, other 0 -> +100. P2: 0 and +100 -> -100. P3: +100 and 0 -> +100. P4 has only text entities, all +100: left out.
    d = _toy({("P1", 0, "I1"): {}, ("P1", 0, "refs_only"): {"e0_c": 0}, ("P2", 0, "I1"): {}, ("P2", 0, "refs_only"): {"e1_c": 0},
              ("P3", 0, "I1"): {}, ("P3", 0, "refs_only"): {"e0_c": 0}, ("P4", 0, "I1"): {}, ("P4", 0, "refs_only"): {"e0_c": 0, "e1_c": 0}})
    d.groups["P4"]["e1"]["text"] = True
    within, pooled = P.View(d, "sdxl").h1a()
    assert within["mean"] == pytest.approx(100 / 3) and within["n"] == 3
    # reference: mean of "yes" over 4 prompts (75) minus mean of "no" over 3 (33.3); a resample of P4 alone has no "no" group
    assert pooled["mean"] == pytest.approx(75 - 100 / 3) and (pooled["n"], pooled["n_yes"], pooled["n_no"]) == (4, 4, 3) and pooled["empty"] > 0
    assert P.boot_groups({"P4": 1.0}, {"P4": None}) is None


def test_coverage_group_uses_the_photos_really_given():
    ans = {("P1", 0, "refs_only"): {}, ("P1", 0, "I0"): {"e0_c": 0}}
    assert P.View(_toy(ans), "sdxl").h1b()[0]["mean"] == 100
    assert P.View(_toy(ans, refs=("other.jpg",)), "sdxl").h1b() == (None, None)       # nothing covered
    assert P.used_refs([r"x\01.jpg", "y/02.webp", "03.jpg"], "sdxl") == ["01.jpg", "02.webp"]
    assert P.used_refs(["y/01.jpg", "y/02.webp"], "flux") == ["01.jpg"]


def _confirm(reg, control, n=30):
    return {"regression": {"n": n, "i0": reg}, "control": {"n": 10, "i0": control}}


def test_reg_confirmed():
    reg = {"mean": 40.0, "lo": 30.0, "hi": 50.0, "n": 15}
    c = P.reg_confirmed(reg, _confirm(0.5, 0.2))
    assert (c["mean"], c["lo"], c["hi"], c["control_ok"]) == (20, 15, 25, True)
    assert P.reg_confirmed(reg, _confirm(1.0, 0.0))["mean"] == 40 and P.reg_confirmed(reg, _confirm(0.0, 0.0))["mean"] == 0
    assert not P.reg_confirmed(reg, _confirm(0.9, 0.9))["control_ok"]       # picks I0 as often when nothing got worse
    none = P.reg_confirmed({**reg, "mean": 0.0}, _confirm(None, 0.3, n=0))
    assert none["mean"] == 0 and P.label("H3", {g: {"H3": none} for g in P.GENS}) == P.NO
    assert P.reg_confirmed(reg, None) is None


# ---------------------------------------------------------------------------------------------- decision rules
def _b(mean, lo=None, hi=None):
    return {"mean": mean, "lo": mean - 1 if lo is None else lo, "hi": mean + 1 if hi is None else hi}


def _h3(mean, ok=True):
    return {**_b(mean), "control_ok": ok}


def _cores(**over):
    base = {"ESR": _b(50), "AllEnt": _b(20), "dE": _b(3), "H1a": _b(-5), "H1b": _b(-5), "H2": _b(5), "H3": _h3(10)}
    one = {g: {**base, **{k: (v[i] if isinstance(v, tuple) else v) for k, v in over.items()}} for i, g in enumerate(P.GENS)}
    return {v: json.loads(json.dumps(one)) for v in ("chính", *P.CHECKED)}


def test_labels():
    lab = lambda h, a, b: P.label(h, {"sdxl": {h: a}, "flux": {h: b}})  # noqa: E731
    assert lab("H1a", _b(5), _b(1, -3, 4)) == P.YES and lab("H1a", _b(5, -1, 9), _b(1, -3, 4)) == P.MAYBE
    assert lab("H1a", _b(5), _b(-1)) == P.NO and lab("H1a", _b(5), None) == P.NA and lab("H1a", _b(0, 0, 0), _b(5)) == P.NO
    assert lab("H2", _b(-5), _b(-1, -3, 1)) == P.YES and lab("H2", _b(5), _b(-5)) == P.NO
    assert [lab("H3", _h3(a), _h3(b)) for a, b in ((20, 25), (20, 19.9), (0, 19))] == [P.YES, P.MAYBE, P.NO]
    assert lab("H3", _h3(40, False), _h3(40, False)) == P.NO and lab("H3", None, _h3(40)) == P.NA
    assert lab("H1b", _b(5), _b(5)) == P.MAYBE and lab("H1b", _b(5), _b(-5)) == P.NO       # capped


def test_decision_order_and_downgrade():
    c = _cores(H1b=(_b(4, -1, 9), _b(4, -1, 9)), H3=_h3(30))
    d = P.decide(c, 0.0, True)
    assert d["order"] == ["H3", "H1b"] and "SAVIER-M" in d["text"]
    c["bỏ no-op"]["flux"]["H3"] = _h3(5)                          # H3 weaker without no-ops: supported -> suggested, table order again
    d = P.decide(c, 0.0, True)
    assert d["final"]["H3"] == P.MAYBE and d["order"] == ["H1b", "H3"] and "bỏ no-op" in d["notes"][0]
    assert "không giả thuyết nào" in P.decide(_cores(), 0.0, True)["text"]


def test_good_enough_that_moves_is_unsure():
    ok = dict(ESR=_b(75), AllEnt=_b(50), dE=_b(-5), H3=_h3(30))
    for main_good in (True, False):
        c = _cores(**ok); c["*-sv" if main_good else "chính"]["sdxl"]["ESR"] = _b(74.9)
        d = P.decide(c, 0.0, True)
        assert d["text"].startswith("KHÔNG CHẮC, người phụ trách quyết") and "E-local" not in d["text"] and d["order"] == []


def test_good_enough_needs_both_generators_and_gates_come_first():
    ok = dict(ESR=_b(75), AllEnt=_b(50), dE=_b(-5))
    assert "ĐỦ TỐT → nhánh dự phòng" in P.decide(_cores(**ok), 0.0, True)["text"]
    assert P.decide(_cores(**{**ok, "dE": (_b(-5), _b(-5.1))}), 0.0, True)["text"].startswith("KHÔNG ĐỦ TỐT")
    assert P.decide(_cores(**ok), 0.21, True)["text"].startswith("DỪNG")
    assert P.decide(_cores(**ok), 0.0, False)["text"].startswith("KHÔNG QUYẾT")
    assert P.decide(_cores(**ok), 0.0, None)["text"].startswith("(TẠM") and P.decide(_cores(**ok), 0.0, True, confirmed=False)["text"].startswith("(TẠM")


# ---------------------------------------------------------------------------------------------- static groups vs the protocol
def test_groups_match_the_tables_in_the_protocol():
    md = (ROOT / "research/experiments/P1-pilot/protocol.md").read_text(encoding="utf-8")
    cs = C.load(CONTRACTS); g = P.entity_groups(cs); refs = P.static_refs(cs)
    names = lambda pid: {e["name"]: e["text"] for e in g[pid].values()}  # noqa: E731
    assert names("C001") == {"ông đồ": True, "thư pháp mực tàu": True, "Văn Miếu - Quốc Tử Giám": False}
    budget = dict(re.findall(r"^\| (C\d{3}) \| ([^|]*→?[^|]*\d) \|$", md, re.M))
    prompts, curated = P.load_prompts(ROOT / "data/multi/prompts_complex.json"), P._json(ROOT / "data/wiki_curated/complex_dev15.json")
    assert set(budget) == set(g)
    for pid, cell in budget.items():                             # characters per page, in page order
        want = [int(x) for part in cell.split(" · ") for x in [re.search(r"(\d+)$", part)[1]] for _ in range(part.count(",") + 1)]
        assert list(P.passage_chars(prompts[pid], curated[pid]).values()) == want, pid
    ref_map = P._json(ROOT / "data/multi/ref_entity_map.json")["prompts"]
    cover = re.findall(r"^\| (C\d{3}) \| (\d+) \| ([^|]+) \| (\d+)/\d+ \| (\d+)/\d+ \|", md, re.M)
    assert len(cover) == 15
    for pid, n, files, sdxl, flux in cover:                      # photos used and entities covered (contextual ones included)
        assert refs[pid] == files.split(", ") and len(cs[pid]["entities"]) == int(n)
        for gen, k in (("sdxl", sdxl), ("flux", flux)):
            shown = {x for f in P.used_refs(refs[pid], gen) for x in ref_map[pid]["images"][f]}
            assert sum(e["name_vi"] in shown for e in cs[pid]["entities"]) == int(k), (pid, gen)
    assert sum(len(v) for v in g.values()) == 48


# ---------------------------------------------------------------------------------------------- judge check
def test_agreement_by_hand():
    # 10 pairs: 4 yes/yes, 1 yes/no, 2 no/yes, 3 no/no -> po 0.7, pe 0.5*0.6 + 0.5*0.4 = 0.5, kappa 0.4
    a = J.agreement([(True, True)] * 4 + [(True, False)] + [(False, True)] * 2 + [(False, False)] * 3)
    assert a["agree"] == 0.7 and a["kappa"] == pytest.approx(0.4)
    assert J.agreement([(True, True)] * 5)["kappa"] is None


def _raw(n_per_cell, kinds):
    return [{"label_key": f"{r}{a}{k}{i}|q", "key": f"{r}|C|{a}|0", "kind": k} for r in P.GENS for a in P.ARMS for k in kinds for i in range(n_per_cell)]


def test_sample_is_even_over_cells_and_fixed():
    raw = _raw(30, J.QUOTA); rows, notes = J.draw(raw)
    assert len(rows) == 240 and not notes and J.draw(raw[::-1])[0] == rows
    for kind, n in J.QUOTA.items():
        cells = [q["key"] for q in rows if q["kind"] == kind]
        assert len(cells) == n and {cells.count(c) for c in set(cells)} == {n // 10} and len(set(cells)) == 10
    few = [q for q in raw if q["kind"] != "leak"] + _raw(30, ["leak"])[:4]
    rows, notes = J.draw(few)
    assert len(rows) == 234 and notes == ["leak: only 4 of 10 questions exist, all taken"]
    cell = [q for q in raw if q["kind"] == "cue" and q["key"] == "flux|C|A|0"]
    rows, notes = J.draw([q for q in raw if q not in cell[4:]])      # that cell has 4 of its 10; the others give the missing 6
    assert len(rows) == 240 and notes == ["cue: 6 questions moved to other generator x arm cells"]


# ---------------------------------------------------------------------------------------------- whole chain
SEEDS = (5000, 5001, 5002)
NOOP, ERROR, CUT = ("sdxl", "C033", 5001), ("flux", "C010", 5000), "C042"


@pytest.fixture(scope="module")
def pilot(tmp_path_factory):
    """5 arms x 3 seeds x 2 generators on dev15, scored by the mock judge."""
    root = tmp_path_factory.mktemp("p1"); cs = C.load(CONTRACTS); refs = P.static_refs(cs); items = []
    for g in P.GENS:
        for s in SEEDS:
            run = root / f"{g}_s{s}"; run.mkdir()
            (run / "run.json").write_text(json.dumps({"backend": g, "seed": s, "ids": list(cs)}), encoding="utf-8")
            for pid in cs:
                d = run / pid; d.mkdir(); noop = (g, pid, s) == NOOP
                t5 = {"t5": {"P1": {"tokens": 700 if pid == CUT else 300, "limit": 512, "n_actions": 1, "actions_cut": [0] if pid == CUT else [], "actions_lost": []}}} if g == "flux" else {}
                (d / "unit.json").write_text(json.dumps({"noop": noop, "refs": [f"x/{pid}/{f}" for f in refs[pid]], **t5}), encoding="utf-8")
                (d / "stage1.json").write_text(json.dumps({"llm_flags": [{"flag": "_error"}] if (g, pid, s) == ERROR else []}), encoding="utf-8")
                for i, arm in enumerate(P.ARMS):
                    if noop and arm == "I1_text_only":
                        continue
                    f = d / f"{arm}.png"; Image.new("RGB", (8, 8), (i * 40, s % 7 * 30, len(items) % 255)).save(f)
                    items.append({"run": g, "pid": pid, "arm": arm, "seed": s, "image": str(f)})
    (root / "images.json").write_text(json.dumps(items), encoding="utf-8")
    m = root / "metrics_multi"
    assert eval_multi.main(["score", "--contracts", str(CONTRACTS), "--images", str(root / "images.json"), "--judge", "mock", "--quiet-tables", "-o", str(m)]) == 0
    assert J.main(["sample", "--metrics", str(m)]) == 0
    return root, m


def _label(m, flip=0):
    """Hand labels equal to the judge except every flip-th question."""
    out = J.folder(m); s = J._json(out / "sample.json"); y = {q["label_key"]: q["y"] for q in J._json(m / "raw_judge.json")}
    lab = {str(i): "YES" if (y[it["key"]] == 1) != bool(flip and i % flip == 0) else "NO" for i, it in enumerate(s["items"])}
    return {"id": s["id"], "labels": lab}


@pytest.fixture(scope="module")
def pairs(pilot, tmp_path_factory):
    """Both label files: every regression confirmed, no control picked as I0."""
    _, m = pilot; d = tmp_path_factory.mktemp("lab"); f, g = d / "labels.json", d / "pairs_labels.json"
    half = _label(m); half["labels"].pop("3"); f.write_text(json.dumps(half), encoding="utf-8")
    args = ["pairs-sample", "--metrics", str(m), "--labels", str(f)]
    assert J.main(args) == 2 and not (J.folder(m) / "pairs.html").exists()         # the 240 questions come first
    f.write_text(json.dumps(_label(m)), encoding="utf-8")
    assert J.main(args) == 0 and J.main(args) == 1                                 # drawn once
    s = J._json(J.folder(m) / "pairs.json"); other = {"LEFT": "RIGHT", "RIGHT": "LEFT"}
    lab = {str(i): r["i0"] if r["kind"] == "regression" else other[r["i0"]] for i, r in enumerate(s["items"])}
    g.write_text(json.dumps({"id": s["id"], "labels": lab}), encoding="utf-8")
    return f, g


def test_refuses_without_labels(pilot, pairs, tmp_path, capsys):
    root, m = pilot; f, g = pairs; out = tmp_path / "a"
    args = ["run", "--runs", str(root), "--metrics", str(m), "-o", str(out)]
    assert P.main(args) == 2 and P.main([*args, "--labels", str(f)]) == 2 and P.main([*args, "--pair-labels", str(g)]) == 2 and not out.exists()
    assert "(pairs:" in capsys.readouterr().out
    assert P.main([*args, "--labels", str(f), "--allow-unlabeled"]) == 0
    js = P._json(out / "analysis_tables.json")
    assert js["decision"]["text"].startswith("(TẠM") and js["decision"]["labels"]["chính"]["H3"] == P.NA


def test_whole_analysis_runs_and_prints_every_section(pilot, pairs, tmp_path):
    root, m = pilot; f, g = pairs
    assert P.main(["run", "--runs", str(root), "--metrics", str(m), "--labels", str(f), "--pair-labels", str(g), "-o", str(tmp_path)]) == 0
    md, js = (tmp_path / "analysis_tables.md").read_text(encoding="utf-8"), P._json(tmp_path / "analysis_tables.json")
    for want in ("Kết luận cơ học", "Kiểm judge", "Kỹ thuật", "sdxl: mức", "flux: hiệu ghép cặp", "BIND-cond", "LEAK-cond", "REG-sv", "FIX", "REG_seed", "REG_confirmed",
                 "độ nhạy", "bỏ no-op", "bỏ _error", "FLUX bỏ prompt bị cắt action", "Số tham khảo", "H5", "H6", "Phân nhóm thực thể direct"):
        assert want in md, want
    assert js["technical"]["sdxl|5001"]["noop"] == 1 and js["technical"]["flux|5000"]["error"] == 1 and js["technical"]["flux|5002"]["cut"] == 1
    main = js["cores"]["chính"]
    assert js["judge"]["pass"] and js["cores"]["bỏ no-op"]["sdxl"]["units"] == 44 and js["cores"]["FLUX bỏ prompt bị cắt action"]["flux"]["units"] == 42
    assert [main[x]["H1a"]["n"] for x in P.GENS] == [13, 13] and [main[x]["H1b"]["n"] for x in P.GENS] == [7, 8]      # as the protocol says
    assert all(main[x]["H3"]["mean"] == main[x]["REG"]["mean"] and main[x]["H3"]["control_ok"] for x in P.GENS)       # share 1
    summary = J._json(m / "metrics_multi.json")["summary"]          # levels agree with eval_multi.py where no arm was filled in
    for k in ("E-VCFS", "ESR", "CCR", "AllEnt-sv"):
        assert js["levels"]["flux|I1"][k]["mean"] == pytest.approx(summary["flux|I1"][k]["mean"], abs=0.006)


def test_incomplete_pilot_is_refused(pilot, tmp_path):
    root, m = pilot; f = tmp_path / "m"; f.mkdir()
    d = J._json(m / "metrics_multi.json"); d["per_image"].pop("flux|C001|I1_text_only|5000")
    (f / "metrics_multi.json").write_text(json.dumps(d), encoding="utf-8"); (f / "raw_judge.json").write_bytes((m / "raw_judge.json").read_bytes())
    with pytest.raises(SystemExit, match="flux_s5000/C001: no scores for I1_text_only"):
        P.load(root, f, CONTRACTS)


def page_items(m):
    return json.loads(re.search(r"const PAGE=(.*?);const IMAGES=", (J.folder(m) / "pairs.html").read_text(encoding="utf-8"))[1])["items"]


def test_pairs_follow_the_quota_and_the_key_matches_the_images(pilot, pairs):
    _, m = pilot; f, g = pairs; s = J._json(J.folder(m) / "pairs.json"); cases = J.pair_cases(m)
    for gen in P.GENS:
        got = [r for r in s["items"] if r["case"].startswith(gen)]
        n = sum(k == "regression" and c.startswith(gen) for c, k in cases.items())      # the mock judge leaves fewer than 30 for one generator
        assert [sum(r["kind"] == k for r in got) for k in J.PAIR_QUOTA] == [min(30, n), 10]
    assert all(cases[r["case"]] == r["kind"] for r in s["items"]) and len({r["case"] for r in s["items"]}) == len(s["items"]) == len(page_items(m))
    assert {r["i0"] for r in s["items"] if r["kind"] == "control"} == {"LEFT", "RIGHT"}
    html = (J.folder(m) / "pairs.html").read_text(encoding="utf-8")
    page = json.loads(re.search(r"const PAGE=(.*?);const IMAGES=", html)[1]); uri = dict(re.findall(r'"(i\d+)":"(data:[^"]+)"', html))
    per = {q["key"]: q["img"] for q in J._json(m / "raw_judge.json")}
    for r, it in zip(s["items"], page["items"]):                    # the side in the key is where I0 really is
        gen, pid, seed, _ = r["case"].split("|"); left = "I0" if r["i0"] == "LEFT" else "I1"
        assert uri[it["img"][0]] == J.data_uri(Path(per[f"{gen}|{pid}|{left}|{seed}"]))
    assert all(set(i) == {"img", "q"} for i in page["items"])
    text = re.sub(r"data:image/jpeg;base64,[\w+/=]+", "", html)
    for leak in ("sdxl", "flux", "I0", "I1", "refs", "seed", "regress", "control", "hồi quy", "đối chứng", "raw_", "_blind"):
        assert leak not in text, leak
    r = J.pairs_compare(m, g)["generators"]
    assert r["flux"] == {"regression": {"n": 30, "i0": 1.0}, "control": {"n": 10, "i0": 0.0}} and r["sdxl"]["regression"]["i0"] == 1


def test_pair_labels_are_checked(pilot, pairs, tmp_path):
    _, m = pilot; lab = J._json(pairs[1]); f = tmp_path / "p.json"
    f.write_text(json.dumps({**lab, "labels": {**lab["labels"], "0": "TIE"}}), encoding="utf-8")
    r = J.pairs_compare(m, f)["generators"]                         # a tie is an answer, not a choice of I0
    first = J._json(J.folder(m) / "pairs.json")["items"][0]
    assert r[first["case"].split("|")[0]][first["kind"]]["i0"] == (pytest.approx(1 - 1 / r[first["case"].split("|")[0]]["regression"]["n"]) if first["kind"] == "regression" else 0)
    lab["labels"].pop("5"); f.write_text(json.dumps(lab), encoding="utf-8")
    with pytest.raises(ValueError, match="1 of "):
        J.pairs_compare(m, f)


def test_few_or_no_regressions():
    cases = {f"sdxl|C|{i}|e": "control" for i in range(20)} | {"flux|C|1|e": "regression"}
    rows = J.draw_pairs(cases)
    assert sorted(r["kind"] for r in rows) == ["control"] * 10 + ["regression"] and J.draw_pairs({}) == []


def test_label_page_is_blind_and_compare_gates(pilot, tmp_path):
    root, m = pilot; out = J.folder(m); html = (out / "label.html").read_text(encoding="utf-8")
    page = json.loads(re.search(r"const PAGE=(.*?);const IMAGES=", html)[1])
    assert len(page["items"]) == 240 and all(set(i) == {"img", "q"} for i in page["items"])
    text = re.sub(r"data:image/jpeg;base64,[\w+/=]+", "", html)
    for leak in ("sdxl", "flux", "refs_only", "I1", "I0", "5000", "C0", "http"):
        assert leak not in text, leak
    assert J.main(["sample", "--metrics", str(m)]) == 1            # drawn once
    f = tmp_path / "l.json"
    f.write_text(json.dumps(_label(m, flip=2)), encoding="utf-8"); assert not J.compare(m, f)["pass"]
    f.write_text(json.dumps(_label(m, flip=10)), encoding="utf-8"); r = J.compare(m, f)
    assert r["gate"]["n"] == 160 and r["pass"] and r["kinds"]["leak"]["n"] == 10
    f.write_text(json.dumps({**_label(m), "id": "other"}), encoding="utf-8")
    with pytest.raises(ValueError, match="another|belong"):
        J.compare(m, f)
