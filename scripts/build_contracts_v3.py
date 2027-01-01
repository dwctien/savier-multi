"""Draft contract v3 for the dev15 complex prompts.

Writes data/multi/contracts_v3_dev15_draft.json (this draft) and data/multi/contracts_v3_dev15.json
(= draft + data/multi/contracts_v3_dev15_review.json if the reviewer has exported one; savier_m/review.py).
Review in the page from scripts/review_contracts_html.py; do not edit either JSON by hand.

Cues reused from contracts_v2 (human-verified for the simple prompts) keep their v2 id in `from_v2`.
New cues were drafted by an LLM (Claude) from the cited Wikipedia pages and general knowledge; every one
still needs human review. Statements are self-contained so the judge can answer from the image alone.

    python -X utf8 scripts/build_contracts_v3.py
"""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]


def VI(t): return "https://vi.wikipedia.org/wiki/" + quote(t.replace(" ", "_"))  # noqa: E704
def EN(t): return "https://en.wikipedia.org/wiki/" + quote(t.replace(" ", "_"))  # noqa: E704


def cue(id, statement, imp=3, src="", scoring="required", v2=None):
    d = {"id": id, "statement": statement, "importance": imp, "scoring": scoring, "source": src}
    if v2:
        d["from_v2"] = v2
    return d


def conf(id, name_en, culture, statement, src):
    return {"id": id, "name_en": name_en, "culture": culture, "statement": statement, "source": src}


def ent(eid, vi, en, kind, presence, carrier, required, confusables=(), evaluable="direct", from_v2=None):
    return {"eid": eid, "name_vi": vi, "name_en": en, "kind": kind, "evaluable": evaluable, "carrier": carrier,
            "presence": presence, "required": list(required), "confusables": list(confusables), "from_v2": from_v2}


def rel(id, group, statement, deps, imp=3):
    return {"id": id, "group": group, "statement": statement, "depends_on": deps, "importance": imp}


def leak(id, statement, deps):
    return {"id": id, "statement": statement, "depends_on": deps}


def scene(id, statement, imp=1):
    return {"id": id, "statement": statement, "importance": imp}


def V(s):
    """Per prompt, the reviewer adds to its S[...] dict: status="verified", reviewed_by="<tên>", changes_vi=[...]."""
    return {"status": s.get("status", "llm_draft"), "drafted_by": "claude-opus-5-5", "reviewed_by": s.get("reviewed_by"),
            "notes_vi": s["notes"], "changes_vi": s.get("changes_vi", [])}


# shared look-alikes
K_KIMONO = lambda id="kimono": conf(id, "kimono", "Japanese", "a wrapped robe closed left over right and secured with a broad obi sash", EN("Kimono"))  # noqa: E731
K_QIPAO = conf("qipao_cheongsam", "qipao cheongsam", "Chinese", "a fitted one-piece dress with a standing collar and side slits, worn without separate trousers", EN("Qipao"))
K_CHANGSHAN = lambda id="changshan": conf(id, "changshan", "Chinese", "a Chinese changshan long gown worn with a round skullcap", EN("Changshan"))  # noqa: E731

S = {}

# --------------------------------------------------------------------------------------------- C001
S["C001"] = dict(
    entities=[
        ent("e1", "ông đồ", "Confucian scholar-calligrapher", "person_role",
            "There is an elderly man sitting on the ground.", "the seated old man",
            [cue("odo_elderly_man", "The calligrapher is an elderly man, for example with grey or white hair or beard.", 2, VI("Ông đồ")),
             cue("odo_long_tunic", "The elderly man wears a long traditional Vietnamese tunic reaching below the knees.", 3, VI("Áo ngũ thân")),
             cue("odo_headcloth", "The elderly man wears a low wrapped headcloth (khăn xếp).", 2, VI("Khăn vấn"), "conditional")],
            [K_CHANGSHAN("odo_changshan"),
             conf("odo_kimono_shodo", "Japanese shodo calligrapher", "Japanese", "a calligrapher in a kimono kneeling on tatami and writing on white paper", EN("Japanese calligraphy"))]),
        ent("e2", "thư pháp mực tàu", "black-ink brush calligraphy", "practice",
            "Someone is writing characters with a brush.", "the writing on the paper",
            [cue("tp_brush", "Writing is done with a pointed hair brush, not with a pen.", 3, VI("Thư pháp")),
             cue("tp_black_ink_strokes", "The written strokes are black ink with brush-like variation in thickness.", 3, VI("Thư pháp")),
             cue("tp_ink_stone", "An ink stone or ink dish is visible near the paper.", 1, VI("Thư pháp"), "conditional")],
            [conf("tp_western_pen", "Western pen calligraphy", "Western", "Latin letters written with a broad-nib pen or fountain pen on white paper", EN("Western calligraphy"))]),
        ent("e3", "Văn Miếu - Quốc Tử Giám", "Temple of Literature, Hanoi", "landmark",
            "There is a traditional gate building in the background.", "the gate behind the man",
            [cue("vm_three_entrance_gate", "The gate behind the man has three entrances, the central one taller than the side ones.", 3, VI("Văn Miếu – Quốc Tử Giám")),
             cue("vm_two_tier_central", "The central part of the gate rises to an upper tier with curved tiled roofs.", 3, VI("Văn Miếu – Quốc Tử Giám")),
             cue("vm_plaque_characters", "A plaque with Chinese characters is set high on the central part of the gate.", 2, VI("Văn Miếu – Quốc Tử Giám")),
             cue("vm_four_pillars", "Tall square pillars stand in front of the gate.", 1, VI("Văn Miếu – Quốc Tử Giám"), "conditional")],
            [conf("vm_multi_storey_pagoda", "multi-storey pagoda", "East Asian", "a tall multi-storey tower pagoda instead of a low three-entrance gate", EN("Pagoda"), ),
             conf("vm_chinese_red_gate", "Chinese imperial gate", "Chinese", "a red-walled gate with yellow glazed roof tiles in Beijing palace style", EN("Hall of Supreme Harmony"))]),
    ],
    relations=[
        rel("c001_r_writes", "binding", "The elderly man is writing calligraphy with a brush himself.", ["e1", "e2"], 3),
        rel("c001_r_red_paper", "binding", "The calligraphy is written on red paper.", ["e2"], 3),
        rel("c001_r_mat", "spatial", "The elderly man sits on a mat on the ground.", ["e1"], 2),
        rel("c001_r_gate_behind", "spatial", "The gate stands behind the elderly man.", ["e1", "e3"], 2),
    ],
    leaks=[],
    scene=[],
    notes=["Cổng: dựa trên mục Văn Miếu Môn (cổng tam quan, cửa giữa 2 tầng, chữ 文廟門, tứ trụ phía trước). v2 S007 tả Khuê Văn Các, không dùng ở đây vì prompt nói 'cổng'.",
           "Trang 'Ông đồ' không tả trang phục; cue áo dài/khăn xếp lấy từ trang Áo ngũ thân/Khăn vấn và hình ảnh phổ biến ông đồ ngày Tết. Cần người duyệt."],
)

# --------------------------------------------------------------------------------------------- C005
S["C005"] = dict(
    entities=[
        ent("e1", "nhã nhạc cung đình Huế", "Hue royal court music", "performance",
            "A group of several musicians is performing.", "the ensemble",
            [cue("nn_ensemble", "Several musicians perform together as a formal ensemble.", 3, VI("Nhã nhạc cung đình Huế"), v2="court_music_ensemble"),
             cue("nn_mixed_instruments", "The ensemble combines traditional string, wind and percussion instruments.", 3, VI("Nhã nhạc cung đình Huế"), v2="mixed_traditional_instruments"),
             cue("nn_court_costume", "The musicians wear matching formal traditional robes with headwear.", 2, VI("Nhã nhạc cung đình Huế"), v2="formal_court_setting")],
            [conf("nn_gagaku", "gagaku", "Japanese", "Japanese gagaku musicians in Japanese court robes playing shō mouth organs", EN("Gagaku")),
             conf("nn_western_orchestra", "Western chamber orchestra", "Western", "Western violins, cellos and music stands", EN("Chamber music"))],
            from_v2="S033"),
        ent("e2", "đàn nguyệt", "moon lute", "instrument",
            "Someone is playing a plucked lute.", "a musician's lute",
            [cue("dn_round_body", "A lute has a flat, round soundbox shaped like a full moon.", 3, VI("Đàn nguyệt")),
             cue("dn_long_neck_frets", "The lute has a long neck with high raised frets.", 3, VI("Đàn nguyệt")),
             cue("dn_two_strings", "The round-bodied lute has only two strings.", 1, VI("Đàn nguyệt"), "conditional")],
            [conf("dn_pipa", "pipa", "Chinese", "a pear-shaped lute held upright on the lap", EN("Pipa")),
             conf("dn_guitar", "guitar", "Western", "a Western guitar with a waisted body and six strings", EN("Guitar"))]),
        ent("e3", "trống bản", "flat barrel drum", "instrument",
            "Someone is playing a drum.", "a musician's drum",
            [cue("tb_small_flat_drum", "A small drum with a shallow, flattened wooden body and skin heads is played.", 3, VI("Nhã nhạc cung đình Huế")),
             cue("tb_struck_with_stick", "The small flat drum is struck with a stick.", 2, VI("Nhã nhạc cung đình Huế"))],
            [conf("tb_snare_drum", "snare drum", "Western", "a Western snare drum with metal hoops and tension rods", EN("Snare drum")),
             conf("tb_taiko", "taiko", "Japanese", "a large Japanese taiko barrel drum on a stand", EN("Taiko"))]),
        ent("e4", "Điện Thái Hòa", "Thai Hoa Palace, Hue", "landmark",
            "There is a large traditional palace hall.", "the hall behind the courtyard",
            [cue("th_yellow_tiles", "The palace hall has a roof of yellow glazed tiles.", 3, VI("Điện Thái Hòa (Hoàng thành Huế)")),
             cue("th_layered_roof", "The hall's roof is split into stacked tiers or a double roof rather than one continuous slope.", 3, VI("Điện Thái Hòa (Hoàng thành Huế)")),
             cue("th_red_gold_columns", "Red-lacquered wooden columns with gold decoration are visible at the front of the hall.", 2, VI("Điện Thái Hòa (Hoàng thành Huế)")),
             cue("th_stone_courtyard", "A wide open stone-paved courtyard lies in front of the hall.", 2, VI("Điện Thái Hòa (Hoàng thành Huế)"))],
            [conf("th_beijing_taihe", "Hall of Supreme Harmony, Beijing", "Chinese", "a very large hall on a triple white marble terrace with red walls, Beijing Forbidden City style", EN("Hall of Supreme Harmony"))]),
    ],
    relations=[
        rel("c005_r_plays_lute", "binding", "One of the musicians is playing the round-bodied lute.", ["e1", "e2"], 3),
        rel("c005_r_plays_drum", "binding", "One of the musicians is playing the small flat drum.", ["e1", "e3"], 3),
        rel("c005_r_in_courtyard", "spatial", "The musicians perform in the courtyard in front of the palace hall.", ["e1", "e4"], 2),
    ],
    leaks=[],
    scene=[],
    notes=["Không có trang Wikipedia 'Trống bản'; cue trống bản viết theo hiểu biết chung, nguồn tạm là trang Nhã nhạc. Cần người duyệt kỹ.",
           "Điện Thái Hòa: ngói hoàng lưu ly, mái chồng diêm / trùng thiềm điệp ốc, 80 cột gỗ lim sơn thếp rồng, sân Đại Triều Nghi phía trước (trang Điện Thái Hòa (Hoàng thành Huế)).",
           "Đàn nguyệt Việt có cần dài, phím cao, 2 dây (khác yueqin Trung Quốc cần ngắn); trang vi chỉ nói rõ hộp đàn tròn. Số dây để conditional."],
)

# --------------------------------------------------------------------------------------------- C008
S["C008"] = dict(
    entities=[
        ent("e1", "hội Lim", "Lim Festival", "event",
            "The scene shows a festive outdoor gathering.", "the overall scene",
            [cue("hl_festive", "The scene has a festive atmosphere, such as colourful flags, decorations or spectators.", 2, VI("Hội Lim")),
             cue("hl_boat_singing", "Singing takes place on a decorated boat on a small lake.", 3, VI("Hội Lim"))],
            evaluable="contextual"),
        ent("e2", "hát quan họ", "quan ho responsive singing", "performance",
            "Several people are singing.", "the singers",
            [cue("qh_male_female_groups", "Male and female singers perform together, facing each other as two groups.", 3, VI("Quan họ"), v2="male_female_responsive_singing"),
             cue("qh_fan_or_hat_in_hand", "Some female singers hold a fan or a hat in their hands while singing.", 1, VI("Quan họ"), "conditional")],
            [conf("qh_chinese_opera", "Chinese opera", "Chinese", "performers with highly stylized painted faces and elaborate opera headdresses", EN("Chinese opera")),
             conf("qh_geisha", "geisha performance", "Japanese", "performers in kimono with obi and white face makeup", EN("Geisha"))],
            from_v2="S017"),
        ent("e3", "áo tứ thân", "four-panel dress", "attire",
            "There is a woman in a long layered traditional dress.", "the female singers",
            [cue("atp_four_panels", "A woman's long outer garment hangs as four separate panels.", 3, VI("Áo tứ thân"), v2="four_long_panels"),
             cue("atp_open_front", "The woman's outer garment has no buttons and stays open at the front.", 3, VI("Áo tứ thân"), v2="open_unbuttoned_front"),
             cue("atp_yem_inner", "A colourful yếm bodice and a light inner blouse show under the open outer garment.", 3, VI("Áo tứ thân"), v2="visible_yem_and_inner_blouse"),
             cue("atp_waist_sash", "A coloured sash is tied at the woman's waist over a skirt.", 2, VI("Áo tứ thân"), v2="waist_sash_over_skirt")],
            [conf("atp_hanfu", "hanfu", "Chinese", "a Chinese robe closed with a crossed overlapping front", EN("Hanfu")), K_KIMONO("atp_kimono")],
            from_v2="S031"),
        ent("e4", "nón quai thao", "flat quai thao hat", "headwear",
            "A woman has a very wide round hat.", "the female singers",
            [cue("nqt_flat_wide", "A very broad round hat has a flat top rather than a pointed cone.", 3, VI("Ba tầm"), v2="very_wide_flat_crown"),
             cue("nqt_raised_rim", "The broad flat hat has a shallow raised rim around its edge.", 3, VI("Ba tầm"), v2="raised_outer_rim"),
             cue("nqt_silk_cords", "Colourful silk cords or tassels hang from the broad flat hat.", 3, VI("Ba tầm"), v2="decorative_silk_cords")],
            [conf("nqt_conical", "conical hat", "East/Southeast Asian", "a pointed conical hat instead of a flat broad disc", EN("Asian conical hat"))],
            from_v2="S020"),
        ent("e5", "áo the", "men's long silk tunic", "attire",
            "There is a man in a long tunic.", "the male singers",
            [cue("ath_dark_long_tunic", "A man wears a dark long traditional tunic reaching below the knees over trousers.", 3, VI("Áo ngũ thân"), v2="dark_long_male_tunic"),
             cue("ath_collar_side_fastening", "The man's tunic has a standing collar and fastens at the side.", 2, VI("Áo ngũ thân"), v2="standing_collar_and_side_fastening")],
            [K_CHANGSHAN("ath_changshan")],
            from_v2="S049"),
        ent("e6", "khăn xếp", "folded headcloth", "headwear",
            "A man wears something on his head.", "the male singers",
            [cue("kx_wrapped_headcloth", "A man wears a dark, low, neatly wrapped or folded headcloth (khăn xếp).", 3, VI("Khăn vấn"), v2="folded_wrapped_headcloth")],
            [conf("kx_turban_south_asian", "South Asian turban", "South Asian", "a tall, voluminous South Asian turban", EN("Turban"))],
            from_v2="S049"),
        ent("e7", "thuyền rồng", "dragon boat", "vehicle",
            "There is a boat on the water.", "the boat",
            [cue("tr_dragon_head", "The boat has a carved dragon head at its bow.", 3, VI("Hội Lim")),
             cue("tr_red_gold", "The boat is painted red and gold.", 2, VI("Hội Lim")),
             cue("tr_wide_stage", "The boat is wide enough for a group of singers to stand or sit on it.", 2, VI("Hội Lim"))],
            [conf("tr_racing_dragon_boat", "racing dragon boat", "Chinese", "a long, narrow racing canoe with rows of paddlers and a drummer", EN("Dragon boat"))]),
    ],
    relations=[
        rel("c008_r_men_ao_the", "binding", "The male singers wear dark long tunics.", ["e5"], 3),
        rel("c008_r_men_khan", "binding", "The male singers wear wrapped headcloths.", ["e6"], 3),
        rel("c008_r_women_tu_than", "binding", "The female singers wear layered four-panel dresses.", ["e3"], 3),
        rel("c008_r_women_quai_thao", "binding", "The female singers wear or hold broad flat hats.", ["e4"], 3),
        rel("c008_r_on_boat", "spatial", "The singers are on the dragon boat.", ["e2", "e7"], 3),
        rel("c008_r_boat_lake", "spatial", "The dragon boat floats on a small lake or pond.", ["e7"], 2),
    ],
    leaks=[
        leak("c008_l_man_quai_thao", "A male singer wears the broad flat hat with silk cords.", ["e4", "e5"]),
        leak("c008_l_man_tu_than", "A male singer wears a four-panel dress with a yếm bodice.", ["e3", "e5"]),
        leak("c008_l_women_male_attire", "The female singers wear the same dark long tunic and low folded headcloth as the men.", ["e3", "e5"]),
    ],
    scene=[],
    notes=["Hội Lim: 'chiếc thuyền hình rồng được sơn son thiếp vàng' trên hồ nhỏ (trang Hội Lim). hội Lim là sự kiện, không nhìn thấy trực tiếp → contextual (không tính vào ESR/AllEnt).",
           "Cue của v2 S017 về trang phục được tách ra thực thể áo tứ thân, nón quai thao, áo the, khăn xếp + relation gán người mặc.",
           "Nữ quan họ đội khăn mỏ quạ, không phải khăn xếp; leak c008_l_women_male_attire bắt lỗi trộn trang phục nam vào nữ."],
)

# --------------------------------------------------------------------------------------------- C010
S["C010"] = dict(
    entities=[
        ent("e1", "lễ hội Katê", "Cham Kate festival", "event",
            "A procession of people is walking together.", "the procession",
            [cue("kt_procession_offerings", "A procession of people carries offerings or ritual objects.", 3, VI("Lễ hội Katé")),
             cue("kt_ritual_items", "Ritual parasols, banners or traditional drums accompany the procession.", 1, VI("Lễ hội Katé"), "conditional")],
            evaluable="contextual"),
        ent("e2", "áo dài Chăm", "Cham long tunic", "attire",
            "People in the procession wear long garments.", "the procession",
            [cue("adc_white_long_robe", "Men in the procession wear long white robes.", 3, VI("Người Chăm")),
             cue("adc_shoulder_scarf", "A long patterned scarf is draped over the shoulder of a white robe.", 2, VI("Người Chăm"), "conditional"),
             cue("adc_loose_cut", "The long garments are loose, not tightly fitted at the waist like a Kinh ao dai.", 2, VI("Người Chăm"))],
            [conf("adc_kinh_ao_dai", "Kinh ao dai", "Vietnamese (Kinh)", "a tightly fitted tunic with high side slits over wide trousers", VI("Áo dài")),
             conf("adc_arab_thobe", "thobe", "Arab", "a plain ankle-length Arab thobe with a red-checked keffiyeh headdress", EN("Thobe"))]),
        ent("e3", "khăn matra", "Cham patterned headcloth", "headwear",
            "People in the procession wear headcloths.", "the procession",
            [cue("km_wrapped_headcloth", "People in the procession wear wrapped cloth headcloths.", 3, VI("Người Chăm")),
             cue("km_pattern_tassels", "The headcloths have woven patterned borders and fringed or tasselled ends.", 2, VI("Người Chăm"))],
            [conf("km_sikh_turban", "Sikh turban", "South Asian", "a tall, neatly pleated single-colour South Asian turban", EN("Turban"))]),
        ent("e4", "tháp Po Klong Garai", "Po Klong Garai towers", "landmark",
            "There is an old brick tower.", "the tower at the top of the steps",
            [cue("pkg_red_brick", "The tower is built of reddish-brown brick.", 3, VI("Tháp Po Klong Garai")),
             cue("pkg_tiered_tower", "The tower rises in stacked tiers that become smaller toward the top.", 3, VI("Tháp Po Klong Garai")),
             cue("pkg_hilltop_group", "The tower stands on a hill together with other smaller brick towers.", 2, VI("Tháp Po Klong Garai"), "conditional"),
             cue("pkg_ornate_doorway", "A doorway on the tower is framed by decorative brick or stone ornaments.", 1, VI("Tháp Po Klong Garai"), "conditional")],
            [conf("pkg_angkor", "Khmer temple", "Cambodian", "a grey sandstone temple tower with lotus-bud shaped spires, Angkor style", EN("Khmer architecture")),
             conf("pkg_chinese_pagoda", "Chinese pagoda", "Chinese", "a multi-storey pagoda with curved tiled eaves on every storey", EN("Pagoda"))]),
    ],
    relations=[
        rel("c010_r_wear_tunic", "binding", "The people in the procession wear the long robes.", ["e1", "e2"], 3),
        rel("c010_r_wear_headcloth", "binding", "The people in the procession wear the headcloths.", ["e1", "e3"], 3),
        rel("c010_r_up_steps", "spatial", "The procession climbs steps leading up to the brick tower.", ["e1", "e4"], 3),
    ],
    leaks=[],
    scene=[],
    notes=["Không tìm thấy nguồn Wikipedia cho 'khăn matra'. Trang Người Chăm: nam quấn khăn trắng dệt hoa văn màu nhạt (vàng/bạc), hai đầu có tua; lễ phục có khăn dài vắt vai ngoài áo dài trắng. Cue khăn và áo dựa vào đoạn này. Cần người am hiểu văn hóa Chăm duyệt.",
           "Prompt không nói nam hay nữ. Cue adc_white_long_robe trong bản nháp chỉ nói nam, nhưng trang Người Chăm ghi lễ phục 'cả nam và nữ thiên về màu trắng' (nữ: áo dài trắng, khăn vắt vai) → người duyệt đã viết lại trung tính giới.",
           "Tháp: tổng thể ba tháp (tháp chính 20,5 m, tháp lửa, tháp cổng) trên đồi Trầu (trang Tháp Po Klong Garai)."],
)

# --------------------------------------------------------------------------------------------- C012
S["C012"] = dict(
    entities=[
        ent("e1", "bánh xèo", "Vietnamese crispy pancake", "food",
            "There is a pancake cooking in a pan.", "the pancake in the pan",
            [cue("bx_yellow_thin", "The pancake is thin and bright yellow.", 3, VI("Bánh xèo")),
             cue("bx_crispy_edges", "The pancake has crispy, lacy browned edges.", 2, VI("Bánh xèo")),
             cue("bx_filling", "Shrimp, pork or bean sprouts are visible on or inside the pancake.", 2, VI("Bánh xèo"), "conditional"),
             cue("bx_folded_half", "The pancake is folded in half into a half-moon shape.", 1, VI("Bánh xèo"), "conditional")],
            [conf("bx_okonomiyaki", "okonomiyaki", "Japanese", "a thick savoury pancake covered with brown sauce, mayonnaise and bonito flakes", EN("Okonomiyaki")),
             conf("bx_crepe", "French crêpe", "French", "a pale, thin crêpe rolled or folded with sweet filling", EN("Crêpe")),
             conf("bx_pajeon", "pajeon", "Korean", "a thick Korean pancake studded with long green scallions", EN("Pajeon"))]),
        ent("e2", "bếp củi chảo gang", "wood fire with cast-iron pan", "object",
            "There is a fire under a pan.", "the cooking fire and pan",
            [cue("bc_wood_fire", "An open wood fire with burning sticks or logs heats the pan.", 3, VI("Bếp")),
             cue("bc_cast_iron_pan", "The pan is a large, heavy, black cast-iron pan.", 3, VI("Bánh xèo")),
             cue("bc_simple_stove", "The fire burns in a simple brick, clay or three-stone stove.", 1, VI("Bếp"), "conditional")],
            [conf("bc_gas_stove", "gas stove", "modern", "a modern gas or electric stove with burners", EN("Gas stove")),
             conf("bc_wok", "Chinese wok", "Chinese", "a deep round-bottomed wok on a gas burner", EN("Wok"))]),
        ent("e3", "rau sống", "fresh raw herbs", "food",
            "There are fresh green leaves.", "the basket of herbs",
            [cue("rs_mixed_leaves", "A mix of fresh raw leafy greens and herbs, such as lettuce, mint or perilla, is present.", 3, VI("Rau sống")),
             cue("rs_whole_leaves", "The herbs are whole fresh leaves, not a dressed chopped salad.", 2, VI("Rau sống"))],
            [conf("rs_western_salad", "Western salad", "Western", "a bowl of chopped salad with dressing, tomatoes and croutons", EN("Salad"))]),
    ],
    relations=[
        rel("c012_r_in_pan", "binding", "The yellow pancake is cooking inside the cast-iron pan.", ["e1", "e2"], 3),
        rel("c012_r_over_fire", "spatial", "The pan sits directly over the wood fire.", ["e2"], 3),
        rel("c012_r_herb_basket", "binding", "The fresh herbs are in a woven basket.", ["e3"], 2),
        rel("c012_r_herbs_beside", "spatial", "The herbs are placed next to the cooking area.", ["e2", "e3"], 1),
    ],
    leaks=[],
    scene=[scene("c012_s_sauce_bowl", "A bowl of light amber dipping sauce is present.", 2),
           scene("c012_s_person_cooking", "A person is cooking at the fire.", 1)],
    notes=["Nước mắm chua ngọt không phải thực thể trong prompts_complex → đưa vào scene.",
           "Không có trang Wikipedia 'Chảo'/'Bếp củi'; nguồn tạm là trang Bếp và Bánh xèo."],
)

# --------------------------------------------------------------------------------------------- C013
S["C013"] = dict(
    entities=[
        ent("e1", "tranh Đông Hồ", "Dong Ho folk prints", "object",
            "There are printed pictures.", "the finished prints on the wall",
            [cue("dh_bold_outline_flat", "The prints have bold black outlines filled with a few flat, unshaded colours.", 3, VI("Tranh Đông Hồ"), v2="diep_paper_and_flat_colours"),
             cue("dh_folk_subjects", "The prints show folk subjects such as pigs, roosters, children or village scenes.", 2, VI("Tranh Đông Hồ"), "conditional")],
            [conf("dh_ukiyo_e", "ukiyo-e", "Japanese", "Japanese ukiyo-e prints of kabuki actors, geishas or Mount Fuji landscapes", EN("Ukiyo-e")),
             conf("dh_nianhua", "Chinese New Year picture", "Chinese", "brightly coloured Chinese New Year pictures of door gods with many fine painted details", EN("New Year picture"))],
            from_v2="S043"),
        ent("e2", "ván khắc gỗ", "carved woodblock", "object",
            "There is a wooden block.", "the block in the artisan's hands",
            [cue("vk_carved_relief", "A flat wooden block has a carved relief image on one face.", 3, VI("Khắc gỗ")),
             cue("vk_inked", "The carved face of the wooden block is coated with ink or colour.", 2, VI("Tranh Đông Hồ"))],
            [conf("vk_screen_printing", "screen printing", "generic", "ink pushed through a framed mesh with a squeegee", EN("Screen printing")),
             conf("vk_rubber_stamp", "rubber stamp", "generic", "a small handled rubber stamp", EN("Rubber stamp"))]),
        ent("e3", "giấy điệp", "điệp paper", "object",
            "There is a sheet of paper.", "the paper being printed",
            [cue("gd_shimmer", "The paper surface shimmers with tiny sparkling flecks.", 3, VI("Giấy điệp")),
             cue("gd_brush_streaks", "The paper is off-white with faint streaks running in one direction.", 2, VI("Giấy điệp"))],
            [conf("gd_plain_white", "plain printer paper", "generic", "plain bright white smooth printer paper", EN("Paper"))]),
    ],
    relations=[
        rel("c013_r_press", "binding", "An artisan presses the carved wooden block onto the paper.", ["e2", "e3"], 3, ),
        rel("c013_r_prints_wall", "spatial", "Many finished prints are displayed on the wall behind the artisan.", ["e1"], 2),
    ],
    leaks=[],
    scene=[],
    notes=["Giấy điệp: vỏ điệp nghiền trộn hồ, quét bằng chổi lá thông lên giấy dó → màu trắng, ánh lấp lánh, vệt chổi theo một hướng (trang Giấy điệp).",
           "Expansion Culture-TRIP của C013 đổi giấy điệp thành giấy dó và chuyển sang tiếng Trung → prompt này dùng để đo H6 (drift)."],
)

# --------------------------------------------------------------------------------------------- C019
S["C019"] = dict(
    entities=[
        ent("e1", "ca trù", "ca tru chamber singing", "performance",
            "A small group of people is performing music indoors.", "the trio",
            [cue("ct_trio", "A female singer, a male lute player and a male listener with a drum perform together.", 3, VI("Ca trù")),
             cue("ct_seated_mat", "The female singer sits on a mat in the middle, with the two men seated to the sides.", 2, VI("Ca trù"))],
            [conf("ct_chinese_opera", "Chinese opera", "Chinese", "costumed opera actors with painted faces on a stage", EN("Peking opera"))]),
        ent("e2", "phách tre", "bamboo clappers", "instrument",
            "The woman is striking something with sticks.", "the female singer's instrument",
            [cue("pt_block", "A small bamboo board lies in front of the woman.", 3, VI("Phách (nhạc cụ)")),
             cue("pt_sticks", "The woman strikes the bamboo board with thin sticks held in her hands.", 3, VI("Phách (nhạc cụ)"))],
            [conf("pt_castanets", "castanets", "Spanish", "castanets clicked in the palm of the hand", EN("Castanets")),
             conf("pt_paiban", "paiban clapper", "Chinese", "a set of wooden slats tied together and clapped against each other", EN("Paiban"))]),
        ent("e3", "đàn đáy", "dan day long-necked lute", "instrument",
            "A man is holding a lute.", "the male musician's lute",
            [cue("dd_very_long_neck", "The man's lute has a very long neck with frets.", 3, VI("Đàn đáy")),
             cue("dd_trapezoid_body", "The lute has a trapezoid-shaped wooden soundbox.", 3, VI("Đàn đáy")),
             cue("dd_three_strings", "The long-necked lute has three strings.", 1, VI("Đàn đáy"), "conditional")],
            [conf("dd_sanxian", "sanxian", "Chinese", "a long-necked lute with a small rounded body covered in snakeskin", EN("Sanxian")),
             conf("dd_banjo", "banjo", "American", "a banjo with a round drum-like body", EN("Banjo"))]),
        ent("e4", "trống chầu quan viên", "patron's praise drum", "instrument",
            "There is a small drum.", "the patron's drum",
            [cue("tc_small_two_headed", "A small two-headed drum stands in front of the seated man.", 3, VI("Trống đế")),
             cue("tc_stick", "The seated man holds a slender drumstick.", 2, VI("Ca trù"))],
            [conf("tc_snare", "snare drum", "Western", "a Western snare drum with metal hoops", EN("Snare drum"))]),
        ent("e5", "áo dài the", "brown silk-gauze ao dai", "attire",
            "The woman wears a long tunic.", "the female singer",
            [cue("adt_long_tunic_trousers", "The woman wears a long traditional tunic over trousers.", 3, VI("Áo dài")),
             cue("adt_dark_brown", "The woman's tunic is brown or dark brown.", 2, VI("Ca trù")),
             cue("adt_sheer_silk", "The tunic is made of thin, slightly sheer silk gauze.", 1, VI("Áo dài"), "conditional")],
            [K_QIPAO]),
        ent("e6", "khăn vấn", "wrapped headband", "headwear",
            "The woman wears something around her head.", "the female singer",
            [cue("kv_ring_wrap", "The woman wears a dark cloth band wrapped around her head like a ring.", 3, VI("Khăn vấn"))],
            [conf("kv_hijab", "hijab", "Islamic", "a headscarf that covers all of the hair and neck", EN("Hijab"))]),
    ],
    relations=[
        rel("c019_r_woman_tunic", "binding", "The female singer wears the brown long tunic.", ["e5"], 3),
        rel("c019_r_woman_headband", "binding", "The female singer wears the wrapped headband.", ["e6"], 3),
        rel("c019_r_woman_clappers", "binding", "The female singer is the one striking the bamboo board.", ["e2"], 3),
        rel("c019_r_man_lute", "binding", "A man holds the long-necked lute.", ["e3"], 3),
        rel("c019_r_patron_drum", "binding", "A different man sits with the small drum.", ["e4"], 3),
        rel("c019_r_patron_opposite", "spatial", "The man with the drum sits opposite or beside the singer.", ["e4"], 2),
    ],
    leaks=[
        leak("c019_l_woman_lute", "The woman is playing the long-necked lute.", ["e3", "e5"]),
        leak("c019_l_man_clappers", "A man is striking the bamboo board with sticks.", ["e2"]),
    ],
    scene=[scene("c019_s_wooden_house", "The scene takes place inside an old wooden house.", 2)],
    notes=["Ca trù: đào hát ngồi trên chiếu ở giữa, kép (đàn đáy) và quan viên (trống chầu) ngồi chếch hai bên (trang Ca trù).",
           "Phách ca trù: bàn phách tre ~30 cm, hai lá phách và tay ba gõ lên (trang Phách (nhạc cụ)).",
           "Đàn đáy: 3 dây, cần rất dài 1,1–1,3 m, đáy thủng; hộp đàn hình thang theo hiểu biết chung (trang chỉ nói 'đáy thủng hình chữ nhật'). Cần duyệt.",
           "Trang 'Trống chầu' là trang định hướng; dùng Trống đế (hai mặt ~15 cm) làm nguồn tạm cho trống nhỏ. Cần duyệt."],
)

# --------------------------------------------------------------------------------------------- C021
S["C021"] = dict(
    entities=[
        ent("e1", "nón lá", "conical leaf hat", "headwear",
            "The woman wears a hat.", "the boatwoman",
            [cue("nl_pointed_cone", "The woman's hat has a broad circular brim rising to a single central point.", 3, VI("Nón lá"), v2="pointed_conical_form"),
             cue("nl_leaf_covering", "The conical hat is made of overlapping pale leaves on a light frame.", 3, VI("Nón lá"), v2="leaf_covering_on_bamboo_frame"),
             cue("nl_chin_strap", "A strap holds the conical hat under the chin.", 1, VI("Nón lá"), "conditional", v2="chin_strap")],
            [conf("nl_quai_thao", "quai thao hat", "Vietnamese", "a broad flat-topped hat with a raised rim instead of a cone", VI("Ba tầm")),
             conf("nl_straw_sun_hat", "straw sun hat", "generic", "a straw hat with a rounded crown above a separate brim", EN("Straw hat"))],
            from_v2="S040"),
        ent("e2", "áo nâu", "plain brown peasant tunic", "attire",
            "The woman wears a top.", "the boatwoman",
            [cue("an_brown", "The woman's tunic is plain brown.", 3, VI("Áo bà ba")),
             cue("an_simple_long_sleeve", "The tunic is a simple, loose long-sleeved peasant top without embroidery.", 2, VI("Áo bà ba"))],
            [conf("an_monk_robe", "monk's robe", "Buddhist", "a Buddhist monk's robe draped over one shoulder", EN("Kasaya (clothing)"))]),
        ent("e3", "Tràng An", "Trang An karst landscape", "landscape",
            "There are mountains rising from the water.", "the background",
            [cue("ta_steep_karst", "Steep limestone karst mountains rise abruptly around the water.", 3, VI("Quần thể danh thắng Tràng An")),
             cue("ta_green_covered", "The karst mountains are covered with green vegetation.", 2, VI("Quần thể danh thắng Tràng An")),
             cue("ta_inland_river", "The water is a calm inland river or lagoon, not the open sea.", 2, VI("Quần thể danh thắng Tràng An")),
             cue("ta_cave", "A cave opening is visible at the foot of a karst mountain.", 1, VI("Quần thể danh thắng Tràng An"), "conditional")],
            [conf("ta_guilin", "Guilin karst", "Chinese", "karst peaks along a wide river with Chinese bamboo rafts and cormorant fishermen", EN("Guilin")),
             conf("ta_ha_long", "Ha Long Bay", "Vietnamese", "limestone islands rising from open sea water with tourist cruise junks", VI("Vịnh Hạ Long"))]),
    ],
    relations=[
        rel("c021_r_wears_hat", "binding", "The boatwoman wears the conical hat.", ["e1"], 3),
        rel("c021_r_wears_brown", "binding", "The boatwoman wears the brown tunic.", ["e2"], 3),
        rel("c021_r_rowing", "binding", "The woman is rowing the boat.", [], 2),
        rel("c021_r_karst_behind", "spatial", "The karst mountains rise behind the boatwoman.", ["e3"], 2),
    ],
    leaks=[],
    scene=[scene("c021_s_green_water", "The water is green.", 1)],
    notes=["Không có trang 'Áo nâu'; 'Áo cánh' chuyển hướng tới Áo bà ba. Cue áo nâu viết theo hiểu biết chung (áo cánh nâu nông thôn Bắc Bộ). Cần duyệt.",
           "Hạ Long đưa vào confusable của Tràng An (biển vs sông nội địa); đây là confusable cùng văn hóa, khác địa điểm."],
)

# --------------------------------------------------------------------------------------------- C025
S["C025"] = dict(
    entities=[
        ent("e1", "xích lô", "cyclo", "vehicle",
            "There is a pedal tricycle carrying a passenger.", "the cyclo",
            [cue("xl_passenger_front", "The passenger sits in a low seat at the front of the tricycle.", 3, VI("Xích lô"), v2="passenger_seat_in_front"),
             cue("xl_driver_behind", "The driver pedals from a bicycle saddle behind the passenger.", 3, VI("Xích lô"), v2="driver_pedals_behind"),
             cue("xl_three_wheels_pedal", "The vehicle has three wheels and is pedal-powered, without an engine.", 3, VI("Xích lô"), v2="human_powered_three_wheeler")],
            [conf("xl_rear_seat_rickshaw", "rear-seat cycle rickshaw", "South/East Asian", "a cycle rickshaw with the passenger seated behind the cyclist", EN("Cycle rickshaw")),
             conf("xl_tuk_tuk", "auto rickshaw", "South/Southeast Asian", "a motorized three-wheeler with a covered cab", EN("Auto rickshaw"))],
            from_v2="S013"),
        ent("e2", "Nhà thờ Lớn Hà Nội", "St. Joseph's Cathedral, Hanoi", "landmark",
            "There is a large church.", "the church in the background",
            [cue("ntl_two_towers", "The church facade has two square bell towers of equal height.", 3, VI("Nhà thờ Lớn Hà Nội")),
             cue("ntl_pointed_arches", "The facade has pointed Gothic arches and a round rose window between the towers.", 2, VI("Nhà thờ Lớn Hà Nội")),
             cue("ntl_dark_weathered", "The church walls are dark grey and weathered.", 2, VI("Nhà thờ Lớn Hà Nội")),
             cue("ntl_cross", "A cross stands on top of the facade.", 1, VI("Nhà thờ Lớn Hà Nội"), "conditional")],
            [conf("ntl_saigon_notre_dame", "Saigon Notre-Dame Cathedral", "Vietnamese", "a church of bright red-orange brick with two spired towers", EN("Notre-Dame Cathedral Basilica of Saigon")),
             conf("ntl_paris_notre_dame", "Notre-Dame de Paris", "French", "a huge ornate pale-stone cathedral with flying buttresses and many sculptures", EN("Notre-Dame de Paris"))]),
    ],
    relations=[
        rel("c025_r_pedals_passenger", "binding", "A driver is pedalling the tricycle with a passenger aboard.", ["e1"], 3),
        rel("c025_r_in_front_of_church", "spatial", "The cyclo passes in front of the church.", ["e1", "e2"], 3),
    ],
    leaks=[],
    scene=[],
    notes=["Nhà thờ Lớn: Gothic theo mẫu Notre-Dame Paris, hai tháp chuông 31,5 m, cửa cuốn nhọn, thánh giá đá trên đỉnh (trang Nhà thờ Lớn Hà Nội). Màu xám sẫm theo hiểu biết chung.",
           "Nhà thờ Đức Bà Sài Gòn (gạch đỏ) là confusable cùng nước, rất dễ nhầm."],
)

# --------------------------------------------------------------------------------------------- C033
S["C033"] = dict(
    entities=[
        ent("e1", "phở bò", "beef pho", "food",
            "There is a bowl of noodle soup.", "the bowl",
            [cue("pb_flat_rice_noodles", "The bowl contains flat white rice noodles.", 3, VI("Phở"), v2="flat_rice_noodles"),
             cue("pb_clear_broth", "The noodles are in a clear broth.", 3, VI("Phở"), v2="clear_broth"),
             cue("pb_sliced_beef", "Thin slices of beef are in the bowl.", 3, VI("Phở"), v2="thin_sliced_beef"),
             cue("pb_onion_garnish", "Sliced onion or scallion garnishes the soup.", 2, VI("Phở"), v2="onion_garnish")],
            [conf("pb_ramen", "ramen", "Japanese", "wavy yellow wheat noodles with a soft-boiled egg, nori or pork chashu", EN("Ramen")),
             conf("pb_lanzhou", "Lanzhou beef noodles", "Chinese", "hand-pulled wheat noodles with white radish and red chili oil", EN("Lamian")),
             conf("pb_udon", "udon", "Japanese", "thick white wheat-flour noodles", EN("Udon"))],
            from_v2="S003"),
        ent("e2", "rau thơm", "fresh herbs plate", "food",
            "There is a plate of green leaves.", "the side plate",
            [cue("rt_herb_plate", "A separate plate holds fresh herbs such as basil, mint or culantro.", 3, VI("Rau thơm")),
             cue("rt_sprouts_lime", "Bean sprouts, lime wedges or chili slices accompany the herbs.", 1, VI("Phở"), "conditional")],
            [conf("rt_salad", "dressed salad", "Western", "a dressed mixed salad with tomato and cucumber", EN("Salad"))]),
    ],
    relations=[
        rel("c033_r_plate_beside", "spatial", "The plate of herbs sits beside the bowl of noodle soup.", ["e1", "e2"], 2),
        rel("c033_r_wooden_table", "spatial", "The bowl sits on a wooden table.", ["e1"], 2),
    ],
    leaks=[],
    scene=[scene("c033_s_steam", "Steam rises from the hot soup.", 1)],
    notes=["Phở bò dùng nguyên cue v2 S003 (đã người duyệt)."],
)

# --------------------------------------------------------------------------------------------- C038
S["C038"] = dict(
    entities=[
        ent("e1", "áo dài", "ao dai", "attire",
            "There is a woman in a long tunic.", "the female musician",
            [cue("ad_side_slits", "The woman's tunic has high side slits at the waist dividing it into front and back panels.", 3, VI("Áo dài"), v2="side_slits_at_hips"),
             cue("ad_over_trousers", "The tunic is worn over separate long trousers.", 3, VI("Áo dài"), v2="worn_over_trousers"),
             cue("ad_long_panels", "The two loose panels of the tunic extend below the knees.", 3, VI("Áo dài"), v2="long_front_back_panels"),
             cue("ad_fitted_bodice", "The tunic has a fitted upper body with close-fitting long sleeves.", 3, VI("Áo dài"), v2="fitted_long_sleeved_bodice")],
            [K_QIPAO, K_KIMONO("ad_kimono"),
             conf("ad_hanbok", "hanbok", "Korean", "a short jacket worn over a full gathered skirt", EN("Hanbok"))],
            from_v2="S001"),
        ent("e2", "đàn tranh", "dan tranh zither", "instrument",
            "There is a long stringed instrument lying horizontally.", "the instrument being played",
            [cue("dt_long_zither", "A long narrow wooden zither lies horizontally and is played from above.", 3, EN("Đàn tranh"), v2="long_horizontal_zither"),
             cue("dt_strings_bridges", "Many strings each pass over their own movable bridge.", 3, EN("Đàn tranh"), v2="multiple_strings_and_bridges"),
             cue("dt_finger_picks", "The player's right-hand fingers wear picks to pluck the strings.", 3, EN("Đàn tranh"), v2="finger_picks")],
            [conf("dt_guzheng", "guzheng", "Chinese", "a large Chinese guzheng with about 21 strings and ornate carving", EN("Guzheng")),
             conf("dt_koto", "koto", "Japanese", "a Japanese koto with 13 strings played kneeling on the floor", EN("Koto (instrument)"))],
            from_v2="S032"),
    ],
    relations=[
        rel("c038_r_wears", "binding", "The musician playing the zither wears the long tunic.", ["e1", "e2"], 3),
        rel("c038_r_lotus", "binding", "The musician's tunic is patterned with lotus flowers.", ["e1"], 2),
        rel("c038_r_plays", "binding", "The woman is plucking the zither strings.", ["e2"], 3),
    ],
    leaks=[],
    scene=[],
    notes=["Cả hai thực thể trùng bộ simple (S001, S032); cue giữ nguyên v2 để so trực tiếp RQ1."],
)

# --------------------------------------------------------------------------------------------- C039
S["C039"] = dict(
    entities=[
        ent("e1", "áo the khăn xếp", "men's long tunic and folded headcloth", "attire",
            "There is an elderly man in a long tunic.", "the elderly man",
            [cue("atkx_dark_long_tunic", "The man wears a dark long traditional tunic reaching below the knees over trousers.", 3, VI("Áo ngũ thân"), v2="dark_long_male_tunic"),
             cue("atkx_collar_side", "The tunic has a standing collar and fastens at the side.", 3, VI("Áo ngũ thân"), v2="standing_collar_and_side_fastening"),
             cue("atkx_headcloth", "The man wears a dark, low, wrapped headcloth (khăn xếp).", 3, VI("Khăn vấn"), v2="folded_wrapped_headcloth")],
            [K_CHANGSHAN("atkx_changshan"), K_KIMONO("atkx_kimono")],
            from_v2="S049"),
        ent("e2", "đọc văn tế", "reading a ritual eulogy", "practice",
            "A man is reading from a paper or scroll.", "the elderly man",
            [cue("vt_reading_aloud", "The man formally reads aloud from a written text held in his hands.", 3, VI("Văn tế"), v2="ritual_text_reading"),
             cue("vt_scroll_or_sheet", "The text is a long sheet or scroll of paper.", 1, VI("Văn tế"), "conditional")],
            [conf("vt_buddhist_chant", "Buddhist chanting", "Buddhist", "a shaven-headed monk in robes chanting from a sutra", EN("Buddhist music")),
             conf("vt_lectern", "lectern speech", "generic", "a secular speaker reading at a lectern", EN("Lectern"))],
            from_v2="S035"),
        ent("e3", "bàn thờ gia tiên", "ancestral altar", "object",
            "There is an altar.", "the altar",
            [cue("btgt_raised_altar", "A raised household altar stands against a wall.", 3, VI("Tín ngưỡng thờ cúng tổ tiên"), v2="raised_ancestral_altar"),
             cue("btgt_incense_offerings", "An incense burner and ritual offerings are arranged on the altar.", 3, VI("Tín ngưỡng thờ cúng tổ tiên"), v2="incense_and_offerings"),
             cue("btgt_ancestor_portraits", "Ancestor portraits or memorial tablets are on the altar.", 2, VI("Tín ngưỡng thờ cúng tổ tiên"), "conditional")],
            [conf("btgt_buddhist_shrine", "Buddhist shrine", "Buddhist", "a Buddha statue as the central object of the altar", EN("Buddhist temple")),
             conf("btgt_butsudan", "butsudan", "Japanese", "a lacquered Japanese household altar cabinet with doors", EN("Butsudan"))],
            from_v2="S045"),
    ],
    relations=[
        rel("c039_r_reader_attire", "binding", "The man reading the text wears the dark long tunic and headcloth.", ["e1", "e2"], 3),
        rel("c039_r_before_altar", "spatial", "The man stands in front of the altar.", ["e2", "e3"], 3),
        rel("c039_r_smoke", "binding", "Incense smoke rises from the altar.", ["e3"], 2),
    ],
    leaks=[],
    scene=[scene("c039_s_elderly", "The man is elderly.", 1)],
    notes=["v2 S045 có mâm ngũ quả (Tết) — prompt C039 không nhắc Tết nên bỏ; thay bằng ảnh/bài vị tổ tiên dạng conditional.",
           "v2 S035 có cue trang phục người đọc; ở v3 chuyển thành relation c039_r_reader_attire."],
)

# --------------------------------------------------------------------------------------------- C042
S["C042"] = dict(
    entities=[
        ent("e1", "Tháp Rùa", "Turtle Tower", "landmark",
            "There is a small tower on the water.", "the tower",
            [cue("tr_small_tiered", "A small tower of a few stacked tiers, each smaller than the one below.", 3, VI("Tháp Rùa")),
             cue("tr_gothic_arches", "The lower tiers have rows of pointed or rounded arched openings.", 3, VI("Tháp Rùa")),
             cue("tr_curved_roof_top", "The top of the tower has a small curved roof in traditional Vietnamese style.", 2, VI("Tháp Rùa")),
             cue("tr_on_islet", "The tower stands on a small tree-covered islet.", 2, VI("Tháp Rùa"))],
            [conf("tr_chinese_pagoda", "multi-storey pagoda", "East Asian", "a tall multi-storey pagoda with flared eaves on every storey", EN("Pagoda")),
             conf("tr_lighthouse", "lighthouse", "generic", "a round lighthouse tower", EN("Lighthouse"))]),
        ent("e2", "hồ Hoàn Kiếm", "Hoan Kiem Lake", "landscape",
            "There is a calm lake.", "the lake",
            [cue("hk_calm_lake", "The tower sits in a calm lake surrounded by trees.", 3, VI("Hồ Hoàn Kiếm")),
             cue("hk_urban_shore", "City buildings line the far shore of the lake.", 1, VI("Hồ Hoàn Kiếm"), "conditional"),
             cue("hk_red_bridge", "A red wooden arched bridge crosses part of the lake.", 1, VI("Hồ Hoàn Kiếm"), "conditional")],
            []),
    ],
    relations=[
        rel("c042_r_in_lake", "spatial", "The tower stands in the middle of the lake.", ["e1", "e2"], 3),
        rel("c042_r_reflection", "spatial", "The tower's reflection is visible in the water.", ["e1", "e2"], 2),
    ],
    leaks=[],
    scene=[scene("c042_s_morning", "The scene is lit by soft morning sunlight.", 1)],
    notes=["Tháp Rùa: kết hợp hàng cửa cuốn gothic hai tầng dưới với mái cong kiểu Việt, trên gò đảo giữa hồ (trang Tháp Rùa). Số tầng (3) theo hiểu biết chung nên không ghi số cụ thể.",
           "Cầu Thê Húc không có trong prompt → conditional, không tính điểm chính."],
)

# --------------------------------------------------------------------------------------------- C043
S["C043"] = dict(
    entities=[
        ent("e1", "vịnh Hạ Long", "Ha Long Bay", "landscape",
            "There are rocky islands in the sea.", "the bay",
            [cue("hlb_many_islets", "Many separate limestone islands and pillars rise from the water.", 3, VI("Vịnh Hạ Long"), v2="many_limestone_islets"),
             cue("hlb_steep_sides", "The islands have steep exposed rock faces.", 3, VI("Vịnh Hạ Long"), v2="steep_rock_sides"),
             cue("hlb_green_tops_sea", "Green vegetation crowns grey rock surrounded by sea water.", 3, VI("Vịnh Hạ Long"), v2="vegetated_tops_and_seawater")],
            [conf("hlb_guilin", "Guilin karst", "Chinese", "karst peaks rising from land and river plains rather than the sea", EN("Guilin")),
             conf("hlb_phang_nga", "Phang Nga Bay", "Thai", "a Thai marine karst bay with longtail boats", EN("Phang Nga Bay"))],
            from_v2="S042"),
        ent("e2", "thuyền buồm cánh dơi", "bat-wing sailboat", "vehicle",
            "There is a sailboat.", "the boat",
            [cue("tbcd_battened_sails", "The boat's sails are stiffened by horizontal battens and fan out like bat wings.", 3, VI("Thuyền buồm")),
             cue("tbcd_brown_sails", "The sails are reddish-brown or ochre.", 2, VI("Thuyền buồm")),
             cue("tbcd_wooden_hull", "The boat has a wooden hull.", 1, VI("Thuyền buồm"), "conditional")],
            [conf("tbcd_western_sloop", "Western sloop", "Western", "a modern yacht with a white triangular sail", EN("Sloop")),
             conf("tbcd_chinese_junk", "Chinese junk", "Chinese", "a large multi-masted Chinese junk with tall rectangular battened sails", EN("Junk (ship)"))]),
    ],
    relations=[
        rel("c043_r_between", "spatial", "The sailboat glides between the limestone islands.", ["e1", "e2"], 3),
        rel("c043_r_small_boat", "spatial", "The sailboat is small compared to the islands.", ["e1", "e2"], 1),
    ],
    leaks=[],
    scene=[scene("c043_s_emerald", "The water is emerald green.", 1)],
    notes=["Trang Thuyền buồm chỉ nói Hạ Long còn dùng thuyền buồm; không tả cánh dơi. Cue cánh dơi viết theo hiểu biết chung. Cần duyệt.",
           "Junk Trung Quốc rất giống về buồm có nẹp → confusable khó; dựa vào kích thước/số cột buồm."],
)

# --------------------------------------------------------------------------------------------- C044
S["C044"] = dict(
    entities=[
        ent("e1", "múa lân", "lion dance", "performance",
            "There is a costumed animal performance.", "the lion",
            [cue("ml_lion_head", "Performers animate a large, colourful, big-eyed lion head attached to a cloth body.", 3, VI("Múa lân - sư - rồng"), v2="lion_costume"),
             cue("ml_people_inside", "The lion costume is worked by performers under the head and the trailing body.", 3, VI("Múa lân - sư - rồng"), v2="multiple_people_per_lion")],
            [conf("ml_dragon_dance", "dragon dance", "Chinese", "a long serpentine dragon held up on poles by many performers", EN("Dragon dance")),
             conf("ml_realistic_lion", "realistic lion suit", "generic", "a naturalistic animal lion suit", EN("Lion dance"))],
            from_v2="S022"),
        ent("e2", "ông Địa", "Ong Dia character", "person_role",
            "There is a costumed character with a mask.", "the masked character",
            [cue("od_smiling_mask", "A character wears a large round smiling mask with a bald head.", 3, VI("Múa lân - sư - rồng"), v2="ong_dia_with_fan"),
             cue("od_pot_belly", "The masked character has a large pot belly.", 3, VI("Múa lân - sư - rồng")),
             cue("od_long_robe", "The masked character wears a loose long robe.", 1, VI("Múa lân - sư - rồng"), "conditional")],
            [conf("od_budai_statue", "laughing Buddha statue", "Chinese", "a seated laughing Buddha statue rather than a costumed performer", EN("Budai"))]),
        ent("e3", "quạt mo", "areca-spathe fan", "object",
            "The masked character holds a fan.", "the fan",
            [cue("qm_spathe_material", "The fan is made of a single stiff, brownish areca palm sheath, not paper or silk.", 3, VI("Cau")),
             cue("qm_paddle_shape", "The fan is a flat, rounded paddle shape with a short handle.", 2, VI("Cau"))],
            [conf("qm_folding_paper_fan", "folding paper fan", "East Asian", "a pleated folding fan of paper or silk", EN("Hand fan"))]),
        ent("e4", "sân đình", "communal-house courtyard", "landmark",
            "There is a courtyard in front of a traditional building.", "the setting",
            [cue("sd_brick_yard", "A wide open courtyard paved with bricks.", 3, VI("Đình")),
             cue("sd_dinh_roof", "A large low traditional building with a sweeping tiled roof and upturned curved corners stands behind the courtyard.", 3, VI("Đình")),
             cue("sd_wooden_columns", "The building rests on large round wooden columns.", 1, VI("Đình"), "conditional")],
            [conf("sd_chinese_temple", "Chinese temple courtyard", "Chinese", "a courtyard of a Chinese temple with red walls and yellow glazed roofs", EN("Chinese temple architecture")),
             conf("sd_japanese_shrine", "Japanese shrine", "Japanese", "a Japanese Shinto shrine with a torii gate", EN("Shinto shrine"))]),
    ],
    relations=[
        rel("c044_r_od_fans", "binding", "The masked character fans with the fan in his hand.", ["e2", "e3"], 3),
        rel("c044_r_od_leads", "spatial", "The masked character is in front of the lion, leading it.", ["e1", "e2"], 2),
        rel("c044_r_in_courtyard", "spatial", "The lion dance takes place in the courtyard.", ["e1", "e4"], 2),
    ],
    leaks=[leak("c044_l_lion_holds_fan", "The lion itself, not the masked character, holds the fan.", ["e1", "e3"])],
    scene=[],
    notes=["Trang Múa lân tả Ông Địa 'tay cầm quạt giấy to', còn prompt ghi quạt mo. Cue quạt mo theo hiểu biết chung (mo cau); nguồn tạm trang Cau. Cần duyệt.",
           "sân đình: thực thể duy nhất trong dev15 không có ảnh tham chiếu (xem ref_freeze_manifest)."],
)


# Cues whose visual claim is NOT supported by the cited source (written from general knowledge, or the source
# is only a stand-in page). Flagged `source_unverified: true`; metrics report a "*-sv" variant without them.
# This lists the cases known from drafting notes and the 2026-11-17 review; it is not a full audit of every cue.
UNVERIFIED = {
    "C001": ["odo_long_tunic", "odo_headcloth"],                      # trang Ông đồ không tả trang phục
    "C005": ["tb_small_flat_drum", "tb_struck_with_stick",            # không có trang Trống bản
             "dn_long_neck_frets", "dn_two_strings"],                 # trang Đàn nguyệt chỉ nói rõ hộp tròn
    "C010": ["adc_loose_cut"],                                        # không có nguồn về độ rộng áo
    "C012": ["bc_cast_iron_pan"],                                     # không có trang Chảo; nguồn tạm Bánh xèo
    "C019": ["dd_trapezoid_body", "tc_small_two_headed", "tc_stick"], # hộp đàn hình thang; Trống chầu là trang định hướng
    "C021": ["an_simple_long_sleeve"],                                # không có trang Áo nâu
    "C025": ["ntl_dark_weathered"],                                   # màu tường theo hiểu biết chung
    "C043": ["tbcd_battened_sails", "tbcd_brown_sails"],              # trang Thuyền buồm không tả buồm cánh dơi
    "C044": ["qm_spathe_material", "qm_paddle_shape"],                # trang Múa lân tả quạt giấy, không phải quạt mo
}


def build() -> dict:
    prompts = {p["id"]: p for p in json.loads((ROOT / "research/experiments/P1-pilot/inputs/multi/prompts_complex.json").read_text(encoding="utf-8"))}
    dev = (ROOT / "data/multi/dev15.txt").read_text(encoding="utf-8").split()
    assert sorted(S) == sorted(dev), sorted(set(dev) ^ set(S))
    out = {}
    for pid in dev:
        p, s = prompts[pid], S[pid]
        assert [e["name_vi"] for e in s["entities"]] == p["entities"], (pid, [e["name_vi"] for e in s["entities"]], p["entities"])
        cues = {r["id"]: r for e in s["entities"] for r in e["required"]}
        for cid in UNVERIFIED.get(pid, []):
            assert cid in cues, (pid, cid)
            cues[cid]["source_unverified"] = True
        out[pid] = {"contract_version": "3.0", "prompt_id": pid, "prompt_text_en": p["text_en"], "prompt_text_vi": p["text_vi"],
                    "entities": s["entities"], "relations": s["relations"], "leaks": s["leaks"], "scene": s["scene"],
                    "verification": V(s)}
    return {"contract_version": "3.0", "split": "dev15",
            "note": "DRAFT. Chỉ dùng để đánh giá, không dùng lúc inference. Phải được người duyệt và đóng băng trước khi sinh ảnh.",
            "contracts": out}


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(ROOT))
    from savier_m.contracts import validate
    from savier_m.review import apply_review

    data = build()
    draft = ROOT / "data/multi/contracts_v3_dev15_draft.json"
    draft.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", draft)
    rv = ROOT / "data/multi/contracts_v3_dev15_review.json"
    if rv.exists():
        review = json.loads(rv.read_text(encoding="utf-8"))
        data["contracts"] = apply_review(data["contracts"], review)
        n_ver = sum(c["verification"]["status"] == "verified" for c in data["contracts"].values())
        data["note"] = (f"Bản nháp + review của {review.get('reviewer')} ({review.get('exported_at')}); "
                        f"{n_ver}/{len(data['contracts'])} prompt đã duyệt. Chỉ dùng để đánh giá.")
        print("applied review", rv.name, f"· verified {n_ver}/{len(data['contracts'])}")
    errs = [e for c in data["contracts"].values() for e in validate(c)]
    for e in errs:
        print("ERR", e)
    final = ROOT / "data/multi/contracts_v3_dev15.json"
    final.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", final, f"· {len(errs)} errors")
    raise SystemExit(1 if errs else 0)
