# Research log — savier-multi

Nhật ký theo ngày, **chỉ ghi thêm** (không sửa mục cũ; nếu mục cũ sai thì ghi mục mới đính chính và trỏ về).
Mỗi ngày: **Đã làm** · **Quyết định** (kèm lý do) · **Mở** (việc/câu hỏi còn treo). Kết luận đã có bằng chứng
chuyển sang `findings.md`; thí nghiệm có protocol riêng trong `experiments/`.

Trước repo này: SAVIER (SOICT 2026) trên 50 prompt đơn, commit `a22409f`…`f143b00` (2026-09-19 → 09-20), xem README.

---

## 2026-11-14

**Đã làm**
- Clone SAVIER sang repo này, thêm `CLAUDE.md`, `docs/review.md`, `docs/plan.md`, bộ `prompts_complex.json` (`c6d651f`).
- Phase 0 bước 1: quét 50 expansion Culture-TRIP của bộ complex → `data/multi/complex_scan.md` (`dd0329b`).
- Phase 0 bước 2: chọn dev15 → `data/multi/dev15.{txt,md}`; 35 prompt còn lại là test (`dd0329b`).
- Ánh xạ 196 ảnh `selected/` → thực thể bằng trang HTML tạm (người dùng gán tay) → `data/multi/ref_entity_map.json`.
- Đóng băng ảnh tham chiếu bộ complex: `data/multi/ref_freeze_manifest.json` (sha256 từng ảnh, 21:37 +07) (`dd0329b`).

**Quyết định**
- dev15 = C001 C005 C008 C010 C012 C013 C019 C021 C025 C033 C038 C039 C042 C043 C044. Lấy dư prompt nhiều thực thể và
  drift nặng (median scene_keep 0.42 so với 0.58 ở test) để kiểm H1–H6 → **không báo kết quả chính trên dev**.
- Ảnh tham chiếu complex nằm ở `data/reference_images_complex/` (candidates = top-20 Bing theo prompt; selected = 3–4 ảnh
  tác giả chọn/tự tìm thêm). Gọi là *curated reference setting*.
- Làm ánh xạ ảnh→thực thể **trước** khi đóng băng, đóng băng cả hai cùng lúc (ánh xạ là lượt soát cuối của `selected/`).
- Đóng băng dù còn 9 thực thể không có ảnh; ghi là lỗ hổng đã biết trong manifest (dev15 chỉ có C044 "sân đình").
- `.gitignore` chặn thêm `.jpeg/.webp/.gif` (trước đó chỉ chặn `.png/.jpg`).
- User study sau này **không** dùng ảnh `selected/` làm ảnh mẫu cho người chấm (đo độ giống ảnh tham chiếu thay vì độ đúng
  văn hóa, nhánh có ảnh được lợi oan); cần bộ riêng, không trùng, thể hiện khoảng biến thể vùng miền.

**Mở**
- Ảnh tham chiếu bộ simple vẫn chưa rõ vị trí.
- Ảnh có nhiều thực thể (8 ảnh gán 6–7 thực thể) khó dùng cho gắn ảnh theo vùng ở SAVIER-M.

## 2026-11-17

**Đã làm**
- Phase 0 bước 4: bản nháp contract v3 cho dev15 (50 thực thể, quan hệ, rò rỉ, cảnh) + công cụ chấm theo thực thể
  `scripts/eval_multi.py` + `savier_m/` + test CPU (`3d82c31`). Kiểm tồn tại 108 URL Wikipedia nguồn.
- Trang HTML duyệt contract (`scripts/review_contracts_html.py`, file sinh ra bị gitignore); người dùng (dwctien) duyệt
  cả 15 prompt → `data/multi/contracts_v3_dev15_review.json`.
- Đóng băng contract v3 dev15 = bản nháp + review (`da0cfce`, 23:10 +07). 11 test qua.

**Quyết định**
- Bản nháp (`contracts_v3_dev15_draft.json`) và review được lưu **tách nhau** để mọi thay đổi của người duyệt truy được.
- C010: cue áo dài Chăm viết lại trung tính giới, giữ `required` mức 3 — trang vi.wikipedia "Người Chăm" ghi lễ phục
  "cả nam và nữ thiên về màu trắng"; ghi chú nháp cũ ("áo trắng chỉ đúng với nam") là sai. `adc_loose_cut` → conditional
  (không có nguồn).
- C005: cue v2 `nn_mixed_instruments` → conditional. Cue v2 được duyệt cho S033 (dàn nhạc không định rõ); C005 chỉ nêu
  đàn nguyệt và trống bản nên ảnh đúng có thể bị phạt oan. Bài học: cue v2 tái dùng vẫn phải kiểm theo prompt mới.
- Hai mức xác minh: `status = verified` (prompt đã được người duyệt) ≠ `source_unverified` (cue không có nguồn xác nhận).
  13 cue tính điểm bị gắn cờ; metric báo thêm bản `*-sv` bỏ các cue này để kiểm độ nhạy. Danh sách cờ không phải kiểm toàn bộ.
- **GPU: ưu tiên HPC Khoa (miễn phí); vast.ai chỉ khi HPC khan hiếm và phải hỏi trước (tốn phí).** Thông tin cụm: `docs/gpu/`.
- Mở research log (`research/`) theo nếp CTIG: log theo ngày + findings + protocol thí nghiệm khóa trước khi chạy.

**Đính chính**
- Ngày 14/11 trong phiên làm việc đã nói "SDXL cắt mọi expansion ở 77 token CLIP". **Sai**: `savier/generators.py` dùng compel
  nối các đoạn sau 77 token (chỉ pooled embedding lấy từ đoạn đầu). Giới hạn cắt thật là FLUX `max_sequence_length=512`
  (6/50 prompt complex vượt). Đã ghi đúng trong `findings.md`.

**Mở**
- Phase 1 trên HPC: mọi GPU là A100 40 GB, còn README ghi Mistral-24B (~48 GB bf16) + SDXL cần một GPU 80 GB → phải chia
  nhiều GPU, tách giai đoạn, hoặc lượng tử hóa (đổi hành vi, cần cờ riêng). Chưa chọn.
- Nguồn chưa kiểm chứng: trống bản (C005), khăn "matra" (tên gọi), đàn đáy hình thang + trống chầu (C019), buồm cánh dơi (C043),
  quạt mo (C044, trái với trang Múa lân ghi quạt giấy).
- `docs/gpu/` chứa IP nội bộ và tên tài khoản: chưa commit, chờ xác nhận repo riêng tư hay công khai.

## 2026-11-18

**Quyết định**
- `docs/gpu/` (thông tin HPC Khoa) là tài liệu riêng → **gitignore**, không commit, vì repo có collaborator. Giải quyết mục
  "Mở" cuối ngày 17/11. File được commit chỉ giữ phần tóm tắt chung (A100 40 GB, giới hạn 4 GPU/12 CPU, quy tắc vùng lưu trữ),
  không chép IP, tên tài khoản hay đường dẫn riêng.
