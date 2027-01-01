"""Judges for contract-v3 questions: one image + one statement -> YES / PARTIAL / NO (1 / 0.5 / 0).

  QwenJudge   Qwen2.5-VL-7B-Instruct, same model and answer format as scripts/eval_metrics.py (needs GPU).
  Qwen3VLJudge  Qwen3-VL-8B-Instruct, second judge, same questions and answer format (needs GPU).
  LabelJudge  answers read from a labels file (human labels or a second judge's output), same key format.
  MockJudge   deterministic pseudo-random answers, only for testing the pipeline on CPU.

The judge sees neither the prompt, the arm nor the file name: only the image and one statement.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

Y = {"YES": 1.0, "PARTIAL": 0.5, "NO": 0.0}

TEMPLATES = {
    # presence / cue / relation / leak / scene: "is this statement shown?"
    "shown": ('Statement: "{s}"\n'
              "Is this clearly shown in the image? Answer with exactly one word: YES (clearly shown), "
              "PARTIAL (unclear or only partly shown), or NO (not shown or contradicted)."),
    # confusable: same wording as the v2 evaluator
    "lookalike": ('Look-alike description: "{s}"\n'
                  "Does the image show THIS look-alike appearance? Answer with exactly one word: YES (clearly present), "
                  "PARTIAL (seems present but unsure), or NO (not present)."),
}


def prompt_for(kind: str, statement: str) -> str:
    return TEMPLATES["lookalike" if kind == "confusable" else "shown"].format(s=statement.strip())


def parse(ans: str) -> float:
    a = ans.strip().upper()
    for k in ("PARTIAL", "YES", "NO"):
        if k in a:
            return Y[k]
    return 0.5   # unreadable -> undecided, no side favoured


class QwenJudge:
    name = "Qwen/Qwen2.5-VL-7B-Instruct"
    arch = "Qwen2_5_VLForConditionalGeneration"

    def __init__(self, model_id: str = name, device: str = "cuda:0"):
        import torch
        import transformers
        self.torch, self.name = torch, model_id
        self.model = getattr(transformers, self.arch).from_pretrained(model_id, torch_dtype=torch.bfloat16, device_map=device)
        self.proc = transformers.AutoProcessor.from_pretrained(model_id)
        self.calls = 0

    def __call__(self, image: str, kind: str, statement: str, key: str = "") -> tuple[float, str]:
        from PIL import Image
        img = Image.open(image).convert("RGB")
        msgs = [{"role": "user", "content": [{"type": "image", "image": img}, {"type": "text", "text": prompt_for(kind, statement)}]}]
        text = self.proc.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        inputs = self.proc(text=[text], images=[img], return_tensors="pt").to(self.model.device)
        with self.torch.no_grad():
            out = self.model.generate(**inputs, max_new_tokens=4, do_sample=False)
        ans = self.proc.batch_decode(out[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0]
        self.calls += 1
        return parse(ans), ans.strip()


class Qwen3VLJudge(QwenJudge):
    name = "Qwen/Qwen3-VL-8B-Instruct"
    arch = "Qwen3VLForConditionalGeneration"

    def __init__(self, model_id: str = name, device: str = "cuda:0"):
        super().__init__(model_id, device)


class LabelJudge:
    """labels.json: {"<image key>|<qid>": "YES"|"PARTIAL"|"NO" | 1|0.5|0}. Missing labels raise."""

    def __init__(self, path: str | Path):
        self.name = f"labels:{Path(path).name}"
        self.lab = json.loads(Path(path).read_text(encoding="utf-8"))
        self.calls = 0

    def __call__(self, image: str, kind: str, statement: str, key: str = "") -> tuple[float, str]:
        v = self.lab[key]
        self.calls += 1
        return (float(v), str(v)) if isinstance(v, (int, float)) else (parse(v), v)


class MockJudge:
    """Deterministic fake answers for CPU tests. p_yes per kind; the rest split between PARTIAL and NO."""

    P_YES = {"presence": 0.85, "cue": 0.6, "relation": 0.5, "scene": 0.7, "confusable": 0.15, "leak": 0.1}

    def __init__(self, seed: int = 0):
        self.name, self.seed, self.calls = f"mock(seed={seed})", seed, 0

    def __call__(self, image: str, kind: str, statement: str, key: str = "") -> tuple[float, str]:
        h = int(hashlib.sha1(f"{self.seed}|{key or image}|{statement}".encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
        p = self.P_YES[kind]
        ans = "YES" if h < p else ("PARTIAL" if h < p + (1 - p) / 3 else "NO")
        self.calls += 1
        return Y[ans], ans
