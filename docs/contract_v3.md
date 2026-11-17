# Contract v3 — đánh giá theo thực thể cho prompt phức

File: `data/multi/contracts_v3_dev15.json` (bản nháp, sinh từ `scripts/build_contracts_v3.py`).
Công cụ chấm: `scripts/eval_multi.py` + `savier_m/` · test: `tests/test_eval_multi.py`.
Chỉ dùng để **đánh giá**, không dùng lúc inference. Phải duyệt và đóng băng trước khi sinh ảnh.

## Khác v2
v2 có một thực thể cho mỗi prompt. v3 tách prompt thành nhiều thực thể, mỗi thực thể có cue riêng, rồi thêm
quan hệ (ai mặc/cầm/chơi gì, cái gì ở đâu), kiểm tra rò rỉ thuộc tính và vài sự kiện không văn hóa của P0.
Câu hỏi vẫn là nguyên tử kiểu DSG: một ảnh + một câu → YES / PARTIAL / NO, judge không thấy prompt hay nhánh.

## Schema (mỗi prompt)
| Trường | Ý nghĩa |
|---|---|
| `entities[]` | `eid`, `name_vi` (khớp `prompts_complex.json`), `kind`, `evaluable` (`direct` hoặc `contextual`), `carrier` (ai/cái gì mang thực thể trong cảnh), `presence` (câu kiểm tra tồn tại, trung tính văn hóa), `required[]` (cue), `confusables[]`, `from_v2` |
| `required[]` | `id`, `statement` (tự đủ nghĩa), `importance` 1–3, `scoring` (`required` tính điểm, `conditional` chỉ báo cáo), `source`, `from_v2` nếu lấy từ v2 |
| `relations[]` | `group` `binding` (gán thuộc tính) hoặc `spatial`; `depends_on` = các thực thể phải có mặt |
| `leaks[]` | thuộc tính hiện trên sai người/vật (YES = xấu); `depends_on` |
| `scene[]` | sự kiện không văn hóa của P0 (màu, giờ, bối cảnh) |
| `verification` | `status` (`llm_draft` → `verified`), `reviewed_by`, `notes_vi` |

Thực thể `contextual` (sự kiện như hội Lim, lễ hội Katê) không nhìn thấy trực tiếp: vẫn chấm nhưng báo riêng, không vào E-VCFS/ESR/AllEnt.

## Metric (định nghĩa đầy đủ trong `savier_m/metrics.py`)
| Metric | Cách tính | Tốt khi |
|---|---|---|
| E-VCFS | trung bình E_e trên thực thể direct; E_e = trung bình có trọng số của cue `required`, bằng 0 nếu presence = NO | cao |
| ESR / AllEnt | tỉ lệ thực thể có E_e ≥ τ (mặc định 0.75) / cả prompt đạt hết | cao |
| BIND / REL | quan hệ binding / spatial, bằng 0 nếu thiếu thực thể phụ thuộc | cao |
| LEAK | tỉ lệ rò rỉ thuộc tính; không tính rò rỉ nếu thiếu thực thể | thấp |
| CCR | tỉ lệ look-alike văn hóa khác | thấp |
| SCENE, E-cond, E-ctx | sự kiện P0, cue conditional, thực thể contextual | cao |
| REG / FIX | giữa hai nhánh cùng seed: thực thể đạt → hỏng / hỏng → đạt | REG thấp |

Gộp: trung bình qua seed trong từng prompt trước, rồi bootstrap theo prompt (giống `eval_metrics.py`).

## Nội dung bản nháp dev15
| | Số lượng |
|---|---:|
| Thực thể | 50 (2 contextual) |
| Cue `required` / `conditional` | 112 / 26 |
| Cue tái dùng từ v2 (đã người duyệt) | 44 / 138 |
| Confusable | 80 |
| Quan hệ binding / spatial | 28 / 21 |
| Leak / scene | 6 / 8 |
| Câu hỏi judge cho 1 ảnh mỗi prompt | 331 |

Mọi URL nguồn (108) đã kiểm tra là tồn tại trên Wikipedia. Nội dung cue chưa được người duyệt.

## Cần người duyệt kỹ (nguồn yếu hoặc viết theo hiểu biết chung)
- **C005 trống bản**: không có trang Wikipedia riêng.
- **C010 áo dài Chăm, khăn matra**: không có nguồn cho "matra"; cue dựa vào mô tả khăn/áo nam Chăm trong trang Người Chăm.
- **C019 đàn đáy (hộp hình thang), trống chầu**: trang "Trống chầu" là trang định hướng, dùng tạm Trống đế.
- **C021 áo nâu**: không có trang riêng.
- **C043 thuyền buồm cánh dơi**: trang Thuyền buồm không tả buồm cánh dơi.
- **C044 quạt mo**: trang Múa lân tả Ông Địa cầm quạt giấy, khác prompt.
- Ghi chú chi tiết từng prompt nằm trong `verification.notes_vi`.

## Quy trình duyệt
1. Đọc từng prompt trong JSON (hoặc sửa `scripts/build_contracts_v3.py` rồi chạy lại).
2. Sửa/xóa cue sai; đặt `verification.status = "verified"`, `reviewed_by`, thêm ghi chú thay đổi.
3. `python -X utf8 scripts/eval_multi.py validate` và `python -m pytest tests/test_eval_multi.py -q`.
4. Commit để đóng băng trước khi sinh ảnh Phase 1.
