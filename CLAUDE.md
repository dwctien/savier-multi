# CLAUDE.md — savier-multi

Repo này là nhánh phát triển của **SAVIER** (SOICT 2026, đã accepted) sang **prompt đa thực thể văn hóa**,
hướng tới bài journal. Đây là bản clone từ `D:\Projects\SAVIER` (tag gốc: camera-ready); không đẩy ngược về repo đó.

## Người dùng và cách làm việc
- Sinh viên CS Việt Nam, co-first author của SAVIER. Trao đổi bằng **tiếng Việt**, thuật ngữ kỹ thuật giữ tiếng Anh.
- Bất kỳ chỗ nào code thật (CTIG) / code public (SAVIER) / paper không khớp nhau là **chủ ý**, không phải lỗi. Đừng "sửa cho khớp".
- Ngắn gọn, đơn giản. Hỏi trước khi làm việc tốn GPU/tiền hoặc khó đảo ngược.
- Không commit ảnh, `results/`, checkpoint, `.env`. `results/` đã nằm trong `.gitignore`.

## Các thư mục liên quan (chỉ đọc nếu không nói khác)
- `D:\Projects\CTIG` — workspace nghiên cứu thật (code đầy đủ: `ctig/stages/websearch.py|refcrop.py|refindex.py`,
  `ctig/agents/inpaint.py|vietrepair.py|copilot.py`, `scripts/run_arms.py`, `docs/HANDOFF.md`, `research/findings.md`).
  **Chỉ đọc, không sửa.** Cần gì thì copy/viết lại trong repo này.
- `D:\Projects\SAVIER` — code public, giữ nguyên bản paper.
- Ảnh tham chiếu bộ complex: `data/reference_images_complex/` (ảnh bị gitignore, không commit). `candidates/<pid>/` = top-20 Bing
  theo prompt; `selected/<pid>/` = 3–4 ảnh tác giả chọn/tự tìm thêm. Ánh xạ ảnh→thực thể: `data/multi/ref_entity_map.json`.
  **Đã đóng băng 2026-11-14** (`data/multi/ref_freeze_manifest.json`, sha256 từng ảnh): không sửa `selected/`.
  Ảnh tham chiếu bộ simple vẫn chưa rõ vị trí; hỏi người dùng.
- User study: không dùng ảnh `selected/` làm ảnh mẫu cho người chấm (vòng tròn); cần bộ riêng, không trùng.

## GPU (đã chốt 2026-11-17)
- **Ưu tiên HPC của Khoa** (Slurm, miễn phí): đọc `docs/gpu/HPC-INFO.md` + `docs/gpu/SLURM-GUIDE.txt` trước khi viết job
  (khi hai file mâu thuẫn thì theo `SLURM-GUIDE.txt`). `docs/gpu/` là tài liệu riêng, **bị gitignore** (repo có collaborator):
  chỉ có trên máy người dùng; không chép IP, tên tài khoản hay đường dẫn riêng từ đó vào file được commit. Tóm tắt: mọi GPU là A100 **40 GB**, tối đa 4 GPU và 12 CPU mỗi người,
  job tối đa 2 ngày, dữ liệu/venv/cache ở `/media02/<user>/<project>`, không chạy việc nặng ở login node, GPU rảnh 60 phút bị giải phóng.
- **vast.ai chỉ khi HPC khan hiếm**, và vì tốn phí nên **luôn hỏi người dùng trước** khi thuê.
- Ràng buộc bộ nhớ: README ghi Mistral-Small-3.1-24B (~48 GB bf16) + SDXL cần một GPU 80 GB → trên HPC 40 GB phải chia
  nhiều GPU hoặc tách giai đoạn; lượng tử hóa làm đổi hành vi so với baseline nên phải đặt sau cờ riêng và ghi rõ.
  **Đã chọn (2026-11-18): tách giai đoạn** — `savier_m/staged.py`, `scripts/run_staged.py`, `scripts/hpc/`, `docs/hpc_runbook.md`.
  **2026-11-25: Phase 1 chạy hết trên vast.ai** (`scripts/vast/`): `/media02` là NFS chung đã đầy (còn 7 GB cho cả cụm).
- Thao tác trên cụm (`ssh hpc`): Claude chỉ được đọc; **xóa và nộp job do người dùng tự làm**; việc chưa chắc thì hỏi trước.

## Cấu trúc
- `savier/` — pipeline gốc: `agents.py` (Curator/Observer/Refiner + machine checks + `build_P1`), `pipeline.py`
  (arms A / I0 / I1), `generators.py` (SDXL + IP-Adapter Plus, FLUX + XLabs IP-Adapter), `llm.py`, `wiki.py`.
- `scripts/` — `run_savier.py`, `eval_metrics.py`, `fetch_wiki.py`, `ablation_table.py`, …
- `data/` — `prompts_simple.json`, `contracts_v2.json` (50 prompt đơn, đã đóng băng), `culture_trip/` (S001–S050, C001–C050),
  `wiki_curated/`, `multi/` (prompts_complex.json + README + map).
- `docs/review.md` — tóm tắt review hệ thống và hướng journal. **Đọc trước khi làm gì.**
- `docs/plan.md` — kế hoạch từng phase và việc cần làm ngay.
- `research/` — `log.md` (nhật ký theo ngày), `findings.md` (đã biết / giả thuyết / kết quả âm / câu hỏi mở),
  `experiments/<id>/protocol.md` + `analysis.md`. Đọc `log.md` (vài mục cuối) và `findings.md` khi bắt đầu phiên mới.

## Tóm tắt SAVIER hiện tại
P0 → Culture-TRIP expansion → I0. Curator (từ P0 + Wikipedia chọn tay) tạo Preservation Card + Evidence Card;
Observer (không thấy prompt) mô tả I0; Refiner ra ≤3 hành động dương + drop_phrases. P1 = P0 + expansion rút gọn +
"Keep clearly visible" + actions, sinh lại **một lần**, **cùng seed (5000)**, kèm ảnh tham chiếu (SDXL ≤2, scale 0.5;
FLUX 1 ảnh, scale 0.6). Không negative prompt. Cả 3 agent dùng một Mistral-Small-3.1-24B.
Ablation cho thấy **ảnh tham chiếu mang phần lớn mức tăng**; agent thêm lợi ích nhỏ (chỉ CAIRE-VN trên FLUX có ý nghĩa).

## Dữ kiện về bộ prompts_complex (50 prompt)
2 thực thể: 19 prompt; 3: 20; 4: 9; 6: 1 (C019); 7: 1 (C008). 141 thực thể khác nhau, 39 thực thể trùng với bộ simple
(xuất hiện ở 34/50 prompt). Expansion Culture-TRIP dài hơn (median 207 từ vs 126) và có drift (đã thấy ở C008, C019).
Chưa có contract cho C001–C050 (CTIG `contracts.json` chỉ phủ S001–S050).

## Quy ước
- Giữ nguyên hành vi pipeline gốc; mọi thay đổi đặt sau cờ/tham số mới hoặc module mới (ví dụ `savier_m/`), để còn so với baseline.
- Mọi thí nghiệm: ghi config + seed + commit hash; ≥3 seed cho kết quả chính; tách dev (~15) / test (~35).
- Không dùng contract để suy luận lúc inference (chỉ dùng để đánh giá).
- Khi nói về ảnh tham chiếu: gọi là "curated reference setting" (do tác giả chọn từ ảnh tìm được), không mô tả như retrieval tự động.
- Việc chưa xác minh phải ghi rõ là chưa xác minh (xem mục cuối `docs/review.md`).
- Research log: cuối mỗi buổi làm việc thêm một mục vào `research/log.md` (Đã làm · Quyết định + lý do · Mở; chỉ ghi thêm,
  sai thì ghi đính chính). Có kết quả hoặc bằng chứng mới thì cập nhật `research/findings.md`. Commit cùng phần việc đó.
- Mỗi thí nghiệm tốn GPU: viết và commit `research/experiments/<id>/protocol.md` **trước** khi chạy (xem README trong đó).
