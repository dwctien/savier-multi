"""SAVIER-M: ba agent của SAVIER cho prompt nhiều thực thể (thiết kế: research/experiments/P2-design/protocol.md).

Khác `savier/agents.py` (file đó giữ nguyên):
  C  Preservation Card có `entities` (đúng danh sách thực thể của prompt) và `relations`; mỗi thực thể một Evidence Card riêng,
     chỉ từ đoạn văn của chính nó.
  O  không đổi; thêm điểm của từng identity cue trên I0.
  R  tối đa K = min(5, n + 2) action, mỗi action gắn một thực thể; chọn tối đa một câu của phần mở rộng cho mỗi thực thể.
  P1 = P0 → action → phần mở rộng (full | short | none). Không có câu "Preserve the current subject…".

Module này không đọc contract. Tên tiếng Anh của thực thể lấy từ Preservation Card.
"""
from __future__ import annotations

import json
import re
import unicodedata

from savier.agents import _arr, _call, _clean_action, _norm, check_statement, observer, xoa_cum
from savier.wiki import cut_passage

PASSAGE_CHARS = 2500                 # trần cho mỗi thực thể
MAX_ID, MAX_DIS = 2, 1               # identity cue, mô tả phân biệt cho mỗi thực thể
SATISFIED = 8                        # như SAVIER gốc: điểm >= 8 trên I0 là đã có
MAX_SENT_WORDS = 40
MODES = ("full", "short", "none")
ACTIONS_HEADER = "Make these additions clearly visible:"      # staged.t5_tokens tìm đúng dòng này
RANK = {"missing_entity": 0, "missing_prompt_detail": 1, "missing_identity_cue": 2}


def key(s) -> str:
    """So tên: NFC, chữ thường, một dấu cách."""
    return _norm(unicodedata.normalize("NFC", str(s or "")))


def _words(s) -> list[str]:
    """Từ viết thường; bỏ sở hữu cách và số nhiều dạng -s để 'lutes' trùng 'lute'."""
    ws = re.findall(r"\w+", re.sub(r"['’]s\b", "", key(s)))
    return [w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in ws]


def _names(text: str, name: str) -> bool:
    a, b = _words(text), _words(name)
    return bool(b) and any(a[i:i + len(b)] == b for i in range(len(a) - len(b) + 1))


# ====================================================================== đoạn văn của từng thực thể
def name_windows(name: str) -> list[list[str]]:
    """Tên đầy đủ, rồi bỏ dần từng âm tiết ở đầu hoặc cuối, dừng ở 2 âm tiết. Các cụm cùng độ dài thuộc cùng một mức."""
    syl = re.findall(r"\w+", key(name))
    out = [[" ".join(syl)]]
    for n in range(len(syl) - 1, 1, -1):
        out.append([" ".join(syl[i:i + n]) for i in range(len(syl) - n + 1)])
    return out


def mention_sentences(name: str, pages: list[dict], cap: int = PASSAGE_CHARS) -> tuple[list[tuple[dict, str]], list[str]]:
    """Câu chứa tên thực thể trong các trang khác của cùng prompt, ở mức dài nhất có kết quả. Trả (trang, câu) và các cụm đã khớp."""
    for level in name_windows(name):
        hits, used, n = [], set(), 0
        for pg in pages:
            for s in re.split(r"(?<=[.!?])\s+", pg["text"]):
                flat = " " + " ".join(re.findall(r"\w+", key(s))) + " "
                found = [w for w in level if f" {w} " in flat]
                if found and n + len(s) <= cap:
                    hits.append((pg, s)); used.update(found); n += len(s) + 1
        if hits:
            return hits, sorted(used)
    return [], []


def entity_passage(entity: str, pages: list[dict], own_url: str | None) -> dict:
    """{source: own_page | mention | none, text, urls, matched, reason}. Không chọn tay, không nới thêm."""
    own = [p for p in pages if own_url and p["url"] == own_url]
    if own and own[0]["text"].strip():
        pg = own[0]
        seg = cut_passage(pg["text"], [entity] + [w for w in entity.split() if len(w) > 2], PASSAGE_CHARS)
        return {"source": "own_page", "text": f"=== PASSAGE [{pg['lang']}] {pg['title']} — {pg['url']} ===\n{seg}", "body": seg,
                "urls": [pg["url"]], "matched": [], "reason": ""}
    hits, used = mention_sentences(entity, pages)
    if not hits:
        return {"source": "none", "text": "", "body": "", "urls": [], "matched": [],
                "reason": "không có trang riêng; không câu nào trong các trang khác của prompt nhắc tới tên này"}
    parts = []
    for url in dict.fromkeys(p["url"] for p, _ in hits):
        pg = next(p for p, _ in hits if p["url"] == url)
        parts.append(f"=== PASSAGE [{pg['lang']}] {pg['title']} — {url} ===\n" + " ".join(s for p, s in hits if p["url"] == url))
    return {"source": "mention", "text": "\n\n".join(parts), "body": " ".join(s for _, s in hits),
            "urls": list(dict.fromkeys(p["url"] for p, _ in hits)), "matched": used, "reason": ""}


# ====================================================================== C · Curator
PRESERVATION_SYSTEM = (
    "You are the Prompt Analyst. From the prompt ONLY, produce prompt_preservation: everything the prompt asks for, grouped. "
    "The prompt contains several cultural entities; they are listed for you in Vietnamese.\n"
    "- entities: exactly one item per listed entity. vi: copy the listed name exactly. en: the words the ENGLISH prompt uses for it "
    "(a short noun phrase a text-to-image model understands). attributes: details the prompt states about THIS entity only.\n"
    "- relations: who wears, holds, plays or uses what, and what is where, one short English phrase each, naming both sides.\n"
    "Keep meaning intact and add nothing. JSON only.")
PRESERVATION_SCHEMA_M = {"type": "object", "properties": {"prompt_preservation": {"type": "object", "properties": {
    "entities": {"type": "array", "items": {"type": "object", "properties": {"vi": {"type": "string"}, "en": {"type": "string"}, "attributes": _arr()}}},
    "relations": _arr(), "supporting_objects": _arr(), "background_and_scene": _arr(), "colors": _arr(), "visual_effects": _arr(),
    "time_weather_lighting": _arr(), "counts": {"type": "object"}, "text_in_image": _arr()}}}, "required": ["prompt_preservation"]}

EVIDENCE_SYSTEM = (
    "You are the Cultural Analyst for a Vietnamese cultural text-to-image system. The prompt has several entities; you work on ONE "
    "FOCUS ENTITY. List ONLY features of the focus entity that identify it and that a camera can capture, taken ONLY from the passages "
    "given to you. Rules:\n"
    "- at most 2 identity_cues and at most 1 positive_disambiguator, all about the focus entity itself, never about the other entities;\n"
    "- each one must carry quote_vi: a VERBATIM sentence or phrase copied exactly from the passage, and source_url from the passage header;\n"
    "- a cue must ADD a visible detail (shape, part, material, colour, how it is worn or held). Never repeat only the entity's name or "
    "what the prompt already says;\n"
    "- if the passage does not clearly state a feature, do not invent it: list what you looked for under insufficient_evidence;\n"
    "- history, etymology, symbolism, taste, smell, sound go to discarded_nonvisual_facts;\n"
    "- the positive_disambiguator describes what the CORRECT object looks like where a look-alike would differ. Never describe the look-alike;\n"
    "- never turn a prompt-specific detail (e.g. 'white') into a universal cultural feature.\n"
    "An empty list is a correct answer. Answer in JSON only.")
_CUE_M = {"type": "object", "properties": {"cue_vi": {"type": "string"}, "cue_en": {"type": "string"}, "quote_vi": {"type": "string"},
                                           "source_url": {"type": "string"}}}
EVIDENCE_SCHEMA_M = {"type": "object", "properties": {"cultural_evidence": {"type": "object", "properties": {
    "identity_cues": {"type": "array", "items": _CUE_M}, "positive_disambiguators": {"type": "array", "items": _CUE_M},
    "discarded_nonvisual_facts": _arr(), "insufficient_evidence": _arr()}}}, "required": ["cultural_evidence"]}

# Từ không mang chi tiết nhìn thấy được. Danh sách cố định, viết trước khi có output nào.
STOPWORDS = {_w for _w in """a an the this that these those it its they their them he she his her who which what where when while
and or but of in on at by for from to with without into onto over under between through as than then so such very more most also only
is are was were be been being has have had having do does did can could will would may might must should
one two three some any each every all both other another same
shape shaped form look looks looking like appearance type kind style design feature features featuring characteristic characteristics distinctive
typical typically traditional traditionally cultural culture vietnam vietnamese authentic iconic famous special unique
visible clearly seen show shows showing shown made make makes called named known used using use usually often commonly generally""".split()}
STOPWORDS |= {w[:-1] for w in STOPWORDS if len(w) > 3 and w.endswith("s") and not w.endswith("ss")}


def adds_nothing(cue: str, entity_vi: str, entity_en: str, p0: str) -> bool:
    """True khi bỏ stopword, tên thực thể và các từ của P0 thì cue không còn từ nào ("the moon lute has the shape of a moon lute")."""
    return not (set(_words(cue)) - STOPWORDS - set(_words(entity_vi)) - set(_words(entity_en)) - set(_words(p0)))


def preservation_card(llm, tr, pid, prompt_vi, prompt_en, entities: list[str], log=print) -> dict:
    d = _call(llm, tr, pid, "C", "preservation_card", PRESERVATION_SYSTEM,
              f"PROMPT VI: {prompt_vi}\nPROMPT EN: {prompt_en}\nENTITIES: {json.dumps(entities, ensure_ascii=False)}\n\n"
              "Return prompt_preservation as JSON.", PRESERVATION_SCHEMA_M, max_new_tokens=900)
    card = dict(d.get("prompt_preservation") or {})
    got = {}
    for e in card.get("entities") or []:
        if isinstance(e, dict): got.setdefault(key(e.get("vi")), e)
    added = [v for v in entities if key(v) not in got]
    extra = [e.get("vi") for k, e in got.items() if k not in {key(v) for v in entities}]
    card["entities"] = [{"vi": v, "en": " ".join(str(got.get(key(v), {}).get("en") or "").split()) or v,
                         "attributes": [str(x) for x in got.get(key(v), {}).get("attributes") or []]} for v in entities]
    card["relations"] = [str(x) for x in card.get("relations") or []]
    tr.log(pid, "C", "machine_check", "(entities = danh sách của prompt; thiếu thì thêm với en = vi; lạ thì bỏ)", "", {"added": added, "removed": extra})
    log(f"  [C] {len(entities)} entities ({len(added)} added by machine) · {len(card['relations'])} relations")
    return card


def evidence_card(llm, tr, pid, prompt_vi, prompt_en, entity: dict, pages: list[dict], own_url: str | None, log=print) -> dict:
    """Một Evidence Card cho một thực thể. Không có đoạn văn thì card rỗng và không gọi LLM."""
    vi, en = entity["vi"], entity["en"]
    ps = entity_passage(vi, pages, own_url)
    card = {"vi": vi, "en": en, "source": ps["source"], "matched": ps["matched"], "urls": ps["urls"], "reason": ps["reason"],
            "identity_cues": [], "positive_disambiguators": [], "insufficient_evidence": [], "dropped": []}
    if ps["source"] == "none":
        tr.log(pid, "C", f"evidence_card·{vi}", "(no passage: empty card, no LLM call)", "", {"reason": ps["reason"]})
        return card
    d = _call(llm, tr, pid, "C", f"evidence_card·{vi}", EVIDENCE_SYSTEM,
              f"PROMPT VI: {prompt_vi}\nPROMPT EN: {prompt_en}\n\nFOCUS ENTITY: {vi} ({en})\n\nPASSAGES (the only allowed source):\n{ps['text']}"
              "\n\nReturn cultural_evidence for the focus entity as JSON. quote_vi must be copied verbatim.", EVIDENCE_SCHEMA_M, max_new_tokens=1200)
    ce = d.get("cultural_evidence") or {}
    text = key(ps["body"])
    for k, cap in (("identity_cues", MAX_ID), ("positive_disambiguators", MAX_DIS)):
        keep = []
        for c in ce.get(k) or []:
            if not isinstance(c, dict): continue
            q, cue_en = key(c.get("quote_vi")), " ".join(str(c.get("cue_en") or "").split())
            about = {w for w in key(c.get("cue_vi")).split() if len(w) > 2} & set(q.split())
            why = ("no cue_en" if not cue_en else
                   "quote not verbatim in this entity's passage" if len(q) < 12 or q not in text else
                   "foreign URL" if c.get("source_url") not in ps["urls"] else
                   "quote not about the cue" if not about else
                   "repeats the name or the prompt" if adds_nothing(cue_en, vi, en, prompt_en) else "")
            if why: card["dropped"].append({"kind": k, "cue_en": cue_en, "cue_vi": str(c.get("cue_vi") or ""), "why": why})
            else: keep.append({**c, "cue_en": cue_en})
        card["dropped"] += [{"kind": k, "cue_en": c["cue_en"], "cue_vi": str(c.get("cue_vi") or ""), "why": f"over the cap of {cap}"} for c in keep[cap:]]
        card[k] = keep[:cap]
    card["insufficient_evidence"] = [str(x) for x in ce.get("insufficient_evidence") or []]
    tr.log(pid, "C", f"machine_check·{vi}", "(quote in this entity's passage; quote about the cue; cue adds a detail; caps 2/1)", "", {"dropped": card["dropped"]})
    log(f"  [C·{vi}] {ps['source']} · identity {len(card['identity_cues'])} · disambiguators {len(card['positive_disambiguators'])} · dropped {len(card['dropped'])}")
    return card


def curator_m(llm, tr, pid, prompt_vi, prompt_en, entities: list[str], pages: list[dict], own_urls: dict[str, str | None], log=print) -> dict:
    """own_urls: thực thể -> URL trang riêng (hoặc None), từ data/multi/wiki_pages_*.json."""
    pres = preservation_card(llm, tr, pid, prompt_vi, prompt_en, entities, log)
    return {"prompt_preservation": pres,
            "evidence": [evidence_card(llm, tr, pid, prompt_vi, prompt_en, e, pages, own_urls.get(e["vi"]), log) for e in pres["entities"]]}


# ====================================================================== O · điểm của từng cue trên I0
def with_name(text: str, entity: dict) -> str:
    """Action và cue phải nêu tên thực thể; thiếu thì thêm tên vào đầu."""
    return text if _names(text, entity["en"]) or _names(text, entity["vi"]) else f"{entity['en']}: {text}"


def score_cues(llm, tr, pid, i0, cards: dict, log=print) -> list[dict]:
    out = []
    for card in cards["evidence"]:
        for c in card["identity_cues"]:
            text = with_name(c["cue_en"], card)
            sc, ev = check_statement(llm, tr, pid, i0, text, "cue_score_I0")
            out.append({"entity": card["vi"], "cue": c["cue_en"], "text": text, "score": sc, "evidence": ev})
    log(f"  [O] {len(out)} cues scored on I0")
    return out


# ====================================================================== R · Refiner
def max_actions(n_entities: int) -> int:
    return min(5, n_entities + 2)


REFINER_SYSTEM_M = (
    "You are the Gap Analyzer & Prompt Refiner. You compare a blind visual report of a generated image against (a) the Prompt "
    "Preservation Card and (b) one Cultural Evidence Card per entity. The prompt has several entities: treat each of them.\n"
    "repair_actions: what the report does not show, at most K items (K is given). type is one of:\n"
    "  missing_entity — an entity of the prompt is absent from the report;\n"
    "  missing_prompt_detail — a relation between entities, or another detail stated by the prompt, is absent;\n"
    "  missing_identity_cue — an entity is there but one of its identity_cues is not evidenced.\n"
    "Use them in that order of priority. Do not give one entity a second identity action while another entity still misses a cue. "
    "Do not repair what the report is unsure about, and do not restate what is already satisfied.\n"
    "entity: the Vietnamese name, copied from the card (empty only for a detail that belongs to no entity).\n"
    "text: ONE positive English instruction (max 18 words) that names the entity in English and says exactly what should be visibly "
    "present, including where it sits when that matters. Never use negation (no/not/without/avoid). Never name the wrong object. "
    "Never change framing, camera angle, lighting or composition.\n"
    "keep_sentences: for each entity at most ONE sentence copied VERBATIM from the EXPANSION TEXT, max 40 words, the one that best "
    "describes how this entity looks. It must not bring in a place, a festival or a person that the original prompt does not have. "
    "Leave the entity out if no sentence fits.\n"
    "drop_phrases: copy VERBATIM any phrase from the EXPANSION TEXT (never from the original prompt) that contradicts an Evidence Card "
    "or the prompt, or pushes toward a look-alike object. Empty list if none. JSON only.")
REFINER_SCHEMA_M = {"type": "object", "properties": {
    "missing_prompt_explicit": _arr(), "missing_cultural_identity": _arr(), "contradictions": _arr(), "already_satisfied": _arr(), "uncertain_no_repair": _arr(),
    "repair_actions": {"type": "array", "items": {"type": "object", "properties": {
        "entity": {"type": "string"}, "type": {"type": "string", "enum": list(RANK)}, "text": {"type": "string"}}}},
    "keep_sentences": {"type": "array", "items": {"type": "object", "properties": {"entity": {"type": "string"}, "sentence": {"type": "string"}}}},
    "drop_phrases": _arr()}, "required": ["repair_actions"]}


def _entity_of(name, entities: list[dict]) -> dict | None:
    return next((e for e in entities if key(name) and key(name) in (key(e["vi"]), key(e["en"]))), None)


def allocate(actions: list[dict], k: int) -> list[dict]:
    """Luật chia action (kiểm bằng máy). actions đã xếp theo ưu tiên trong từng loại.
    Thực thể thiếu → chi tiết prompt thiếu → identity cue thiếu; với cue thì chia theo vòng: mọi thực thể thiếu cue nhận một action
    trước khi có thực thể nhận action thứ hai."""
    plain = sorted((a for a in actions if a["type"] != "missing_identity_cue"), key=lambda a: RANK[a["type"]])
    turn, cues = {}, []
    for a in (a for a in actions if a["type"] == "missing_identity_cue"):
        turn[a["entity"]] = turn.get(a["entity"], 0) + 1
        cues.append((turn[a["entity"]], a))
    return (plain + [a for _, a in sorted(cues, key=lambda x: x[0])])[:k]


def check_sentences(raw: list, expansion: str, entities: list[dict], drop: list[str]) -> tuple[list[dict], list[dict]]:
    """Tối đa một câu cho mỗi thực thể, nguyên văn trong phần mở rộng, <= 40 từ, không chứa cụm bị bỏ. Trả (giữ, loại)."""
    flat = " ".join(expansion.split()); keep, bad, seen = [], [], set()
    for r in raw or []:
        if not isinstance(r, dict): continue
        s, e = " ".join(str(r.get("sentence") or "").split()), _entity_of(r.get("entity"), entities)
        at = flat.lower().find(s.lower()) if s else -1
        why = ("empty" if not s else "unknown entity" if e is None else "second sentence of this entity" if e["vi"] in seen else
               "not verbatim in the expansion" if at < 0 else f"over {MAX_SENT_WORDS} words" if len(s.split()) > MAX_SENT_WORDS else
               "more than one sentence" if re.search(r"[.!?][\"”']?\s+\S", s) else
               "contains a dropped phrase" if any(x.lower() in s.lower() for x in drop) else "")
        if why:
            bad.append({"entity": str(r.get("entity")), "sentence": s, "why": why}); continue
        seen.add(e["vi"]); keep.append({"entity": e["vi"], "sentence": flat[at:at + len(s)]})
    return keep, bad


def refiner_m(llm, tr, pid, prompt_en, expansion, cards, report, cue_scores: list[dict], i0, log=print) -> dict:
    pres, entities = cards["prompt_preservation"], cards["prompt_preservation"]["entities"]
    k = max_actions(len(entities))
    evidence = [{x: c[x] for x in ("vi", "en", "identity_cues", "positive_disambiguators")} for c in cards["evidence"]]
    d = _call(llm, tr, pid, "R", "gap_analysis", REFINER_SYSTEM_M,
              f"ORIGINAL PROMPT: {prompt_en}\n\nK = {k}\n\nEXPANSION TEXT (added by Culture-TRIP, may be trimmed):\n{expansion}\n\n"
              f"PROMPT PRESERVATION CARD:\n{json.dumps(pres, ensure_ascii=False)}\n\nCULTURAL EVIDENCE CARDS:\n{json.dumps(evidence, ensure_ascii=False)}\n\n"
              f"BLIND VISUAL REPORT OF THE IMAGE:\n{json.dumps(report, ensure_ascii=False)}\n\nReturn the gap analysis as JSON.", REFINER_SCHEMA_M, max_new_tokens=1600)
    # ---- 1. lọc action của LLM: phủ định, khung hình, loại lạ, thực thể lạ; thêm tên thực thể nếu thiếu
    cand, rejected = [], []
    for r in d.get("repair_actions") or []:
        r = r if isinstance(r, dict) else {"text": r}
        text, typ, e = _clean_action(str(r.get("text") or "")), r.get("type"), _entity_of(r.get("entity"), entities)
        why = ("negation or framing, or empty" if not text else "unknown type" if typ not in RANK else
               "unknown entity" if e is None and (typ != "missing_prompt_detail" or key(r.get("entity"))) else "")
        if why: rejected.append({**r, "why": why}); continue
        cand.append({"entity": e["vi"] if e else "", "type": typ, "text": with_name(text, e) if e else text, "from": "refiner"})
    # ---- 2. action đã có trên I0 (>= 8) thì bỏ, như SAVIER gốc
    todo, already = [], []
    for a in cand:
        a["score_I0"], _ = check_statement(llm, tr, pid, i0, a["text"], "pre_score_I0")
        (already if a["score_I0"] is not None and a["score_I0"] >= SATISFIED else todo).append(a)
    # ---- 3. bổ sung bằng cue còn thiếu, điểm thấp trước, không chấm được thì sau cùng
    miss = [c for c in cue_scores if c["score"] is None or c["score"] < SATISFIED]
    for c in sorted(miss, key=lambda c: (c["score"] is None, c["score"] or 0)):
        w = set(_words(c["cue"])) - STOPWORDS
        if any(a["entity"] == c["entity"] and len(w & set(_words(a["text"]))) >= 0.6 * len(w) for a in todo): continue   # đã có action nói điều này
        text = _clean_action(c["text"])
        if text: todo.append({"entity": c["entity"], "type": "missing_identity_cue", "text": text, "from": "cue_score", "score_I0": c["score"]})
        else: rejected.append({"entity": c["entity"], "text": c["text"], "why": "negation or framing, or empty"})
    actions = allocate(todo, k)
    # ---- 4. cụm bỏ và câu giữ: nguyên văn trong phần mở rộng
    drop = [" ".join(str(x).split()) for x in d.get("drop_phrases") or []]
    drop = [x for x in drop if len(x) >= 6 and x.lower() in expansion.lower() and x.lower() not in prompt_en.lower()][:3]
    keep, bad = check_sentences(d.get("keep_sentences"), expansion, entities, drop)
    out = {"K": k, "raw": d, "repair_actions": actions, "not_used": [a for a in todo if a not in actions], "already_satisfied_on_I0": already,
           "rejected_actions": rejected, "keep_sentences": keep, "rejected_sentences": bad, "drop_phrases": drop}
    tr.log(pid, "R", "machine_check", "(negation/framing; entity named; >= 8 on I0 removed; order and turns; verbatim sentences)", "", {x: v for x, v in out.items() if x != "raw"})
    log(f"  [R] actions {len(actions)}/{k} · sentences {len(keep)} · drop {len(drop)} · rejected {len(rejected)}+{len(bad)}")
    return out


# ====================================================================== prompt cuối
def expansion_text(expansion: str, keep_sentences: list[dict], drop: list[str], mode: str) -> str:
    if mode not in MODES: raise ValueError(f"mode {mode!r}: {MODES}")
    if mode == "none": return ""
    if mode == "full": return xoa_cum(expansion, drop) if drop else expansion.strip()
    return " ".join(s if s[-1] in ".!?\"”" else s + "." for s in dict.fromkeys(x["sentence"] for x in keep_sentences))


def build_P1_m(p0: str, expansion: str, actions: list[dict], keep_sentences: list[dict], drop: list[str], mode: str) -> str:
    """P0 → action → phần mở rộng."""
    parts = [p0.strip()]
    if actions:
        parts.append(ACTIONS_HEADER + "\n" + "\n".join(f"{i + 1}. {a['text'].rstrip('.')}." for i, a in enumerate(actions)))
    exp = expansion_text(expansion, keep_sentences, drop, mode)
    return "\n\n".join(parts + [exp] if exp else parts)


def blind_report(llm, tr, pid, i0, log=print) -> dict:
    """Observer của SAVIER gốc, không đổi: chỉ thấy ảnh."""
    return observer(llm, tr, pid, i0, "I0", log)
