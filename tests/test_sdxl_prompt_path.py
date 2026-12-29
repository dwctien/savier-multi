"""SDXLGen prompt path of SAVIER a29636d: plain text up to 75 CLIP tokens, compel + last-token padding beyond (fakes, no GPU)."""
import inspect
import sys
import types
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from savier.generators import SDXLGen  # noqa: E402


class FakeTensor:
    """The few torch.Tensor operations _pad_same uses, on numpy."""

    def __init__(self, a): self.a = np.asarray(a)
    @property
    def shape(self): return self.a.shape
    def __getitem__(self, i): return FakeTensor(self.a[i])
    def expand(self, *n): return FakeTensor(np.broadcast_to(self.a, [s if k == -1 else k for k, s in zip(n, self.a.shape)]))


def _embedding(n_tokens, base):
    return FakeTensor(base + np.arange(n_tokens * 4, dtype=float).reshape(1, n_tokens, 4))


@pytest.fixture
def gen(monkeypatch):
    calls = []

    class Compel:
        def __init__(self, **kw): pass
        def __call__(self, text):
            calls.append(text)
            return (_embedding(77, 1000.0), "npooled") if text == "" else (_embedding(154, 0.0), "pooled")
        def pad_conditioning_tensors_to_same_length(self, *a): raise AssertionError("compel's own padding must not be used")

    monkeypatch.setitem(sys.modules, "compel", types.SimpleNamespace(
        Compel=Compel, ReturnedEmbeddingsType=types.SimpleNamespace(PENULTIMATE_HIDDEN_STATES_NON_NORMALIZED=0)))
    g = SDXLGen.__new__(SDXLGen)                              # no weights: only the prompt path is under test
    g.torch = types.SimpleNamespace(cat=lambda xs, dim: FakeTensor(np.concatenate([x.a for x in xs], axis=dim)))
    g.pipe = types.SimpleNamespace(tokenizer=lambda p, truncation: {"input_ids": p.split()}, tokenizer_2=None,
                                   text_encoder=None, text_encoder_2=None)
    g._compel, g.calls = None, calls
    return g


def test_default_guidance_and_variant():
    p = inspect.signature(SDXLGen.__init__).parameters
    assert p["guidance"].default == 6.5 and p["variant"].default is None


def test_short_prompt_is_plain_text(gen):
    prompt = " ".join(["w"] * 75)
    assert gen._embeds(prompt) == {"prompt": prompt}
    assert gen.calls == [] and gen._compel is None


def test_long_prompt_pads_with_last_token(gen):
    e = gen._embeds(" ".join(["w"] * 75 + ["(x)"]))           # 76 tokens
    assert gen.calls == [" ".join(["w"] * 75 + ["\\(x\\)"]), ""]
    cond, ncond = e["prompt_embeds"], e["negative_prompt_embeds"]
    assert cond.shape == ncond.shape == (1, 154, 4)
    short = _embedding(77, 1000.0).a
    assert np.array_equal(cond.a, _embedding(154, 0.0).a) and np.array_equal(ncond.a[:, :77], short)
    assert np.array_equal(ncond.a[:, 77:], np.repeat(short[:, -1:], 77, axis=1))
    assert (e["pooled_prompt_embeds"], e["negative_pooled_prompt_embeds"]) == ("pooled", "npooled")
