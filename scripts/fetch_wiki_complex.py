"""Fetch the Curator's Wikipedia pages for complex prompts -> data/wiki_curated/complex_<split>.json, data/multi/wiki_pages_<split>.json.

SAVIER took its Wikipedia URLs from contracts_v2 (simple set). For complex prompts the v3 contracts are
evaluation-only, so the pages here are chosen independently: ONE page per entity, picked from the entity's
NAME (its own Vietnamese article, English only if no Vietnamese one), without reading any contract cue.
Entities with no article of their own get no page (listed with the reason); a page shared by two entities is
fetched once. Pages are ordered as the entities appear in the prompt, which matters because the Curator splits a
4,000-character budget over pages in order (Vietnamese first) — that is the unchanged SAVIER-naive behaviour.

    python -X utf8 scripts/fetch_wiki_complex.py --split test35

The test35 list was fixed on 2027-01-02, before any test35 contract was written.
"""
from __future__ import annotations

import argparse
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
    "C008": {"hát quan họ": ("vi", "Quan họ"), "áo tứ thân": ("vi", "Áo tứ thân"),
             "nón quai thao": ("vi", "Nón quai thao"), "áo the khăn xếp": ("vi", "Áo ngũ thân")},
    "C010": {"lễ hội Katê": ("vi", "Lễ hội Katé"), "áo dài Chăm": ("vi", "Người Chăm"),
             "khăn matra": (None, "không có bài riêng; trang phục Chăm nằm trong bài Người Chăm (đã lấy)"),
             "tháp Po Klong Garai": ("vi", "Tháp Po Klong Garai")},
    "C012": {"bánh xèo": ("vi", "Bánh xèo"), "bếp củi chảo gang": ("vi", "Bếp"), "rau sống": ("vi", "Rau sống")},
    "C013": {"tranh Đông Hồ": ("vi", "Tranh Đông Hồ"), "ván khắc gỗ": ("vi", "Khắc gỗ"), "giấy điệp": ("vi", "Giấy điệp")},
    "C019": {"ca trù": ("vi", "Ca trù"), "phách tre": ("vi", "Phách (nhạc cụ)"), "đàn đáy": ("vi", "Đàn đáy"),
             "trống chầu quan viên": (None, "'Trống chầu' là trang định hướng; không có bài riêng")},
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

_IN = "không có bài riêng; được nhắc trong bài {} (đã lấy)"
PAGES_TEST35 = {
    "C002": {"áo bà ba": ("vi", "Áo bà ba"), "khăn rằn": ("vi", "Khăn rằn"), "chợ nổi": ("vi", "Chợ nổi")},
    "C003": {"múa rối nước": ("vi", "Múa rối nước"), "rối gỗ": ("vi", "Con rối"), "thủy đình": (None, "không có bài riêng")},
    "C004": {"váy xòe thổ cẩm H'Mông": ("vi", "Người H'mong"), "cao nguyên đá Đồng Văn": ("vi", "Cao nguyên đá Đồng Văn")},
    "C006": {"bánh chưng": ("vi", "Bánh chưng"), "Tết Nguyên Đán": ("vi", "Tết Nguyên Đán"), "cành đào": ("vi", "Đào"), "mâm ngũ quả": ("vi", "Mâm ngũ quả")},
    "C007": {"ruộng bậc thang Mù Cang Chải": ("vi", "Ruộng bậc thang Mù Cang Chải"), "liềm gặt lúa": ("vi", "Liềm"),
             "bó lúa": (None, "không có bài riêng ('Lúa' là bài về cây)")},
    "C009": {"cốm": ("vi", "Cốm"), "gói lá sen": (None, "không có bài riêng ('Sen hồng' là bài về cây)"), "cối đá chày gỗ": ("vi", "Chày cối"), "rơm nếp": ("vi", "Rơm")},
    "C011": {"đờn ca tài tử": ("vi", "Đờn ca tài tử Nam Bộ"), "đàn kìm": ("vi", "Đàn nguyệt"), "đàn cò": ("vi", "Đàn nhị"), "vườn cây trái miệt vườn": ("vi", "Vườn cây ăn trái")},
    "C014": {"áo dài": ("vi", "Áo dài"), "xe đạp": ("vi", "Xe đạp"), "hàng cây phượng": ("vi", "Phượng vĩ")},
    "C015": {"lễ ăn hỏi": ("vi", "Lễ ăn hỏi"), "tráp sơn đỏ trầu cau": (None, "không có bài riêng"), "bánh phu thê": ("vi", "Bánh phu thê")},
    "C016": {"hát bội": ("vi", "Tuồng"), "vẽ mặt tuồng": (None, _IN.format("Tuồng")), "đình làng": ("vi", "Đình"),
             "trống chầu": (None, "'Trống chầu' là trang định hướng; không có bài riêng")},
    "C017": {"mì Quảng": ("vi", "Mì Quảng"), "bánh tráng mè": ("vi", "Bánh tráng"), "quán ăn bình dân": (None, "không có bài riêng")},
    "C018": {"đồi chè": ("vi", "Trà (thực vật)"), "hái chè": (None, "không có bài riêng"), "sọt tre": ("vi", "Gùi"), "trang phục truyền thống H'Mông": ("vi", "Người H'mong")},
    "C020": {"bánh tét": ("vi", "Bánh tét"), "nhân đậu xanh thịt mỡ": (None, _IN.format("Bánh tét"))},
    "C022": {"đàn t'rưng": ("vi", "T'rưng"), "trang phục thổ cẩm Gia Rai": ("vi", "Người Gia Rai")},
    "C023": {"nước mắm Phú Quốc": ("vi", "Nước mắm Phú Quốc"), "thùng gỗ ủ chượp": (None, "không có bài riêng"), "biển đảo Phú Quốc": ("vi", "Phú Quốc")},
    "C024": {"làm gốm": ("vi", "Gốm"), "lò bầu gạch cổ": (None, "không có bài riêng")},
    "C026": {"cải lương": ("vi", "Cải lương"), "phục trang cải lương": (None, "không có bài riêng"), "mão hoa cải lương": (None, "không có bài riêng")},
    "C027": {"làng hương": (None, "không có bài riêng"), "bó chân hương": ("vi", "Hương (tế lễ)")},
    "C028": {"ruộng muối": ("vi", "Ruộng muối"), "cào muối gỗ": (None, "không có bài riêng"), "ụ muối": (None, "không có bài riêng")},
    "C029": {"áo dài nam": ("vi", "Áo dài"), "khăn xếp": ("vi", "Khăn vấn"), "đàn bầu": ("vi", "Đàn bầu")},
    "C030": {"cầu Long Biên": ("vi", "Cầu Long Biên"), "sông Hồng": ("vi", "Sông Hồng")},
    "C031": {"tranh Hàng Trống": ("vi", "Tranh Hàng Trống"), "tranh Ngũ Hổ": (None, "không có bài riêng"), "tô màu bút lông": ("vi", "Bút lông")},
    "C032": {"nón lá": ("vi", "Nón lá"), "gánh hàng rong": ("vi", "Gánh hàng rong")},
    "C034": {"bánh mì": ("vi", "Bánh mì Việt Nam"), "xe đẩy bán hàng rong": ("vi", "Người bán hàng rong")},
    "C035": {"đèn lồng lụa Hội An": ("vi", "Đèn lồng"), "phố cổ Hội An": ("vi", "Phố cổ Hội An")},
    "C036": {"cồng chiêng Tây Nguyên": ("vi", "Không gian văn hóa Cồng chiêng Tây Nguyên"), "nhà rông Tây Nguyên": ("vi", "Nhà rông")},
    "C037": {"đèn ông sao": (None, "không có bài riêng"), "Tết Trung Thu": ("vi", "Tết Trung thu")},
    "C040": {"áo dài cô dâu chú rể": ("vi", "Áo dài"), "mâm quả phủ khăn đỏ": (None, "không có bài riêng"), "lễ ăn hỏi": ("vi", "Lễ ăn hỏi")},
    "C041": {"chèo thuyền thúng": ("vi", "Thuyền thúng"), "làng chài": (None, "không có bài riêng")},
    "C045": {"bao lì xì đỏ": ("vi", "Lì xì"), "chúc Tết": (None, "không có bài riêng"), "Tết Nguyên Đán": ("vi", "Tết Nguyên Đán")},
    "C046": {"hát then": ("vi", "Hát then"), "đàn tính": ("vi", "Tính tẩu"), "áo chàm người Tày": ("vi", "Áo chàm"), "nhà sàn": ("vi", "Nhà sàn")},
    "C047": {"dệt thổ cẩm": ("vi", "Thổ cẩm"), "khung cửi gỗ": ("vi", "Khung cửi"), "khăn piêu": (None, "không có bài riêng")},
    "C048": {"gỏi cuốn": ("vi", "Gỏi cuốn"), "bánh tráng": ("vi", "Bánh tráng"), "tương đen đậu phộng": ("vi", "Tương đen")},
    "C049": {"áo dài": ("vi", "Áo dài"), "Chùa Cầu Hội An": ("vi", "Chùa Cầu")},
    "C050": {"mâm cỗ Trung Thu": ("vi", "Tết Trung thu"), "bánh nướng": ("vi", "Bánh trung thu")},
}
SPLITS = {"dev15": PAGES, "test35": PAGES_TEST35}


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
    ap = argparse.ArgumentParser(); ap.add_argument("--split", choices=SPLITS, required=True); split = ap.parse_args().split
    prompts = {p["id"]: p for p in json.loads((ROOT / "data/multi/prompts_complex.json").read_text(encoding="utf-8"))}
    out, plan, cache = {}, {}, {}
    for pid, ents in SPLITS[split].items():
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
            if url not in cache:
                cache[url] = fetch(url); time.sleep(1.5)
            pg = cache[url]
            if len(pg["text"]) < 200:
                raise RuntimeError(f"{pid}/{ent}: empty extract for {url}")
            out[pid].append(pg)
        print(pid, [(p["title"], len(p["text"])) for p in out[pid]], flush=True)
    (ROOT / f"data/wiki_curated/complex_{split}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / f"data/multi/wiki_pages_{split}.json").write_text(json.dumps(
        {"note": "Trang Wikipedia cho Curator, chọn theo TÊN thực thể (không đọc contract). Lấy ngày "
                 + time.strftime("%Y-%m-%d") + ". Nội dung CC BY-SA 4.0.", "pages": plan}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("pages:", sum(len(v) for v in out.values()), "· entities without page:",
          sum(1 for v in plan.values() for x in v.values() if x["url"] is None))


if __name__ == "__main__":
    main()
