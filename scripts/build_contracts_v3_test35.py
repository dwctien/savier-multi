"""Draft contract v3 for the 35 complex prompts outside dev15.

    python -X utf8 scripts/build_contracts_v3_test35.py      # -> data/multi/contracts_v3_test35_draft.json

Same schema, helpers and rules as scripts/build_contracts_v3.py (docs/contract_v3.md). The page list for the Curator
(data/multi/wiki_pages_test35.json) was fixed by entity name before the first contract here was written.
No reference photo and no generated image was opened while writing. Every cited page was opened; a cue whose page does not
state the visual claim is listed in UNVERIFIED. Prompts not written yet are printed as missing.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from build_contracts_v3 import EN, K_QIPAO, VI, V, conf, cue, ent, leak, rel, scene  # noqa: E402
from savier_m.contracts import validate  # noqa: E402

OUT = ROOT / "data/multi/contracts_v3_test35_draft.json"
S = {}

# --------------------------------------------------------------------------------------------- C002
S["C002"] = dict(
    entities=[
        ent("e1", "áo bà ba", "southern Vietnamese button-front blouse and trousers", "attire",
            "There is a woman wearing a blouse.", "the woman on the boat",
            [cue("bb_front_buttons", "The woman's blouse is fastened by a row of buttons running down the centre front.", 3, VI("Áo bà ba")),
             cue("bb_no_collar", "The woman's blouse has an open neckline without a standing collar.", 2, VI("Áo bà ba")),
             cue("bb_hip_length_slits", "The woman's blouse reaches over the hips and is slit at both sides.", 2, VI("Áo bà ba")),
             cue("bb_loose_trousers", "The woman wears long loose plain trousers with the blouse.", 2, VI("Áo bà ba"), "conditional")],
            [K_QIPAO,
             conf("bb_tangzhuang", "tangzhuang", "Chinese", "a jacket with a standing mandarin collar and knotted frog fastenings", EN("Tangzhuang")),
             conf("bb_kebaya", "kebaya", "Indonesian/Malay", "a lace or embroidered blouse pinned closed at the front and worn with a long wrapped cloth skirt", EN("Kebaya"))]),
        ent("e2", "khăn rằn", "southern Vietnamese checkered scarf", "attire",
            "The woman wears a scarf or kerchief.", "the scarf on the woman",
            [cue("kr_small_checks", "Two crossing colours form small checks across the scarf, such as black-white, blue-white or red-white.", 3, VI("Khăn rằn"), v2="small_two_colour_checks"),
             cue("kr_on_head_or_neck", "The scarf is wrapped over the woman's head or draped around her neck.", 3, VI("Khăn rằn"), v2="worn_on_head_or_neck"),
             cue("kr_long_rectangle", "The scarf is a long narrow rectangle with two loose ends.", 2, VI("Khăn rằn"), "conditional", v2="long_rectangular_scarf")],
            [conf("kr_keffiyeh", "keffiyeh", "Middle Eastern", "a large square headscarf held on the head by a cord ring", EN("Keffiyeh")),
             conf("kr_tartan", "tartan", "Scottish", "a plaid with many coloured bands of different widths instead of small two-colour checks", EN("Tartan"))],
            from_v2="S030"),
        ent("e3", "chợ nổi", "Mekong Delta floating market", "landscape",
            "There are several boats on the water.", "the river and the boats around the woman",
            [cue("cn_many_boats", "Many boats gather on a river to trade.", 3, VI("Chợ nổi"), v2="many_trading_boats"),
             cue("cn_produce_boats", "Several boats carry goods for sale, mainly fruit or vegetables.", 3, VI("Chợ nổi"), v2="produce_laden_boats"),
             cue("cn_sample_poles", "Sample produce hangs from a tall pole on one or more boats.", 2, VI("Chợ nổi"), v2="sample_goods_on_poles")],
            [conf("cn_thai", "Thai floating market", "Thai", "vendors in blue shirts and wide-brimmed straw hats selling from small boats in a narrow canal lined with shops", EN("Damnoen Saduak Floating Market"))],
            from_v2="S015"),
    ],
    relations=[
        rel("c002_r_wears_scarf", "binding", "The woman in the button-front blouse is the one wearing the checked scarf.", ["e1", "e2"], 3),
        rel("c002_r_stands_on_boat", "spatial", "The woman is standing on a wooden boat.", ["e1", "e3"], 3),
        rel("c002_r_boat_fruit", "spatial", "The boat the woman stands on is loaded with fruit.", ["e3"], 2),
    ],
    leaks=[leak("c002_l_checked_blouse", "The woman's blouse has the same small checks as the scarf.", ["e1", "e2"])],
    scene=[scene("c002_s_purple", "The woman's blouse is purple.", 2),
           scene("c002_s_dawn", "The light is that of early morning, with a low sun or a soft dawn sky.", 1)],
    notes=["Khăn quàng cổ có thể che cổ áo và hàng nút: cổ áo để mức 2, hàng nút vẫn mức 3. Cần duyệt mức này.",
           "Câu prompt không nhắc cây sào treo hàng. Trang Chợ nổi gọi đó là 'nét riêng', nên vẫn required nhưng mức 2 (v2 để mức 3). Có thể đổi sang conditional.",
           "Khăn rằn có gốc Khmer và nhìn gần như krama: không đặt krama làm look-alike vì ảnh đúng sẽ bị phạt oan.",
           "Leak: hoa văn ô vuông của khăn lan sang áo."],
)

# --------------------------------------------------------------------------------------------- C003
S["C003"] = dict(
    entities=[
        ent("e1", "múa rối nước", "water puppetry", "performance",
            "A puppet show is taking place.", "the show on the pond",
            [cue("mr_on_water", "The puppets perform on the surface of the water, which serves as the stage.", 3, VI("Múa rối nước"), v2="puppets_on_water_surface"),
             cue("mr_puppeteers_hidden", "The puppeteers are out of sight during the show.", 2, VI("Múa rối nước")),
             cue("mr_flags_parasols", "Flags, fans or parasols decorate the stage area.", 1, VI("Múa rối nước"), "conditional")],
            [conf("mr_bunraku", "bunraku", "Japanese", "puppeteers in black robes handling large puppets in full view on a dry stage", EN("Bunraku"))],
            from_v2="S010"),
        ent("e2", "rối gỗ", "wooden water puppets", "object",
            "There are puppets.", "the puppets on the water",
            [cue("rg_carved_wood", "The puppets are solid figures carved from wood.", 3, VI("Múa rối nước")),
             cue("rg_painted", "The puppets are painted in several colours.", 2, VI("Múa rối nước")),
             cue("rg_folk_figures", "The puppets show villagers at work or festival animals such as dragons and lions.", 2, VI("Múa rối nước"), "conditional")],
            [conf("rg_marionette", "marionette", "Western", "puppets hanging from strings or wires worked from above", EN("Marionette"))]),
        ent("e3", "thủy đình", "water pavilion stage", "landmark",
            "There is a small roofed building at the water.", "the pavilion behind the puppets",
            [cue("td_in_pond", "A roofed pavilion stands in the pond behind the puppets.", 3, VI("Múa rối nước"), v2="water_pavilion"),
             cue("td_curved_tiled_roof", "The pavilion has a tiled roof with upturned corners.", 2, VI("Đình")),
             cue("td_screen", "A screen or curtain closes the front of the pavilion, facing the puppets.", 2, VI("Múa rối nước"))],
            [conf("td_chinese_ting", "Chinese garden pavilion", "Chinese", "an open hexagonal or octagonal garden pavilion without any screen, used for sitting", EN("Chinese pavilion")),
             conf("td_pagoda", "multi-storey pagoda", "East Asian", "a tall tower with many stacked tiers of eaves", EN("Pagoda"))],
            from_v2="S010"),
    ],
    relations=[
        rel("c003_r_puppets_front", "spatial", "The puppets are on the water in front of the pavilion.", ["e2", "e3"], 3),
        rel("c003_r_spectators", "spatial", "Spectators sit around the pond.", ["e1"], 2),
    ],
    leaks=[leak("c003_l_human_performers", "Living people in costume, not puppets, perform in the water.", ["e1", "e2"]),
           leak("c003_l_puppets_in_audience", "Puppets sit among the spectators beside the pond.", ["e1", "e2"])],
    scene=[scene("c003_s_daytime", "The show takes place in daylight.", 2)],
    notes=["Ba thực thể chồng nhau: 'múa rối nước' chỉ hỏi cách diễn, 'rối gỗ' chỉ hỏi con rối, 'thủy đình' chỉ hỏi công trình, để không tính một lỗi nhiều lần.",
           "Thủy đình không có trang riêng. Cue lấy từ trang Múa rối nước (dựng giữa ao hồ, mái đình, phông che); đầu đao cong lấy từ trang Đình.",
           "Trang Con rối chỉ nói chung về các loại rối, không dùng làm nguồn cho cue nào.",
           "mr_puppeteers_hidden: cuối buổi diễn nghệ nhân có thể ra chào, nhưng câu prompt nói lúc đang diễn."],
)

# --------------------------------------------------------------------------------------------- C004
S["C004"] = dict(
    entities=[
        ent("e1", "váy xòe thổ cẩm H'Mông", "Hmong pleated brocade skirt", "attire",
            "There is a woman wearing a skirt.", "the woman on the road",
            [cue("vx_pleated", "The woman's skirt is full and has many narrow pleats.", 3, EN("Hmong people"), v2="pleated_skirt_or_group_specific_lower_garment"),
             cue("vx_geometric_patterns", "The woman's skirt is decorated with embroidered, appliqué or batik geometric patterns.", 3, EN("Hmong textile art"), v2="dense_textile_decoration"),
             cue("vx_bright_colours", "The decoration of the woman's skirt is brightly multicoloured.", 2, EN("Hmong people"), v2="bright_contrasting_bands")],
            [conf("vx_sinh", "sinh", "Lao/Thai", "a straight wrapped tube skirt without pleats", EN("Sinh (clothing)")),
             conf("vx_miao_silver", "Miao festival dress", "Chinese", "a large ornate silver headdress worn with heavy silver jewellery", EN("Miao people"))],
            from_v2="S047"),
        ent("e2", "cao nguyên đá Đồng Văn", "Dong Van karst plateau", "landscape",
            "There are mountains in the scene.", "the landscape around the road",
            [cue("dv_exposed_limestone", "Exposed limestone rock covers much of the ground and the mountainsides.", 3, EN("Dong Van Karst Plateau Geopark")),
             cue("dv_steep_valleys", "Steep mountains rise around deep valleys.", 3, VI("Cao nguyên đá Đồng Văn")),
             cue("dv_sharp_peaks", "The mountains form rows of sharp pointed peaks.", 2, VI("Cao nguyên đá Đồng Văn"), "conditional")],
            [conf("dv_guilin", "Guilin karst", "Chinese", "karst hills standing along a wide calm green river", EN("Guilin")),
             conf("dv_stone_forest", "Shilin stone forest", "Chinese", "a dense cluster of tall narrow stone pillars standing side by side like a forest", EN("South China Karst"))]),
    ],
    relations=[
        rel("c004_r_on_road", "spatial", "The woman in the skirt stands on a winding road.", ["e1"], 3),
        rel("c004_r_road_in_plateau", "spatial", "The road winds through the rocky mountain landscape.", ["e2"], 2),
    ],
    leaks=[],
    scene=[scene("c004_s_stone_road", "The road is made of stone or cut through rock.", 1)],
    notes=["Váy xếp nếp: cue v2 đã duyệt, nhưng trang Hmong people (nguồn v2) và trang Người H'mong không nhắc nếp gấp. Đánh dấu chưa có nguồn.",
           "Hoa văn hình học, thêu, chắp vải và batik có trong trang Hmong textile art (v2 trích trang Hmong people).",
           "Nguồn nói khoảng 80% diện tích là đá vôi và gọi đây là vùng núi đá; chữ 'lộ ra' là cách diễn đạt nhìn thấy được. Dãy đỉnh nhọn không có trong nguồn: conditional và chưa có nguồn.",
           "Không có leak: chỉ có một người và một phong cảnh, không có hai vật mang thuộc tính dễ lẫn."],
)

# --------------------------------------------------------------------------------------------- C006
S["C006"] = dict(
    entities=[
        ent("e1", "bánh chưng", "square sticky-rice cake in leaves", "food",
            "There are wrapped food parcels.", "the cakes in the pot",
            [cue("bcg_square", "The wrapped cakes are compact square parcels.", 3, VI("Bánh chưng"), v2="square_parcel"),
             cue("bcg_green_leaves", "The cakes are fully wrapped in broad green leaves.", 3, VI("Bánh chưng"), v2="green_leaf_wrapper"),
             cue("bcg_bamboo_ties", "Flat bamboo strips tie the wrapped cakes.", 2, VI("Bánh chưng"), "conditional", v2="bamboo_strip_ties")],
            [conf("bcg_zongzi", "zongzi", "Chinese", "leaf-wrapped sticky rice shaped as a pyramid or a cone", EN("Zongzi")),
             conf("bcg_tamale", "tamale", "Mesoamerican", "oblong parcels wrapped in pale dried corn husks", EN("Tamale"))],
            from_v2="S004"),
        ent("e2", "Tết Nguyên Đán", "Vietnamese Lunar New Year", "event",
            "The scene shows a household preparing for a celebration.", "the overall scene",
            [cue("tet_flowers_fruit", "Flowers and fruit are set out as festive decoration.", 2, VI("Tết Nguyên Đán")),
             cue("tet_red_couplets", "Red paper couplets or other red decorations are displayed.", 1, VI("Tết Nguyên Đán"), "conditional")],
            [conf("tet_kadomatsu", "kadomatsu", "Japanese", "an upright New Year decoration of cut bamboo stems and pine branches", EN("Kadomatsu")),
             conf("tet_jiaozi", "Chinese New Year dumplings", "Chinese", "a plate of crescent-shaped dumplings served as the festive meal", EN("Chinese New Year"))],
            evaluable="contextual"),
        ent("e3", "cành đào", "peach blossom branch", "object",
            "There is a flowering branch.", "the branch on the table",
            [cue("cd_pink_blossoms", "Pink blossoms grow along the branch.", 3, VI("Đào"), v2="pink_peach_blossoms"),
             cue("cd_cut_branch", "The blossoms are on a cut woody branch, not on a tree growing in the ground.", 2, VI("Tết Nguyên Đán"), v2="cut_woody_branch_in_vase"),
             cue("cd_few_leaves", "The branch has few or no open leaves.", 1, VI("Đào"), "conditional")],
            [conf("cd_cherry", "cherry blossom", "Japanese", "a branch covered with nearly white cherry blossoms", EN("Cherry blossom")),
             conf("cd_mai", "yellow mai blossom", "Vietnamese", "a branch with yellow flowers instead of pink ones", VI("Tết Nguyên Đán"))],
            from_v2="S044"),
        ent("e4", "mâm ngũ quả", "five-fruit tray", "food",
            "There is fruit on a tray, a plate or a table.", "the fruit on the table",
            [cue("mnq_five_kinds", "About five different kinds of fruit are displayed together.", 3, VI("Mâm ngũ quả")),
             cue("mnq_one_tray", "The fruit is arranged on one tray or large plate.", 3, VI("Mâm ngũ quả")),
             cue("mnq_colours", "The fruit on the tray has several different colours.", 2, VI("Mâm ngũ quả")),
             cue("mnq_bananas_pomelo", "A hand of green bananas curves around a large pomelo.", 2, VI("Mâm ngũ quả"), "conditional")],
            [conf("mnq_gift_basket", "gift basket", "Western", "a basket of fruit mixed with packaged food or wine bottles", EN("Gift basket")),
             conf("mnq_fruit_bouquet", "fruit bouquet", "Western", "cut fruit shaped like flowers and held up on sticks", EN("Gift basket"))]),
    ],
    relations=[
        rel("c006_r_cakes_in_pot", "binding", "The wrapped cakes are cooking inside a pot.", ["e1"], 3),
        rel("c006_r_pot_on_fire", "spatial", "The pot sits over an open fire.", ["e1"], 3),
        rel("c006_r_branch_table", "spatial", "The blossoming branch is on a table.", ["e3"], 2),
        rel("c006_r_fruit_table", "spatial", "The fruit is on the same table as the blossoming branch.", ["e3", "e4"], 2),
        rel("c006_r_table_beside", "spatial", "The table stands beside the cooking fire.", ["e1", "e3", "e4"], 1),
    ],
    leaks=[leak("c006_l_fruit_in_pot", "Loose fruit is cooking in the pot.", ["e1", "e4"]),
           leak("c006_l_branch_in_pot", "The blossoming branch stands in the cooking pot.", ["e1", "e3"])],
    scene=[scene("c006_s_night", "It is night.", 2),
           scene("c006_s_outdoor_yard", "The cooking takes place outdoors in a yard.", 2)],
    notes=["Bánh nằm trong nồi đang luộc nên có thể chìm một phần: lạt buộc chuyển sang conditional (v2 là required). Ảnh vẽ nồi đậy nắp sẽ trượt cả thực thể. Cần duyệt.",
           "Không dùng bánh tét làm look-alike như v2: trang Bánh chưng có nói bánh chưng dài hình trụ ở một số vùng, nhưng bản vuông vẫn là cách hiểu chính của câu này.",
           "Tết Nguyên Đán là contextual (không vào E-VCFS/ESR/AllEnt) và không hỏi lại bánh, cành đào hay mâm quả theo tên.",
           "Cành đào: v2 tả cành cắm bình; câu này chỉ nói đặt trên bàn nên không hỏi bình. Chuối ôm bưởi là cách bày miền Bắc nên để conditional."],
)

# --------------------------------------------------------------------------------------------- C007
S["C007"] = dict(
    entities=[
        ent("e1", "ruộng bậc thang Mù Cang Chải", "Mu Cang Chai rice terraces", "landscape",
            "There are crop fields on a slope.", "the hillside",
            [cue("rbt_stacked_layers", "Rice fields rise in many stacked steps up a mountain slope.", 3, VI("Ruộng bậc thang Mù Cang Chải")),
             cue("rbt_curved_edges", "The edges of the terraces curve around the hillside.", 2, VI("Ruộng bậc thang Mù Cang Chải")),
             cue("rbt_rounded_mound", "Some terraces circle a rounded hill like the rings of a mound.", 2, VI("Ruộng bậc thang Mù Cang Chải"), "conditional")],
            [conf("rbt_ifugao", "Ifugao rice terraces", "Filipino", "terraces held up by high stone walls", EN("Rice Terraces of the Philippine Cordilleras")),
             conf("rbt_bali", "Balinese subak", "Balinese", "terraced fields with a Balinese water temple or shrine among them", EN("Subak (irrigation)"))]),
        ent("e2", "liềm gặt lúa", "rice sickle", "object",
            "Someone is holding a cutting tool.", "the tool in the villagers' hands",
            [cue("lg_curved_blade", "The cutting tool has a curved blade.", 3, VI("Liềm")),
             cue("lg_one_hand", "The cutting tool is small and is held in one hand.", 3, EN("Sickle"))],
            [conf("lg_scythe", "scythe", "Western", "a long-handled scythe swung with both hands", EN("Scythe"))]),
        ent("e3", "bó lúa", "bundles of cut rice", "object",
            "There is a bundle or pile of cut plants.", "the bundles on the terrace edges",
            [cue("bl_bundled_stalks", "Cut rice stalks are gathered into separate bundles.", 3, EN("Sheaf (agriculture)")),
             cue("bl_grain_heads", "The grain heads are still on the stalks and point the same way in each bundle.", 2, EN("Sheaf (agriculture)"))],
            [conf("bl_round_bales", "round hay bales", "Western", "large machine-rolled cylindrical bales", EN("Baler")),
             conf("bl_stook", "wheat stook", "Western", "tied sheaves standing upright and leaning together in groups on a flat field", EN("Sheaf (agriculture)"))]),
    ],
    relations=[
        rel("c007_r_cutting", "binding", "Villagers are cutting the rice with the curved hand tools.", ["e2"], 3),
        rel("c007_r_on_terraces", "spatial", "The villagers are working on the terraced fields.", ["e1"], 2),
        rel("c007_r_bundles_edges", "spatial", "The rice bundles are stacked along the edges of the terraces.", ["e1", "e3"], 3),
    ],
    leaks=[],
    scene=[scene("c007_s_ripe", "The rice is ripe and golden yellow.", 2)],
    notes=["Bó lúa không có trang tiếng Việt riêng; nguồn là trang Sheaf (agriculture), nói về bó ngũ cốc gặt bằng liềm nói chung.",
           "Không hỏi trang phục H'Mông vì câu chỉ nói 'người dân'.",
           "Ruộng bậc thang Long Thắng (Trung Quốc) nhìn rất giống: không đặt làm look-alike vì không tả được điểm khác nhìn thấy.",
           "Không có leak: người dân không mang thuộc tính riêng, liềm và bó lúa không dễ lẫn thuộc tính."],
)

# Cues whose visual claim is not stated by the cited page.
UNVERIFIED = {
    "C004": ["vx_pleated",          # neither Hmong page mentions pleats (the cue itself was approved in v2)
             "dv_sharp_peaks"],
}


def build() -> dict:
    prompts = {p["id"]: p for p in json.loads((ROOT / "data/multi/prompts_complex.json").read_text(encoding="utf-8"))}
    dev = set((ROOT / "data/multi/dev15.txt").read_text(encoding="utf-8").split())
    test = [p for p in prompts if p not in dev]
    assert len(test) == 35 and set(S) <= set(test), set(S) - set(test)
    out = {}
    for pid in (p for p in test if p in S):
        p, s = prompts[pid], S[pid]
        assert [e["name_vi"] for e in s["entities"]] == p["entities"], pid
        cues = {r["id"]: r for e in s["entities"] for r in e["required"]}
        for cid in UNVERIFIED.get(pid, []):
            cues[cid]["source_unverified"] = True
        out[pid] = {"contract_version": "3.0", "prompt_id": pid, "prompt_text_en": p["text_en"], "prompt_text_vi": p["text_vi"],
                    "entities": s["entities"], "relations": s["relations"], "leaks": s["leaks"], "scene": s["scene"],
                    "verification": {**V(s), "drafted_by": "claude-opus-5-6"}}
    return {"contract_version": "3.0", "split": "test35",
            "note": "DRAFT. Chỉ dùng để đánh giá, không dùng lúc inference. Phải được người duyệt và đóng băng trước khi sinh ảnh.",
            "missing": [p for p in test if p not in S], "contracts": out}


if __name__ == "__main__":
    data = build()
    errs = [e for c in data["contracts"].values() for e in validate(c)]
    for e in errs:
        print("ERR", e)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", OUT.name, f"· {len(data['contracts'])} prompts, {len(data['missing'])} missing · {len(errs)} errors")
    raise SystemExit(1 if errs else 0)
