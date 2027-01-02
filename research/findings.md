# Findings — savier-multi

Những gì đã biết, cập nhật khi có kết quả mới. Mỗi mục ghi **bằng chứng ở đâu** và **cỡ mẫu**. Mục nào đổi trạng thái
(giả thuyết → có bằng chứng, hoặc bị bác) thì sửa tại chỗ và ghi nhật ký làm việc (riêng, không commit).

## Đã có bằng chứng

### Từ SAVIER (bộ simple, 50 prompt, 1 seed) — README, `docs/review.md`
- **Ảnh tham chiếu mang phần lớn mức tăng.** VCFS SDXL 55.6 → 69.6 với SAVIER, nhưng refs-only đạt 72.3; FLUX 59.1 → 67.3,
  refs-only 65.3. Agent chỉ thêm lợi ích nhỏ (có ý nghĩa thống kê duy nhất ở CAIRE-VN trên FLUX).
- **Nhiễu 1 seed lớn**: điểm một prompt dao động 26–33 điểm khi đổi text nhẹ → kết quả chính cần ≥3 seed.
- Prompt đa thực thể **chưa được đánh giá** trong paper.

### Dữ liệu bộ complex (Phase 0, `data/multi/complex_scan.md`, n = 50 prompt)
- **Expansion Culture-TRIP dài**: median 207 từ (P0: 24), 283 token CLIP, 312 token T5. Mọi expansion bắt đầu bằng nguyên P0 (50/50).
- **Giới hạn độ dài thực sự**: SDXL không cắt (compel nối các đoạn > 77 token, pooled embedding chỉ từ đoạn đầu —
  `savier/generators.py`); FLUX cắt ở 512 token T5 → **6/50** expansion bị cắt đuôi.
- **Drift rõ ràng**: C013 chuyển sang tiếng Trung giữa chừng và đổi giấy điệp thành giấy dó (1/50 có ký tự CJK);
  C008 giữ được 0.13 cảnh (tự chấm của Culture-TRIP); 14/50 có so sánh với văn hóa nước ngoài.
  Median scene_keep 0.53. Chỉ số "giữ tên thực thể" là heuristic (dò tên tiếng Việt trong văn bản tiếng Anh), không dùng làm kết luận.
- **Ảnh tham chiếu không phủ hết thực thể**: 9/147 vị trí thực thể không có ảnh `selected/` nào (dev15: C021 "áo nâu", C044 "sân đình");
  phần lớn ảnh mang 2–3 thực thể, 8 ảnh mang 6–7 thực thể (`ref_entity_map.json`, `ref_freeze_manifest.json`).

### Contract v3 dev15 (`data/multi/contracts_v3_dev15.json`, `docs/contract_v3.md`)
- 50 thực thể (2 contextual), 331 câu hỏi judge cho một ảnh mỗi prompt; 44/138 cue tái dùng từ v2.
- 13 cue tính điểm không có nguồn xác nhận; 4 thực thể chỉ có cue loại này (trống bản, trống chầu, thuyền buồm cánh dơi,
  quạt mo) → bị loại khỏi metric `*-sv`.
- Cue v2 không tự động đúng khi chuyển sang prompt đa thực thể (ví dụ `nn_mixed_instruments` ở C005).

### Đầu vào của SAVIER-naive trên dev15 (tính tĩnh từ code, chưa chạy model; 2026-11-18)
- **Ngân sách văn bản của Curator dồn vào thực thể đầu.** Curator chia 4.000 ký tự cho các trang theo thứ tự; trang đầu
  thường lấy gần hết. Ở **13/15** prompt chỉ 1–2 trang đầu nhận được chữ (C008: 7 thực thể, chỉ trang Hội Lim được đọc).
  Ngoài ra Curator giới hạn 3 identity cue cho cả prompt, không theo thực thể. Đây là cơ chế cụ thể của H1 (phần văn bản);
  ảnh hưởng lên ảnh sinh chưa đo. Bảng: `experiments/P1-pilot/protocol.md`.
- **Ảnh tham chiếu lấy theo tên file, không theo thực thể.** `reference_images()` lấy 2 file đầu (FLUX dùng 1). Phủ
  42/50 thực thể với SDXL, 40/50 với FLUX, 48/50 nếu dùng hết `selected/`. Ảnh cảnh nhiều thực thể làm phủ cao ở C008, C019.
- 7/50 thực thể dev15 không có bài Wikipedia riêng (trống bản, thuyền rồng, khăn matra, trống chầu, áo nâu, ông Địa, quạt mo).

### Hạ tầng (2026-11-18)
- File `.fp16.safetensors` của SDXL base trùng từng bit với file fp32 ép xuống fp16 (cách paper nạp) trên **mẫu** 36 tensor
  của unet, text_encoder, text_encoder_2; tên tensor và shape khớp toàn bộ. Kiểm toàn bộ: `scripts/check_sdxl_fp16.py` [chưa chạy; không cần cho Phase 1 vì chạy fp32 trên vast].

### Đối chiếu với ảnh và văn bản của paper (SDXL, S001–S010, seed 5000; ngưỡng đặt trước lần so đầu)
Số đo: r = median tỉ số giữa sai khác của ảnh sinh lại so với ảnh paper và sai khác A–I0 của chính paper (Tốt ≤ 0,10; Chấp nhận ≤ 0,30).
- **Lần 1 không qua phần generator** (rA 0,493; rI 0,460; 4/10 prompt có dA/s > 0,60). Đường sinh SDXL của repo khi đó khác SAVIER
  `a29636d` ở ba điểm: guidance 5.0 thay vì 6.5; prompt ngắn (≤ 75 token CLIP) cũng qua compel thay vì đưa thẳng văn bản; cách đệm
  embedding rỗng cho prompt dài.
- **Lần 2 qua phần generator, mức Tốt** (rA 0,045; rI 0,058; 0/10 prompt > 0,60), sau khi đồng bộ `savier/generators.py` và phiên bản
  thư viện với `a29636d`. Code và phiên bản đổi cùng lúc nên chưa tách được phần đóng góp của từng thay đổi.
- **Phần LLM, lần 2** (Mistral trên chính I0 của paper): cấu trúc đầu ra 10/10, noop trùng 10/10, nhưng P1 và actions trùng 0/10 và
  median Jaccard của identity cue 0,42, **dưới ngưỡng 0,50** (lần 1: 0,75, với bộ phiên bản khác). Văn bản agent ở môi trường này không
  tái lập được văn bản của paper; thí nghiệm sau phải ghi điều này như một giới hạn.
- Phạm vi: chỉ A và I0, 10 prompt, một seed. **Chưa phủ nhánh có ảnh tham chiếu** (refs-only, I1). Lần 2 được so sau khi đã biết kết quả
  lần 1. Bằng chứng: `runs/parity/report.md`, `runs/parity/v2/report.md` (không commit); commit chạy lần 2: `3bd3ba8` cộng torchvision 0.21.0.

## Chưa có bằng chứng (giả thuyết, từ `docs/review.md`)
Trạng thái: tất cả **chưa kiểm**. Pilot Phase 1 (dev15 × 2 generator × 3 seed) được thiết kế để kiểm chúng.
- **H1 Ngân sách**: nhiều thực thể chia nhau token và slot ảnh tham chiếu → điểm theo thực thể giảm khi số thực thể tăng.
- **H2 Concept bleeding**: IP-Adapter toàn cục trộn đặc trưng giữa thực thể (SDXL ≤2 ảnh, FLUX 1 ảnh) → LEAK tăng ở nhánh có ảnh.
- **H3 Sinh lại toàn ảnh gây hồi quy**: thực thể đúng ở I0 hỏng ở I1, xác suất ~(1−r)^k → REG tăng theo số thực thể.
- **H4** Một báo cáo Observer không gắn thuộc tính với từng thực thể.
- **H5** VCFS mù với gán sai thuộc tính → VCFS cao trong khi BIND/LEAK xấu.
- **H6** Baseline Culture-TRIP bị nhiễu do drift/độ dài (C013, C008 là ca thử).

## Kết quả âm đáng giữ
- (chưa có)

## Câu hỏi mở
- SAVIER-naive trên complex đã đủ tốt chưa? Nếu có → nhánh dự phòng (journal = đánh giá mở rộng + RQ1).
- ~~Chạy Mistral-24B thế nào trên A100 40 GB mà không đổi hành vi so với baseline?~~ Không chạy trên HPC: chạy trên 1 GPU 80 GB (vast.ai), xem log 18/11 và 25/11.
- Judge Qwen2.5-VL-7B có đáng tin ở mức cue × thực thể không? Chấm tay 240 câu (một người): khớp 126/160 = 0,79, κ 0,57 trên câu cue và quan hệ, **trượt cổng 0,80**.
  Vẫn là judge chính. Judge thứ hai (Qwen3-VL-8B) cùng 160 câu: 121/160 = 0,76, κ 0,49, **cũng trượt cổng**. Bằng chứng: `experiments/P1-pilot/analysis.md`.
- Kết luận giữa các nhánh có đổi giữa metric chính và bản `*-sv` không?
