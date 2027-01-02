"""Draft contract v3 for the 35 complex prompts outside dev15.

    python -X utf8 scripts/build_contracts_v3_test35.py      # -> data/multi/contracts_v3_test35_draft.json

Same schema, helpers and rules as scripts/build_contracts_v3.py (docs/contract_v3.md). The page list for the Curator
(data/multi/wiki_pages_test35.json) was fixed by entity name before the first contract here was written.
No reference photo and no generated image was opened while writing. Every cited page was opened; a cue whose page does not
state the visual claim is listed in UNVERIFIED. source = "prompt" means the prompt sentence itself states the cue.
Prompts not written yet are printed as missing.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from build_contracts_v3 import EN, K_CHANGSHAN, K_KIMONO, K_QIPAO, VI, V, conf, cue, ent, leak, rel, scene  # noqa: E402
from savier_m.contracts import validate  # noqa: E402

OUT = ROOT / "data/multi/contracts_v3_test35_draft.json"
P = "prompt"      # the cue is stated by the prompt sentence itself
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
             cue("kr_on_head_or_neck", "The scarf is wrapped over the woman's head or draped around her neck.", 1, VI("Khăn rằn"), v2="worn_on_head_or_neck"),
             cue("kr_long_rectangle", "The scarf is a long narrow rectangle with two loose ends.", 2, VI("Khăn rằn"), "conditional", v2="long_rectangular_scarf")],
            [conf("kr_keffiyeh", "keffiyeh", "Middle Eastern", "a large square headscarf held on the head by a cord ring", EN("Keffiyeh")),
             conf("kr_tartan", "tartan", "Scottish", "a plaid with many coloured bands of different widths instead of small two-colour checks", EN("Tartan"))],
            from_v2="S030"),
        ent("e3", "chợ nổi", "Mekong Delta floating market", "landscape",
            "There are several boats on the water.", "the river and the boats around the woman",
            [cue("cn_many_boats", "Many boats gather on a river to trade.", 3, VI("Chợ nổi"), v2="many_trading_boats"),
             cue("cn_produce_boats", "Several boats carry goods for sale, mainly fruit or vegetables.", 3, VI("Chợ nổi"), v2="produce_laden_boats"),
             cue("cn_sample_poles", "Sample produce hangs from a tall pole on one or more boats.", 2, VI("Chợ nổi"), "conditional", v2="sample_goods_on_poles")],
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
           "Cây sào treo hàng là conditional (người duyệt chốt 2027-01-02): câu prompt không nhắc, thiếu nó vẫn nhận ra chợ nổi.",
           "kr_on_head_or_neck gần trùng câu presence nên để mức 1 (người duyệt chốt 2027-01-02).",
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
            [cue("vx_pleated", "The woman's skirt is full and has many narrow pleats.", 3, P, v2="pleated_skirt_or_group_specific_lower_garment"),
             cue("vx_geometric_patterns", "The woman's skirt is decorated with embroidered, appliqué or batik geometric patterns.", 3, EN("Hmong textile art"), v2="dense_textile_decoration"),
             cue("vx_bright_colours", "The decoration of the woman's skirt is brightly multicoloured.", 2, EN("Hmong people"), v2="bright_contrasting_bands")],
            [conf("vx_sinh", "sinh", "Lao/Thai", "a straight wrapped tube skirt without pleats", EN("Sinh (clothing)")),
             conf("vx_miao_silver", "Miao festival dress", "Chinese", "a large ornate silver headdress worn with heavy silver jewellery", EN("Miao people"))],
            from_v2="S047"),
        ent("e2", "cao nguyên đá Đồng Văn", "Dong Van karst plateau", "landscape",
            "There are mountains in the scene.", "the landscape around the road",
            [cue("dv_exposed_limestone", "Exposed limestone rock covers much of the ground and the mountainsides.", 3, EN("Dong Van Karst Plateau Geopark")),
             cue("dv_steep_valleys", "Steep mountains rise around deep valleys.", 3, VI("Cao nguyên đá Đồng Văn"))],
            [conf("dv_guilin", "Guilin karst", "Chinese", "karst hills standing along a wide calm green river", EN("Guilin")),
             conf("dv_stone_forest", "Shilin stone forest", "Chinese", "a dense cluster of tall narrow stone pillars standing side by side like a forest", EN("South China Karst"))]),
    ],
    relations=[
        rel("c004_r_on_road", "spatial", "The woman in the skirt stands on a winding road.", ["e1"], 3),
        rel("c004_r_road_in_plateau", "spatial", "The road winds through the rocky mountain landscape.", ["e2"], 2),
    ],
    leaks=[],
    scene=[scene("c004_s_stone_road", "The road is made of stone or cut through rock.", 1)],
    notes=["Váy xếp nếp: nguồn là chính câu prompt ('pleated'), vì hai trang về người H'mong không nhắc nếp gấp (người duyệt chốt 2027-01-02).",
           "Hoa văn hình học, thêu, chắp vải và batik có trong trang Hmong textile art (v2 trích trang Hmong people).",
           "Nguồn nói khoảng 80% diện tích là đá vôi và gọi đây là vùng núi đá; chữ 'lộ ra' là cách diễn đạt nhìn thấy được.",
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
    notes=["Bánh nằm trong nồi đang luộc nên có thể chìm một phần: lạt buộc chuyển sang conditional (v2 là required).",
           "Câu prompt viết lại 2027-01-02: nồi mở nắp ('uncovered'), nên bánh phải nhìn thấy được. Cue không đổi.",
           "Nồi đậy nắp, không thấy bánh: bánh chưng 0 điểm, áp dụng như nhau cho mọi nhánh (người duyệt chốt 2027-01-02).",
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

# --------------------------------------------------------------------------------------------- C009
S["C009"] = dict(
    entities=[
        ent("e1", "cốm", "green young rice flakes", "food",
            "There are loose grains or flakes of food.", "the food being wrapped",
            [cue("cm_flat_flakes", "The food being wrapped is made of small flattened grains.", 3, VI("Cốm"), v2="flattened_green_rice"),
             cue("cm_green", "The flattened grains are green.", 3, P, v2="flattened_green_rice")],
            [conf("cm_lo_mai_gai", "lo mai gai", "Chinese", "a leaf parcel holding a ball of cooked sticky rice with meat", EN("Lo mai gai")),
             conf("cm_mochi", "mochi", "Japanese", "a smooth white lump of pounded rice dough", EN("Mochi"))],
            from_v2="S029"),
        ent("e2", "gói lá sen", "lotus leaf wrapper", "object",
            "There is a large leaf used as a wrapper.", "the leaf in the worker's hands",
            [cue("gls_around_flakes", "The leaf is being folded around the green rice flakes.", 3, P, v2="lotus_leaf_wrapper"),
             cue("gls_round_leaf", "The leaf is broad and round, with veins spreading out from its centre.", 3, EN("Nelumbo nucifera"))],
            [conf("gls_zongzi", "zongzi", "Chinese", "a tight pyramid-shaped or cone-shaped parcel made of narrow leaves", EN("Zongzi")),
             conf("gls_tamale", "tamale", "Mesoamerican", "a parcel wrapped in a pale dried corn husk", EN("Tamale"))],
            from_v2="S029"),
        ent("e3", "cối đá chày gỗ", "stone mortar and wooden pestle", "object",
            "There is a mortar.", "the mortar beside the worker",
            [cue("cdcg_stone_mortar", "The mortar is made of stone.", 3, P),
             cue("cdcg_wooden_pestle", "There is a wooden pestle with the mortar.", 3, P),
             cue("cdcg_stick_pestle", "The pestle is a long heavy stick.", 2, VI("Chày cối"), "conditional")],
            [conf("cdcg_molcajete", "molcajete", "Mexican", "a small round bowl of rough volcanic rock standing on three short legs", EN("Molcajete")),
             conf("cdcg_usu_kine", "usu and kine", "Japanese", "a large wooden mallet swung to pound white rice dough", EN("Mochi"))]),
        ent("e4", "rơm nếp", "rice straw", "object",
            "There is a string or strand used for tying.", "the tie around the leaf parcel",
            [cue("rn_straw_strand", "The leaf parcel is tied with strands of rice straw.", 3, P, v2="straw_tie"),
             cue("rn_dry_stalks", "The tying strands are thin dry plant stalks.", 2, VI("Rơm"))],
            [], from_v2="S029"),
    ],
    relations=[
        rel("c009_r_worker_wraps", "binding", "The worker is the one wrapping the rice flakes in the leaf.", ["e1", "e2"], 3),
        rel("c009_r_mortar_beside", "spatial", "The mortar and the pestle are beside the worker.", ["e3"], 2),
    ],
    leaks=[leak("c009_l_stone_pestle", "The pestle is made of stone like the mortar.", ["e3"]),
           leak("c009_l_wrapped_in_straw", "The rice flakes are wrapped in straw instead of a leaf.", ["e1", "e2", "e4"])],
    scene=[],
    notes=["Lá sen và rơm không có trang cốm nào tả kỹ hình dáng: dáng lá sen lấy từ trang Nelumbo nucifera, rơm lấy từ trang Rơm.",
           "Không đặt look-alike cho rơm nếp: chưa thấy vật dễ nhầm nào nhận ra được bằng mắt.",
           "gls_round_leaf hỏi lá tròn, gân tỏa từ tâm. Lá đã gấp có thể khó thấy tâm lá: cần duyệt mức 3."],
)

# --------------------------------------------------------------------------------------------- C011
S["C011"] = dict(
    entities=[
        ent("e1", "đờn ca tài tử", "southern Vietnamese amateur chamber music", "performance",
            "Several people are making music together.", "the group of musicians",
            [cue("dctt_singer", "At least one person in the group is singing.", 3, P),
             cue("dctt_two_instruments", "At least two different kinds of string instruments are played in the group.", 3, P),
             cue("dctt_everyday_clothes", "The musicians wear ordinary everyday clothes, not stage costumes.", 2, VI("Đờn ca tài tử Nam Bộ"), "conditional")],
            [conf("dctt_gamelan", "gamelan", "Indonesian", "players seated behind metal-keyed instruments and sets of gongs", EN("Gamelan")),
             conf("dctt_gagaku", "gagaku", "Japanese", "musicians in Japanese court robes playing mouth organs", EN("Gagaku"))]),
        ent("e2", "đàn kìm", "moon lute", "instrument",
            "Someone is plucking a string instrument.", "the plucked lute",
            [cue("dk_round_body", "The plucked lute has a flat round body shaped like a full moon.", 3, VI("Đàn nguyệt")),
             cue("dk_long_neck", "The plucked lute has a long slender neck.", 3, VI("Đàn nguyệt")),
             cue("dk_two_strings", "The plucked lute has two strings.", 2, VI("Đàn nguyệt"), "conditional")],
            [conf("dk_pipa", "pipa", "Chinese", "a pear-shaped lute held upright on the lap", EN("Pipa")),
             conf("dk_guitar", "guitar", "Western", "a guitar with a waisted body and six strings", EN("Guitar"))]),
        ent("e3", "đàn cò", "two-string fiddle", "instrument",
            "Someone is playing a string instrument with a bow.", "the bowed fiddle",
            [cue("dco_small_body", "The bowed fiddle has a small sound body at the bottom end of a thin straight neck.", 3, VI("Đàn nhị")),
             cue("dco_upright", "The bowed fiddle is held upright, not under the chin.", 3, VI("Đàn nhị")),
             cue("dco_two_strings", "The bowed fiddle has two strings.", 2, P, "conditional")],
            [conf("dco_violin", "violin", "Western", "a violin with an hourglass-shaped body", EN("Violin")),
             conf("dco_morin_khuur", "morin khuur", "Mongolian", "a bowed fiddle with a carved horse's head at the top of the neck", EN("Morin khuur"))]),
        ent("e4", "vườn cây trái miệt vườn", "Mekong Delta fruit orchard", "landscape",
            "There are trees around the group.", "the trees and water around the musicians",
            [cue("vct_fruit", "Fruit is visible on the trees.", 2, P),
             cue("vct_canal", "A canal or narrow waterway runs beside the trees.", 3, P)],
            [conf("vct_grid_orchard", "temperate orchard", "Western", "trees planted in a regular grid on an open mown lawn", EN("Orchard"))]),
    ],
    relations=[
        rel("c011_r_different_players", "binding", "The plucked lute and the bowed fiddle are played by two different musicians.", ["e2", "e3"], 3),
        rel("c011_r_under_canopy", "spatial", "The musicians are under the canopy of the trees.", ["e1", "e4"], 2),
    ],
    leaks=[leak("c011_l_lute_bowed", "The round-bodied lute is played with a bow.", ["e2", "e3"]),
           leak("c011_l_fiddle_round_body", "The bowed fiddle has the large flat round body of the lute.", ["e2", "e3"])],
    scene=[],
    notes=["Đàn kìm = đàn nguyệt, đàn cò = đàn nhị (dùng trang theo tên đó).",
           "Không đặt erhu, yueqin hay Jiangnan sizhu làm look-alike: nhìn gần như nhạc cụ đúng nên sẽ phạt oan.",
           "Số dây khó đếm trong ảnh: để conditional dù câu prompt có nói 'two-string'.",
           "Tư thế cầm đứng suy từ chi tiết cần đàn thẳng đứng, gốc cắm vào bầu đàn trong trang Đàn nhị."],
)

# --------------------------------------------------------------------------------------------- C014
S["C014"] = dict(
    entities=[
        ent("e1", "áo dài", "ao dai", "attire",
            "There is a girl or young woman wearing a garment.", "the schoolgirl",
            [cue("ad14_side_slits", "The girl's tunic is split at both sides from about the waist into a front panel and a back panel.", 3, VI("Áo dài"), v2="side_slits_at_hips"),
             cue("ad14_trousers", "The girl wears long trousers under the tunic.", 3, VI("Áo dài"), v2="worn_over_trousers"),
             cue("ad14_long_panels", "The panels of the girl's tunic reach below the knees.", 2, VI("Áo dài"), v2="long_front_back_panels"),
             cue("ad14_fitted_bodice", "The girl's tunic has a fitted upper part with long sleeves.", 2, VI("Áo dài"), "conditional", v2="fitted_long_sleeved_bodice")],
            [K_QIPAO,
             conf("ad14_sailor_uniform", "sailor school uniform", "Japanese", "a school uniform with a wide flap sailor collar", EN("Sailor suit"))],
            from_v2="S001"),
        ent("e2", "xe đạp", "bicycle", "vehicle",
            "There is a two-wheeled vehicle.", "the vehicle beside the girl",
            [cue("xd_pedals", "The two-wheeled vehicle has pedals.", 3, VI("Xe đạp")),
             cue("xd_spoked_wheels", "The two-wheeled vehicle has thin wheels with spokes.", 2, VI("Xe đạp"))],
            [conf("xd_scooter", "motor scooter", "generic", "a motor scooter with a step-through frame and a platform for the feet", EN("Scooter (motorcycle)"))]),
        ent("e3", "hàng cây phượng", "row of flame trees", "landscape",
            "There are trees.", "the trees above the girl",
            [cue("pv_red_flowers", "The trees carry many bright red or orange-red flowers.", 3, VI("Phượng vĩ")),
             cue("pv_row", "Several of these trees stand in a row.", 2, P),
             cue("pv_wide_canopy", "The trees have wide, spreading, dense canopies.", 2, VI("Phượng vĩ"), "conditional")],
            [conf("pv_cherry", "cherry blossom", "Japanese", "trees covered with white or pale pink cherry blossoms", EN("Cherry blossom")),
             conf("pv_jacaranda", "jacaranda", "South American", "trees covered with blue or purple-blue flowers", EN("Jacaranda"))]),
    ],
    relations=[
        rel("c014_r_walks_bicycle", "binding", "The girl in the tunic is walking and pushing the bicycle, not riding it.", ["e1", "e2"], 3),
        rel("c014_r_under_trees", "spatial", "The girl is under the row of trees.", ["e1", "e3"], 2),
    ],
    leaks=[leak("c014_l_red_tunic", "The girl's tunic is red or has red flowers like those on the trees.", ["e1", "e3"])],
    scene=[scene("c014_s_white_tunic", "The girl's tunic is white.", 2),
           scene("c014_s_shade", "The trees cast shade on the path.", 1)],
    notes=["Câu prompt không nói cây đang nở hoa, nhưng không có hoa đỏ thì khó nhận ra cây phượng: pv_red_flowers vẫn required mức 3. Cần duyệt.",
           "Màu trắng của áo để ở scene, như cách làm với màu áo ở C002.",
           "Leak: màu đỏ của hoa lan sang áo."],
)

# --------------------------------------------------------------------------------------------- C015
S["C015"] = dict(
    entities=[
        ent("e1", "lễ ăn hỏi", "betrothal ceremony", "event",
            "Several people are taking part in a formal occasion.", "the procession",
            [cue("lah15_procession", "Several people walk one behind another in a line.", 3, P),
             cue("lah15_formal_bearers", "The people in the line wear formal traditional clothes, such as red tunics.", 2, VI("Lễ ăn hỏi"), "conditional")],
            [conf("lah15_white_wedding", "white wedding", "Western", "a bride in a white wedding gown", EN("White wedding"))],
            evaluable="contextual", from_v2="S036"),
        ent("e2", "tráp sơn đỏ trầu cau", "red lacquered trays of betel and areca", "object",
            "Someone is carrying a tray, a box or a round container.", "the trays in the bearers' hands",
            [cue("tsd_red_lacquer", "The carried trays or boxes are red and have a glossy lacquered surface.", 3, P),
             cue("tsd_betel_areca", "Green betel leaves and areca nuts are on at least one tray.", 3, P, v2="betel_areca_offering"),
             cue("tsd_several", "Several similar trays or boxes are carried.", 2, P, v2="multiple_red_gift_trays")],
            [conf("tsd_gift_basket", "gift basket", "Western", "baskets of packaged gifts wrapped with ribbons", EN("Gift basket"))],
            from_v2="S036"),
        ent("e3", "bánh phu thê", "husband-and-wife cakes", "food",
            "There are small cakes or small food parcels.", "the cakes on the trays",
            [cue("bpt_wrapped", "The small cakes are individually wrapped in leaves or in small red boxes.", 3, VI("Bánh phu thê")),
             cue("bpt_on_tray", "The small cakes are arranged on one of the trays.", 2, P),
             cue("bpt_translucent_yellow", "An unwrapped cake is translucent yellow with thin coconut shreds inside.", 2, VI("Bánh phu thê"), "conditional")],
            [conf("bpt_wedding_cake", "wedding cake", "Western", "a tall tiered cake covered with white icing", EN("Wedding cake"))]),
    ],
    relations=[
        rel("c015_r_bearers_carry", "binding", "The people walking in the line are the ones carrying the trays.", ["e1", "e2"], 3),
        rel("c015_r_courtyard", "spatial", "The line of people crosses a brick-paved courtyard.", ["e1"], 2),
    ],
    leaks=[leak("c015_l_betel_worn", "Betel leaves or areca nuts decorate the bearers' clothes or heads.", ["e1", "e2"]),
           leak("c015_l_red_cakes", "The cakes themselves are red and glossy like the lacquered trays.", ["e2", "e3"])],
    scene=[],
    notes=["Lễ ăn hỏi là contextual (sự kiện), không vào điểm theo thực thể. Tráp và bánh được chấm trực tiếp.",
           "Trầu cau: v2 để conditional, ở đây câu prompt nói rõ nên là required.",
           "Bánh trên tráp thường còn gói: màu vàng trong để conditional.",
           "Trang Lễ ăn hỏi cũng cho phép mâm đồng phủ vải đỏ, nhưng câu prompt nói tráp sơn đỏ nên theo câu prompt.",
           "Không dùng lễ yuino của Nhật làm look-alike: không có trang Wikipedia để dẫn."],
)

# --------------------------------------------------------------------------------------------- C016
S["C016"] = dict(
    entities=[
        ent("e1", "hát bội", "hat boi classical opera", "performance",
            "People are performing in front of others or on a stage.", "the actors",
            [cue("hb_headdress", "The actors wear large theatrical headdresses.", 3, P),
             cue("hb_long_beard", "At least one actor wears a long beard.", 3, P),
             cue("hb_embroidered", "The actors wear colourful embroidered costumes.", 2, VI("Tuồng"))],
            [conf("hb_noh", "noh", "Japanese", "actors wearing carved masks over their faces", EN("Noh")),
             conf("hb_kabuki", "kabuki", "Japanese", "actors on a long walkway that runs from the stage through the audience", EN("Kabuki"))]),
        ent("e2", "vẽ mặt tuồng", "tuong face painting", "attire",
            "There is a person whose face is visible.", "the actors' faces",
            [cue("vmt_painted", "The actors' faces are covered with thick theatrical paint.", 3, P),
             cue("vmt_colours", "The face paint uses strong colours such as red, white, black or blue.", 3, VI("Tuồng"))],
            [conf("vmt_geisha", "geisha makeup", "Japanese", "a face painted all white, without any other painted pattern", EN("Geisha"))]),
        ent("e3", "đình làng", "village communal house", "landmark",
            "There is a building.", "the building around or behind the stage",
            [cue("dl_tiled_roof", "The building has a large tiled roof with upturned corners.", 3, VI("Đình"), v2="large_low_communal_hall"),
             cue("dl_wooden_columns", "Thick round wooden columns support the building.", 2, VI("Đình"), v2="timber_columns_and_tiled_roof"),
             cue("dl_ridge_dragons", "Two dragons decorate the ridge of the roof.", 1, VI("Đình"), "conditional")],
            [conf("dl_shinto", "Shinto shrine", "Japanese", "a Shinto shrine with a torii gate", EN("Shinto shrine")),
             conf("dl_pagoda", "multi-storey pagoda", "East Asian", "a tall tower with many stacked tiers of eaves", EN("Pagoda"))],
            from_v2="S034"),
        ent("e4", "trống chầu", "praise drum", "instrument",
            "There is a drum.", "the drum beside the stage",
            [cue("tch_barrel", "The drum is a large barrel-shaped wooden drum.", 3, VI("Trống cái")),
             cue("tch_sticks", "The drum is played with sticks.", 2, VI("Trống cái"), "conditional")],
            [conf("tch_drum_kit", "drum kit", "Western", "a set of several drums with metal cymbals", EN("Drum kit"))]),
    ],
    relations=[
        rel("c016_r_painted_actors", "binding", "The actors with painted faces are the same people who wear the headdresses.", ["e1", "e2"], 3),
        rel("c016_r_on_stage", "spatial", "The actors perform on a stage.", ["e1"], 2),
        rel("c016_r_drum_side", "spatial", "The drum stands at the side of the stage.", ["e1", "e4"], 2),
    ],
    leaks=[leak("c016_l_audience_painted", "Spectators or the drummer have painted faces like the actors.", ["e1", "e2"]),
           leak("c016_l_drum_face", "A painted actor's face appears on the drum.", ["e2", "e4"])],
    scene=[scene("c016_s_night", "The performance takes place at night.", 2)],
    notes=["Không đặt kinh kịch làm look-alike: trang Tuồng nói hóa trang 'khá giống kinh kịch', chỉ khác đường nét, nên câu hỏi mô tả mặt vẽ sẽ phạt oan ảnh đúng.",
           "Trang Trống chầu chỉ là trang định hướng; nó nói trống chầu trong hát bội là trống cái, nên dùng trang Trống cái.",
           "hb_* chỉ hỏi phục trang và mũ, vmt_* chỉ hỏi mặt vẽ, để không tính một lỗi hai lần.",
           "Ảnh chụp trong đình có thể không thấy mái: cần duyệt mức của dl_tiled_roof."],
)

# --------------------------------------------------------------------------------------------- C017
S["C017"] = dict(
    entities=[
        ent("e1", "mì Quảng", "mi Quang noodles", "food",
            "There is a bowl of food.", "the bowl on the table",
            [cue("mq_yellow_flat", "The bowl holds wide flat yellow noodles.", 3, VI("Mì Quảng")),
             cue("mq_little_broth", "There is only a little broth, so the noodles are not submerged.", 3, VI("Mì Quảng")),
             cue("mq_shrimp_pork", "Shrimp and pieces of pork lie on the noodles.", 3, P),
             cue("mq_herbs_peanuts", "Fresh herbs and roasted peanuts are on the noodles.", 2, VI("Mì Quảng"), "conditional")],
            [conf("mq_khao_soi", "khao soi", "Thai", "noodles in a creamy curry soup topped with crisp deep-fried noodles", EN("Khao soi")),
             conf("mq_ramen", "ramen", "Japanese", "noodles in a full bowl of soup with sheets of dark seaweed", EN("Ramen"))]),
        ent("e2", "bánh tráng mè", "sesame rice cracker", "food",
            "There is a cracker or another flat crisp piece of food.", "the cracker with the bowl",
            [cue("btm_sesame", "Sesame seeds are visible on the cracker.", 3, P),
             cue("btm_thin", "The cracker is a thin crisp sheet or a broken piece of one.", 3, VI("Bánh tráng"))],
            [conf("btm_senbei", "senbei", "Japanese", "a cracker wrapped in a strip of dark seaweed", EN("Senbei"))]),
        ent("e3", "quán ăn bình dân", "modest street eatery", "landmark",
            "The setting is a place to eat.", "the surroundings of the table",
            [cue("qa_plastic_table", "The table is made of plastic.", 3, P),
             cue("qa_plain", "The eatery is simple and plain, next to the street.", 2, P),
             cue("qa_low_stools", "There are small plastic stools at the table.", 2, VI("Quán cà phê vỉa hè"), "conditional", v2="low_plastic_stools")],
            [conf("qa_diner", "diner", "American", "a diner with upholstered booths and a long counter", EN("Diner"))],
            from_v2="S037"),
    ],
    relations=[
        rel("c017_r_bowl_on_table", "spatial", "The bowl of noodles is on the plastic table.", ["e1", "e3"], 3),
        rel("c017_r_cracker_with_bowl", "spatial", "The cracker is in the bowl or right next to it.", ["e1", "e2"], 2),
    ],
    leaks=[leak("c017_l_shrimp_cracker", "Whole shrimp are baked into the cracker.", ["e1", "e2"])],
    scene=[],
    notes=["Quán ăn bình dân không có trang riêng: bàn nhựa và vẻ bình dân lấy từ câu prompt, ghế nhựa lấy từ trang Quán cà phê vỉa hè.",
           "Ảnh cận cảnh tô mì có thể không thấy ghế và quán: ghế để conditional.",
           "Trang Mì Quảng gọi nước dùng là 'rất cô đặc và ít nước'."],
)

# --------------------------------------------------------------------------------------------- C018
S["C018"] = dict(
    entities=[
        ent("e1", "đồi chè", "tea hills", "landscape",
            "There are green plants growing on the land.", "the hills around the woman",
            [cue("dc_low_bushes", "The land is covered with low, dense, trimmed green bushes.", 3, VI("Trà (thực vật)")),
             cue("dc_hills", "The bushes grow over rounded hills or slopes.", 3, P)],
            [conf("dc_vineyard", "vineyard", "Western", "grapevines trained along trellises", EN("Vineyard")),
             conf("dc_rice_terraces", "rice terraces", "generic", "stepped flooded rice fields instead of bushes", VI("Ruộng bậc thang"))]),
        ent("e2", "hái chè", "tea picking", "practice",
            "A person is standing among the plants.", "the woman's hands",
            [cue("hc_by_hand", "The woman's hands are picking leaves from the bushes.", 3, P),
             cue("hc_young_shoots", "The leaves being picked are young shoots at the top of the bush.", 2, VI("Trà (thực vật)"), "conditional")],
            [conf("hc_sickle", "harvesting with a sickle", "generic", "a person cutting plants with a curved blade", EN("Sickle"))]),
        ent("e3", "sọt tre", "bamboo back basket", "object",
            "There is a basket or a bag.", "the basket on the woman's back",
            [cue("st_woven_bamboo", "The basket is woven from bamboo strips.", 3, P),
             cue("st_tea_buds", "The basket is full of green tea leaves.", 3, P),
             cue("st_cylinder", "The basket is tall and roughly cylindrical.", 2, VI("Gùi"), "conditional")],
            [conf("st_backpack", "backpack", "generic", "a fabric backpack", EN("Backpack"))]),
        ent("e4", "trang phục truyền thống H'Mông", "traditional Hmong dress", "attire",
            "There is a woman wearing clothes.", "the woman picking tea",
            [cue("hm_geometric", "The woman's clothes carry embroidered, appliqué or batik geometric patterns.", 3, EN("Hmong textile art"), v2="dense_textile_decoration"),
             cue("hm_bright_bands", "Brightly coloured bands stand out on the woman's clothes.", 2, EN("Hmong people"), v2="bright_contrasting_bands"),
             cue("hm_pleated_skirt", "The woman wears a full skirt with many narrow pleats.", 2, EN("Hmong people"), "conditional", v2="pleated_skirt_or_group_specific_lower_garment")],
            [conf("hm_sinh", "sinh", "Lao/Thai", "a straight wrapped tube skirt without pleats", EN("Sinh (clothing)")),
             conf("hm_miao_silver", "Miao festival dress", "Chinese", "a large ornate silver headdress worn with heavy silver jewellery", EN("Miao people"))],
            from_v2="S047"),
    ],
    relations=[
        rel("c018_r_same_woman", "binding", "The woman in the patterned clothes is the one picking the leaves.", ["e2", "e4"], 3),
        rel("c018_r_basket_on_back", "binding", "The woman carries the basket on her back.", ["e3", "e4"], 3),
    ],
    leaks=[leak("c018_l_patterned_basket", "The basket is covered with the same embroidered patterns as the woman's clothes.", ["e3", "e4"])],
    scene=[],
    notes=["Váy xếp nếp: ở C004 chữ 'pleated' có trong câu prompt, ở đây thì không. Trang nguồn không nhắc nếp gấp nên để conditional và ghi chưa có nguồn (váy cũng có thể bị bụi chè che).",
           "Hái chè không có trang riêng: hái tay lấy từ câu prompt, búp non lấy từ trang Trà (thực vật).",
           "Leak: hoa văn thổ cẩm lan sang sọt."],
)

# --------------------------------------------------------------------------------------------- C020
S["C020"] = dict(
    entities=[
        ent("e1", "bánh tét", "cylindrical sticky-rice cake", "food",
            "There are wrapped food parcels.", "the cakes in and beside the pot",
            [cue("btt_cylinder", "The wrapped cakes are thick cylindrical logs.", 3, VI("Bánh tét"), v2="cylindrical_log"),
             cue("btt_banana_leaf", "The cakes are wrapped in green banana leaves.", 3, P, v2="cylindrical_log"),
             cue("btt_round_slices", "The cut cake forms thick round slices.", 3, EN("Bánh tét"), v2="wheel_shaped_slices"),
             cue("btt_ties", "Strings are tied around the wrapped cakes.", 2, VI("Bánh tét"), "conditional")],
            [conf("btt_banh_chung", "bánh chưng", "Vietnamese (north)", "square leaf-wrapped cakes instead of cylindrical ones", VI("Bánh chưng")),
             conf("btt_zongzi", "zongzi", "Chinese", "leaf-wrapped sticky rice shaped as a pyramid or a cone", EN("Zongzi"))],
            from_v2="S028"),
        ent("e2", "nhân đậu xanh thịt mỡ", "mung bean and fatty pork filling", "food",
            "The inside of a cut piece of food is visible.", "the cut face of the sliced cake",
            [cue("nd_mung_bean", "A yellow layer of mung bean paste is visible in the cut cake.", 3, P, v2="sticky_rice_with_mung_bean_filling"),
             cue("nd_fatty_pork", "A piece of pork with pale fat is visible in the filling.", 3, P),
             cue("nd_centre", "Sticky rice surrounds the filling, which sits in the centre of the slice.", 2, VI("Bánh tét"), v2="sticky_rice_with_mung_bean_filling")],
            [conf("nd_makizushi", "makizushi", "Japanese", "rice rolls wrapped in dark seaweed", EN("Makizushi"))],
            from_v2="S028"),
    ],
    relations=[
        rel("c020_r_cakes_in_pot", "binding", "Whole wrapped cakes are boiling inside a pot.", ["e1"], 3),
        rel("c020_r_pot_on_fire", "spatial", "The pot sits over a wood fire.", ["e1"], 3),
        rel("c020_r_slices_beside", "spatial", "The sliced cake is beside the pot.", ["e1", "e2"], 2),
    ],
    leaks=[leak("c020_l_filling_outside", "Mung bean paste or pork covers the outside of the whole wrapped cakes.", ["e1", "e2"]),
           leak("c020_l_slices_in_pot", "Unwrapped slices of cake are boiling in the pot.", ["e1", "e2"])],
    scene=[],
    notes=["Khác C006: có một đòn đã cắt nằm ngoài nồi, nên nồi đậy nắp không làm mất cả thực thể; chỉ trượt quan hệ 'bánh ở trong nồi'.",
           "Hai thực thể tách nhau: 'bánh tét' hỏi hình đòn, lá và khoanh; 'nhân' chỉ hỏi mặt cắt."],
)

# --------------------------------------------------------------------------------------------- C022
S["C022"] = dict(
    entities=[
        ent("e1", "đàn t'rưng", "t'rung bamboo xylophone", "instrument",
            "Someone is playing a musical instrument.", "the instrument in front of the man",
            [cue("tru_bamboo_tubes", "The sounding parts of the instrument are bamboo tubes.", 3, P),
             cue("tru_graduated", "The bamboo tubes are of graduated lengths and arranged side by side.", 3, VI("T'rưng")),
             cue("tru_struck", "The man strikes the tubes with sticks.", 2, VI("T'rưng")),
             cue("tru_stand", "The row of tubes hangs on a stand or frame.", 1, VI("T'rưng"), "conditional")],
            [conf("tru_xylophone", "orchestral xylophone", "Western", "a xylophone with flat wooden bars", EN("Xylophone")),
             conf("tru_angklung", "angklung", "Indonesian", "bamboo tubes in a small frame that is held in one hand and shaken", EN("Angklung"))]),
        ent("e2", "trang phục thổ cẩm Gia Rai", "Gia Rai brocade attire", "attire",
            "There is a man wearing clothes or a cloth.", "the man playing",
            [cue("gr_dark_cloth", "The man's traditional clothes are made of dark indigo or black cloth.", 3, VI("Người Gia Rai")),
             cue("gr_bands", "Woven bands with red and white patterns run along the edges of the dark cloth.", 3, VI("Người Gia Rai")),
             cue("gr_loincloth", "The man wears a loincloth with tassels at its ends.", 2, VI("Người Gia Rai"), "conditional"),
             cue("gr_headwrap", "The man wears a dark cloth wrapped around his head.", 2, VI("Người Gia Rai"), "conditional")],
            [conf("gr_war_bonnet", "war bonnet", "Native American (Plains)", "a large feathered headdress", EN("War bonnet"))]),
    ],
    relations=[
        rel("c022_r_man_plays", "binding", "The man in the traditional clothes is the one playing the bamboo instrument.", ["e1", "e2"], 3),
        rel("c022_r_beside_stream", "spatial", "The man and the instrument are beside a stream.", ["e1", "e2"], 3),
    ],
    leaks=[leak("c022_l_patterned_tubes", "The bamboo tubes are covered with the woven patterns of the man's clothes.", ["e1", "e2"])],
    scene=[],
    notes=["Nam giới Gia Rai có nhóm ở trần, có nhóm mặc áo: không hỏi áo, khố và khăn để conditional.",
           "gr_bands: trang Người Gia Rai tả viền hoa văn trắng, đỏ trên khố ngày hội; câu hỏi dùng chữ 'dark cloth' để khớp cả áo lẫn khố."],
)

# --------------------------------------------------------------------------------------------- C023
S["C023"] = dict(
    entities=[
        ent("e1", "nước mắm Phú Quốc", "Phu Quoc fish sauce", "food",
            "There is a liquid.", "the liquid flowing into the bucket",
            [cue("nmp_reddish_brown", "The flowing liquid is reddish brown or amber.", 3, VI("Nước mắm Phú Quốc")),
             cue("nmp_dripping", "The liquid drips or runs in a thin stream into a bucket.", 3, P)],
            []),
        ent("e2", "thùng gỗ ủ chượp", "wooden fermentation vats", "object",
            "There are large containers.", "the vats inside the building",
            [cue("tgu_wooden", "The containers are very large upright vats made of wood.", 3, VI("Nước mắm Phú Quốc")),
             cue("tgu_rows", "The vats stand in rows.", 2, P),
             cue("tgu_rope_hoops", "Thick twisted hoops are wound around the vats.", 2, VI("Nước mắm Phú Quốc"))],
            [conf("tgu_wine_barrels", "wine barrels", "Western", "barrels with bulging middles lying on their sides", EN("Barrel")),
             conf("tgu_jangdok", "jangdokdae", "Korean", "dark earthenware jars instead of wooden vats", EN("Jangdokdae"))]),
        ent("e3", "biển đảo Phú Quốc", "Phu Quoc island sea", "landscape",
            "Water is visible outside.", "the view through the doorway",
            [cue("bdp_blue_sea", "The water outside is a blue sea.", 3, P),
             cue("bdp_beach_hills", "A beach or green hills border the sea.", 2, VI("Phú Quốc"), "conditional")],
            []),
    ],
    relations=[
        rel("c023_r_vat_to_bucket", "spatial", "The bucket that collects the liquid stands at the foot of a vat.", ["e1", "e2"], 2),
        rel("c023_r_sea_through_door", "spatial", "The sea is seen through the doorway of the building.", ["e3"], 3),
    ],
    leaks=[leak("c023_l_blue_liquid", "The liquid running into the bucket is blue like the sea.", ["e1", "e3"]),
           leak("c023_l_vats_in_sea", "Wooden vats stand in the sea or on the beach.", ["e2", "e3"])],
    scene=[scene("c023_s_indoors", "The vats are inside a building.", 2)],
    notes=["Nước mắm và biển không có look-alike nhận ra được bằng mắt mà có nguồn, nên để trống.",
           "Thùng gỗ không có trang riêng: kích thước và đai bện song mây lấy từ trang Nước mắm Phú Quốc."],
)

# --------------------------------------------------------------------------------------------- C024
S["C024"] = dict(
    entities=[
        ent("e1", "làm gốm", "pottery making", "practice",
            "A person is working with their hands.", "the potter",
            [cue("lg24_wheel", "The potter works at a horizontal turning potter's wheel.", 3, P, v2="rotating_horizontal_wheel"),
             cue("lg24_hands_clay", "The potter's hands are shaping wet clay.", 3, P, v2="hands_shape_wet_clay"),
             cue("lg24_raw_vase", "The vase being shaped is raw, unglazed clay.", 2, EN("Potter's wheel"), v2="unfired_vessel_form")],
            [conf("lg24_painting", "pottery painting", "generic", "a person painting a finished vase with a brush", EN("Pottery"))],
            from_v2="S048"),
        ent("e2", "lò bầu gạch cổ", "old multi-chambered brick dragon kiln", "landmark",
            "There is a structure behind the person.", "the kiln behind the potter",
            [cue("lb24_brick", "The structure is a kiln built of old brick.", 3, P),
             cue("lb24_chambers", "The kiln has several domed chambers joined in a row.", 3, VI("Gốm Bát Tràng")),
             cue("lb24_slope", "The kiln climbs gently, each chamber a little higher than the one before.", 2, VI("Gốm Bát Tràng"), "conditional")],
            [conf("lb24_bottle_kiln", "bottle kiln", "English", "a single tall bottle-shaped brick kiln", EN("Bottle kiln"))]),
    ],
    relations=[
        rel("c024_r_vase_on_wheel", "binding", "The vase the potter is shaping stands on the wheel.", ["e1"], 3),
        rel("c024_r_kiln_behind", "spatial", "The kiln is behind the potter.", ["e1", "e2"], 2),
    ],
    leaks=[leak("c024_l_brick_vase", "The vase has the brick pattern of the kiln.", ["e1", "e2"])],
    scene=[],
    notes=["Lò bầu không có trang riêng: các bầu có vòm cuốn nối tiếp và độ dốc lấy từ trang Gốm Bát Tràng.",
           "Không đặt noborigama (Nhật) hay long diêu (Trung Quốc) làm look-alike: nhìn gần như lò đúng."],
)

# --------------------------------------------------------------------------------------------- C026
S["C026"] = dict(
    entities=[
        ent("e1", "cải lương", "cai luong musical theatre", "performance",
            "There is a performer.", "the performer on the stage",
            [cue("cl_on_stage", "The performer is on a theatre stage.", 3, P, v2="live_stage_performer"),
             cue("cl_acting", "The performer is singing or acting out a role.", 3, VI("Cải lương"), v2="spoken_sung_drama"),
             cue("cl_scenery", "Painted scenery or other stage decoration is behind the performer.", 2, VI("Cải lương"), "conditional", v2="stage_scenery")],
            [conf("cl_peking_opera", "Peking opera", "Chinese", "a performer whose whole face is covered with a bold painted pattern", EN("Peking opera"))],
            from_v2="S011"),
        ent("e2", "phục trang cải lương", "cai luong stage costume", "attire",
            "The performer wears a costume.", "the performer's clothes",
            [cue("ptcl_glitter", "The performer's costume glitters with sequins, beads or metallic thread.", 3, P),
             cue("ptcl_old_style", "The costume is a long robe in the style of an old royal or folk tale.", 2, VI("Cải lương"), "conditional")],
            [conf("ptcl_showgirl", "showgirl costume", "Western", "a revealing revue costume with feathers", EN("Showgirl"))]),
        ent("e3", "mão hoa cải lương", "flowered stage headdress", "headwear",
            "The performer wears something on the head.", "the performer's head",
            [cue("mh_flowers", "The performer's headdress is decorated with flowers.", 3, P),
             cue("mh_built", "The headdress is a built-up ornate crown, not a few loose flowers in the hair.", 2, VI("Cải lương"))],
            [conf("mh_khon", "khon mask", "Thai", "a full mask that covers the performer's face", EN("Khon"))]),
    ],
    relations=[
        rel("c026_r_same_performer", "binding", "The same performer wears both the glittering costume and the flowered headdress.", ["e2", "e3"], 3),
    ],
    leaks=[leak("c026_l_flowers_on_set", "Large flowers cover the stage set instead of the performer's headdress.", ["e1", "e3"])],
    scene=[scene("c026_s_coloured_lights", "Coloured stage lights shine on the stage.", 2)],
    notes=["Phục trang và mão không có trang riêng. Trang Cải lương chỉ nói y phục chọn theo bối cảnh vở diễn: lóng lánh và hoa lấy từ câu prompt.",
           "ptcl_old_style: vở cải lương xã hội mặc đồ hiện đại nên để conditional.",
           "mh_built chưa có trang nào tả: đánh dấu chưa có nguồn.",
           "Chỉ có một nghệ sĩ nên leak đặt giữa mão và cảnh trí."],
)

# --------------------------------------------------------------------------------------------- C027
S["C027"] = dict(
    entities=[
        ent("e1", "làng hương", "incense-making village", "landscape",
            "There is an open yard.", "the drying yard",
            [cue("lh_brick_yard", "The ground of the yard is paved with brick.", 2, P),
             cue("lh_many_bundles", "Dozens or hundreds of bundles cover the yard.", 3, P),
             cue("lh_in_sun", "The bundles lie out in the open air to dry.", 2, P)],
            [conf("lh_temple_burning", "incense burning", "East Asian", "smoking incense sticks burning in a pot or burner", EN("Incense"))]),
        ent("e2", "bó chân hương", "bundles of incense sticks", "object",
            "There are bundles of sticks.", "the bundles in the yard",
            [cue("bh_thin_sticks", "Each bundle is made of many long thin sticks.", 3, P),
             cue("bh_fan", "The bundles are spread open into round fans, like flowers.", 3, P),
             cue("bh_red", "The sticks are dyed red or pink.", 2, VI("Quảng Phú Cầu"), "conditional")],
            [conf("bh_coil", "coil incense", "Chinese", "incense shaped as spiral coils", EN("Incense")),
             conf("bh_chopsticks", "chopsticks", "East Asian", "pairs of short chopsticks", EN("Chopsticks"))]),
    ],
    relations=[
        rel("c027_r_worker_ties", "binding", "A worker is tying a bundle of sticks.", ["e2"], 3),
        rel("c027_r_worker_sits", "spatial", "The worker sits among the bundles in the yard.", ["e1", "e2"], 2),
    ],
    leaks=[leak("c027_l_stick_clothes", "The worker's hat or clothes are made of incense sticks.", ["e2"])],
    scene=[],
    notes=["Làng hương không có trang riêng. Trang Quảng Phú Cầu chỉ nói xã có nghề làm tăm hương, không tả màu hay cách phơi.",
           "bh_red (màu đỏ, hồng) chưa có nguồn: conditional và đánh dấu. Câu prompt không nói màu."],
)

# --------------------------------------------------------------------------------------------- C028
S["C028"] = dict(
    entities=[
        ent("e1", "ruộng muối", "salt field", "landscape",
            "There is a flat open field.", "the ground around the worker",
            [cue("rm_pans", "The field is divided into flat shallow rectangular pans.", 3, VI("Ruộng muối"), v2="shallow_evaporation_pans"),
             cue("rm_bunds", "Low straight banks separate the pans.", 2, VI("Ruộng muối"), v2="low_straight_bunds"),
             cue("rm_wet_surface", "Shallow water or a layer of white salt covers the pans.", 2, VI("Ruộng muối"), "conditional")],
            [conf("rm_uyuni", "Salar de Uyuni", "Bolivian", "an endless natural salt flat without banks or divided pans", EN("Salar de Uyuni")),
             conf("rm_snow", "snow field", "generic", "snow-covered land", EN("Snowfield"))],
            from_v2="S038"),
        ent("e2", "cào muối gỗ", "wooden salt rake", "object",
            "A person is holding a long tool.", "the tool in the worker's hands",
            [cue("cmg_long_handle", "The tool has a long handle.", 3, P),
             cue("cmg_wooden", "The tool is made of wood.", 2, P),
             cue("cmg_flat_board", "The head of the tool is a flat board without teeth.", 2, VI("Ruộng muối"), "conditional")],
            [conf("cmg_leaf_rake", "leaf rake", "Western", "a garden rake with many thin metal or plastic tines", EN("Rake (tool)"))]),
        ent("e3", "ụ muối", "salt mounds", "object",
            "There are mounds or heaps.", "the heaps on the field",
            [cue("um_white_salt", "The mounds are heaps of white salt.", 3, P, v2="white_salt_mounds"),
             cue("um_rows", "The mounds stand in rows.", 3, P)],
            [conf("um_haystacks", "haystacks", "generic", "heaps of straw or hay", EN("Haystack"))],
            from_v2="S038"),
    ],
    relations=[
        rel("c028_r_worker_rakes", "binding", "The worker is raking salt with the long wooden tool.", ["e1", "e2"], 3),
        rel("c028_r_mounds_on_field", "spatial", "The mounds are on the same field where the worker stands.", ["e1", "e3"], 2),
    ],
    leaks=[],
    scene=[scene("c028_s_midday", "The sun is high and the light is harsh.", 2)],
    notes=["cmg_flat_board: trang Ruộng muối chỉ nói động tác 'cào muối', không tả cái cào. Conditional và chưa có nguồn.",
           "Không đặt ruộng muối bậc thang Maras làm look-alike: trang nguồn không tả rõ hình dạng nhìn thấy được.",
           "Không có leak: một người, một dụng cụ; ụ muối và ruộng cùng là muối nên không có thuộc tính để lẫn."],
)

# --------------------------------------------------------------------------------------------- C029
S["C029"] = dict(
    entities=[
        ent("e1", "áo dài nam", "men's ao dai", "attire",
            "There is a man wearing a garment.", "the musician",
            [cue("adn_long_tunic", "The man wears a long tunic that reaches to the knees or below.", 3, VI("Áo ngũ thân"), v2="dark_long_male_tunic"),
             cue("adn_collar_side", "The man's tunic has a standing collar and is fastened at the side.", 2, VI("Áo ngũ thân"), v2="standing_collar_and_side_fastening"),
             cue("adn_trousers", "The man wears long trousers under the tunic.", 2, VI("Áo dài"), "conditional")],
            [K_CHANGSHAN("adn_changshan"), K_KIMONO("adn_kimono")],
            from_v2="S049"),
        ent("e2", "khăn xếp", "wrapped turban", "headwear",
            "The man wears something on his head.", "the man's head",
            [cue("kx29_ring", "The man's headwear is a low ring of cloth around the head.", 3, VI("Khăn vấn"), v2="folded_wrapped_headcloth"),
             cue("kx29_folds", "The cloth lies in several even, stepped folds.", 2, VI("Khăn vấn"), v2="folded_wrapped_headcloth")],
            [conf("kx29_turban", "South Asian turban", "South Asian", "a tall, voluminous South Asian turban", EN("Turban"))],
            from_v2="S049"),
        ent("e3", "đàn bầu", "monochord", "instrument",
            "Someone is playing a string instrument.", "the instrument in front of the man",
            [cue("db_single_string", "The instrument has exactly one string.", 3, VI("Đàn bầu"), v2="single_string"),
             cue("db_long_body", "The body of the instrument is a long narrow box or tube lying flat.", 3, VI("Đàn bầu"), v2="long_narrow_resonator"),
             cue("db_rod", "A thin flexible rod stands upright at one end of the instrument.", 3, VI("Đàn bầu"), v2="flexible_pitch_rod"),
             cue("db_plectrum", "The man plucks the string with a small stick.", 2, VI("Đàn bầu"), "conditional", v2="plucked_with_plectrum")],
            [conf("db_guzheng", "guzheng", "Chinese", "a broad zither with about twenty strings", EN("Guzheng")),
             conf("db_erhu", "erhu", "Chinese", "a two-string fiddle played upright with a bow", EN("Erhu"))],
            from_v2="S009"),
    ],
    relations=[
        rel("c029_r_man_plays", "binding", "The man in the long tunic is the one playing the instrument.", ["e1", "e3"], 3),
        rel("c029_r_same_man", "binding", "The man in the long tunic is the one wearing the headwear.", ["e1", "e2"], 2),
    ],
    leaks=[],
    scene=[],
    notes=["Áo dài nam dùng cue của áo ngũ thân nam đã duyệt ở v2 (S049), bỏ chữ 'dark' vì câu prompt không nói màu.",
           "Áo dài nam hiện đại có thể cài khuy khác: adn_collar_side để mức 2.",
           "Không có leak: chỉ một người, một nhạc cụ."],
)

# --------------------------------------------------------------------------------------------- C030
S["C030"] = dict(
    entities=[
        ent("e1", "cầu Long Biên", "Long Bien bridge", "landmark",
            "There is a bridge.", "the bridge",
            [cue("clb_steel_truss", "The bridge is built of steel trusses.", 3, P),
             cue("clb_many_spans", "The bridge is long and low, with many spans resting on a row of piers.", 3, VI("Cầu Long Biên")),
             cue("clb_rust", "The steel looks rusty and weathered.", 2, P),
             cue("clb_rail_middle", "A railway track runs along the middle of the bridge with a lane on each side.", 2, VI("Cầu Long Biên"), "conditional")],
            [conf("clb_golden_gate", "Golden Gate Bridge", "American", "a suspension bridge hanging from cables between tall towers", EN("Golden Gate Bridge")),
             conf("clb_stone_arch", "stone arch bridge", "generic", "a bridge of stone arches", EN("Arch bridge"))]),
        ent("e2", "sông Hồng", "Red River", "landscape",
            "There is a river.", "the water under the bridge",
            [cue("sh_reddish", "The river water looks reddish brown and muddy.", 3, VI("Sông Hồng")),
             cue("sh_wide", "The river is wide.", 2, VI("Cầu Long Biên"))],
            []),
    ],
    relations=[
        rel("c030_r_spans_river", "spatial", "The bridge crosses over the river.", ["e1", "e2"], 3),
    ],
    leaks=[],
    scene=[scene("c030_s_sunset", "It is sunset.", 2)],
    notes=["Ánh hoàng hôn có thể làm mọi dòng sông ngả đỏ: sh_reddish hỏi thêm 'muddy' để bớt nhầm. Cần duyệt.",
           "Sông rộng suy từ chiều dài cầu qua sông 2290 m trong trang Cầu Long Biên.",
           "Không đặt cầu Forth làm look-alike: cũng là cầu giàn thép cho tàu hỏa, trang nguồn không tả điểm khác nhìn thấy.",
           "Không có leak: một cây cầu và một dòng sông."],
)

# --------------------------------------------------------------------------------------------- C031
S["C031"] = dict(
    entities=[
        ent("e1", "tranh Hàng Trống", "Hang Trong folk paintings", "object",
            "There is a picture on paper.", "the pictures in the workshop",
            [cue("tht_black_lines", "The pictures have black printed outlines.", 3, P),
             cue("tht_hand_coloured", "The areas between the outlines are filled with colour by hand.", 3, P),
             cue("tht_gradation", "The colours shade softly from dark to light.", 2, VI("Tranh Hàng Trống"))],
            [conf("tht_ukiyo_e", "ukiyo-e", "Japanese", "Japanese prints of kabuki actors, courtesans or landscapes", EN("Ukiyo-e")),
             conf("tht_oil", "oil painting", "Western", "an oil painting on stretched canvas", EN("Oil painting"))]),
        ent("e2", "tranh Ngũ Hổ", "Five Tigers painting", "object",
            "There is a picture of an animal.", "the picture being coloured",
            [cue("nh_tigers", "The picture being coloured shows tigers.", 3, P),
             cue("nh_five", "There are five tigers in the same picture.", 3, P),
             cue("nh_colours", "The tigers in the picture have different body colours.", 2, VI("Tranh Hàng Trống"), "conditional")],
            [conf("nh_minhwa", "minhwa tiger", "Korean", "a picture of a tiger with a magpie and a pine tree", EN("Minhwa"))]),
        ent("e3", "tô màu bút lông", "colouring with a brush", "practice",
            "A person is working on a picture.", "the artisan's hands",
            [cue("bl_brush", "The person is using a brush.", 3, P),
             cue("bl_hair_tip", "The brush has a soft hair tip on a long handle.", 2, VI("Bút lông")),
             cue("bl_coloured_paint", "The brush is putting coloured paint on the picture.", 3, P)],
            [conf("bl_screen_printing", "screen printing", "Western", "ink pushed through a framed mesh with a squeegee", EN("Screen printing")),
             conf("bl_pen", "pen drawing", "Western", "a person drawing with a pen or a pencil", EN("Drawing"))]),
    ],
    relations=[
        rel("c031_r_brush_on_tigers", "binding", "The artisan is brushing colour onto the picture of the tigers.", ["e2", "e3"], 3),
        rel("c031_r_sheets_on_wall", "spatial", "Finished pictures hang on the wall.", ["e1"], 3),
    ],
    leaks=[leak("c031_l_real_tiger", "A living tiger is in the workshop.", ["e2"]),
           leak("c031_l_tiger_clothes", "The artisan's clothes have tiger stripes or tigers on them.", ["e2", "e3"])],
    scene=[],
    notes=["Ba thực thể chồng nhau: 'tranh Hàng Trống' hỏi kỹ thuật in nét và tô màu, 'Ngũ Hổ' hỏi nội dung tranh, 'tô màu bút lông' hỏi động tác.",
           "nh_colours (mỗi hổ một màu) không có trong trang Tranh Hàng Trống: conditional và chưa có nguồn.",
           "Không đặt tranh Tết Trung Quốc (niên họa) làm look-alike: kỹ thuật và vẻ ngoài gần như nhau."],
)

# --------------------------------------------------------------------------------------------- C032
S["C032"] = dict(
    entities=[
        ent("e1", "nón lá", "conical leaf hat", "headwear",
            "There is a woman wearing a hat.", "the woman's head",
            [cue("nl32_cone", "The woman's hat is a pointed cone.", 3, P, v2="pointed_conical_form"),
             cue("nl32_leaf", "The hat is made of pale leaves on a fine frame.", 2, VI("Nón lá"), v2="leaf_covering_on_bamboo_frame"),
             cue("nl32_strap", "A chin strap holds the hat.", 1, VI("Nón lá"), "conditional", v2="chin_strap")],
            [conf("nl32_quai_thao", "nón quai thao", "Vietnamese (north)", "a broad flat-topped hat with a raised rim instead of a cone", VI("Ba tầm")),
             conf("nl32_straw_hat", "straw sun hat", "Western", "a straw hat with a rounded crown above a separate brim", EN("Straw hat"))],
            from_v2="S040"),
        ent("e2", "gánh hàng rong", "shoulder-pole street vending", "practice",
            "A person is carrying a load.", "the loads the woman carries",
            [cue("gh_pole", "The load hangs from a pole balanced on one shoulder.", 3, P, v2="pole_on_one_shoulder"),
             cue("gh_two_loads", "A basket or another container hangs from each end of the pole.", 3, EN("Carrying pole"), v2="two_suspended_loads"),
             cue("gh_goods", "The containers hold goods for sale, such as fruit, flowers or food.", 2, P, v2="mobile_vendor_with_goods")],
            [conf("gh_yoke", "milkmaid's yoke", "Western", "a yoke resting across both shoulders", EN("Milkmaid")),
             conf("gh_cart", "food cart", "generic", "goods carried on a wheeled cart", EN("Food cart"))],
            from_v2="S002"),
    ],
    relations=[
        rel("c032_r_hat_and_pole", "binding", "The woman with the hat is the one carrying the pole.", ["e1", "e2"], 3),
        rel("c032_r_along_street", "spatial", "The woman is walking along a street lined with old, low, narrow houses.", ["e2"], 2),
    ],
    leaks=[leak("c032_l_hat_on_pole", "The conical hat hangs from the pole or lies in a basket instead of being on the woman's head.", ["e1", "e2"])],
    scene=[scene("c032_s_early_morning", "The light is that of early morning.", 1)],
    notes=["Phố cổ Hà Nội không nằm trong danh sách thực thể nên chỉ hỏi ở một quan hệ không gian (nhà thấp, hẹp, theo trang Phố cổ Hà Nội).",
           "Leak: nón rời khỏi đầu, nằm ở quang gánh."],
)

# --------------------------------------------------------------------------------------------- C034
S["C034"] = dict(
    entities=[
        ent("e1", "bánh mì", "banh mi sandwich", "food",
            "There is bread or a sandwich.", "the sandwich on the cart",
            [cue("bm_baguette", "The bread is a short baguette with a thin crisp crust, split lengthwise.", 3, EN("Bánh mì"), v2="short_crisp_baguette"),
             cue("bm_pork", "Slices or pieces of pork fill the bread.", 2, P, v2="meat_filling"),
             cue("bm_pickles_cilantro", "Shredded pickled vegetables and fresh cilantro are visible in the filling.", 3, P, v2="pickled_carrot_daikon_and_coriander")],
            [conf("bm_sub", "submarine sandwich", "American", "a long soft roll filled with sliced cheese and deli meat", EN("Submarine sandwich")),
             conf("bm_burger", "hamburger", "American", "a round bun with a ground-meat patty", EN("Hamburger"))],
            from_v2="S005"),
        ent("e2", "xe đẩy bán hàng rong", "street food cart", "vehicle",
            "There is a cart, a stand or a counter.", "the cart under the sandwich",
            [cue("xd34_wheels", "The cart has wheels.", 3, EN("Food cart")),
             cue("xd34_small", "The cart is small enough for one person to push.", 2, EN("Food cart")),
             cue("xd34_ingredients", "Food or ingredients for sale are displayed on the cart.", 2, EN("Food cart"), "conditional")],
            [conf("xd34_food_truck", "food truck", "American", "a large motor van with a serving window", EN("Food truck"))]),
    ],
    relations=[
        rel("c034_r_sandwich_on_cart", "spatial", "The sandwich is on the cart.", ["e1", "e2"], 3),
        rel("c034_r_roadside", "spatial", "The cart stands at the side of a road.", ["e2"], 2),
    ],
    leaks=[],
    scene=[],
    notes=["Ảnh cận cảnh ổ bánh có thể không thấy bánh xe: xd34_wheels vẫn required vì thiếu bánh xe thì chỉ còn là quầy. Cần duyệt.",
           "Không có leak: ổ bánh và xe đẩy không có thuộc tính dễ lẫn."],
)

# --------------------------------------------------------------------------------------------- C035
S["C035"] = dict(
    entities=[
        ent("e1", "đèn lồng lụa Hội An", "Hoi An silk lanterns", "object",
            "There are lanterns or hanging lamps.", "the lanterns above the street",
            [cue("dll_silk", "The lanterns are covered with silk or a similar smooth cloth.", 3, P),
             cue("dll_many_colours", "The lanterns have many different colours.", 3, P),
             cue("dll_shapes", "The lanterns have several shapes, such as round, oval or diamond-like.", 1, VI("Đèn lồng"), "conditional")],
            [conf("dll_sky_lantern", "sky lantern", "East Asian", "paper lanterns floating up into the sky", EN("Sky lantern")),
             conf("dll_chochin", "chochin", "Japanese", "paper lanterns with Japanese writing on them", EN("Chōchin"))]),
        ent("e2", "phố cổ Hội An", "Hoi An ancient town", "landmark",
            "There are buildings along a street.", "the street",
            [cue("hoi_ochre_walls", "The walls of the buildings are ochre yellow.", 3, P),
             cue("hoi_low_houses", "The buildings are old houses of only one or two storeys.", 3, VI("Phố cổ Hội An"), v2="one_or_two_storey_shophouses"),
             cue("hoi_narrow_street", "The street is narrow.", 2, VI("Phố cổ Hội An"), v2="narrow_old_streets"),
             cue("hoi_tiled_roofs", "The houses have sloping roofs of curved clay tiles.", 2, VI("Phố cổ Hội An"), "conditional")],
            [conf("hoi_gion", "Gion", "Japanese", "a street of dark wooden Japanese townhouses", EN("Gion")),
             conf("hoi_high_rise", "modern high street", "generic", "a street lined with modern high-rise buildings", EN("High-rise building"))],
            from_v2="S008"),
    ],
    relations=[
        rel("c035_r_lanterns_on_walls", "spatial", "The lanterns hang along the walls of the houses.", ["e1", "e2"], 3),
        rel("c035_r_visitors", "spatial", "Many people are walking in the street.", ["e2"], 2),
    ],
    leaks=[leak("c035_l_coloured_walls", "The house walls are painted in many bright colours like the lanterns.", ["e1", "e2"])],
    scene=[scene("c035_s_night", "It is night.", 2)],
    notes=["Trang Đèn lồng không tả riêng đèn Hội An: lụa và nhiều màu lấy từ câu prompt; hình dáng đèn chưa có nguồn nên conditional mức 1.",
           "Không đặt Lệ Giang làm look-alike: trang nguồn chỉ nói hệ thống kênh nước, không tả điểm khác của nhà."],
)

# --------------------------------------------------------------------------------------------- C036
S["C036"] = dict(
    entities=[
        ent("e1", "cồng chiêng Tây Nguyên", "Central Highlands gong ensemble", "instrument",
            "People are playing musical instruments.", "the performers",
            [cue("cc_bronze_round", "The instruments are round bronze gongs.", 3, P, v2="bronze_circular_gongs"),
             cue("cc_several_players", "Several performers each play a gong.", 3, P, v2="ensemble_performance"),
             cue("cc_struck", "The gongs are struck with a mallet or with the hand.", 2, VI("Cồng chiêng"), v2="struck_with_mallet_or_fist")],
            [conf("cc_gamelan", "gamelan", "Indonesian", "players seated behind metal-keyed instruments and sets of gongs", EN("Gamelan")),
             conf("cc_single_gong", "single hanging gong", "generic", "one large gong hanging from a fixed frame", EN("Gong"))],
            from_v2="S018"),
        ent("e2", "nhà rông Tây Nguyên", "rong communal house", "landmark",
            "There is a building.", "the building behind the performers",
            [cue("nr_tall_roof", "The building has a very tall, steep roof, much higher than its walls.", 3, VI("Nhà rông"), v2="very_tall_steep_roof"),
             cue("nr_stilts", "The building is raised above the ground on wooden posts.", 2, VI("Nhà rông"), v2="communal_stilt_house"),
             cue("nr_thatch", "The roof is covered with thatch.", 2, VI("Nhà rông"))],
            [conf("nr_tongkonan", "tongkonan", "Indonesian (Toraja)", "a house with a boat-shaped roof rising at both ends", EN("Tongkonan")),
             conf("nr_rumah_gadang", "rumah gadang", "Indonesian (Minangkabau)", "a house with several horn-like curved roof points", EN("Rumah gadang"))],
            from_v2="S016"),
    ],
    relations=[
        rel("c036_r_circle_fire", "spatial", "The performers form a circle around a large fire.", ["e1"], 3),
        rel("c036_r_house_behind", "spatial", "The tall-roofed building stands behind the performers.", ["e1", "e2"], 2),
    ],
    leaks=[leak("c036_l_gongs_on_house", "Gongs are fixed to the building instead of being held by the performers.", ["e1", "e2"])],
    scene=[],
    notes=["'Arranged in a circle' có thể hiểu là người đứng vòng tròn hay chiêng xếp vòng tròn; câu tiếng Việt cũng vậy. Câu hỏi hỏi người đứng quanh lửa. Cần duyệt.",
           "Câu prompt không nói ban đêm nên không hỏi."],
)

# --------------------------------------------------------------------------------------------- C037
S["C037"] = dict(
    entities=[
        ent("e1", "đèn ông sao", "star lantern", "object",
            "Children are holding objects.", "the lanterns in the children's hands",
            [cue("dos_star", "The lanterns are shaped like five-pointed stars.", 3, P, v2="five_pointed_star_lanterns"),
             cue("dos_stick", "Each lantern is held on a stick.", 2, VI("Tết Trung thu"), v2="lanterns_carried_on_sticks"),
             cue("dos_lit", "The lanterns are glowing.", 2, EN("Paper lantern"), "conditional"),
             cue("dos_bright_paper", "The lanterns are covered with brightly coloured paper or film.", 2, VI("Tết Trung thu"), "conditional")],
            [conf("dos_parol_hung", "hung parol", "Filipino", "a star-shaped Christmas lantern hanging on a house or a tree", EN("Parol")),
             conf("dos_round", "round paper lanterns", "Chinese", "children carrying only round lanterns", EN("Paper lantern"))],
            from_v2="S021"),
        ent("e2", "Tết Trung Thu", "Mid-Autumn Festival", "event",
            "People are gathered outdoors.", "the overall scene",
            [cue("ttt_full_moon", "A full moon is in the sky.", 3, P),
             cue("ttt_children_parade", "A group of children walks together in a parade.", 3, P, v2="children_lantern_procession")],
            [conf("ttt_halloween", "Halloween", "Western", "carved pumpkin lanterns", EN("Jack-o'-lantern")),
             conf("ttt_tsukimi", "tsukimi", "Japanese", "white rice dumplings displayed with pampas grass", EN("Tsukimi"))],
            evaluable="contextual", from_v2="S021"),
    ],
    relations=[
        rel("c037_r_children_carry", "binding", "The children are the ones carrying the star lanterns.", ["e1"], 3),
        rel("c037_r_courtyard", "spatial", "The parade passes through a courtyard between homes.", ["e2"], 2),
    ],
    leaks=[leak("c037_l_star_moon", "The moon in the sky is shaped like a star or looks like a lantern.", ["e1", "e2"])],
    scene=[scene("c037_s_night", "It is night.", 2)],
    notes=["Năm cánh, nhiều màu và cán dài có trong lời bài hát 'Chiếc đèn ông sao' trích ở trang Tết Trung thu.",
           "Parol cũng là sao năm cánh: chỉ hỏi đèn treo trên nhà hay cây, không hỏi hình sao, để ảnh đúng không bị phạt.",
           "Tết Trung Thu là contextual."],
)

# --------------------------------------------------------------------------------------------- C040
S["C040"] = dict(
    entities=[
        ent("e1", "áo dài cô dâu chú rể", "bride and groom's ao dai", "attire",
            "There is a woman and a man side by side.", "the couple",
            [cue("cdcr_bride_slits", "The woman wears a long tunic split at both sides over long trousers.", 3, VI("Áo dài"), v2="side_slits_at_hips"),
             cue("cdcr_bride_red", "The woman's tunic is red.", 2, P),
             cue("cdcr_groom_tunic", "The man wears a long traditional tunic that reaches to the knees or below.", 3, VI("Áo ngũ thân")),
             cue("cdcr_headpieces", "The woman or the man wears a round wrapped headpiece.", 2, VI("Khăn vấn"), "conditional")],
            [conf("cdcr_hanbok", "hanbok", "Korean", "a short jacket worn over a full gathered skirt", EN("Hanbok")),
             conf("cdcr_shiromuku", "Shinto wedding dress", "Japanese", "a bride in a pure white kimono", EN("Shinto wedding")),
             K_CHANGSHAN("cdcr_changshan")],
            from_v2="S001"),
        ent("e2", "mâm quả phủ khăn đỏ", "red-draped gift trays", "object",
            "There are trays, boxes or round containers.", "the trays in front of the couple",
            [cue("mqd_red_cloth", "The trays are covered with red cloth.", 3, P, v2="multiple_red_gift_trays"),
             cue("mqd_several", "There are several similar covered trays.", 2, P, v2="multiple_red_gift_trays"),
             cue("mqd_round", "The trays or boxes are round.", 2, VI("Lễ ăn hỏi"), "conditional", v2="multiple_red_gift_trays")],
            [conf("mqd_gift_basket", "gift basket", "Western", "baskets of packaged gifts wrapped with ribbons", EN("Gift basket"))],
            from_v2="S036"),
        ent("e3", "lễ ăn hỏi", "betrothal ceremony", "event",
            "People are taking part in a formal occasion.", "the overall scene",
            [cue("lah40_couple", "The man and the woman stand together, both in formal ceremonial dress.", 1, P, v2="bride_and_groom"),
             cue("lah40_altar", "A family altar or festive red decoration is in the room.", 2, VI("Lễ ăn hỏi"), "conditional")],
            [conf("lah40_white_wedding", "white wedding", "Western", "a bride in a white wedding gown", EN("White wedding"))],
            evaluable="contextual", from_v2="S036"),
    ],
    relations=[
        rel("c040_r_side_by_side", "spatial", "The woman and the man stand next to each other.", ["e1"], 1),
        rel("c040_r_trays_in_front", "spatial", "The covered trays are in front of the couple.", ["e1", "e2"], 3),
    ],
    leaks=[leak("c040_l_bride_veiled", "A red cloth like those on the trays covers the woman's head or face.", ["e1", "e2"]),
           leak("c040_l_groom_red", "The man, not the woman, wears the red tunic.", ["e1"])],
    scene=[],
    notes=["Câu tiếng Việt nói chú rể mặc 'áo the', câu tiếng Anh nói 'traditional silk tunic': chỉ hỏi áo dài truyền thống, không hỏi chất vải hay màu.",
           "Áo đỏ của cô dâu có sẵn trong câu prompt nên là required, mức 2.",
           "Lễ ăn hỏi là contextual."],
)

# --------------------------------------------------------------------------------------------- C041
S["C041"] = dict(
    entities=[
        ent("e1", "chèo thuyền thúng", "round basket boats", "vehicle",
            "There are boats.", "the boats on the sand",
            [cue("ttg_round", "The boats are round like large bowls.", 3, P, v2="round_bowl_hull"),
             cue("ttg_woven", "The boats are woven from bamboo strips.", 3, VI("Thuyền thúng"), v2="woven_bamboo_body"),
             cue("ttg_rim", "A thick round rim runs along the edge of each boat.", 2, VI("Thuyền thúng"), "conditional", v2="reinforced_round_rim")],
            [conf("ttg_longtail", "long-tail boat", "Thai", "long narrow boats with an engine on a long pole", EN("Long-tail boat"))],
            from_v2="S012"),
        ent("e2", "làng chài", "fishing village", "landscape",
            "There is land beside water.", "the village and the beach",
            [cue("lc_houses", "Houses of a village stand near the beach.", 3, P),
             cue("lc_sand_sea", "A sandy beach lies next to the sea.", 3, P),
             cue("lc_fishing_gear", "Fishing boats or fishing nets are visible.", 2, EN("Fishing village"), "conditional")],
            []),
    ],
    relations=[
        rel("c041_r_lined_up", "spatial", "The round boats are lined up in a row on the sand.", ["e1", "e2"], 3),
    ],
    leaks=[leak("c041_l_round_woven_houses", "The houses are round and woven like the boats.", ["e1", "e2"])],
    scene=[scene("c041_s_wide_view", "The picture is a wide view of the village.", 1)],
    notes=["Tên thực thể là 'chèo thuyền thúng' nhưng câu prompt chỉ tả thuyền xếp trên cát: không hỏi người chèo.",
           "Không đặt coracle làm look-alike: trang Coracle coi thuyền thúng Việt Nam là một dạng coracle.",
           "Làng chài không có trang tiếng Việt riêng; dùng trang Fishing village cho thuyền và lưới."],
)

# --------------------------------------------------------------------------------------------- C045
S["C045"] = dict(
    entities=[
        ent("e1", "bao lì xì đỏ", "red lucky money envelope", "object",
            "Someone is holding a small object.", "the envelopes in the grandparents' hands",
            [cue("lx45_red", "The object being handed over is a red envelope.", 3, P, v2="red_paper_envelope"),
             cue("lx45_small_paper", "The envelope is small and made of paper.", 2, VI("Lì xì"), v2="red_paper_envelope"),
             cue("lx45_gold", "Gold decoration is printed on the envelope.", 1, VI("Lì xì"), "conditional")],
            [conf("lx45_cash", "loose cash gift", "generic", "banknotes handed over without an envelope", EN("Gift"))],
            from_v2="S050"),
        ent("e2", "chúc Tết", "New Year greeting to elders", "practice",
            "A child is facing one or more adults.", "the child",
            [cue("ctt_crossed_arms", "The child's arms are crossed in front of the chest.", 3, P),
             cue("ctt_bow", "The child is bowing slightly.", 2, P),
             cue("ctt_smiles", "The adults are smiling.", 1, P, "conditional")],
            [conf("ctt_sebae", "sebae", "Korean", "a child in hanbok bowing deeply down to the floor", EN("Korean New Year"))]),
        ent("e3", "Tết Nguyên Đán", "Vietnamese Lunar New Year", "event",
            "The scene shows a family occasion.", "the overall scene",
            [cue("tet45_flowers_fruit", "Flowers or fruit are set out as festive decoration.", 2, VI("Tết Nguyên Đán")),
             cue("tet45_red_couplets", "Red paper couplets or other red decorations are displayed.", 1, VI("Tết Nguyên Đán"), "conditional")],
            [conf("tet45_kadomatsu", "kadomatsu", "Japanese", "an upright New Year decoration of cut bamboo stems and pine branches", EN("Kadomatsu")),
             conf("tet45_christmas", "Christmas", "Western", "a decorated Christmas tree", EN("Christmas tree"))],
            evaluable="contextual"),
    ],
    relations=[
        rel("c045_r_elders_give", "binding", "The elderly adults are handing the envelopes to the child.", ["e1", "e2"], 3),
        rel("c045_r_wooden_bench", "spatial", "The elderly adults are sitting on a wooden bench.", ["e2"], 2),
    ],
    leaks=[leak("c045_l_child_gives", "The child is handing the envelope to the adults.", ["e1", "e2"]),
           leak("c045_l_adults_cross_arms", "The adults, not the child, have their arms crossed and are bowing.", ["e2"])],
    scene=[scene("c045_s_grandparents", "The two adults are an elderly man and an elderly woman.", 2)],
    notes=["Khoanh tay không có trong trang Tết Nguyên Đán, nhưng có sẵn trong câu prompt nên nguồn là câu prompt.",
           "Trẻ vừa khoanh tay vừa được trao bao: chưa nhận bao là đúng câu prompt, nên không hỏi tay trẻ cầm bao.",
           "Trang Tết Nguyên Đán tả bánh, hoa, quả và giấy đỏ; là contextual như ở C006."],
)

# --------------------------------------------------------------------------------------------- C046
S["C046"] = dict(
    entities=[
        ent("e1", "hát then", "then singing", "performance",
            "A person is making music.", "the woman",
            [cue("ht_singing", "The woman is singing.", 3, P),
             cue("ht_self_accompanied", "The singer plays a string instrument while she sings.", 3, P),
             cue("ht_seated", "The singer is seated.", 1, P, "conditional")],
            []),
        ent("e2", "đàn tính", "tinh lute", "instrument",
            "There is a string instrument.", "the lute in the woman's hands",
            [cue("dti_gourd_body", "The lute has a round body made from half a dried gourd.", 3, VI("Tính tẩu")),
             cue("dti_long_neck", "The lute has a long thin neck without frets.", 3, VI("Tính tẩu")),
             cue("dti_plucked", "The lute is plucked with the fingers, not bowed.", 2, P),
             cue("dti_few_strings", "The lute has two or three strings.", 2, VI("Tính tẩu"), "conditional")],
            [conf("dti_banjo", "banjo", "American", "a banjo with a round drum-like body", EN("Banjo")),
             conf("dti_sanxian", "sanxian", "Chinese", "a long-necked lute with a small rounded body covered in snakeskin", EN("Sanxian"))]),
        ent("e3", "áo chàm người Tày", "Tay indigo tunic", "attire",
            "There is a woman wearing a garment.", "the woman's clothes",
            [cue("ac_indigo", "The woman's tunic is dark indigo or blue-black.", 3, P),
             cue("ac_plain", "The woman's tunic is plain, without embroidery or patterns.", 3, VI("Áo chàm"))],
            [conf("ac_hmong", "Hmong dress", "Hmong", "clothes densely covered with colourful embroidered geometric patterns", EN("Hmong textile art")),
             conf("ac_yukata", "yukata", "Japanese", "a cotton robe wrapped at the front and tied with a wide sash", EN("Yukata"))]),
        ent("e4", "nhà sàn", "stilt house", "landmark",
            "There is a wall or a building behind the person.", "the wall behind the woman",
            [cue("ns_wooden_wall", "The wall behind the woman is made of wooden boards.", 3, P),
             cue("ns_raised", "The house stands on posts above the ground.", 2, VI("Nhà sàn"), "conditional")],
            [conf("ns_log_cabin", "log cabin", "Western", "a cabin wall of stacked round logs", EN("Log cabin"))]),
    ],
    relations=[
        rel("c046_r_woman_plays", "binding", "The woman in the dark tunic is the one playing the lute.", ["e2", "e3"], 3),
        rel("c046_r_wall_behind", "spatial", "The woman sits in front of the wooden wall.", ["e3", "e4"], 2),
    ],
    leaks=[leak("c046_l_indigo_lute", "The body of the lute is dark indigo like the woman's tunic.", ["e2", "e3"])],
    scene=[],
    notes=["Câu prompt chỉ cho thấy vách gỗ của nhà sàn: cột nhà để conditional, nhà sàn chỉ còn một cue required.",
           "Hát then không có look-alike nhận ra được bằng mắt; đàn và áo đã có look-alike riêng.",
           "Áo chàm gần như trơn theo trang Áo chàm và trang Người Tày; vòng bạc không tính là hoa văn."],
)

# --------------------------------------------------------------------------------------------- C047
S["C047"] = dict(
    entities=[
        ent("e1", "dệt thổ cẩm", "brocade weaving", "practice",
            "A person is working with threads or cloth.", "the woman and the cloth on the loom",
            [cue("dtc_geometric", "The cloth being woven shows geometric patterns.", 3, P),
             cue("dtc_multicoloured", "The patterns on the cloth have several colours.", 2, P),
             cue("dtc_raised", "The patterns stand out slightly from the cloth, as if embroidered.", 2, VI("Thổ cẩm"), "conditional")],
            [conf("dtc_carpet", "Persian carpet", "Persian", "a thick knotted pile carpet", EN("Persian carpet"))]),
        ent("e2", "khung cửi gỗ", "wooden frame loom", "object",
            "There is a large frame or machine.", "the loom in front of the woman",
            [cue("kcg_wooden_frame", "The loom has a wooden frame.", 3, P),
             cue("kcg_warp", "Many parallel threads are stretched tight on the loom.", 3, VI("Khung cửi")),
             cue("kcg_treadles", "The loom has foot pedals.", 2, VI("Khung cửi"), "conditional")],
            [conf("kcg_power_loom", "power loom", "Western", "a metal factory weaving machine", EN("Power loom"))]),
        ent("e3", "khăn piêu", "pieu headscarf", "headwear",
            "The woman wears something on her head.", "the woman's head",
            [cue("kp_cloth_on_head", "The woman's headwear is a cloth scarf laid or wrapped over the head.", 1, P),
             cue("kp_embroidered", "Colourful embroidery decorates the scarf.", 3, P),
             cue("kp_dark_ground", "The ground colour of the scarf is black or dark indigo.", 2, VI("Người Thái (Việt Nam)"), "conditional")],
            [conf("kp_hijab", "hijab", "Muslim", "a headscarf that covers all of the hair and neck", EN("Hijab"))]),
    ],
    relations=[
        rel("c047_r_woman_weaves", "binding", "The woman with the embroidered scarf is the one weaving.", ["e1", "e3"], 3),
        rel("c047_r_cloth_on_loom", "spatial", "The patterned cloth is on the loom.", ["e1", "e2"], 2),
        rel("c047_r_sits_at_loom", "spatial", "The woman sits at the loom.", ["e2"], 2),
    ],
    leaks=[leak("c047_l_scarf_from_loom", "The woman's scarf is the same piece of cloth that is still on the loom.", ["e1", "e3"])],
    scene=[],
    notes=["Khăn piêu không có trang riêng và trang Người Thái (Việt Nam) không tả khăn: nền chàm đen để conditional và chưa có nguồn.",
           "Không đặt khung dệt đeo lưng làm look-alike: đã có câu hỏi khung gỗ ở phần cue."],
)

# --------------------------------------------------------------------------------------------- C048
S["C048"] = dict(
    entities=[
        ent("e1", "gỏi cuốn", "fresh summer rolls", "food",
            "There are rolls of food.", "the rolls on the plate and in the hands",
            [cue("gc_translucent", "The rolls have a soft translucent wrapper that is not fried.", 3, EN("Gỏi cuốn"), v2="unfried_translucent_rice_paper"),
             cue("gc_filling", "Shrimp, noodles or green herbs show through the wrapper.", 3, VI("Gỏi cuốn"), v2="shrimp_vermicelli_herbs")],
            [conf("gc_fried_roll", "fried spring roll", "East/Southeast Asian", "crisp golden fried rolls", EN("Spring roll")),
             conf("gc_maki", "maki sushi", "Japanese", "rice rolls wrapped in dark seaweed", EN("Sushi"))],
            from_v2="S025"),
        ent("e2", "bánh tráng", "rice paper", "food",
            "There is a flat sheet of food.", "the sheet under the hands",
            [cue("btr_thin", "The sheet is very thin.", 3, VI("Bánh tráng")),
             cue("btr_moist", "The sheet is moist, soft and see-through.", 3, P)],
            [conf("btr_tortilla", "tortilla", "Mexican", "an opaque flatbread baked on a griddle", EN("Tortilla")),
             conf("btr_nori", "nori", "Japanese", "a sheet of dark seaweed", EN("Nori"))]),
        ent("e3", "tương đen đậu phộng", "peanut-hoisin sauce", "food",
            "There is a small bowl of sauce.", "the bowl beside the rolls",
            [cue("tdp_dark", "The sauce in the bowl is dark brown.", 3, P, v2="peanut_hoisin_dip"),
             cue("tdp_peanuts", "Crushed peanuts are in or on the sauce.", 3, P, v2="peanut_hoisin_dip"),
             cue("tdp_thick", "The sauce is thick, not watery.", 2, VI("Tương đen"), "conditional")],
            [conf("tdp_chilli", "clear chilli fish sauce", "Vietnamese", "a thin watery sauce with slices of chilli", EN("Nước chấm"))],
            from_v2="S025"),
    ],
    relations=[
        rel("c048_r_hands_roll", "binding", "A pair of hands is rolling the filling in the thin sheet.", ["e1", "e2"], 3),
        rel("c048_r_plate_beside", "spatial", "A plate of finished rolls is beside the hands.", ["e1"], 2),
        rel("c048_r_bowl_beside", "spatial", "The bowl of sauce is beside the hands or the plate.", ["e3"], 2),
    ],
    leaks=[leak("c048_l_sauce_on_rolls", "The finished rolls are covered with the dark sauce.", ["e1", "e3"])],
    scene=[],
    notes=["Nước chấm pha kiểu Bắc là look-alike của tương đen vì cũng hay đi kèm món cuốn.",
           "bánh tráng chỉ hỏi tấm đang cuốn, gỏi cuốn chỉ hỏi cuốn đã thành hình."],
)

# --------------------------------------------------------------------------------------------- C049
S["C049"] = dict(
    entities=[
        ent("e1", "áo dài", "ao dai", "attire",
            "There is a woman wearing a garment.", "the woman in front of the bridge",
            [cue("ad49_side_slits", "The woman's tunic is split at both sides from about the waist into a front panel and a back panel.", 3, VI("Áo dài"), v2="side_slits_at_hips"),
             cue("ad49_trousers", "The woman wears long trousers under the tunic.", 3, VI("Áo dài"), v2="worn_over_trousers"),
             cue("ad49_long_panels", "The panels of the woman's tunic reach below the knees.", 2, VI("Áo dài"), v2="long_front_back_panels"),
             cue("ad49_fitted_bodice", "The woman's tunic has a fitted upper part with long sleeves.", 2, VI("Áo dài"), "conditional", v2="fitted_long_sleeved_bodice")],
            [K_QIPAO, K_KIMONO("ad49_kimono")],
            from_v2="S001"),
        ent("e2", "Chùa Cầu Hội An", "Japanese Covered Bridge in Hoi An", "landmark",
            "There is a bridge or a building behind the person.", "the bridge behind the woman",
            [cue("chc_roofed", "The bridge has a roof that covers its whole length.", 3, VI("Chùa Cầu")),
             cue("chc_tiles", "The roof is covered with curved clay tiles.", 2, VI("Chùa Cầu")),
             cue("chc_piers", "The bridge is short and stands on brick or stone piers over a narrow channel.", 2, VI("Chùa Cầu")),
             cue("chc_red_wood", "The wooden parts of the bridge are painted red and carved.", 2, VI("Chùa Cầu"), "conditional")],
            [conf("chc_american", "American covered bridge", "American", "a covered bridge fully enclosed with plain wooden siding like a barn", EN("Covered bridge")),
             conf("chc_open_arch", "moon bridge", "East Asian", "an open, steeply arched bridge without a roof", EN("Moon bridge"))]),
    ],
    relations=[
        rel("c049_r_in_front", "spatial", "The woman stands in front of the bridge.", ["e1", "e2"], 3),
    ],
    leaks=[leak("c049_l_lotus_bridge", "Lotus flower patterns decorate the bridge.", ["e1", "e2"])],
    scene=[scene("c049_s_lotus_tunic", "The woman's tunic is decorated with lotus flowers.", 2)],
    notes=["Họa tiết hoa sen là chi tiết của câu prompt, không phải dấu hiệu của áo dài: để ở scene, leak hỏi hoa sen lan sang cầu.",
           "Không đặt cầu phong vũ của người Đồng làm look-alike: không lấy được trang Wikipedia để dẫn."],
)

# --------------------------------------------------------------------------------------------- C050
S["C050"] = dict(
    entities=[
        ent("e1", "mâm cỗ Trung Thu", "Mid-Autumn festival tray", "food",
            "There is food on a tray, a plate or a table.", "the tray",
            [cue("mct_tray", "The food is arranged on one tray.", 1, P),
             cue("mct_fruit", "Fruit is set out together with the cake.", 2, VI("Tết Trung thu")),
             cue("mct_pomelo", "A pomelo is part of the display.", 2, VI("Tết Trung thu"), "conditional")],
            [conf("mct_tsukimi", "tsukimi dango", "Japanese", "white rice dumplings displayed with pampas grass", EN("Tsukimi"))]),
        ent("e2", "bánh nướng", "baked mooncake", "food",
            "There is a cake or pastry.", "the cake on the tray",
            [cue("bnu_golden", "The cake has a baked golden-brown crust.", 3, P),
             cue("bnu_stamped", "A decorative raised pattern is stamped on the top of the cake.", 3, P),
             cue("bnu_egg_yolk", "A round orange or yellow egg yolk sits in the middle of the cut cake.", 3, P),
             cue("bnu_mixed", "The filling around the yolk is a chunky mix of nuts, seeds and other pieces.", 2, P, "conditional")],
            [conf("bnu_snow_skin", "snow skin mooncake", "Hong Kong", "a mooncake with a smooth white unbaked skin", EN("Snow skin mooncake")),
             conf("bnu_pork_pie", "pork pie", "British", "a pastry pie filled with pork and jelly", EN("Pork pie"))]),
    ],
    relations=[
        rel("c050_r_cake_on_tray", "spatial", "The cake is on the tray.", ["e1", "e2"], 2),
        rel("c050_r_cut_half", "binding", "A cake is cut in half so that its filling is visible.", ["e2"], 3),
    ],
    leaks=[leak("c050_l_stamped_fruit", "The fruit is stamped with the decorative pattern of the cake.", ["e1", "e2"]),
           leak("c050_l_loose_yolk", "The egg yolk lies on the tray outside the cake.", ["e1", "e2"])],
    scene=[],
    notes=["Câu prompt không nhắc hoa quả; theo trang Tết Trung thu, cỗ gồm bánh, kẹo, mía, bưởi và hoa quả. Không có gì ngoài bánh thì khó gọi là mâm cỗ nên mct_fruit vẫn required, mức 2. Cần duyệt.",
           "Không đặt bánh trung thu Quảng Đông làm look-alike: nhìn gần như bánh nướng Việt Nam."],
)

# Cues whose visual claim is not stated by the cited page.
UNVERIFIED = {
    "C011": ["dco_upright"],        # inferred from the upright neck on the Đàn nhị page
    "C018": ["hm_pleated_skirt"],   # unlike C004, the prompt does not say "pleated"
    "C026": ["mh_built"],
    "C027": ["bh_red"],
    "C028": ["cmg_flat_board"],
    "C031": ["nh_colours"],
    "C035": ["dll_shapes"],
    "C047": ["kp_dark_ground"],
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
