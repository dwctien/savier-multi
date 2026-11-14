# Quét 50 expansion Culture-TRIP cho prompts_complex (Phase 0 · bước 1)

- Thực thể/prompt: 2: 19, 3: 20, 4: 9, 6: 1, 7: 1
- Thực thể khác nhau: 141; trùng với bộ simple: 39 (xuất hiện ở 34/50 prompt)
- Median words expansion: 207.0 (P0: 24.0) · CLIP tokens: 282.5 (giới hạn 77) · T5 tokens: 312.0 (FLUX max_sequence_length 512)
- Vượt 77 CLIP tokens: 50/50 · vượt 512 T5 tokens: 6/50
- ent_cov < 1 (có thực thể không còn tên trong expansion): 38/50 · foreign > 0: 14/50 · cjk > 0: 1/50 · years > 0: 0/50
- Median scene_keep_raw (tự chấm của Culture-TRIP): 0.53 · median p0_keep: 0.55 · median nonvis: 8.5

Cột: n = số thực thể · sh = số thực thể trùng simple · w = từ (expansion) · clip/t5 = token · cov = ent_cov · p0k = p0_keep · nv = nonvis · fo = foreign · cjk = ký tự CJK · sk = scene_keep_raw.

Lưu ý: cov chỉ kiểm tra tên tiếng Việt (bỏ dấu) có còn trong expansion không. Expansion viết bằng tiếng Anh nên cov thấp chưa chắc là mất thực thể (ví dụ dùng 'Temple of Literature' thay vì tên Việt). Cột này chỉ để lọc, cần đọc tay.

| id | n | sh | w | clip | t5 | cov | p0k | nv | fo | cjk | sk | thiếu tên | categories |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C001 | 3 | 1 | 213 | 290 | 326 | 0.67 | 0.47 | 12 | 0 | 0 | 0.42 | thư pháp mực tàu | Customs & Rituals, Architecture & Landmark |
| C002 | 3 | 2 | 251 | 355 | 387 | 1.0 | 0.67 | 10 | 0 | 0 | 0.58 |  | Clothing, Everyday Life & Trades |
| C003 | 3 | 1 | 113 | 151 | 171 | 0.33 | 0.64 | 6 | 0 | 0 | 0.53 | múa rối nước, rối gỗ | Arts & Music, Architecture & Landmark |
| C004 | 2 | 0 | 312 | 429 | 484 | 0.0 | 0.93 | 26 | 1 | 0 | 0.92 | váy xòe thổ cẩm H'Mông, cao nguyên đá Đồng Văn | Clothing, Landscape |
| C005 | 4 | 1 | 161 | 219 | 238 | 0.75 | 0.47 | 7 | 0 | 0 | 0.47 | nhã nhạc cung đình Huế | Arts & Music, Architecture & Landmark |
| C006 | 4 | 2 | 248 | 355 | 392 | 1.0 | 0.61 | 8 | 0 | 0 | 0.65 |  | Food & Drink, Festival |
| C007 | 3 | 0 | 100 | 125 | 148 | 0.33 | 0.79 | 2 | 0 | 0 | 0.71 | ruộng bậc thang Mù Cang Chải, liềm gặt lúa | Landscape, Everyday Life & Trades |
| C008 | 7 | 3 | 226 | 304 | 357 | 0.14 | 0.14 | 6 | 0 | 0 | 0.13 | hội Lim, hát quan họ, áo tứ thân, nón quai thao, áo the, thuyền rồng | Festival, Arts & Music, Clothing |
| C009 | 4 | 1 | 281 | 367 | 404 | 0.5 | 0.57 | 12 | 2 | 0 | 0.27 | gói lá sen, cối đá chày gỗ | Food & Drink, Everyday Life & Trades |
| C010 | 4 | 0 | 117 | 153 | 174 | 0.75 | 0.64 | 6 | 0 | 0 | 0.67 | lễ hội Katê | Festival, Clothing, Architecture & Landmark |
| C011 | 4 | 0 | 245 | 356 | 405 | 0.75 | 0.42 | 6 | 1 | 0 | 0.53 | vườn cây trái miệt vườn | Arts & Music, Landscape |
| C012 | 3 | 0 | 238 | 316 | 358 | 0.67 | 0.71 | 6 | 1 | 0 | 0.76 | bếp củi chảo gang | Food & Drink, Everyday Life & Trades |
| C013 | 3 | 1 | 39 | 337 | 72 | 0.0 | 0.07 | 1 | 0 | 98 | 0.06 | tranh Đông Hồ, ván khắc gỗ, giấy điệp | Arts & Music, Everyday Life & Trades |
| C014 | 3 | 1 | 151 | 194 | 220 | 0.33 | 0.55 | 6 | 0 | 0 | 0.44 | xe đạp, hàng cây phượng | Clothing, Everyday Life & Trades |
| C015 | 3 | 1 | 264 | 376 | 421 | 1.0 | 0.73 | 13 | 1 | 0 | 0.67 |  | Customs & Rituals, Food & Drink |
| C016 | 4 | 1 | 184 | 236 | 271 | 0.5 | 0.33 | 9 | 0 | 0 | 0.25 | hát bội, vẽ mặt tuồng | Arts & Music, Festival, Architecture & Landmark |
| C017 | 3 | 0 | 362 | 454 | 524 | 0.67 | 0.73 | 13 | 0 | 0 | 0.71 | quán ăn bình dân | Food & Drink, Everyday Life & Trades |
| C018 | 4 | 1 | 190 | 234 | 282 | 0.0 | 0.62 | 10 | 0 | 0 | 0.58 | đồi chè, hái chè, sọt tre, trang phục truyền thống H'Mông | Landscape, Everyday Life & Trades, Clothing |
| C019 | 6 | 0 | 260 | 365 | 422 | 0.5 | 0.39 | 20 | 0 | 0 | 0.4 | phách tre, đàn đáy, áo dài the | Arts & Music, Clothing |
| C020 | 2 | 1 | 328 | 428 | 493 | 1.0 | 0.47 | 12 | 0 | 0 | 0.47 |  | Food & Drink |
| C021 | 3 | 1 | 231 | 295 | 338 | 0.67 | 0.4 | 6 | 0 | 0 | 0.2 | nón lá | Clothing, Landscape, Everyday Life & Trades |
| C022 | 2 | 0 | 118 | 152 | 177 | 0.5 | 0.73 | 5 | 0 | 0 | 0.56 | trang phục thổ cẩm Gia Rai | Arts & Music, Clothing |
| C023 | 3 | 0 | 347 | 474 | 500 | 0.33 | 0.55 | 20 | 1 | 0 | 0.56 | thùng gỗ ủ chượp, biển đảo Phú Quốc | Food & Drink, Everyday Life & Trades, Landscape |
| C024 | 2 | 1 | 201 | 275 | 305 | 0.5 | 0.78 | 15 | 0 | 0 | 0.9 | làm gốm | Everyday Life & Trades |
| C025 | 2 | 1 | 117 | 167 | 196 | 0.5 | 0.38 | 2 | 0 | 0 | 0.33 | xích lô | Everyday Life & Trades, Architecture & Landmark |
| C026 | 3 | 1 | 242 | 355 | 368 | 1.0 | 0.27 | 15 | 3 | 0 | 0.3 |  | Arts & Music, Clothing |
| C027 | 2 | 0 | 157 | 204 | 242 | 1.0 | 0.5 | 4 | 0 | 0 | 0.53 |  | Everyday Life & Trades |
| C028 | 3 | 1 | 197 | 244 | 273 | 0.33 | 0.81 | 6 | 0 | 0 | 0.8 | ruộng muối, ụ muối | Everyday Life & Trades, Landscape |
| C029 | 3 | 1 | 93 | 124 | 145 | 0.33 | 0.33 | 4 | 0 | 0 | 0.5 | áo dài nam, khăn xếp | Clothing, Arts & Music |
| C030 | 2 | 0 | 414 | 535 | 583 | 0.5 | 0.8 | 22 | 3 | 0 | 0.78 | cầu Long Biên | Architecture & Landmark, Landscape |
| C031 | 3 | 0 | 201 | 251 | 282 | 0.67 | 0.72 | 13 | 0 | 0 | 0.68 | tranh Ngũ Hổ | Arts & Music, Everyday Life & Trades |
| C032 | 2 | 2 | 224 | 274 | 319 | 1.0 | 0.6 | 9 | 0 | 0 | 0.62 |  | Everyday Life & Trades, Clothing |
| C033 | 2 | 1 | 390 | 495 | 559 | 0.5 | 0.73 | 22 | 1 | 0 | 0.7 | phở bò | Food & Drink |
| C034 | 2 | 1 | 112 | 159 | 181 | 1.0 | 0.3 | 1 | 0 | 0 | 0.3 |  | Food & Drink, Everyday Life & Trades |
| C035 | 2 | 1 | 122 | 161 | 177 | 0.0 | 0.33 | 9 | 1 | 0 | 0.4 | đèn lồng lụa Hội An, phố cổ Hội An | Architecture & Landmark |
| C036 | 2 | 2 | 267 | 358 | 420 | 1.0 | 0.86 | 23 | 1 | 0 | 0.88 |  | Arts & Music, Architecture & Landmark |
| C037 | 2 | 1 | 356 | 458 | 515 | 1.0 | 0.93 | 21 | 2 | 0 | 0.93 |  | Customs & Rituals |
| C038 | 2 | 2 | 119 | 164 | 206 | 1.0 | 0.38 | 7 | 0 | 0 | 0.45 |  | Clothing, Arts & Music |
| C039 | 3 | 3 | 106 | 143 | 158 | 0.67 | 0.25 | 7 | 0 | 0 | 0.27 | áo the khăn xếp | Customs & Rituals, Clothing |
| C040 | 3 | 1 | 234 | 315 | 339 | 0.67 | 0.93 | 16 | 0 | 0 | 0.92 | áo dài cô dâu chú rể | Customs & Rituals, Clothing |
| C041 | 2 | 1 | 123 | 154 | 173 | 1.0 | 0.36 | 2 | 0 | 0 | 0.45 |  | Landscape, Everyday Life & Trades |
| C042 | 2 | 0 | 450 | 588 | 660 | 0.5 | 0.64 | 23 | 0 | 0 | 0.69 | hồ Hoàn Kiếm | Architecture & Landmark |
| C043 | 2 | 1 | 115 | 164 | 187 | 0.5 | 0.53 | 10 | 0 | 0 | 0.5 | vịnh Hạ Long | Landscape |
| C044 | 4 | 1 | 144 | 196 | 218 | 0.75 | 0.53 | 5 | 0 | 0 | 0.4 | sân đình | Festival, Architecture & Landmark |
| C045 | 3 | 1 | 527 | 720 | 774 | 0.67 | 0.37 | 24 | 0 | 0 | 0.31 | bao lì xì đỏ | Customs & Rituals, Festival |
| C046 | 4 | 0 | 326 | 427 | 487 | 0.75 | 0.53 | 34 | 0 | 0 | 0.6 | áo chàm người Tày | Arts & Music, Clothing, Architecture & Landmark |
| C047 | 3 | 0 | 121 | 160 | 179 | 0.33 | 0.63 | 7 | 2 | 0 | 0.63 | dệt thổ cẩm, khăn piêu | Everyday Life & Trades, Clothing |
| C048 | 3 | 1 | 230 | 342 | 349 | 0.33 | 0.19 | 8 | 0 | 0 | 0.28 | gỏi cuốn, bánh tráng | Food & Drink, Everyday Life & Trades |
| C049 | 2 | 1 | 128 | 185 | 204 | 0.5 | 0.9 | 7 | 2 | 0 | 1.0 | Chùa Cầu Hội An | Clothing, Architecture & Landmark |
| C050 | 2 | 0 | 164 | 227 | 263 | 0.5 | 0.11 | 3 | 0 | 0 | 0.12 | mâm cỗ Trung Thu | Food & Drink, Customs & Rituals |
