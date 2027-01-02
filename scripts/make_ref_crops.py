"""Khung cắt cho biến thể R-b của P2-design: data/multi/ref_crops_dev15.json và trang xem runs/p2/crops.html.

    python -X utf8 scripts/make_ref_crops.py

Ảnh của mỗi prompt: ảnh chứa nhiều thực thể nhất theo ref_entity_map.json, hòa thì số nhỏ. TIGHT là khung ôm sát mọi thực thể của ảnh đó,
đặt bằng mắt, tính theo phần trăm (trái, trên, phải, dưới). Sau đó máy thêm lề 5% mỗi phía (theo cạnh của khung) và nới thành hình vuông
trong phạm vi ảnh; không đủ chỗ thì cạnh ngắn nới hết mức và ảnh cắt bị co về vuông (ghi tỉ lệ rộng/cao trước khi co).
BOX là khung người duyệt đặt thẳng bằng pixel để khỏi ép méo; prompt có trong BOX thì không dùng khung máy tính ra.
Chỉ đọc data/reference_images_complex/selected/.
"""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFS = ROOT / "data/reference_images_complex/selected"
MARGIN = 0.05
TIGHT = {
    "C001": (4, 22, 98, 100), "C005": (11, 13, 93, 100), "C008": (38, 53, 67, 75), "C010": (12, 0, 91, 100), "C012": (4, 2, 97, 98),
    "C013": (31, 44, 91, 93), "C019": (4, 0, 100, 92), "C021": (0, 0, 100, 100), "C025": (0, 11, 92, 94), "C033": (0, 14, 83, 100),
    "C038": (1, 11, 100, 94), "C039": (26, 20, 86, 100), "C042": (35, 19, 67, 98), "C043": (20, 20, 82, 79), "C044": (25, 0, 98, 100),
}
BOX = {"C001": (200, 0, 1400, 1200), "C010": (100, 0, 474, 374), "C021": (667, 0, 2000, 1333)}
NOTE = {"C021": "Tràng An là cảnh quan phủ kín ảnh nên khung sát là cả ảnh.", "C042": "Hồ Hoàn Kiếm: lấy phần mặt nước ngay trước tháp.",
        "C043": "Vịnh Hạ Long: lấy hai đảo đá lớn và mặt nước quanh thuyền."}


def pick(images: dict[str, list[str]]) -> str:
    """Nhiều thực thể nhất, hòa thì số nhỏ."""
    return min(images, key=lambda f: (-len(images[f]), f))


def frame(tight: tuple, w: int, h: int) -> tuple[list[int], list[int]]:
    """(khung sát, khung cuối), pixel."""
    t = [round(tight[0] * w / 100), round(tight[1] * h / 100), round(tight[2] * w / 100), round(tight[3] * h / 100)]
    mx, my = MARGIN * (t[2] - t[0]), MARGIN * (t[3] - t[1])
    b = [max(0, round(t[0] - mx)), max(0, round(t[1] - my)), min(w, round(t[2] + mx)), min(h, round(t[3] + my))]
    side = max(b[2] - b[0], b[3] - b[1])
    for lo, hi, full in ((0, 2, w), (1, 3, h)):
        n = min(side, full); start = round((b[lo] + b[hi] - n) / 2); start = min(max(0, start), full - n)
        b[lo], b[hi] = start, start + n
    return t, b


def main() -> None:
    from PIL import Image, ImageDraw
    maps = json.loads((ROOT / "data/multi/ref_entity_map.json").read_text(encoding="utf-8"))["prompts"]
    prompts = {p["id"]: p for p in json.loads((ROOT / "data/multi/prompts_complex.json").read_text(encoding="utf-8"))}
    out, body, view = {}, [], ROOT / "runs/p2/crops"; view.mkdir(parents=True, exist_ok=True)
    for pid in (ROOT / "data/multi/dev15.txt").read_text(encoding="utf-8").split():
        f = pick(maps[pid]["images"])
        im = Image.open(REFS / pid / f).convert("RGB"); t, b = frame(TIGHT[pid], *im.size)
        if pid in BOX:
            b = list(BOX[pid])
            assert 0 <= b[0] < b[2] <= im.width and 0 <= b[1] < b[3] <= im.height, pid
        w, h = b[2] - b[0], b[3] - b[1]
        ents = [e for e in prompts[pid]["entities"] if e in maps[pid]["images"][f]]
        out[pid] = {"file": f, "size": list(im.size), "tight": t, "box": b, "square": w == h, "ratio": round(w / h, 3), "by_reviewer": pid in BOX, "entities": ents}
        im.crop(tuple(b)).resize((480, 480)).save(view / f"{pid}_crop.jpg", quality=88)
        d = ImageDraw.Draw(im); lw = max(3, im.width // 200)
        d.rectangle(t, outline=(255, 210, 0), width=lw); d.rectangle((b[0], b[1], b[2] - 1, b[3] - 1), outline=(255, 0, 0), width=lw)
        im.thumbnail((760, 560)); im.save(view / f"{pid}_box.jpg", quality=88)
        missing = [e for e in prompts[pid]["entities"] if e not in ents]
        body.append(f"<section><h2>{pid} · {html.escape(f)}</h2><p>{html.escape(prompts[pid]['text_vi'])}</p>"
                    f"<p><b>Thực thể trong khung:</b> {html.escape(', '.join(ents))}" + (f" · <b>không có trong ảnh:</b> {html.escape(', '.join(missing))}" if missing else "") + "</p>"
                    f"<p>Ảnh gốc {im.size and out[pid]['size'][0]}×{out[pid]['size'][1]} · khung {w}×{h} · "
                    + ("vuông, không co" if w == h else f"không đủ chỗ để vuông: co từ tỉ lệ rộng/cao {w / h:.2f} về 1") + "</p>"
                    + ("<p>Khung do người duyệt đặt, có thể cắt bớt phần khung sát.</p>" if pid in BOX else "")
                    + (f"<p>{html.escape(NOTE[pid])}</p>" if pid in NOTE else "")
                    + f"<div class='row'><figure><img src='crops/{pid}_box.jpg' alt='{pid}, ảnh gốc và khung'><figcaption>Vàng: khung sát. Đỏ: khung cắt</figcaption></figure>"
                    f"<figure><img src='crops/{pid}_crop.jpg' alt='{pid}, ảnh sau khi cắt'><figcaption>Ảnh đưa vào generator</figcaption></figure></div></section>")
    (ROOT / "data/multi/ref_crops_dev15.json").write_text(json.dumps(
        {"note": "Khung cắt của R-b (P2-design), đặt bằng mắt, pixel trên ảnh gốc (trái, trên, phải, dưới). Tạo bởi scripts/make_ref_crops.py.", "prompts": out},
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    css = ("body{font:16px/1.5 system-ui,sans-serif;max-width:1320px;margin:24px auto;padding:0 16px;color:#222;background:#fff}section{border-top:1px solid #ccc;padding:12px 0}"
           "h2{margin:4px 0;font-size:20px}p{margin:4px 0}.row{display:flex;gap:16px;flex-wrap:wrap;align-items:flex-start}figure{margin:8px 0}img{max-width:100%;display:block}figcaption{color:#555;font-size:14px}")
    n = sum(not v["square"] for v in out.values())
    (ROOT / "runs/p2/crops.html").write_text(
        f"<!doctype html><html lang='vi'><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>Khung cắt ảnh tham chiếu, dev15</title><style>{css}</style>"
        f"<h1>Khung cắt ảnh tham chiếu (R-b), dev15</h1><p>{len(out)} prompt. {n} ảnh không đủ chỗ để khung vuông nên bị co. Ảnh gốc không bị sửa. "
        "Contract đã đóng băng trước khi xem các ảnh này: chỉ duyệt khung, không sửa contract.</p>" + "".join(body) + "</html>", encoding="utf-8")
    print(f"{len(out)} crops, {n} not square · runs/p2/crops.html")


if __name__ == "__main__":
    main()
