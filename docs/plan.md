# Kế hoạch

## Phase 0 — Chuẩn bị (không cần GPU)
1. Quét toàn bộ 50 file `data/culture_trip/C*.json`: độ dài, số token CLIP/T5, dấu hiệu drift; xuất bảng.
2. Chọn ~15 prompt dev từ complex (phủ số thực thể 2–7, loại thực thể, quan hệ; có cả prompt chứa thực thể trùng simple). Ghi vào `data/multi/dev15.txt`.
3. ~~Xác định nơi lưu ảnh tham chiếu~~ Xong: `data/reference_images_complex/selected`, ánh xạ ảnh→thực thể ở
   `data/multi/ref_entity_map.json`, đóng băng 2026-11-14. 9 thực thể chưa có ảnh (2 thuộc dev15: C021 "áo nâu", C044 "sân đình"), xem manifest.
4. Viết contract v3 cho dev15 (thực thể + quan hệ + confusables) và công cụ chấm theo thực thể.
   Bản nháp xong (`data/multi/contracts_v3_dev15.json`, `scripts/eval_multi.py`, xem `docs/contract_v3.md`).
   **Còn lại: người duyệt contract rồi đóng băng trước Phase 1.**

## Phase 1 — Pilot baseline (cần GPU, hỏi trước)
GPU: HPC Khoa, pipeline tách giai đoạn (Mistral bf16 trên 2 × A100 40 GB) (chi tiết cách chạy: `scripts/hpc/`, `scripts/vast/`). Protocol nháp: `research/experiments/P1-pilot/protocol.md`.
Chạy A, I0, refs-only, SAVIER-naive trên dev15 × 2 generator × 3 seed. Đo ESR/AllEnt, BIND, LEAK, REG.
Quyết định: nếu SAVIER-naive đã tốt → nhánh dự phòng; nếu hỏng → xác định H1–H6 nào đóng góp (ablation).

## Phase 2 — SAVIER-M tối thiểu
M0 + M1 + M2 + M3 rule-based, thực thi E-local (inpaint) trước; sau đó E-global nếu pilot cho thấy cần.

## Phase 3 — Đánh giá đầy đủ
Test ~35 prompt, ≥3 seed, nhãn người, judge thứ hai, ImageRAG, ablation nguồn ảnh.

## Quyết định đang chờ
- Có thêm judge thứ hai nào.
