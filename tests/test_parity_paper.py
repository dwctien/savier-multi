"""parity_paper.py compare on synthetic images and JSON: metrics and the mechanical reading of decision (10)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import parity_paper as pp  # noqa: E402

IDS = [f"S{i:03d}" for i in range(1, 11)]


def _png(path: Path, value: int, size=(16, 16)):
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.full((size[1], size[0], 3), value, dtype=np.uint8)).save(path)


def _unit(pid, noop=False, cues=("non la",), err=False, n_obs=3, actions=("add hat",)):
    report = {"_error": "RuntimeError"} if err else {"main_subjects": [f"o{i}" for i in range(n_obs)]}
    return {"prompt_id": pid, "P0": "p0", "P_ct": "pct", "P1": f"P1 {pid}", "seed": 5000, "noop": noop,
            "actions": list(actions), "report_I0": report,
            "cards": {"cultural_evidence": {"identity_cues": [{"cue_en": c} for c in cues]}}}


@pytest.fixture
def paper(tmp_path):
    p = tmp_path / "paper"
    for pid in IDS:
        _png(p / pid / "A.png", 0)
        _png(p / pid / "I0.png", 100)          # s(p) = 100
    (p / "savier.json").write_text(json.dumps({"units": [_unit(pid) for pid in IDS]}), encoding="utf-8")
    return p


def _gen_run(tmp_path, a_vals, i_vals, sizes=None):
    r = tmp_path / "gen"
    for k, pid in enumerate(IDS):
        _png(r / pid / "A.png", a_vals[k], (sizes or {}).get(pid, (16, 16)))
        _png(r / pid / "I0.png", i_vals[k])
    (r / "run.json").write_text(json.dumps({"ids": IDS}), encoding="utf-8")
    return r


def _llm_run(tmp_path, units):
    r = tmp_path / "llm"
    for u in units:
        (r / u["prompt_id"]).mkdir(parents=True, exist_ok=True)
        (r / u["prompt_id"] / "stage1.json").write_text(json.dumps(u), encoding="utf-8")
    (r / "run.json").write_text(json.dumps({"ids": IDS}), encoding="utf-8")
    return r


def test_identical_run_passes_at_good(tmp_path, paper):
    g = pp.gen_part(_gen_run(tmp_path, [0] * 10, [100] * 10), paper)
    l = pp.llm_part(_llm_run(tmp_path, [_unit(pid) for pid in IDS]), pp._units(paper))
    assert g["rA"] == 0 and g["rI"] == 0 and g["levelA"] == g["levelI"] == "Tốt"
    assert l["l1"] and l["l2"] and l["l3"] and l["jacc_median"] == 1.0
    assert pp.verdict(g, l) == ["G đạt và L1–L3 đạt → qua, sang pilot; khớp mức Tốt."]


def test_ratios_levels_and_bad_count(tmp_path, paper):
    # dA = 20 -> 0.20 (Chấp nhận); dI = 50 -> 0.50 median (Không qua)
    g = pp.gen_part(_gen_run(tmp_path, [20] * 10, [150] * 10), paper)
    assert g["rA"] == pytest.approx(0.20) and g["levelA"] == "Chấp nhận"
    assert g["rI"] == pytest.approx(0.50) and g["levelI"] == "Không qua"
    assert "chỉ rI không qua" in pp.verdict(g, None)[0]
    # median fine (0.05) but 3 prompts above 0.60 -> Không qua
    g = pp.gen_part(_gen_run(tmp_path, [5] * 7 + [70] * 3, [100] * 10), paper)
    assert g["rA"] == pytest.approx(0.05) and g["badA"] == 3 and g["levelA"] == "Không qua"


def test_level_boundaries():
    assert pp._level(0.10, 0, False) == "Tốt"
    assert pp._level(0.30, 0, False) == "Chấp nhận"
    assert pp._level(0.3001, 0, False) == "Không qua"
    assert pp._level(0.0, 2, False) == "Tốt" and pp._level(0.0, 3, False) == "Không qua"
    assert pp._level(0.0, 0, True) == "Không qua"


def test_size_difference_fails(tmp_path, paper):
    g = pp.gen_part(_gen_run(tmp_path, [0] * 10, [100] * 10, sizes={"S003": (8, 8)}), paper)
    assert g["size_diff"] and g["levelA"] == g["levelI"] == "Không qua"


def test_low_s_prompt_is_left_out(tmp_path, paper):
    _png(paper / "S002" / "I0.png", 5)          # s(S002) = 5 < 10
    g = pp.gen_part(_gen_run(tmp_path, [0] * 10, [100, 5] + [100] * 8), paper)
    assert g["low_s"] == ["S002"] and g["n_kept"] == 9


def test_l1_failure_stops_reading(tmp_path, paper):
    units = [_unit(pid, err=(pid == "S004")) for pid in IDS]
    l = pp.llm_part(_llm_run(tmp_path, units), pp._units(paper))
    assert not l["l1"] and l["l1_count"] == 9
    g = pp.gen_part(_gen_run(tmp_path, [0] * 10, [100] * 10), paper)
    assert pp.verdict(g, l) == ["L1 không đạt → sửa rồi chạy lại llm, không đọc tiếp L2/L3."]


def test_l1_checks_actions_and_observations(tmp_path, paper):
    units = [_unit(pid, actions=("a", "b", "c", "d")) if pid == "S001" else _unit(pid, n_obs=0) if pid == "S002" else _unit(pid)
             for pid in IDS]
    l = pp.llm_part(_llm_run(tmp_path, units), pp._units(paper))
    assert [r["l1"] for r in l["rows"]][:3] == [False, False, True]


def test_l2_l3_failure_allows_pilot_with_limitation(tmp_path, paper):
    units = [_unit(pid, noop=(k < 4), cues=("other",) if k < 6 else ("non la",)) for k, pid in enumerate(IDS)]
    l = pp.llm_part(_llm_run(tmp_path, units), pp._units(paper))
    assert l["noop_same"] == 6 and not l["l2"]
    assert l["jacc_median"] == 0.0 and not l["l3"]
    g = pp.gen_part(_gen_run(tmp_path, [0] * 10, [100] * 10), paper)
    v = pp.verdict(g, l)
    assert len(v) == 1 and "L2 và L3 không qua → pilot vẫn được" in v[0]


def test_jaccard_skips_both_empty(tmp_path, paper):
    data = json.loads((paper / "savier.json").read_text(encoding="utf-8"))
    for u in data["units"][:3]:
        u["cards"]["cultural_evidence"]["identity_cues"] = []
    (paper / "savier.json").write_text(json.dumps(data), encoding="utf-8")
    units = [_unit(pid, cues=() if k < 3 else ("non la",)) for k, pid in enumerate(IDS)]
    l = pp.llm_part(_llm_run(tmp_path, units), pp._units(paper))
    assert l["jacc_n"] == 7 and l["jacc_median"] == 1.0


def test_compare_writes_three_tables(tmp_path, paper):
    gen, llm = _gen_run(tmp_path, [0] * 10, [100] * 10), _llm_run(tmp_path, [_unit(pid) for pid in IDS])
    out = tmp_path / "report.md"
    pp.main(["compare", "--paper", str(paper), "--llm-run", str(llm), "--gen-run", str(gen), "-o", str(out)])
    text = out.read_text(encoding="utf-8")
    for h in ("Bảng 1", "Bảng 2", "Bảng 3", "Kết luận cơ học", "P1 trùng", "pixel lệch > 8"):
        assert h in text
