"""Vietnamese reading copy of the merged contracts that no person has read in full (test35, C008).

    python -X utf8 scripts/export_contracts_vi.py      # -> data/multi/contracts_v3_test35_doc_vi.md

Short translations live in data/multi/contracts_v3_vi.json next to the English statement they were made from; the script stops
when a statement is missing there or has changed since. The judge only ever sees the English statements.
No score, no image.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from savier_m.contracts import load  # noqa: E402

M = ROOT / "data/multi"
SOURCES = ("contracts_v3_test35.json", "contracts_v3_c008_c019.json")
VI, OUT = M / "contracts_v3_vi.json", M / "contracts_v3_test35_doc_vi.md"
GROUPS = (("marked_items", "Chỉ duyệt mục được đánh dấu", "Người duyệt mới xem các mục ghi ở dòng \"Đã duyệt\"; phần còn lại chưa có người đọc."),
          ("none", "Chưa có người đọc", "Toàn bộ là bản nháp của LLM."))
INTRO = """# Contract test35 và C008: bản tiếng Việt để đọc duyệt

Sinh bởi `scripts/export_contracts_vi.py`. Bản dịch rút gọn do LLM viết, chưa có người soát; judge dùng câu tiếng Anh trong file contract.

- Số trong ngoặc vuông là mức quan trọng: 3 cao nhất, 1 thấp nhất.
- **Phải có**: thiếu thì trừ điểm. **Tùy ảnh**: không tính vào điểm chính. **Dễ nhầm với**, **Lỗi rò rỉ**: thấy trong ảnh là lỗi.
- *(chưa có nguồn)*: trang đã trích không nói rõ điều này. *(theo sự kiện)*: thực thể là sự kiện, không tính vào điểm thực thể.
"""


def render() -> str:
    vi = json.loads(VI.read_text(encoding="utf-8")); cs = {p: c for f in SOURCES for p, c in load(M / f).items()}; bad = []

    def t(x):
        r = vi.get(x["id"])
        if r is None or r["en"] != x["statement"]:
            bad.append(x["id"]); return "?"
        return r["vi"] + (" *(chưa có nguồn)*" if x.get("source_unverified") else "")
    lvl = lambda xs: "; ".join(f"{t(x)} [{x['importance']}]" for x in xs)  # noqa: E731
    md = [INTRO]
    for level, title, text in GROUPS:
        pids = sorted(p for p, c in cs.items() if c["verification"]["review_level"] == level)
        md.append(f"\n# {title} ({len(pids)} prompt)\n\n{text}\n")
        for p in pids:
            c = cs[p]; md.append(f"\n## {p}\n\n> {c['prompt_text_vi']}\n\n")
            if level == "marked_items":
                md.append(f"- **Đã duyệt:** {c['verification']['review_note']}\n")
            for e in c["entities"]:
                must, opt = ([r for r in e["required"] if r["scoring"] == s] for s in ("required", "conditional"))
                md.append(f"- **{e['name_vi']}**{' *(theo sự kiện)*' if e['evaluable'] == 'contextual' else ''}. Phải có: {lvl(must) or '–'}."
                          + (f" Tùy ảnh: {lvl(opt)}." if opt else "") + (f" Dễ nhầm với: {'; '.join(map(t, e['confusables']))}." if e.get("confusables") else "") + "\n")
            md.append(f"- **Quan hệ:** {lvl(c['relations']) or '–'}.\n")
            if c["leaks"]:
                md.append(f"- **Lỗi rò rỉ:** {'; '.join(map(t, c['leaks']))}.\n")
            if c["scene"]:
                md.append(f"- **Bối cảnh:** {lvl(c['scene'])}.\n")
    if bad:
        raise ValueError(f"{VI.name}: {len(bad)} statements without a current translation: {' '.join(bad[:20])}")
    return "".join(md)


if __name__ == "__main__":
    try:
        text = render()
    except ValueError as e:
        print("FAIL:", e); raise SystemExit(1)
    OUT.write_text(text, encoding="utf-8", newline="\n"); print("wrote", OUT.name)
