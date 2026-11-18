"""Fetch the Curator's Wikipedia pages for complex prompts -> data/wiki_curated/complex_dev15.json.

SAVIER took its Wikipedia URLs from contracts_v2 (simple set). For complex prompts the v3 contracts are
evaluation-only, so the pages here are chosen independently: ONE page per entity, picked from the entity's
NAME (its own Vietnamese article, English only if no Vietnamese one), without reading any contract cue.
Entities with no article of their own get no page (listed with the reason); a page shared by two entities is
fetched once. Pages are ordered as the entities appear in the prompt, which matters because the Curator splits a
4,000-character budget over pages in order (Vietnamese first) — that is the unchanged SAVIER-naive behaviour.

    python -X utf8 scripts/fetch_wiki_complex.py
"""
from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from savier.wiki import fetch_page  # noqa: E402

# entity (name_vi as in prompts_complex.json) -> (lang, article title) or (None, reason)
PAGES = {
    "C001": {"ông đồ": ("vi", "Ông đồ"), "thư pháp mực tàu": ("vi", "Thư pháp"),
             "Văn Miếu - Quốc Tử Giám": ("vi", "Văn Miếu – Quốc Tử Giám")},
    "C005": {"nhã nhạc cung đình Huế": ("vi", "Nhã nhạc cung đình Huế"), "đàn nguyệt": ("vi", "Đàn nguyệt"),
             "trống bản": (None, "không có bài Wikipedia riêng"),
             "Điện Thái Hòa": ("vi", "Điện Thái Hòa (Hoàng thành Huế)")},
    "C008": {"hội Lim": ("vi", "Hội Lim"), "hát quan họ": ("vi", "Quan họ"), "áo tứ thân": ("vi", "Áo tứ thân"),
             "nón quai thao": ("vi", "Nón quai thao"), "áo the": ("vi", "Áo ngũ thân"), "khăn xếp": ("vi", "Khăn vấn"),
             "thuyền rồng": (None, "không có bài riêng về thuyền rồng Việt Nam ('Long thuyền' là bài khác)")},
    "C010": {"lễ hội Katê": ("vi", "Lễ hội Katé"), "áo dài Chăm": ("vi", "Người Chăm"),
             "khăn matra": (None, "không có bài riêng; trang phục Chăm nằm trong bài Người Chăm (đã lấy)"),
             "tháp Po Klong Garai": ("vi", "Tháp Po Klong Garai")},
    "C012": {"bánh xèo": ("vi", "Bánh xèo"), "bếp củi chảo gang": ("vi", "Bếp"), "rau sống": ("vi", "Rau sống")},
    "C013": {"tranh Đông Hồ": ("vi", "Tranh Đông Hồ"), "ván khắc gỗ": ("vi", "Khắc gỗ"), "giấy điệp": ("vi", "Giấy điệp")},
    "C019": {"ca trù": ("vi", "Ca trù"), "phách tre": ("vi", "Phách (nhạc cụ)"), "đàn đáy": ("vi", "Đàn đáy"),
             "trống chầu quan viên": (None, "'Trống chầu' là trang định hướng; không có bài riêng"),
             "áo dài the": ("vi", "Áo dài"), "khăn vấn": ("vi", "Khăn vấn")},
    "C021": {"nón lá": ("vi", "Nón lá"), "áo nâu": (None, "không có bài riêng"),
             "Tràng An": ("vi", "Quần thể danh thắng Tràng An")},
    "C025": {"xích lô": ("vi", "Xích lô"), "Nhà thờ Lớn Hà Nội": ("vi", "Nhà thờ Lớn Hà Nội")},
    "C033": {"phở bò": ("vi", "Phở"), "rau thơm": ("vi", "Rau thơm")},
    "C038": {"áo dài": ("vi", "Áo dài"), "đàn tranh": ("vi", "Đàn tranh")},
    "C039": {"áo the khăn xếp": ("vi", "Áo ngũ thân"), "đọc văn tế": ("vi", "Văn tế"),
             "bàn thờ gia tiên": ("vi", "Tín ngưỡng thờ cúng tổ tiên")},
    "C042": {"Tháp Rùa": ("vi", "Tháp Rùa"), "hồ Hoàn Kiếm": ("vi", "Hồ Hoàn Kiếm")},
    "C043": {"vịnh Hạ Long": ("vi", "Vịnh Hạ Long"), "thuyền buồm cánh dơi": ("vi", "Thuyền buồm")},
    "C044": {"múa lân": ("vi", "Múa lân - sư - rồng"),
             "ông Địa": (None, "không có bài riêng; Ông Địa được tả trong bài Múa lân - sư - rồng (đã lấy)"),
             "quạt mo": (None, "không có bài riêng"), "sân đình": ("vi", "Đình")},
}


def fetch(url: str) -> dict:
    for k in range(6):
        try:
            return fetch_page(url)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(30 * (k + 1))
    raise RuntimeError(f"rate-limited: {url}")


def main() -> None:
    prompts = {p["id"]: p for p in json.loads((ROOT / "data/multi/prompts_complex.json").read_text(encoding="utf-8"))}
    out, plan = {}, {}
    for pid, ents in PAGES.items():
        assert list(ents) == prompts[pid]["entities"], (pid, list(ents), prompts[pid]["entities"])
        out[pid], plan[pid], seen = [], {}, set()
        for ent, (lang, title) in ents.items():
            if lang is None:
                plan[pid][ent] = {"url": None, "reason": title}
                continue
            url = f"https://{lang}.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))
            plan[pid][ent] = {"url": url}
            if url in seen:
                plan[pid][ent]["shared"] = True
                continue
            seen.add(url)
            pg = fetch(url); time.sleep(1.5)
            if len(pg["text"]) < 200:
                raise RuntimeError(f"{pid}/{ent}: empty extract for {url}")
            out[pid].append(pg)
        print(pid, [(p["title"], len(p["text"])) for p in out[pid]], flush=True)
    (ROOT / "data/wiki_curated/complex_dev15.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "data/multi/wiki_pages_dev15.json").write_text(json.dumps(
        {"note": "Trang Wikipedia cho Curator, chọn theo TÊN thực thể (không đọc contract). Lấy ngày "
                 + time.strftime("%Y-%m-%d") + ". Nội dung CC BY-SA 4.0.", "pages": plan}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("pages:", sum(len(v) for v in out.values()), "· entities without page:",
          sum(1 for v in plan.values() for x in v.values() if x["url"] is None))


if __name__ == "__main__":
    main()
