"""LLM, generator, judge và dữ liệu giả cho test P2-design và cho ví dụ P1 (không cần GPU)."""
import hashlib
import json
import re
from pathlib import Path

from savier_m import agents_m as A

EN = {"đàn nguyệt": "moon lute", "trống bản": "flat barrel drum", "nhã nhạc cung đình Huế": "Hue royal court music", "Điện Thái Hòa": "Thai Hoa Palace",
      "Tháp Rùa": "Turtle Tower", "hồ Hoàn Kiếm": "Hoan Kiem Lake", "áo the khăn xếp": "ao the with a turban", "đọc văn tế": "reading a ritual text",
      "bàn thờ gia tiên": "ancestral altar"}


def h(*xs) -> int:
    return int(hashlib.sha1("|".join(map(str, xs)).encode()).hexdigest()[:8], 16)


class FakeLLM:
    """Trả lời đúng cấu trúc, tất định. Evidence: trích câu thật trong đoạn văn, cue giả, kèm một cue chỉ lặp tên và một trích dẫn bịa.
    Refiner: hai action văn hóa cho thực thể đầu, mỗi thực thể một câu của phần mở rộng."""

    def __init__(self, fail=()): self.fail, self.seen = fail, []

    def complete_json(self, system, user, schema, images=None, max_new_tokens=None):
        self.seen.append((system, user))
        if system == A.PRESERVATION_SYSTEM:
            if "preservation" in self.fail: raise RuntimeError("boom")
            ents = json.loads(re.search(r"ENTITIES: (\[.*\])", user).group(1))
            return {"prompt_preservation": {"entities": [{"vi": e, "en": EN.get(e, ""), "attributes": []} for e in ents], "relations": ["both in one scene"]}}
        if system == A.EVIDENCE_SYSTEM:
            vi, en = re.search(r"FOCUS ENTITY: (.*) \((.*)\)\n", user).groups()
            url, body = re.search(r"=== PASSAGE .* — (\S+) ===\n(.*)", user).groups()
            sents = [s for s in re.split(r"(?<=[.!?])\s+", body) if len(s) > 20]
            cue = lambda s, i: {"cue_vi": s[:60], "cue_en": f"carved detail number {h(vi, i) % 90 + 10}", "quote_vi": s, "source_url": url}  # noqa: E731
            return {"cultural_evidence": {"identity_cues": [{**cue(sents[0], 9), "cue_en": f"the {en} has the shape of a {en}"}, *[cue(s, i) for i, s in enumerate(sents[:3])]],
                                          "positive_disambiguators": [{**cue(sents[0], 7), "quote_vi": "câu này không có trong trang"}]}}
        if system == A.REFINER_SYSTEM_M:
            ents = json.loads(re.search(r"PROMPT PRESERVATION CARD:\n(.*)\n", user).group(1))["entities"]
            exp = re.search(r"EXPANSION TEXT .*:\n(.*)\n", user).group(1); sents = re.split(r"(?<=[.!?])\s+", exp)
            return {"repair_actions": [{"entity": ents[0]["vi"], "type": "missing_identity_cue", "text": "a bright silk tassel on the left"},
                                       {"entity": ents[0]["vi"], "type": "missing_identity_cue", "text": "a red lacquer surface"},
                                       {"entity": ents[-1]["vi"], "type": "missing_entity", "text": f"{ents[-1]['en']} in the middle distance"},
                                       {"entity": "", "type": "missing_prompt_detail", "text": "no people"}],
                    "keep_sentences": [{"entity": e["vi"], "sentence": s} for e, s in zip(ents, sents)] + [{"entity": ents[-1]["vi"], "sentence": "An invented sentence."}],
                    "drop_phrases": []}
        if "in_frame" in schema["properties"]: return {"in_frame": True, "score": h(user, Path(images[0]).read_bytes()) % 8, "evidence": "x"}
        return self._fill(schema, h(system, user))                     # agent của SAVIER gốc và Observer

    def _fill(self, n, k):
        t = n.get("type")
        if t == "object": return {x: self._fill(v, f"{k}.{x}") for x, v in n.get("properties", {}).items()}
        if t == "array": return [self._fill(n["items"], f"{k}{i}") for i in range(2)]
        return h(k) % 5 if t in ("number", "integer") else bool(h(k) % 2) if t == "boolean" else f"a visible detail {h(k) % 997}"


class FakeGen:
    def __init__(self): self.calls = []

    def generate(self, prompt, seed, out_path, refs=None, square=False):
        if square:
            from savier_m.generators_m import require_square
            require_square(refs)
        self.calls.append((Path(out_path).name, len(refs or [])))
        Path(out_path).parent.mkdir(parents=True, exist_ok=True)
        Path(out_path).write_bytes(f"{prompt}|{seed}|{[hashlib.sha1(Path(r).read_bytes()).hexdigest() for r in refs or []]}".encode())
        return str(out_path)


class FakeJudge:
    name = "Qwen/Qwen2.5-VL-7B-Instruct"
    asked = 0

    def __call__(self, image, kind, text, key=""):
        FakeJudge.asked += 1
        y = h(Path(image).read_bytes(), text) % 3
        return y / 2, ("NO", "PARTIAL", "YES")[y]


class FakeT5:
    def __call__(self, s, truncation=False, add_special_tokens=False): return {"input_ids": s.split()}
