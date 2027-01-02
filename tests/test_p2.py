"""P2-design: agent cho nhiều thực thể, quy tắc chọn, và toàn chuỗi với LLM, generator, judge giả (CPU)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts"), str(ROOT / "tests")]

import run_p2  # noqa: E402
from fake_p2 import FakeGen, FakeJudge, FakeLLM, FakeT5  # noqa: E402
from savier.agents import Transcript  # noqa: E402
from savier_m import agents_m as A  # noqa: E402
from savier_m import contracts as C  # noqa: E402
from savier_m import metrics as M  # noqa: E402
from savier_m import p2, p2_eval, staged  # noqa: E402

IDS = ["C005", "C008", "C019", "C042"]
PROMPTS = {p["id"]: p for p in json.loads((ROOT / "data/multi/prompts_complex.json").read_text(encoding="utf-8"))}
quiet = lambda *a, **k: None  # noqa: E731


# ------------------------------------------------------------------ agent
def page(url, text): return {"lang": "vi", "title": url, "url": url, "text": text}


def test_passage_own_page_then_mentions_then_empty():
    pages = [page("u/a", "Đàn nguyệt có mặt tròn. Trống chầu đặt cạnh người hát."), page("u/b", "Không liên quan.")]
    assert A.entity_passage("đàn nguyệt", pages, "u/a")["source"] == "own_page"
    got = A.entity_passage("trống chầu quan viên", pages, None)           # bỏ dần âm tiết tới "trống chầu"
    assert (got["source"], got["matched"], got["body"], got["urls"]) == ("mention", ["trống chầu"], "Trống chầu đặt cạnh người hát.", ["u/a"])
    none = A.entity_passage("trống bản", pages, None)                     # không hạ xuống một âm tiết "trống"
    assert none["source"] == "none" and none["reason"]


def test_name_windows_stop_at_two_syllables():
    assert A.name_windows("trống chầu quan viên") == [["trống chầu quan viên"], ["trống chầu quan", "chầu quan viên"], ["trống chầu", "chầu quan", "quan viên"]]
    assert A.name_windows("áo nâu") == [["áo nâu"]]


def test_cue_that_only_repeats_the_name_or_the_prompt():
    p0 = PROMPTS["C005"]["text_en"]
    assert A.adds_nothing("the moon lute has the shape of a moon lute", "đàn nguyệt", "moon lute", p0)
    assert A.adds_nothing("moon lutes played by the musicians", "đàn nguyệt", "moon lute", p0.replace("playing", "played"))
    assert not A.adds_nothing("round body with two strings", "đàn nguyệt", "moon lute", p0)


class Reply:
    def __init__(self, d): self.d = d
    def complete_json(self, *a, **k): return self.d


def test_evidence_card_checks():
    q = "Đàn nguyệt có mặt tròn và hai dây."
    cue = lambda **k: {"cue_vi": "mặt tròn", "cue_en": "round face with two strings", "quote_vi": q, "source_url": "u/a", **k}  # noqa: E731
    llm = Reply({"cultural_evidence": {"identity_cues": [
        cue(cue_en="the moon lute has the shape of a moon lute"), cue(quote_vi="Trống bản có hai mặt da."), cue(source_url="u/x"), cue(), cue(cue_en="long neck"), cue(cue_en="third cue")],
        "positive_disambiguators": [cue(cue_en="flat back"), cue(cue_en="short pegs")]}})
    tr = Transcript()                                                    # trích dẫn thứ hai có thật, nhưng ở trang của thực thể khác
    c = A.evidence_card(llm, tr, "C005", "", PROMPTS["C005"]["text_en"], {"vi": "đàn nguyệt", "en": "moon lute"}, [page("u/a", q), page("u/b", "Trống bản có hai mặt da.")], "u/a", quiet)
    assert [x["cue_en"] for x in c["identity_cues"]] == ["round face with two strings", "long neck"] and [x["cue_en"] for x in c["positive_disambiguators"]] == ["flat back"]
    assert [d["why"].split(" ")[0] for d in c["dropped"]] == ["repeats", "quote", "foreign", "over", "over"]
    assert any(r["step"].startswith("machine_check") and r["reply"]["dropped"] for r in tr.rows)


def test_preservation_card_keeps_exactly_the_entities_of_the_prompt():
    llm = Reply({"prompt_preservation": {"entities": [{"vi": "Đàn Nguyệt", "en": "moon lute"}, {"vi": "đàn tranh", "en": "zither"}]}})
    c = A.preservation_card(llm, Transcript(), "C005", "", "", ["đàn nguyệt", "trống bản"], quiet)
    assert [(e["vi"], e["en"]) for e in c["entities"]] == [("đàn nguyệt", "moon lute"), ("trống bản", "trống bản")]


def act(e, t, n=""): return {"entity": e, "type": {"e": "missing_entity", "p": "missing_prompt_detail", "c": "missing_identity_cue"}[t], "text": n}


def test_allocation_order_and_turns():
    a = [act("x", "c", "x1"), act("x", "c", "x2"), act("", "p", "rel"), act("y", "c", "y1"), act("z", "e", "z!"), act("z", "c", "z1")]
    assert [i["text"] for i in A.allocate(a, 9)] == ["z!", "rel", "x1", "y1", "z1", "x2"]
    assert [i["text"] for i in A.allocate(a, 5)] == ["z!", "rel", "x1", "y1", "z1"]       # x không nhận cue thứ hai khi còn người chờ
    assert [A.max_actions(n) for n in (2, 3, 4)] == [4, 5, 5]


def cards_of(*ents):
    return {"prompt_preservation": {"entities": [{"vi": v, "en": e, "attributes": []} for v, e in ents], "relations": []},
            "evidence": [{"vi": v, "en": e, "identity_cues": [], "positive_disambiguators": []} for v, e in ents]}


class RefinerLLM:
    def __init__(self, gap, scores=None): self.gap, self.scores = gap, scores or {}
    def complete_json(self, system, user, schema, images=None, max_new_tokens=None):
        if system == A.REFINER_SYSTEM_M: return self.gap
        return {"in_frame": True, "score": next((v for k, v in self.scores.items() if k in user), 2)}


def test_refiner_checks_fill_and_names():
    llm = RefinerLLM({"repair_actions": [{"entity": "áo dài", "type": "missing_identity_cue", "text": "a high collar"}, {"entity": "áo dài", "type": "missing_identity_cue", "text": "long side slits"},
                                         {"entity": "áo dài", "type": "missing_identity_cue", "text": "ao dai without buttons"}, {"entity": "sáo trúc", "type": "missing_entity", "text": "a flute"},
                                         {"entity": "", "type": "missing_entity", "text": "a hill"}, {"entity": "", "type": "missing_prompt_detail", "text": "the woman sits on a mat"}]}, {"high collar": 9})
    scores = [{"entity": "đàn tranh", "cue": "sixteen strings", "text": "zither: sixteen strings", "score": 7.0}, {"entity": "đàn tranh", "cue": "arched top", "text": "zither: arched top", "score": 1.0},
              {"entity": "đàn tranh", "cue": "metal pegs", "text": "zither: metal pegs", "score": 9.0}, {"entity": "áo dài", "cue": "side slits", "text": "ao dai: side slits", "score": None}]
    g = A.refiner_m(llm, Transcript(), "C038", "P0", "An expansion.", cards_of(("áo dài", "ao dai"), ("đàn tranh", "zither")), {}, scores, "x.png", quiet)
    assert g["K"] == 4 and [a["text"] for a in g["repair_actions"]] == ["the woman sits on a mat", "ao dai: long side slits", "zither: arched top", "zither: sixteen strings"]
    assert [a["text"] for a in g["already_satisfied_on_I0"]] == ["ao dai: a high collar"]
    assert [r["why"] for r in g["rejected_actions"]] == ["negation or framing, or empty", "unknown entity", "unknown entity"]


def test_kept_sentences_are_verbatim_and_one_per_entity():
    ents = [{"vi": "áo dài", "en": "ao dai"}, {"vi": "đàn tranh", "en": "zither"}]
    exp = "The Ao Dai is  long and silky. The zither has strings. It is played at Tet. " + " ".join(["word"] * 41) + "."
    keep, bad = A.check_sentences([{"entity": "áo dài", "sentence": "the ao dai is long and silky."}, {"entity": "áo dài", "sentence": "It is played at Tet."},
                                   {"entity": "đàn tranh", "sentence": "The zither has many strings."}, {"entity": "đàn tranh", "sentence": "The zither has strings. It is played at Tet."},
                                   {"entity": "đàn tranh", "sentence": " ".join(["word"] * 41)}, {"entity": "đàn tranh", "sentence": "It is played at Tet."}, {"entity": "nón lá", "sentence": "The zither has strings."}],
                                  exp, ents, ["at Tet"])
    assert keep == [{"entity": "áo dài", "sentence": "The Ao Dai is long and silky."}]           # chữ của phần mở rộng, không phải của LLM
    assert [b["why"] for b in bad] == ["second sentence of this entity", "not verbatim in the expansion", "more than one sentence", "over 40 words", "contains a dropped phrase", "unknown entity"]


def test_P1_order_and_modes():
    acts, keep = [act("x", "c", "a red drum"), act("y", "c", "a round lute.")], [{"entity": "x", "sentence": "Kept one."}, {"entity": "y", "sentence": "Kept one."}]
    b = lambda mode, a=acts: A.build_P1_m("P zero.", "Kept one. A tasty smell fills the air.", a, keep, ["A tasty smell"], mode)  # noqa: E731
    head = "P zero.\n\nMake these additions clearly visible:\n1. a red drum.\n2. a round lute."
    assert b("none") == head and b("short") == head + "\n\nKept one." and b("full").startswith(head + "\n\nKept one.") and "tasty" not in b("full")
    assert b("none", []) == "P zero." and "Preserve" not in b("full")
    with pytest.raises(ValueError): b("other")
    t = staged.t5_tokens(FakeT5(), b("full"), ["a red drum", "a round lute."])
    assert t["n_actions"] == 2 and t["actions_cut"] == []


# ------------------------------------------------------------------ RFS, quy tắc chọn
def test_rfs_is_one_weighted_mean_over_all_relations_and_gated():
    c = {"entities": [{"eid": e, "name_vi": e, "evaluable": "direct", "required": [{"id": e + "c", "importance": 1, "scoring": "required"}]} for e in ("e1", "e2")],
         "relations": [{"id": "r1", "group": "binding", "importance": 3, "depends_on": ["e1"]}, {"id": "r2", "group": "spatial", "importance": 1, "depends_on": ["e1", "e2"]}]}
    y = {"e1.presence": 1, "e2.presence": 1, "e1c": 1, "e2c": 0, "r1": 0.5, "r2": 1}
    m = M.score_image(c, y); assert (m["RFS"], m["E-VCFS"], m["S"]) == (62.5, 50, 56.25)
    m = M.score_image(c, {**y, "e2.presence": 0}); assert (m["RFS"], m["BIND"], m["REL"]) == (37.5, 50, 0)
    assert M.score_image({**c, "relations": []}, y)["S"] is None


def s1(full, short, none): return {b: {"T-full": full, "T-short": short, "T-none": none} for b in ("sdxl", "flux")}


def test_round1_rule():
    pick = lambda *v: p2_eval.select_text(s1(*v))["chosen"]  # noqa: E731
    assert pick(52.9, 50, 40) == "T-short" and pick(53, 50, 40) == "T-full" and pick(40, 50, 53.1) == "T-none"
    assert pick(50, 50, 50) == "T-short" and pick(55, 50, 55) == "T-full"                         # hòa ở đầu bảng: bản đứng trước trong protocol
    assert "hòa" in p2_eval.select_text(s1(55, 50, 55))["why"]
    assert pick(0.1 + 0.2 + 3, 0.3, 0) == "T-full"                                               # đúng 3 điểm, sai số số thực
    r = p2_eval.select_text({"sdxl": {"T-full": 60, "T-short": 50, "T-none": 0}, "flux": {"T-full": 45, "T-short": 50, "T-none": 0}})
    assert r["chosen"] == "T-short"                                                              # một bản chung: +10 và −5 chỉ hơn 2,5


def test_round2_rule():
    r = p2_eval.select_refs({"sdxl": {"R-a": 50, "R-b": 54, "R-c": 51, "R-d": None, "R-none": 53.9}, "flux": {"R-a": 52, "R-b": 50, "R-c": None, "R-d": 50, "R-none": 50}})
    assert (r["sdxl"]["chosen"], r["sdxl"]["stop"]) == ("R-b", False) and (r["flux"]["chosen"], r["flux"]["stop"]) == ("R-d", True)   # bằng nhau cũng phải dừng
    assert r["flux"]["note"] == "ảnh không giúp ở generator này"
    r = p2_eval.select_refs({"sdxl": {"R-a": 50, "R-b": 50, "R-c": 50, "R-none": 90}, "flux": {"R-a": 0, "R-b": 0, "R-d": 0, "R-none": 0}})
    assert r["sdxl"]["chosen"] == "R-c" and r["sdxl"]["stop"]                                     # R-none cao nhất vẫn không được chọn


def test_round3_rule():
    d = lambda a, b: (p2_eval.decide({"sdxl": a, "flux": b}), p2_eval.decide({"sdxl": b, "flux": a}))  # noqa: E731
    assert d(3, -2.9) == ("Đi tiếp",) * 2 and d(3, -3) == ("Không rõ",) * 2 and d(0, 0) == d(-5, 0) == ("Dừng để bàn",) * 2
    assert d(2.9, 2.9) == d(0.1, -9) == ("Không rõ",) * 2


# ------------------------------------------------------------------ ảnh tham chiếu
def test_weakest_entity():
    sc = lambda *v: [{"entity": e, "score": s} for e, s in v]  # noqa: E731
    w = lambda s, photo=lambda e: True: p2.weakest_entity(["a", "b", "c"], s, photo)  # noqa: E731
    assert w(sc(("a", 5), ("b", 2), ("b", 9), ("c", None))) == "b" and w(sc(("b", 2), ("a", 2))) == "a" and w(sc(("c", None))) is None
    assert w(sc(("a", 5), ("b", 2)), lambda e: e != "b") == "a"


def test_crops_cover_dev15_and_stay_inside_the_photo():
    crops = json.loads((ROOT / "data/multi/ref_crops_dev15.json").read_text(encoding="utf-8"))["prompts"]
    maps = json.loads((ROOT / "data/multi/ref_entity_map.json").read_text(encoding="utf-8"))["prompts"]
    assert list(crops) == run_p2.dev15()
    for pid, c in crops.items():
        im, (x0, y0, x1, y1), (w, h), t = maps[pid]["images"], c["box"], c["size"], c["tight"]
        assert len(im[c["file"]]) == max(map(len, im.values())) and c["file"] == min(f for f in im if len(im[f]) == len(im[c["file"]]))
        assert 0 <= x0 < x1 <= w and 0 <= y0 < y1 <= h and c["square"] == (x1 - x0 == y1 - y0)
        assert c["square"] if c["by_reviewer"] else x0 <= t[0] < t[2] <= x1 and y0 <= t[1] < t[3] <= y1      # khung người duyệt đặt được cắt vào khung sát
        assert set(c["entities"]) == set(im[c["file"]])
    assert {p: c["box"] for p, c in crops.items() if c["by_reviewer"]} == {"C001": [200, 0, 1400, 1200], "C010": [100, 0, 474, 374], "C021": [667, 0, 2000, 1333]}


def test_sdxl_with_more_than_two_images_and_square_guard(tmp_path):
    from PIL import Image
    from savier_m.generators_m import FluxGenM, SDXLGenM, require_square
    Image.new("RGB", (8, 8)).save(tmp_path / "a.png"); Image.new("RGB", (9, 8)).save(tmp_path / "b.png"); seen = {}

    class Enc:
        def to(self, *a, **k): return self

    class Pipe:
        image_encoder, _execution_device = Enc(), "cpu"
        unet = type("U", (), {"parameters": lambda self: iter([type("P", (), {"device": "cpu", "dtype": None})()])})()
        def prepare_ip_adapter_image_embeds(self, ip_adapter_image, **k): seen["n"] = ip_adapter_image; return "emb"
    g = SDXLGenM.__new__(SDXLGenM); g.pipe, g.guidance = Pipe(), 6.5; a = str(tmp_path / "a.png")
    assert g._ip_embeds([a] * 4) == "emb" and len(seen["n"]) == 1 and len(seen["n"][0]) == 4       # một adapter, bốn ảnh
    g._ip_embeds([a] * 2); assert len(seen["n"][0]) == 2
    with pytest.raises(ValueError): require_square([str(tmp_path / "b.png")])
    with pytest.raises(ValueError): FluxGenM.generate(FluxGenM.__new__(FluxGenM), "p", 1, tmp_path / "o.png", refs=[a, a])


# ------------------------------------------------------------------ toàn chuỗi
@pytest.fixture
def chain(tmp_path, monkeypatch):
    """Thư mục tạm với P1-pilot giả (C005, C042), ảnh tham chiếu giả và expansion mới giả cho C008, C019."""
    from PIL import Image
    monkeypatch.setattr("savier.pipeline.contact_sheet", quiet); monkeypatch.setattr("savier_m.staged.contact_sheet", quiet)
    monkeypatch.setattr(run_p2, "env_info", lambda: {}); monkeypatch.setattr("run_staged.env_info", lambda: {})
    maps, crops = (json.loads((ROOT / f"data/multi/{f}.json").read_text(encoding="utf-8"))["prompts"] for f in ("ref_entity_map", "ref_crops_dev15"))
    for pid in IDS:
        (tmp_path / "refs/selected" / pid).mkdir(parents=True)
        for i, f in enumerate(maps[pid]["images"]): Image.new("RGB", tuple(crops[pid]["size"]), (i * 40, IDS.index(pid) * 40, 9)).save(tmp_path / "refs/selected" / pid / f)
    cs, p1, rows = run_p2.contracts(), tmp_path / "p1", []
    for b, s, pid in p2.units(["C005", "C042"]):
        d = p1 / f"{b}_s{s}"; staged.stage_gen0(FakeGen(), PROMPTS, [pid], ROOT / "data/culture_trip", d, s, tmp_path / "refs", True, quiet)
        st = staged._read(d / pid / "stage0.json"); (d / pid / "I1.png").write_bytes(f"I1{b}{s}{pid}".encode()); staged._write(d / pid / "unit.json", st)
        for arm in p2_eval.OLD_ARMS:
            for q in C.questions(cs[pid]): rows.append({**q, "key": f"{b}|{pid}|{arm}|{s}", "y": FakeJudge()(d / pid / f"{arm}.png", "", q["text"])[0]})
    (p1 / "metrics_multi").mkdir(); staged._write(p1 / "metrics_multi/raw_judge.json", rows); staged._write(p1 / "metrics_multi/metrics_multi.json", {"config": {"judge": FakeJudge.name}})
    new = tmp_path / "new"; new.mkdir()
    for pid in ("C008", "C019"):
        staged._write(new / f"{pid}.json", {**p2.CTRIP_CONFIG, "prompt_en": PROMPTS[pid]["text_en"], "refined_prompt": PROMPTS[pid]["text_en"] + " They wear long silk robes. The lake is calm.", "per_step": []})
    for n, f in (("dev15", lambda: IDS), ("REFS", tmp_path / "refs"), ("make_llm", FakeLLM), ("make_gen", lambda b: FakeGen()), ("make_judge", FakeJudge), ("make_t5", FakeT5)):
        monkeypatch.setattr(run_p2, n, f)
    out = tmp_path / "p2"

    def run(cmd, *args): return run_p2.main([cmd, "--out", str(out), "--p1", str(p1), "--new-expansions", str(new), *args])

    def base():
        for b in p2.SEEDS:
            for s in p2.SEEDS[b]:
                o = out / f"base/{b}_s{s}"; staged.stage_gen0(FakeGen(), PROMPTS, ["C008", "C019"], out / "culture_trip", o, s, tmp_path / "refs", True, quiet)
                staged._write(o / "run.json", {"ids": ["C008", "C019"]})

    def base_gen1():
        for o in (out / "base").iterdir(): staged.stage_gen1(FakeGen(), ["C008", "C019"], o, tmp_path / "refs", log=quiet)
    return type("Chain", (), dict(out=out, p1=p1, new=new, run=staticmethod(run), base=staticmethod(base), base_gen1=staticmethod(base_gen1)))


def test_whole_chain(chain, monkeypatch):
    out, run = chain.out, chain.run; before = {p: p.read_bytes() for p in chain.p1.rglob("*") if p.is_file()}
    assert run("prepare") == 0 and run("expansions") == 0
    assert staged._read(out / "ids.json") == {"ids": IDS, "rerun": ["C008", "C019"], "dropped": {}}
    chain.base()
    # ---- các bước sinh không đọc được contract
    real, real_open = Path.read_text, Path.open

    def guard(f):
        def g(self, *a, **k):
            assert "contract" not in self.name.lower(), f"{self} read while generating"
            return f(self, *a, **k)
        return g
    def generating(on): monkeypatch.setattr(Path, "read_text", guard(real) if on else real); monkeypatch.setattr(Path, "open", guard(real_open) if on else real_open)
    generating(True)
    assert run("llm") == 0 and run("check-llm") == 0
    n_llm = len(list((out / "units").rglob("*.json"))); assert n_llm == 4 * 5
    u = staged._read(out / "units/flux_s5000/C005.json")
    assert set(u["P1"]) == {"T-full", "T-short", "T-none"} and all(x.startswith(PROMPTS["C005"]["text_en"]) for x in u["P1"].values())
    assert len(u["gap"]["repair_actions"]) <= 5 and all(s["sentence"] in u["P_ct"] for s in u["gap"]["keep_sentences"])
    got = [a["entity"] for a in u["gap"]["repair_actions"] if a["type"] == "missing_identity_cue"]; waiting = {c["entity"] for c in u["cue_scores"]}
    assert len(waiting) == 3 and set(got[:3]) == waiting                                        # mọi thực thể thiếu cue trước, rồi mới tới cue thứ hai
    assert "repeats the name or the prompt" in (out / "stop2.md").read_text(encoding="utf-8")
    chain.base_gen1()
    for b in p2.SEEDS: assert run("gen", "--round", "1", "--backend", b) == 0
    generating(False)
    FakeJudge.asked = 0; assert run("eval", "--round", "1") == 0 and FakeJudge.asked > 0
    n, FakeJudge.asked = FakeJudge.asked, 0
    with (out / "answers.jsonl").open("a", encoding="utf-8") as f: f.write('{"sha": "cut')     # máy dừng giữa dòng
    assert run("eval", "--round", "1") == 0 and FakeJudge.asked == 0                             # không hỏi lại
    lines = (out / "answers.jsonl").read_text(encoding="utf-8").splitlines(); (out / "answers.jsonl").write_text("\n".join(lines[:100] + ['{"sha": "cut']), encoding="utf-8")
    assert run("eval", "--round", "1") == 0 and FakeJudge.asked == n - 100
    assert run("select", "--round", "1") == 0
    generating(True)
    for b in p2.SEEDS: assert run("gen", "--round", "2", "--backend", b) == 0
    generating(False)
    assert run("eval", "--round", "2") == 0 and run("select", "--round", "2") in (0, 3) and run("select", "--round", "2", "--allow") == 0
    generating(True)
    for b in p2.SEEDS: assert run("gen", "--round", "3", "--backend", b) == 0
    generating(False)
    assert run("eval", "--round", "3") == 0 and run("report") == 0
    rep = staged._read(out / "report.json"); assert rep["verdict"] in ("Đi tiếp", "Dừng để bàn", "Không rõ")
    assert {"sdxl|A", "sdxl|I1", "sdxl|R-a", "sdxl|R-c", "flux|R-d", "flux|Z"} <= set(rep["table"]) and "flux|R-c" not in rep["table"]
    chosen = staged._read(out / "select1.json")["chosen"]
    assert rep["table"]["sdxl|R-a"] == rep["table"][f"sdxl|{chosen}"]                            # R-a là ảnh của vòng 1
    z = staged._read(out / "images/sdxl_s5000/C005/Z.json"); assert z["prompt"] == PROMPTS["C005"]["text_en"]
    rc, rn = (staged._read(out / f"images/sdxl_s5000/C005/{a}.json") for a in ("R-c", "R-none"))
    assert rc["note"] == "01.jpg 03.jpg" and len(rc["refs"]) == 2 and rn["refs"] == [] and rc["prompt"] == rn["prompt"]
    f = staged._read(out / "images/flux_s5000/C042/R-d.json"); assert f["reused_from"]           # mọi thực thể ở ảnh đầu: R-d trùng R-a, không sinh lại
    # ---- chạy lại không sinh gì; ảnh bị đổi thì báo
    monkeypatch.setattr(run_p2, "make_gen", lambda b: None)
    assert run("gen", "--round", "2", "--backend", "sdxl") == 0
    (out / "images/sdxl_s5000/C005/R-c.png").write_bytes(b"x")
    with pytest.raises(ValueError): run("gen", "--round", "2", "--backend", "sdxl")
    assert before == {p: p.read_bytes() for p in chain.p1.rglob("*") if p.is_file()}             # runs/p1 chỉ đọc


def test_without_new_expansions_both_prompts_are_dropped(chain):
    (chain.new / "C019.json").unlink(); chain.run("prepare"); chain.run("expansions")
    r = staged._read(chain.out / "ids.json"); assert r["ids"] == ["C005", "C042"] and r["rerun"] == [] and set(r["dropped"]) == {"C008", "C019"}
    assert chain.run("llm") == 0 and chain.run("check-llm") == 0
    (chain.out / "ids.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit): chain.run("expansions")                                     # không đổi tập prompt sau khi agent đã chạy


def test_stop_rules_after_llm(chain, monkeypatch):
    (chain.new / "C019.json").unlink(); chain.run("prepare"); chain.run("expansions")
    monkeypatch.setattr(run_p2, "make_llm", lambda: FakeLLM(fail=("preservation",))); chain.run("llm")
    assert chain.run("check-llm") == 1 and chain.run("check-llm", "--allow") == 0                 # lỗi ở card tính cho mọi unit của prompt
    f = chain.out / "units/flux_s5000/C005.json"; u = staged._read(f); u["llm_flags"] = []; u["t5"]["T-short"]["actions_cut"] = [4]; staged._write(f, u)
    assert any("T-short: actions cut [4]" in x for x in p2.check_llm(chain.out))


def test_prepare_refuses_other_questions_and_changed_images(chain):
    chain.run("prepare"); p = chain.out / "from_p1/sdxl_s5000/C005/I0.png"; p.write_bytes(b"x")
    with pytest.raises(ValueError): p2.i0_path(chain.out, "sdxl", 5000, "C005")
    f = chain.p1 / "metrics_multi/raw_judge.json"; rows = staged._read(f); rows[0]["text"] += "!"; staged._write(f, rows)
    with pytest.raises(ValueError, match="questions differ"): chain.run("prepare")


def test_generation_modules_do_not_import_contracts():
    code = "import sys; import savier_m.p2, savier_m.agents_m, savier_m.generators_m; sys.exit(any(m in sys.modules for m in ('savier_m.contracts', 'savier_m.p2_eval', 'savier_m.metrics')))"
    assert subprocess.run([sys.executable, "-c", code], cwd=ROOT).returncode == 0


def test_original_savier_is_unchanged():
    base = "99309c4"
    if subprocess.run(["git", "cat-file", "-e", base], cwd=ROOT, capture_output=True).returncode: pytest.skip("no git history")
    assert subprocess.run(["git", "diff", "--quiet", base, "--", "savier"], cwd=ROOT).returncode == 0
