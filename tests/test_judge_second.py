"""Second judge: the bundle carries the sampled questions without arms, and its answers go through the same agreement code."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import judge_check as JC  # noqa: E402
import judge_second as J2  # noqa: E402


@pytest.fixture
def metrics(tmp_path):
    m = tmp_path / "run/metrics"; (m / "_blind").mkdir(parents=True); (tmp_path / "run/judge_check").mkdir()
    raw = []
    for i in range(8):
        (m / "_blind" / f"h{i % 4}.png").write_bytes(bytes([i % 4]))
        raw.append({"label_key": f"sdxl|C001|{'I0' if i % 2 else 'I1'}|5000|q{i}", "key": "x", "kind": "cue" if i < 6 else "relation",
                    "text": f"Statement {i}.", "img": f"old\\_blind\\h{i % 4}.png", "y": 1.0 if i < 4 else 0.0})
    JC._write(m / "raw_judge.json", raw)
    JC._write(tmp_path / "run/judge_check/sample.json", {"id": "abc", "notes": [], "items": [{"key": q["label_key"], "kind": q["kind"]} for q in raw[::-1]]})
    JC._write(tmp_path / "run/judge_check/labels.json", {"id": "abc", "labels": {str(i): "YES" if i % 2 else "NO" for i in range(8)}})
    return m


def test_bundle_hides_the_arm_and_keeps_the_order(metrics, tmp_path):
    out = tmp_path / "b"; J2.pack(metrics, out); txt = (out / "items.json").read_text(encoding="utf-8")
    assert not any(w in txt for w in ("I0", "I1", "sdxl", "C001", "5000"))
    items = json.loads(txt)["items"]
    assert [i["text"] for i in items] == [f"Statement {i}." for i in range(7, -1, -1)] and len(list((out / "img").iterdir())) == 4


def test_round_trip_uses_the_same_agreement(metrics, tmp_path):
    out = tmp_path / "b"; J2.pack(metrics, out)
    assert J2.main(["run", "--bundle", str(out), "--judge", "mock"]) == 0
    a = json.loads((out / "answers.json").read_text(encoding="utf-8")); assert len(a["answers"]) == 8
    # a second judge that repeats the first one's answers must give exactly the first judge's result
    first = {q["label_key"]: q["y"] for q in JC._json(metrics / "raw_judge.json")}
    keys = [i["key"] for i in JC._json(JC.folder(metrics) / "sample.json")["items"]]
    a["answers"] = [{"y": first[k], "raw": "YES" if first[k] else "NO"} for k in keys]; a["answers"][0]["raw"] = "?"
    JC._write(out / "answers.json", a)
    r = J2.compare(metrics, out, None); base = JC.compare(metrics)
    assert {k: r[k] for k in base} == base and r["unreadable"] == 1
    a["id"] = "other"; JC._write(out / "answers.json", a)
    assert J2.main(["compare", "--metrics", str(metrics), "--bundle", str(out)]) == 2


def test_architectures_exist_in_transformers():
    import importlib.util
    for mod in ("qwen2_5_vl", "qwen3_vl"):
        assert importlib.util.find_spec(f"transformers.models.{mod}") is not None
    assert J2.Qwen3VLJudge.arch == "Qwen3VLForConditionalGeneration" and J2.Qwen3VLJudge.name.endswith("Qwen3-VL-8B-Instruct")


# ------------------------------------------------------------------------------------------------ all questions of the pilot
@pytest.fixture
def full(tmp_path):
    """Two prompts, two arms, two seeds scored by eval_multi.py with the mock judge, as the pilot was."""
    import eval_multi
    cs = ROOT / "data/multi/contracts_v3_dev15.json"; items = []; (tmp_path / "png").mkdir()
    for pid in sorted(eval_multi.C.load(cs))[:2]:
        for arm in ("I0", "I1"):
            for seed in (1, 2):
                f = tmp_path / f"png/{pid}{arm}{seed}.png"; f.write_bytes(f.name.encode())
                items.append({"run": "sdxl", "pid": pid, "arm": arm, "seed": seed, "image": str(f)})
    JC._write(tmp_path / "images.json", items); m = tmp_path / "p1/metrics_multi"
    assert eval_multi.main(["score", "--images", str(tmp_path / "images.json"), "-o", str(m), "--judge", "mock", "--pair", "I0:I1", "--quiet-tables"]) == 0
    assert J2.main(["pack-all", "--metrics", str(m), "-o", str(tmp_path / "b")]) == 0
    return tmp_path, m, tmp_path / "b"


def _run(b, m, *more):
    return J2.main(["run-all", "--bundle", str(b), "--images", str(b / "img"), str(m / "_blind"), "--judge", "mock", *more])


def test_bundle_of_all_questions_hides_arm_seed_and_prompt(full):
    _, m, b = full; d = JC._json(b / "items.json"); raw = JC._json(m / "raw_judge.json")
    assert [i["text"] for i in d["items"]] == [q["text"] for q in raw] and len(d["images"]) == 8 and {k for i in d["items"] for k in i} == {"img", "kind", "text"}
    assert not any(w in json.dumps(d) for w in ('"I0', "sdxl|", "|I1|"))


def test_interrupted_run_continues_and_equals_one_run(full):
    _, m, b = full; f = b / "answers.jsonl"
    assert _run(b, m) == 0; once = f.read_bytes(); f.unlink()
    assert _run(b, m, "--limit", "0") == 0 and not f.exists()                 # input check only
    assert _run(b, m, "--limit", "7") == 0
    with f.open("ab") as h:
        h.write(b'{"i": 7, "y": 1.')                                          # killed in the middle of a line
    assert _run(b, m) == 0 and f.read_bytes() == once
    assert _run(b, m) == 0 and f.read_bytes() == once                         # nothing left to do


def test_run_refuses_wrong_images_and_another_setup(full, capsys):
    _, m, b = full; name = next(iter(JC._json(b / "items.json")["images"]))
    (b / "img").mkdir(); (b / "img" / name).write_bytes(b"other")
    assert _run(b, m) == 2 and "wrong sha256" in capsys.readouterr().out and not (b / "answers.jsonl").exists()
    (b / "img" / name).unlink(); assert _run(b, m, "--limit", "3") == 0
    t = (b / "answers.jsonl").read_text(encoding="utf-8").replace('"mock"', '"x"'); (b / "answers.jsonl").write_text(t, encoding="utf-8", newline="\n")
    assert _run(b, m) == 2
    assert J2.main(["run-all", "--bundle", str(b), "--images", str(b / "img"), "--judge", "mock"]) == 2      # images missing


def test_rebuild_with_the_first_judges_answers_gives_the_first_judges_scores(full):
    tmp, m, b = full; before = {p: p.read_bytes() for p in (tmp / "p1").rglob("*") if p.is_file()}
    args = ["rebuild", "--metrics", str(m), "--bundle", str(b), "--out", str(tmp / "p1_judge2")]
    _run(b, m, "--limit", "5"); assert J2.main(args) == 2                     # incomplete answers are refused
    head = (b / "answers.jsonl").read_text(encoding="utf-8").splitlines()[0]
    rows = [json.dumps({"i": i, "y": q["y"], "raw": q["raw"]}) for i, q in enumerate(JC._json(m / "raw_judge.json"))]
    (b / "answers.jsonl").write_text("\n".join([head, *rows]) + "\n", encoding="utf-8", newline="\n")
    assert J2.main(args) == 0
    new, old = (JC._json(d / "metrics_multi.json") for d in (tmp / "p1_judge2/metrics_multi", m))
    assert all(new[k] == old[k] for k in ("summary", "pairs", "per_image"))
    assert before == {p: p.read_bytes() for p in (tmp / "p1").rglob("*") if p.is_file()}
    assert J2.main([*args[:-1], str(tmp / "p1")]) == 2                        # never into the folder of the pilot


def test_rule_for_robust():
    ci = lambda m, lo, hi: {"mean": m, "lo": lo, "hi": hi}  # noqa: E731
    v = J2.verdict
    assert v("ESR", ci(5, 1, 9), ci(2, -3, 6)) == "**vững**" == v("ESR", ci(-5, -9, -1), ci(-1, -3, 6))
    assert v("ESR", ci(5, -1, 9), ci(5, 1, 9)) == "cùng chiều, KTC chứa 0"    # the interval of the second judge does not count
    assert v("ESR", ci(5, 1, 9), ci(-1, -3, 1)) == "khác chiều" and v("ESR", ci(5, 0, 9), ci(5, 1, 9)) != "**vững**"
    assert v("ESR", ci(0, 0, 0), ci(5, 1, 9)).startswith("không vững")
    assert v("CCR", ci(5, 1, 9), ci(5, 1, 9)) == "không kết luận" and v("ESR", None, ci(1, 1, 1)) == "–"


def test_table_of_two_judges(tmp_path):
    ci = lambda m: {"mean": m, "lo": m - 1, "hi": m + 1}  # noqa: E731
    for d, k in (("a", 1), ("b", -1)):
        (tmp_path / d).mkdir(); JC._write(tmp_path / d / "analysis_tables.json", {"deltas": {"sdxl|ESR": {"X": ci(5), "Y": ci(5 * k)}, "sdxl|REG": {"X": ci(5), "Y": None}}})
    assert J2.main(["robust", "--main", str(tmp_path / "a"), "--second", str(tmp_path / "b"), "-o", str(tmp_path / "t")]) == 0
    r = JC._json(tmp_path / "t.json"); assert [r[k]["verdict"] for k in ("sdxl|ESR|X", "sdxl|ESR|Y", "sdxl|REG|X")] == ["vững", "khác chiều", "–"]
