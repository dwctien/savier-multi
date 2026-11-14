"""Phase 0 / step 1: scan the 50 Culture-TRIP expansions for complex prompts (C001–C050).

Per prompt: entity count, categories, overlap with the simple set, expansion length
(words / CLIP tokens / T5 tokens), and drift signals. Writes data/multi/complex_scan.{json,md}.

Drift signals (all heuristic; the Culture-TRIP "scene_keep_raw" is its own self-score):
  ent_cov    fraction of the prompt's entities whose Vietnamese name (diacritic-insensitive)
             or a per-step cue survives in the final refined_prompt
  p0_keep    fraction of P0 content words that survive in the expansion body (P0 prefix removed)
  nonvis     count of non-visual / encyclopedic cue words (symbolize, history, century, scent, ...)
  foreign    count of foreign-culture comparisons (Japanese, Chinese, Korean, ...)
  cjk        count of CJK characters (expansion switched language)
  scene_keep Culture-TRIP's own final scene_keep_raw

Usage:  python -X utf8 scripts/scan_complex.py
"""
from __future__ import annotations

import json
import re
import statistics
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CT = ROOT / "data" / "culture_trip"
MULTI = ROOT / "data" / "multi"

NONVIS = re.compile(
    r"\b(symboli[sz]\w*|signif\w*|reflect\w*|represent\w*|embod\w*|histor\w*|centur\w*|founded|dynast\w*|"
    r"tradition\w*|heritage|cultur\w*|importan\w*|believ\w*|spirit\w*|meaning|scent|smell|aroma|sound|rustl\w*|"
    r"whisper\w*|melod\w*|rhythm\w*|unesco|generation\w*|preserv\w*|values?)\b",
    re.I,
)
FOREIGN = re.compile(
    r"\b(japan\w*|chin\w+|korea\w*|thai\w*|cambodia\w*|lao\w*|india\w*|western|europe\w*|french|american|"
    r"shodo|kimono|hanbok|cheongsam|qipao|sushi|origami|zen)\b",
    re.I,
)
CJK = re.compile(r"[぀-ヿ㐀-鿿가-힯]")
YEAR = re.compile(r"\b(1[0-9]{3}|20[0-2][0-9])\b")
STOP = set(
    "a an the of in on at to and or with by for from as is are be his her their its this that these those "
    "into onto over under behind front beside near while during who which it he she they them".split()
)


def strip_accents(s: str) -> str:
    s = s.replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn").lower()


def words(s: str) -> list[str]:
    return re.findall(r"[a-zA-ZÀ-ỹđĐ'\-]+", s)


def content_words(s: str) -> set[str]:
    return {w.lower() for w in words(s) if w.lower() not in STOP and len(w) > 2}


def main() -> None:
    from transformers import AutoTokenizer

    tok_clip = AutoTokenizer.from_pretrained("openai/clip-vit-large-patch14")
    tok_t5 = AutoTokenizer.from_pretrained("google/t5-v1_1-xxl")

    complex_ = json.loads((MULTI / "prompts_complex.json").read_text(encoding="utf-8"))
    simple = json.loads((ROOT / "data" / "prompts_simple.json").read_text(encoding="utf-8"))
    simple_ents = {strip_accents(e): e for p in simple for e in p["entities"]}

    rows = []
    for p in complex_:
        pid = p["id"]
        ct = json.loads((CT / f"{pid}.json").read_text(encoding="utf-8"))
        p0 = p["text_en"].strip()
        full = " ".join(str(ct.get("refined_prompt", "")).split())
        body = full[len(p0):].strip() if full.startswith(p0) else full
        body_norm = strip_accents(body)

        ents = p["entities"]
        shared = [e for e in ents if strip_accents(e) in simple_ents]
        covered = []
        for e in ents:
            if strip_accents(e) in body_norm:
                covered.append(e)
                continue
            # fall back: any ≥5-char token of the Vietnamese name or an English keyword from that step's output
            toks = [t for t in strip_accents(e).split() if len(t) >= 5]
            if toks and any(t in body_norm for t in toks):
                covered.append(e)
        ent_cov = len(covered) / len(ents)

        p0_cw = content_words(p0)
        p0_keep = len(p0_cw & content_words(body)) / max(1, len(p0_cw))

        rows.append(
            {
                "id": pid,
                "n_ent": len(ents),
                "entities": ents,
                "shared_with_simple": shared,
                "categories": p["categories"],
                "words_p0": len(words(p0)),
                "words_exp": len(words(full)),
                "clip_tok": len(tok_clip(full).input_ids),
                "t5_tok": len(tok_t5(full).input_ids),
                "ent_cov": round(ent_cov, 2),
                "ent_missing": [e for e in ents if e not in covered],
                "p0_keep": round(p0_keep, 2),
                "nonvis": len(NONVIS.findall(body)),
                "foreign": len(FOREIGN.findall(body)),
                "years": len(YEAR.findall(body)),
                "cjk": len(CJK.findall(full)),
                "scene_keep": ct.get("scene_keep_raw"),
                "ct_seconds": ct.get("seconds"),
            }
        )

    (MULTI / "complex_scan.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

    def med(k):
        return statistics.median(r[k] for r in rows)

    n_shared_prompts = sum(1 for r in rows if r["shared_with_simple"])
    all_ents = {strip_accents(e) for r in rows for e in r["entities"]}
    shared_ents = {strip_accents(e) for r in rows for e in r["shared_with_simple"]}
    by_n = {}
    for r in rows:
        by_n[r["n_ent"]] = by_n.get(r["n_ent"], 0) + 1

    md = ["# Quét 50 expansion Culture-TRIP cho prompts_complex (Phase 0 · bước 1)", ""]
    md += [
        f"- Thực thể/prompt: " + ", ".join(f"{k}: {v}" for k, v in sorted(by_n.items())),
        f"- Thực thể khác nhau: {len(all_ents)}; trùng với bộ simple: {len(shared_ents)} (xuất hiện ở {n_shared_prompts}/50 prompt)",
        f"- Median words expansion: {med('words_exp')} (P0: {med('words_p0')}) · CLIP tokens: {med('clip_tok')} (giới hạn 77) · "
        f"T5 tokens: {med('t5_tok')} (FLUX max_sequence_length 512)",
        f"- Vượt 77 CLIP tokens: {sum(r['clip_tok'] > 77 for r in rows)}/50 · vượt 512 T5 tokens: {sum(r['t5_tok'] > 512 for r in rows)}/50",
        f"- ent_cov < 1 (có thực thể không còn tên trong expansion): {sum(r['ent_cov'] < 1 for r in rows)}/50 · "
        f"foreign > 0: {sum(r['foreign'] > 0 for r in rows)}/50 · cjk > 0: {sum(r['cjk'] > 0 for r in rows)}/50 · years > 0: {sum(r['years'] > 0 for r in rows)}/50",
        f"- Median scene_keep_raw (tự chấm của Culture-TRIP): {med('scene_keep')} · median p0_keep: {med('p0_keep')} · median nonvis: {med('nonvis')}",
        "",
        "Cột: n = số thực thể · sh = số thực thể trùng simple · w = từ (expansion) · clip/t5 = token · cov = ent_cov · "
        "p0k = p0_keep · nv = nonvis · fo = foreign · cjk = ký tự CJK · sk = scene_keep_raw.",
        "",
        "Lưu ý: cov chỉ kiểm tra tên tiếng Việt (bỏ dấu) có còn trong expansion không. Expansion viết bằng tiếng Anh nên cov thấp "
        "chưa chắc là mất thực thể (ví dụ dùng 'Temple of Literature' thay vì tên Việt). Cột này chỉ để lọc, cần đọc tay.",
        "",
        "| id | n | sh | w | clip | t5 | cov | p0k | nv | fo | cjk | sk | thiếu tên | categories |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        md.append(
            f"| {r['id']} | {r['n_ent']} | {len(r['shared_with_simple'])} | {r['words_exp']} | {r['clip_tok']} | {r['t5_tok']} | "
            f"{r['ent_cov']} | {r['p0_keep']} | {r['nonvis']} | {r['foreign']} | {r['cjk']} | {r['scene_keep']} | "
            f"{', '.join(r['ent_missing'])} | {', '.join(r['categories'])} |"
        )
    (MULTI / "complex_scan.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md[:10]))
    print(f"wrote {MULTI / 'complex_scan.md'} and .json")


if __name__ == "__main__":
    main()
