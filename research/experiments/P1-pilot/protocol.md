# P1-pilot — SAVIER-naive trên dev15 (protocol)

**Trạng thái: KHÓA** (2026-12-31, xem mục "Khóa"). Không sửa file này sau khi bắt đầu chạy; thay đổi ghi ở "Sai lệch so với protocol" trong `analysis.md`.

## Câu hỏi
1. SAVIER giữ nguyên thiết kế một thực thể ("SAVIER-naive") có đủ tốt trên prompt đa thực thể không?
2. Nếu không, lỗi đến từ đâu: thiếu văn bản hoặc ảnh cho từng thực thể (H1), trộn thuộc tính do ảnh tham chiếu (H2), hay sinh lại toàn ảnh
   làm hỏng thực thể đang đúng (H3)? Kết quả dùng để chọn module làm trước cho SAVIER-M.

Đây là thí nghiệm **thăm dò trên dev**: 15 prompt, không báo làm kết quả chính của bài.

## Thiết kế
| | |
|---|---|
| Prompt | dev15 (`data/multi/dev15.txt`): 50 thực thể, 48 thấy trực tiếp (direct), 2 theo ngữ cảnh |
| Generator | SDXL 1.0 (30 bước, guidance 6.5, IP-Adapter Plus ≤ 2 ảnh, scale 0.5, fp32 ép fp16) · FLUX.1-dev (28 bước, guidance 3.5, XLabs IP-Adapter 1 ảnh, scale 0.6, CPU offload) |
| Seed | 5000, 5001, 5002; mọi nhánh cùng seed trong một lượt |
| LLM | Mistral-Small-3.1-24B-Instruct-2503, bf16, greedy, ép `pixel_values` về bf16 |
| Code | `savier/` đồng bộ với SAVIER `a29636d` (đường sinh SDXL, cứu JSON bị cắt, dọn câu trong P1, no-op vẫn dùng ảnh tham chiếu) |
| Môi trường | Python 3.12, torch 2.6.0+cu124, torchvision 0.21.0, transformers 5.17.0, diffusers 0.40.0, compel 2.6.0 |
| Nơi chạy | Một máy thuê 1 × A100 80 GB; **toàn bộ pilot trên cùng một máy** |
| Đầu vào Curator | `data/wiki_curated/complex_dev15.json`; từ khóa cắt đoạn = tên thực thể + từ > 3 ký tự của prompt tiếng Việt; `--contracts none` |
| Ảnh tham chiếu | `data/reference_images_complex/selected/` đã đóng băng (curated reference setting), chọn bằng `reference_images()` gốc |
| Chấm | `scripts/eval_multi.py`, contract v3 đóng băng `da0cfce`, judge Qwen2.5-VL-7B, τ = 0,75 |

**Nhánh.** Bốn nhánh cuối tạo thành thiết kế 2 × 2, nên tách được phần của ảnh và phần của agent:

| Nhánh | Prompt | Ảnh tham chiếu |
|---|---|---|
| A | P0 | không |
| I0 | P_ct (P0 + expansion Culture-TRIP) | không |
| refs_only | P_ct | có |
| I1_text_only | P1 (do agent viết) | không |
| I1 (SAVIER-naive) | P1 | có |

Tổng: 15 prompt × 3 seed × 2 generator × 5 nhánh = 450 ảnh (ít hơn nếu có no-op).
Khi no-op (agent không đề xuất gì), P1 = P_ct: I1 trùng refs_only, còn I1_text_only không được sinh và lấy bằng I0 khi phân tích.

## Dữ kiện đầu vào đã biết (tính tĩnh, chưa chạy)
**Ngân sách văn bản Curator** (4.000 ký tự, chia theo thứ tự trang; số ký tự mỗi trang nhận được):

| prompt | trang → ký tự |
|---|---|
| C001 | Ông đồ 2164 · Thư pháp 1835 · Văn Miếu 0 |
| C005 | Nhã nhạc 3986 · Đàn nguyệt 0 · Điện Thái Hòa 0 |
| C008 | Hội Lim 3812 · Quan họ, Áo tứ thân, Ba tầm, Áo ngũ thân, Khăn vấn 0 |
| C010 | Lễ hội Katé 1173 · Người Chăm 2825 · Tháp Po Klong Garai 0 |
| C012 | Bánh xèo 3990 · Bếp 0 · Rau sống 0 |
| C013 | Tranh Đông Hồ 3957 · Khắc gỗ 0 · Giấy điệp 0 |
| C019 | Ca trù 3991 · Phách, Đàn đáy, Áo dài, Khăn vấn 0 |
| C021 | Nón lá 3388 · Tràng An 612 |
| C025 | Xích lô 3972 · Nhà thờ Lớn 0 |
| C033 | Phở 3988 · Rau thơm 0 |
| C038 | Áo dài 3972 · Đàn tranh 0 |
| C039 | Áo ngũ thân 1873 · Văn tế 2127 · Thờ cúng tổ tiên 0 |
| C042 | Tháp Rùa 2119 · Hồ Hoàn Kiếm 1856 |
| C043 | Vịnh Hạ Long 3993 · Thuyền buồm 0 |
| C044 | Múa lân 3978 · Đình 0 |

**Thực thể được ảnh tham chiếu phủ** (theo `ref_entity_map.json`):

| prompt | n | ảnh SDXL lấy | phủ SDXL | phủ FLUX | phủ nếu dùng hết selected | thiếu ở SDXL |
|---|---:|---|---:|---:|---:|---|
| C001 | 3 | 01.jpg, 02.jpg | 2/3 | 2/3 | 3/3 | Văn Miếu - Quốc Tử Giám |
| C005 | 4 | 01.jpg, 02.webp | 2/4 | 2/4 | 4/4 | đàn nguyệt, trống bản |
| C008 | 7 | 01.jpg, 02.jpg | 7/7 | 7/7 | 7/7 | – |
| C010 | 4 | 01.jpg, 02.webp | 3/4 | 3/4 | 4/4 | tháp Po Klong Garai |
| C012 | 3 | 01.webp, 02.jpeg | 2/3 | 2/3 | 3/3 | rau sống |
| C013 | 3 | 01.jpg, 02.jpeg | 2/3 | 2/3 | 3/3 | ván khắc gỗ |
| C019 | 6 | 01.jpg, 02.webp | 6/6 | 6/6 | 6/6 | – |
| C021 | 3 | 01.webp, 02.webp | 2/3 | 1/3 | 2/3 | áo nâu |
| C025 | 2 | 01.jpg, 02.webp | 2/2 | 2/2 | 2/2 | – |
| C033 | 2 | 01.jpg, 02.jpg | 2/2 | 2/2 | 2/2 | – |
| C038 | 2 | 01.webp, 02.jpg | 2/2 | 2/2 | 2/2 | – |
| C039 | 3 | 01.jpg, 02.webp | 3/3 | 2/3 | 3/3 | – |
| C042 | 2 | 01.jpg, 02.jpeg | 2/2 | 2/2 | 2/2 | – |
| C043 | 2 | 01.jpg, 02.webp | 2/2 | 2/2 | 2/2 | – |
| C044 | 4 | 01.jpg, 02.jpg | 3/4 | 3/4 | 3/4 | sân đình |
| **tổng** | 50 | | **42/50** | **40/50** | 48/50 | |

**Prompt quá dài với FLUX** (T5 cắt ở 512 token; số token của P_ct từ `data/multi/complex_scan.md`): C042 660, C033 559. Hành động của agent
nằm ở **cuối** P1, nên ở hai prompt này FLUX chắc chắn không đọc được chúng; C019 (422) có thể cũng bị cắt sau khi thêm hành động.
Phải đếm token thật của P1 và báo số lượt có hành động bị cắt.

## Điểm yếu đã biết của thiết kế
- **Ít prompt.** Khoảng tin cậy sẽ rộng; "không thấy khác biệt" không có nghĩa là không có. Chỉ hai prompt có hơn 4 thực thể (C008, C019).
- **LEAK chỉ có 6 câu, ở 3 prompt** (C008, C019, C044): không đủ để kết luận H2, chỉ mô tả. BIND có 28 câu ở 12 prompt nên là số đo chính cho H2.
- **LEAK và BIND bị cổng presence làm lệch:** nhánh vẽ đủ thực thể hơn sẽ có nhiều cơ hội rò rỉ hơn. Vì vậy dùng bản có điều kiện (`-cond`): chỉ tính câu
  mà mọi thực thể phụ thuộc đều có mặt ở **cả hai** nhánh đang so.
- **H1 bị trộn với độ quan trọng:** thực thể nhận được văn bản thường là thực thể chính của câu. Vì vậy so **mức tăng**, không so điểm tuyệt đối.
- **H3 có hồi quy về trung bình:** thực thể đạt ở I0 một phần do may mắn, và judge có thể trả lời thất thường. Vì vậy báo kèm REG_seed và dùng REG đã được
  người chấm xác nhận.
- **Judge chưa được kiểm ở mức cue × thực thể.** Xem mục "Kiểm judge".
- **H4 (Observer không gắn thuộc tính với thực thể) không kiểm được** ở pilot này.
- **Hành vi agent khác paper.** Khi cho Mistral xem đúng ảnh I0 của paper (10 prompt đơn), identity cue chỉ trùng ở mức median Jaccard 0,42, dưới ngưỡng
  0,50 đặt trước. Mọi nhánh ở đây dùng chung một môi trường nên so sánh nội bộ vẫn hợp lệ, nhưng số tuyệt đối không so trực tiếp với paper.

## Số đo
Gộp: trung bình qua seed trong từng prompt, rồi bootstrap theo prompt (2.000 lần, KTC 95%). Mọi so sánh là hiệu **ghép cặp** cùng prompt, seed, generator;
báo riêng từng generator. Δ(X − Y) là hiệu của nhánh X trừ nhánh Y.

- **Chính:** E-VCFS, với hai so sánh Δ(I1 − I0) và Δ(I1 − refs_only).
- **Mức đạt:** ESR và AllEnt của I1.
- **Phụ:** BIND-cond, REL, CCR, SCENE, REG/FIX, LEAK-cond (mô tả), mọi số `*-sv`.
- **REG_seed** (mức đổi tự nhiên): tỉ lệ thực thể đạt ở I0 seed a nhưng không đạt ở I0 seed b, trên mọi cặp seed có thứ tự.
- **Kỹ thuật:** số no-op, `_error`, `_truncated` (JSON bị cắt hoặc sai cú pháp nhưng cứu được), số lượt P1 vượt 512 token T5 và số lượt có hành động bị cắt.

## Dự đoán (viết trước khi chạy)
| | Dự đoán | Phép kiểm |
|---|---|---|
| H1a văn bản | Agent giúp nhiều hơn ở thực thể có trang Wikipedia được Curator đọc | Δ E_e (I1 − refs_only) ở nhóm có văn bản **trừ** nhóm không có văn bản > 0 |
| H1b ảnh | Ảnh giúp nhiều hơn ở thực thể có mặt trong ảnh được dùng | Δ E_e (refs_only − I0) ở nhóm được phủ **trừ** nhóm không được phủ > 0 |
| H2 trộn thuộc tính | Ảnh tham chiếu làm gán thuộc tính kém đi | Δ BIND-cond (refs_only − I0) < 0 |
| H3 hồi quy | Sinh lại toàn ảnh làm hỏng thực thể đang đúng | REG_confirmed(I0 → I1) ≥ 20% (xem "Xác nhận hồi quy") |
| H5 VCFS mù | Có lượt E-VCFS tăng mà BIND-cond giảm | tỉ lệ lượt như vậy ở Δ(I1 − I0), chỉ mô tả |
| H6 expansion nhiễu | Expansion không giúp, nhất là ở prompt bị drift | Δ E-VCFS (I0 − A); xem riêng C008, C013, chỉ mô tả |

Với H3, báo thêm REG_seed: nếu REG(I0 → I1) không thấp hơn REG_seed thì sinh lại cùng seed không giữ thực thể đúng tốt hơn sinh ảnh mới.

**Cách gọi kết quả cho H1a, H1b, H2:**
- **Ủng hộ:** đúng chiều ở cả hai generator, và KTC 95% không chứa 0 ở ít nhất một.
- **Gợi ý:** đúng chiều ở cả hai generator, KTC đều chứa 0.
- **Không ủng hộ:** còn lại.

H1a và H1b tính **trong từng prompt** (mức tăng trung bình của nhóm có trừ nhóm không, chỉ ở prompt có cả hai nhóm), rồi bootstrap theo prompt; cách này
loại khác biệt độ khó giữa các prompt. H1a còn 13 prompt. H1b chỉ còn 7 (SDXL) và 8 (FLUX) prompt nên **tối đa là "gợi ý"**.

H3 là "ủng hộ" nếu REG_confirmed ≥ 20% ở cả hai generator, "gợi ý" nếu ở một; nhưng nếu tỉ lệ chọn I0 ở các cặp đối chứng không thấp hơn ở các cặp hồi quy
thì H3 là "không ủng hộ". Điều kiện đối chứng xét riêng từng generator; generator không đạt thì không được tính vào nhãn. Không hiệu chỉnh đa so sánh vì đây là bước thăm dò.

## Tiêu chí quyết định
Các ngưỡng dưới đây chọn theo lý lẽ, **chưa hiệu chỉnh bằng dữ liệu**.

1. **SAVIER-naive đủ tốt** nếu trên **cả hai** generator: ESR(I1) ≥ 75, AllEnt(I1) ≥ 50, và Δ E-VCFS (I1 − refs_only) ≥ −5.
   → Nhánh dự phòng: journal là đánh giá mở rộng + RQ1.
2. **Không đủ tốt** → làm SAVIER-M, thứ tự module theo bằng chứng:

| Kết quả | Làm trước |
|---|---|
| H1a ủng hộ hoặc gợi ý | Evidence card riêng cho từng thực thể (M0) |
| H1b ủng hộ hoặc gợi ý | Ngân hàng ảnh theo thực thể (M0) |
| H2 ủng hộ hoặc gợi ý | Ảnh tham chiếu có mặt nạ vùng (E-global) |
| H3 ủng hộ hoặc gợi ý | Sửa cục bộ, giữ nguyên thực thể đúng (E-local) |

   Nhiều giả thuyết cùng có bằng chứng: "ủng hộ" trước "gợi ý"; cùng mức thì theo thứ tự trong bảng.
3. **Không đủ tốt mà không giả thuyết nào có bằng chứng** → dừng, xem ảnh lỗi và lập giả thuyết mới, chưa viết phương pháp.
4. **Kiểm độ nhạy:** kết luận phải giữ ở bản `*-sv`, khi bỏ unit no-op, và khi bỏ unit có `_error`. Nhãn "ủng hộ" đổi ở một bản thì hạ xuống "gợi ý"; nhãn cao hơn ở
   bản độ nhạy chỉ ghi chú, không nâng. Kết luận "đủ tốt" hoặc "không đủ tốt" đổi ở một bản thì gọi là **không chắc**: không tự chọn nhánh, người phụ trách quyết.
   Riêng FLUX, báo thêm bản bỏ các prompt có hành động bị cắt.

**Quy ước tính:** ngưỡng so với ước lượng điểm, KTC báo kèm. Presence PARTIAL tính là có mặt. Prompt "có hành động bị cắt" là bị cắt ở ít nhất một seed.
Nhóm "có văn bản" xét trang riêng của thực thể; khăn matra (C010) xếp vào nhóm không, dù trang Người Chăm có tả trang phục.

## Kiểm judge (làm trước khi xem bảng kết quả theo nhánh)
- Một tác giả chấm tay **240 câu** lấy ngẫu nhiên phân tầng: 100 cue (gồm cả conditional và contextual), 60 binding + spatial, 40 presence, 30 confusable, 10 leak; chia đều theo generator và nhánh.
- Trang chấm chỉ hiện ảnh và câu; không hiện nhánh, generator, seed, prompt hay câu trả lời của judge.
- So "YES" với "không phải YES". **Judge dùng được** nếu trên 160 câu cue + quan hệ: tỉ lệ khớp ≥ 0,80 **và** Cohen κ ≥ 0,40.
- Không đạt: không quyết nhánh theo số của judge; chấm tay thêm hoặc thử judge khác trước.
- Giới hạn: một người chấm, cũng là tác giả đã duyệt contract.

## Xác nhận hồi quy (sau kiểm judge, trước khi xem bảng kết quả)
REG theo judge không phân biệt được hỏng thật với judge trả lời thất thường: judge trả lời ngẫu nhiên cũng cho REG 30–55%. Vì vậy người chấm xác nhận bằng mắt.
- Mỗi generator lấy tối đa **30 ca hồi quy** (thực thể direct đạt ở I0, không đạt ở I1, cùng seed) và **10 ca đối chứng** (đạt ở cả hai nhánh), chọn ngẫu nhiên, trộn lẫn.
- Trang chấm hiện hai ảnh trái/phải theo thứ tự ngẫu nhiên, tên thực thể và các cue `required` của nó; hỏi ảnh nào thể hiện thực thể đúng hơn: Trái / Phải / Ngang nhau.
  Không hiện nhánh, generator, loại ca hay điểm.
- **REG_confirmed = REG × tỉ lệ ca hồi quy mà người chấm chọn ảnh I0.** Báo kèm tỉ lệ chọn I0 ở đối chứng và REG_seed.
- Không áp dụng cho các bản độ nhạy: ở đó dùng cùng tỉ lệ xác nhận nhân với REG của bản đó.

## Cổng kỹ thuật (trên máy thuê, trước pilot)
1. `verify_ref_freeze.py`: 0 lỗi; git sạch, đúng commit khóa.
2. Parity sinh ảnh S001–S010: rA ≤ 0,30 và rI ≤ 0,30, không quá 2/10 prompt có d/s > 0,60. Phần LLM: cấu trúc 10/10; noop và Jaccard chỉ báo cáo.
3. Thử cả chuỗi với C008 và C042, seed 1234, cả hai generator: đủ ảnh mọi nhánh, không Traceback, không `_error`.
   Nạp judge và hỏi 10 câu chỉ để kiểm nó trả lời đúng định dạng; không tính hay xem điểm.

Trượt cổng nào thì dừng, không chạy pilot.

## Quy tắc khi chạy
- Thiếu ảnh hoặc Traceback: chạy lại đúng lệnh cũ (stage tự bỏ qua phần đã xong), ghi lại.
- `_error` của agent là hành vi của hệ thống: giữ nguyên, không chạy lại, tính vào kết quả. Sau stage llm, script đếm và tự dừng nếu hơn 20% unit có `_error`.
- Không đổi seed, prompt, tham số hay phiên bản giữa chừng. Không xem điểm từng phần để quyết định chạy tiếp.
- Trần thời gian thuê: **15 giờ**. Chạm trần thì tải kết quả về rồi hỏi.
- Tải `runs/p1/` về và kiểm đủ file (sha256) trước khi hủy máy.

## Lệnh
```bash
bash scripts/vast/parity.sh      # cổng 2
bash scripts/vast/pilot.sh       # gen0 → llm → gen1 → eval, 6 run dir; nhánh refs_only và I1_text_only bật sẵn
```

## Ước tính tài nguyên
Pilot khoảng 7–8 GPU-giờ, cộng khoảng 2–3 giờ cài đặt, tải trọng số và ba cổng kỹ thuật [ước tính từ transcript paper, chưa đo trên dev15].

## Việc phải xong trước khi khóa
- [x] Đồng bộ ba thay đổi còn lại của SAVIER `a29636d`, test qua (`2d1320d`).
- [x] `pilot.sh` bật `--text-only-arm`; lệnh chấm có đủ các cặp so sánh.
- [x] `scripts/analyze_pilot.py` tính đủ các số trên, chạy được với judge giả.
- [x] Trang chấm tay 240 câu.
- [x] Trang xác nhận hồi quy; `analyze_pilot.py` theo quy tắc mới của H1 và H3.
- [x] Người phụ trách duyệt ngưỡng (2026-12-31).
- [x] Người phụ trách duyệt thay đổi quy tắc H1, H3 và kết luận "không chắc".
- [x] Điền mục "Khóa".

## Khóa
- Ngày: 2026-12-31
- Commit code: `c30da6b` (commit khóa chỉ đổi file này)
- Người duyệt: người phụ trách (dwctien)
- Nơi chạy: một máy thuê 1 × A100 80 GB

GPU, driver, build torch được ghi tự động trong `run.json`.
