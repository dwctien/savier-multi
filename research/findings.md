# Findings — savier-multi

Những gì đã biết, cập nhật khi có kết quả mới. Mỗi mục ghi **bằng chứng ở đâu** và **cỡ mẫu**. Mục nào đổi trạng thái
(giả thuyết → có bằng chứng, hoặc bị bác) thì sửa tại chỗ và ghi một dòng trong `log.md`.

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
- **Ảnh tham chiếu không phủ hết thực thể**: 9/147 vị trí thực thể không có ảnh `selected/` nào (dev15: C044 "sân đình");
  phần lớn ảnh mang 2–3 thực thể, 8 ảnh mang 6–7 thực thể (`ref_entity_map.json`, `ref_freeze_manifest.json`).

### Contract v3 dev15 (`data/multi/contracts_v3_dev15.json`, `docs/contract_v3.md`)
- 50 thực thể (2 contextual), 331 câu hỏi judge cho một ảnh mỗi prompt; 44/138 cue tái dùng từ v2.
- 13 cue tính điểm không có nguồn xác nhận; 4 thực thể chỉ có cue loại này (trống bản, trống chầu, thuyền buồm cánh dơi,
  quạt mo) → bị loại khỏi metric `*-sv`.
- Cue v2 không tự động đúng khi chuyển sang prompt đa thực thể (ví dụ `nn_mixed_instruments` ở C005).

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
- Chạy Mistral-24B thế nào trên A100 40 GB mà không đổi hành vi so với baseline?
- Judge Qwen2.5-VL-7B có đáng tin ở mức cue × thực thể không? Cần nhãn người trên một tập con và judge thứ hai.
- Kết luận giữa các nhánh có đổi giữa metric chính và bản `*-sv` không?
