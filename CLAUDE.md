# CLAUDE.md — savier-multi

Repo này là nhánh phát triển của **SAVIER** (SOICT 2026, đã accepted) sang **prompt đa thực thể văn hóa**,
hướng tới bài journal. Bản clone từ repo SAVIER (tag gốc: camera-ready); không đẩy ngược về repo đó.

## Quy ước chung
- Tài liệu và comment bằng **tiếng Việt**, thuật ngữ kỹ thuật giữ tiếng Anh; tên biến bằng tiếng Anh.
- Tách **đã kiểm chứng** (đã chạy, đã đọc) với **suy đoán**. Không bịa số, tên checkpoint, phiên bản.
- Việc tốn GPU hoặc tiền, hoặc khó đảo ngược: hỏi người phụ trách trước.
- Không commit ảnh, `results/`, checkpoint, `.env`. `results/` đã nằm trong `.gitignore`.

## Đọc trước khi làm
- `docs/review.md` — tóm tắt review hệ thống và hướng journal.
- `docs/plan.md` — kế hoạch từng phase.
- `research/findings.md` — đã biết / giả thuyết / kết quả âm / câu hỏi mở.
- `research/experiments/<id>/protocol.md` (+ `analysis.md` sau khi chạy).

## Dữ liệu và ảnh tham chiếu
- Ảnh tham chiếu bộ complex: `data/reference_images_complex/` (ảnh bị gitignore, không commit). `candidates/<pid>/` = top-20 Bing
  theo prompt; `selected/<pid>/` = 3–4 ảnh tác giả chọn/tự tìm thêm. Ánh xạ ảnh→thực thể: `data/multi/ref_entity_map.json`.
  **Đã đóng băng 2026-11-14** (`data/multi/ref_freeze_manifest.json`, sha256 từng ảnh): không sửa `selected/`;
  kiểm bằng `scripts/verify_ref_freeze.py`.
- User study: không dùng ảnh `selected/` làm ảnh mẫu cho người chấm (vòng tròn); cần bộ riêng, không trùng.
- Khi nói về ảnh tham chiếu: gọi là "curated reference setting" (do tác giả chọn từ ảnh tìm được), không mô tả như retrieval tự động.

## Chạy GPU
Pipeline tách giai đoạn (Mistral-Small-3.1-24B bf16 + SDXL/FLUX cần GPU 80 GB, hoặc chia nhiều GPU 40 GB):
`savier_m/staged.py`, `scripts/run_staged.py`, `scripts/hpc/` (Slurm), `scripts/vast/` (một máy thuê 80 GB).
Lượng tử hóa làm đổi hành vi so với baseline nên phải đặt sau cờ riêng và ghi rõ.

## Cấu trúc
- `savier/` — pipeline gốc: `agents.py` (Curator/Observer/Refiner + machine checks + `build_P1`), `pipeline.py`
  (arms A / I0 / I1), `generators.py` (SDXL + IP-Adapter Plus, FLUX + XLabs IP-Adapter), `llm.py`, `wiki.py`.
- `savier_m/` — phần mở rộng cho đa thực thể (staged, contracts v3, judge, metrics, review; SAVIER-M: `agents_m`, `generators_m`, `p2` sinh, `p2_eval` chấm và chọn).
- `scripts/` — `run_savier.py`, `run_staged.py`, `eval_metrics.py`, `eval_multi.py`, `fetch_wiki.py`, `ablation_table.py`, …
- `data/` — `prompts_simple.json`, `contracts_v2.json` (50 prompt đơn, đã đóng băng), `culture_trip/` (S001–S050, C001–C050),
  `wiki_curated/`, `multi/` (prompts_complex.json, dev15, contract v3 dev15, map).
- `research/` — `findings.md`, `experiments/<id>/protocol.md` + `analysis.md`.

## Tóm tắt SAVIER hiện tại
P0 → Culture-TRIP expansion → I0. Curator (từ P0 + Wikipedia chọn tay) tạo Preservation Card + Evidence Card;
Observer (không thấy prompt) mô tả I0; Refiner ra ≤3 hành động dương + drop_phrases. P1 = P0 + expansion rút gọn +
"Keep clearly visible" + actions, sinh lại **một lần**, **cùng seed (5000)**, kèm ảnh tham chiếu (SDXL ≤2, scale 0.5;
FLUX 1 ảnh, scale 0.6). Không negative prompt. Cả 3 agent dùng một Mistral-Small-3.1-24B.
Ablation cho thấy **ảnh tham chiếu mang phần lớn mức tăng**; agent thêm lợi ích nhỏ (chỉ CAIRE-VN trên FLUX có ý nghĩa).

## Dữ kiện về bộ prompts_complex (50 prompt)
2 thực thể: 19 prompt; 3: 20; 4: 11 (C008 và C019 viết lại còn 4 ngày 2027-01-01; câu cũ ở `research/experiments/P1-pilot/inputs/`). 136 thực thể khác nhau, 39 thực thể trùng với bộ simple
(xuất hiện ở 34/50 prompt). Expansion Culture-TRIP dài hơn (median 207 từ vs 126) và có drift (đã thấy ở C008, C019 bản cũ). Expansion của C006 (viết lại 2027-01-02), C008, C019 đang chờ chạy lại, code từ chối dùng.
Contract v3: dev15 (`data/multi/contracts_v3_dev15.json`, đã đóng băng, ứng với câu cũ của C008, C019); test35 và câu mới của C008, C019 (`contracts_v3_test35.json`, `contracts_v3_c008_c019.json`)
đóng băng 2027-01-02 (`contract_freeze_manifest.json`), nhưng mới 8/37 được người đọc đủ: xem `verification.review_level`.

## Quy ước nghiên cứu
- Giữ nguyên hành vi pipeline gốc; mọi thay đổi đặt sau cờ/tham số mới hoặc module mới (ví dụ `savier_m/`), để còn so với baseline.
- Mọi thí nghiệm: ghi config + seed + commit hash; ≥3 seed cho kết quả chính; tách dev (~15) / test (~35).
- Không dùng contract để suy luận lúc inference (chỉ dùng để đánh giá).
- Việc chưa xác minh phải ghi rõ là chưa xác minh (xem mục cuối `docs/review.md`).
- Mỗi thí nghiệm tốn GPU: viết và commit `research/experiments/<id>/protocol.md` **trước** khi chạy (xem README trong đó).
- Có kết quả hoặc bằng chứng mới thì cập nhật `research/findings.md`.
