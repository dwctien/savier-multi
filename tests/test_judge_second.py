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
