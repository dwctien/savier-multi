"""The staged pipeline must reproduce savier.pipeline.run() exactly (CPU, fake deterministic LLM and generator)."""
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from savier.pipeline import load_prompts, run  # noqa: E402
from savier_m import staged  # noqa: E402


def _h(*xs) -> int:
    return int(hashlib.sha1("|".join(map(str, xs)).encode()).hexdigest()[:8], 16)


class FakeLLM:
    """Deterministic: the reply depends only on (system, user, image bytes), like greedy decoding."""

    def __init__(self):
        self.calls = 0

    def _fill(self, node, key):
        t = node.get("type")
        if t == "object":
            return {k: self._fill(v, f"{key}.{k}") for k, v in node.get("properties", {}).items()}
        if t == "array":
            return [self._fill(node.get("items", {"type": "string"}), f"{key}[{i}]") for i in range(1 + _h(key) % 3)]
        if "enum" in node:
            return node["enum"][_h(key) % len(node["enum"])]
        if t in ("number", "integer"):
            return _h(key) % 5
        if t == "boolean":
            return bool(_h(key) % 2)
        return f"add a clearly visible detail {_h(key) % 997}"

    def complete_json(self, system, user, schema, images=None, max_new_tokens=None):
        self.calls += 1
        img = "".join(hashlib.sha1(Path(p).read_bytes()).hexdigest() for p in images or [])
        return self._fill(schema, f"{_h(system, user, img)}")


class FakeGen:
    """Writes a file whose bytes depend on (prompt, seed, refs) only, like a seeded generator."""

    def generate(self, prompt, seed, out_path, refs=None):
        out_path = Path(out_path); out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(hashlib.sha1(f"{prompt}|{seed}|{[Path(r).name for r in refs or []]}".encode()).digest())
        return str(out_path)


@pytest.fixture(autouse=True)
def no_grid(monkeypatch):
    # contact sheets need real images; irrelevant to equivalence
    monkeypatch.setattr("savier.pipeline.contact_sheet", lambda *a, **k: None)
    monkeypatch.setattr("savier_m.staged.contact_sheet", lambda *a, **k: None)


def _strip(obj, root):
    """Make two runs comparable: relative paths, no timestamps / durations."""
    if isinstance(obj, dict):
        return {k: _strip(v, root) for k, v in obj.items() if k not in ("t", "seconds")}
    if isinstance(obj, list):
        return [_strip(v, root) for v in obj]
    if isinstance(obj, str) and str(root) in obj:
        return Path(obj).relative_to(root).as_posix()
    return obj


@pytest.mark.parametrize("prompt_set,ids,wiki,contracts", [
    ("data/prompts_simple.json", ["S001", "S002", "S003"], "data/wiki_curated/S001_S010.json", "data/contracts_v2.json"),
    ("data/multi/prompts_complex.json", ["C001", "C008", "C044"], "data/wiki_curated/complex_dev15.json", None),
])
def test_staged_equals_run(tmp_path, prompt_set, ids, wiki, contracts):
    prompts = load_prompts(ROOT / prompt_set)
    wk = json.loads((ROOT / wiki).read_text(encoding="utf-8"))
    ct = json.loads((ROOT / contracts).read_text(encoding="utf-8")) if contracts else None
    refs = tmp_path / "refs"
    for pid in ids:                                   # fake curated photos so the I1 branch uses references
        (refs / "selected" / pid).mkdir(parents=True)
        for n in ("01.jpg", "02.jpg", "03.jpg"):
            (refs / "selected" / pid / n).write_bytes(n.encode())
    quiet = lambda *a, **k: None  # noqa: E731

    a_dir, b_dir = tmp_path / "orig", tmp_path / "staged"
    orig = run(FakeLLM(), FakeGen(), prompts, ids, wk, ROOT / "data/culture_trip", a_dir, refs_dir=refs, seed=5000,
               contracts=ct, log=quiet)
    staged.stage_gen0(FakeGen(), prompts, ids, ROOT / "data/culture_trip", b_dir, seed=5000, refs_dir=refs, log=quiet)
    staged.stage_llm(FakeLLM(), prompts, ids, wk, b_dir, contracts=ct, log=quiet)
    new = staged.stage_gen1(FakeGen(), ids, b_dir, refs_dir=refs, log=quiet)

    assert any(u["actions"] for u in orig["units"]), "fake LLM produced no actions: I1 branch not exercised"
    assert _strip(orig["units"], a_dir) == _strip(new["units"], b_dir)
    tr_a = _strip(json.loads(json.dumps(orig["transcript"])), a_dir)   # run() writes it as JSON too (tuples -> lists)
    tr_b = _strip(json.loads((b_dir / "transcript_llm.json").read_text(encoding="utf-8"))["rows"], b_dir)
    assert tr_a == tr_b
    for pid in ids:                                    # identical image bytes for every arm
        for arm in ("A", "I0", "I1"):
            fa, fb = a_dir / pid / f"{arm}.png", b_dir / pid / f"{arm}.png"
            assert fa.exists() == fb.exists()
            if fa.exists():
                assert fa.read_bytes() == fb.read_bytes()


def test_resume_skips_finished_prompts(tmp_path):
    prompts = load_prompts(ROOT / "data/multi/prompts_complex.json")
    wk = json.loads((ROOT / "data/wiki_curated/complex_dev15.json").read_text(encoding="utf-8"))
    quiet = lambda *a, **k: None  # noqa: E731
    staged.stage_gen0(FakeGen(), prompts, ["C001", "C005"], ROOT / "data/culture_trip", tmp_path, log=quiet)
    llm = FakeLLM()
    staged.stage_llm(llm, prompts, ["C001"], wk, tmp_path, log=quiet)
    before = json.loads((tmp_path / "transcript_llm.json").read_text(encoding="utf-8"))["rows"]
    n = llm.calls
    staged.stage_llm(llm, prompts, ["C001", "C005"], wk, tmp_path, log=quiet)   # resumed job: C001 is skipped
    rows = json.loads((tmp_path / "transcript_llm.json").read_text(encoding="utf-8"))["rows"]
    assert {r["prompt_id"] for r in rows} == {"C001", "C005"}
    assert [r for r in rows if r["prompt_id"] == "C001"] == before          # finished prompt untouched
    # the resumed job made exactly the calls C005 needs on its own
    fresh, other = FakeLLM(), tmp_path / "c005_only"
    staged.stage_gen0(FakeGen(), prompts, ["C005"], ROOT / "data/culture_trip", other, log=quiet)
    staged.stage_llm(fresh, prompts, ["C005"], wk, other, log=quiet)
    assert llm.calls - n == fresh.calls


def test_refs_only_arm(tmp_path):
    prompts = load_prompts(ROOT / "data/multi/prompts_complex.json")
    refs = tmp_path / "refs"; (refs / "selected" / "C001").mkdir(parents=True)
    (refs / "selected" / "C001" / "01.jpg").write_bytes(b"x")
    staged.stage_gen0(FakeGen(), prompts, ["C001"], ROOT / "data/culture_trip", tmp_path / "o", refs_dir=refs,
                      refs_only_arm=True, log=lambda *a, **k: None)
    s0 = json.loads((tmp_path / "o/C001/stage0.json").read_text(encoding="utf-8"))
    assert set(s0["images"]) == {"A", "I0", "refs_only"}
    assert (tmp_path / "o/C001/refs_only.png").read_bytes() != (tmp_path / "o/C001/I0.png").read_bytes()


def test_cli_end_to_end_with_fakes(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_staged
    import savier.llm
    gen = FakeGen(); gen.guidance = 6.5
    monkeypatch.setattr(run_staged, "make_gen", lambda backend, device, sdxl_variant=None: gen)
    monkeypatch.setattr(savier.llm, "MistralVL", lambda model, device, **kw: FakeLLM())
    out = tmp_path / "sdxl_s5000"
    common = ["--backend", "sdxl", "--seed", "5000", "--ids", "C001,C044", "--prompts", str(ROOT / "data/multi/prompts_complex.json"),
              "--wiki", str(ROOT / "data/wiki_curated/complex_dev15.json")]
    with pytest.raises(SystemExit, match="--contracts none"):            # contracts_v2 default is refused for C*
        run_staged.main(["gen0", "--out", str(out)] + common)
    run_staged.main(["gen0", "--out", str(out), "--contracts", "none"] + common)
    with pytest.raises(SystemExit, match="different config"):            # same dir, other seed -> refused
        run_staged.main(["gen0", "--out", str(out), "--contracts", "none"] + [x if x != "5000" else "5001" for x in common])
    run_staged.main(["llm", "--out", str(out)])
    run_staged.main(["gen1", "--out", str(out)])
    run_staged.main(["manifest", "--out", str(out), "-o", str(tmp_path / "images.json")])
    cfg = json.loads((out / "run.json").read_text(encoding="utf-8"))
    assert [s["stage"] for s in cfg["stages"]] == ["gen0", "llm", "gen1"] and cfg["contracts"] == "none"
    assert all("compel" in s for s in cfg["stages"])
    assert [s.get("guidance") for s in cfg["stages"]] == [6.5, None, 6.5]   # read from the generator, not from a constant
    items = json.loads((tmp_path / "images.json").read_text(encoding="utf-8"))
    assert {(i["pid"], i["arm"]) for i in items} >= {("C001", "A"), ("C001", "I0"), ("C001", "I1"), ("C044", "I0")}
    assert all(Path(i["image"]).exists() for i in items)


def test_sdxl_variant_is_pinned_in_run_json(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_staged
    import savier.llm
    calls = []
    monkeypatch.setattr(run_staged, "make_gen", lambda backend, device, sdxl_variant=None: calls.append(sdxl_variant) or FakeGen())
    monkeypatch.setattr(savier.llm, "MistralVL", lambda model, device, **kw: FakeLLM())
    common = ["--backend", "sdxl", "--ids", "C001", "--prompts", str(ROOT / "data/multi/prompts_complex.json"),
              "--wiki", str(ROOT / "data/wiki_curated/complex_dev15.json"), "--contracts", "none"]
    old, new = tmp_path / "paper", tmp_path / "fp16"
    run_staged.main(["gen0", "--out", str(old)] + common)
    assert "sdxl_variant" not in json.loads((old / "run.json").read_text(encoding="utf-8"))   # old run.json format unchanged
    run_staged.main(["gen0", "--out", str(new), "--sdxl-variant", "fp16"] + common)
    assert json.loads((new / "run.json").read_text(encoding="utf-8"))["sdxl_variant"] == "fp16"
    with pytest.raises(SystemExit, match="different config"):            # cannot resume an fp16 run with fp32 weights
        run_staged.main(["gen0", "--out", str(new)] + common)
    with pytest.raises(SystemExit, match="different config"):            # nor the reverse
        run_staged.main(["gen0", "--out", str(old), "--sdxl-variant", "fp16"] + common)
    run_staged.main(["llm", "--out", str(new), "--out", str(old)])
    run_staged.main(["gen1", "--out", str(new)])                         # gen1 reads the variant from run.json
    run_staged.main(["gen1", "--out", str(old)])
    assert calls == [None, "fp16", "fp16", None]


def test_sdxlgen_paper_path_passes_no_variant(monkeypatch):
    """Default: fp32 files cast to fp16, no variant kwarg (the one difference from SAVIER a29636d); with it, only variant= is added."""
    import types
    seen = []

    class Pipe:
        scheduler = types.SimpleNamespace(config={})
        @classmethod
        def from_pretrained(cls, repo, **kw):
            seen.append((repo, kw)); return cls()
        def to(self, device): return self
        def set_progress_bar_config(self, **kw): pass

    fake_diffusers = types.SimpleNamespace(AutoencoderKL=types.SimpleNamespace(from_pretrained=lambda *a, **k: "vae"),
                                           DPMSolverMultistepScheduler=types.SimpleNamespace(from_config=lambda *a, **k: "sched"),
                                           AutoPipelineForText2Image=Pipe)
    monkeypatch.setitem(sys.modules, "diffusers", fake_diffusers)
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(float16="fp16dtype"))
    from savier.generators import SDXLGen
    SDXLGen(device="cpu", log=lambda *a: None)
    SDXLGen(device="cpu", log=lambda *a: None, variant="fp16")
    base = {"vae": "vae", "torch_dtype": "fp16dtype", "use_safetensors": True}
    assert seen == [("stabilityai/stable-diffusion-xl-base-1.0", base),
                    ("stabilityai/stable-diffusion-xl-base-1.0", {**base, "variant": "fp16"})]
