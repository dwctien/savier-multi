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

**Đã làm** (chuẩn bị Phase 1)
- Trang Wikipedia cho Curator bộ complex: một trang/thực thể, chọn theo **tên** thực thể (không đọc contract) →
  `scripts/fetch_wiki_complex.py`, `data/wiki_curated/complex_dev15.json` (43 trang), `data/multi/wiki_pages_dev15.json`
  (7 thực thể không có bài riêng, có lý do).
- `scripts/run_savier.py`: thêm `--contracts none`; từ chối contract v3 và từ chối chạy prompt C* khi còn contract.
  Hành vi trên bộ simple không đổi (đã thử 4 trường hợp bằng cách dừng trước khi nạp model).
- Tính tĩnh đầu vào SAVIER-naive trên dev15 (ngân sách chữ của Curator, độ phủ ảnh tham chiếu) → `findings.md`,
  protocol nháp `experiments/P1-pilot/protocol.md`.
- Đo thời gian từ transcript paper: median 119 s/lượt (SDXL), 148 s/lượt (FLUX) trên GPU 80 GB.

**Đính chính**
- Mục 14/11 ghi "dev15 chỉ có C044 'sân đình'" không có ảnh. **Sai**: còn C021 "áo nâu" (manifest đã ghi đúng từ đầu).
  Đã sửa `docs/plan.md`, `findings.md`. Ghi chú trong contract v3 (C044, "thực thể duy nhất…") cũng sai nhưng contract đã
  đóng băng nên không sửa; ghi chú đó không ảnh hưởng điểm.

**Mở**
- Chọn nơi chạy pilot: HPC (cần code tách giai đoạn + kiểm khớp) hay vast.ai 80 GB (~6–7 GPU-giờ + cài đặt, tốn phí).
- Script nhánh refs-only chưa có trong repo.

**Quyết định** (chiều 18/11)
- **Chạy Phase 1 trên HPC Khoa, tách giai đoạn**: gen0 (1 GPU) → llm (Mistral bf16 chia 2 × A100 40 GB) → gen1 (1 GPU) → eval.
  Lý do: miễn phí; giữ Mistral bf16 + greedy như paper (không lượng tử hóa); job 1 GPU dễ xếp lịch.

**Đã làm**
- `savier_m/staged.py` + `scripts/run_staged.py`: ba giai đoạn gọi đúng các hàm của `run()` theo cùng thứ tự; cấu hình chạy
  ghi một lần vào `run.json`, mỗi giai đoạn thêm host/GPU/torch/commit; chạy tiếp được khi job hết giờ. Nhánh refs-only ở gen0.
- `tests/test_staged.py`: với LLM và generator giả (tất định), bản tách giai đoạn trùng `run()` từng trường unit, transcript và
  từng byte ảnh, trên cả bộ simple (contract v2) và complex (không contract). 16/16 test qua.
- `scripts/parity_paper.py`: so với lần chạy paper (S001–S010, SDXL, seed 5000) gồm phần LLM (I0 của paper → Mistral 2 GPU)
  và phần generator (I0 sinh lại). Đã chuẩn bị `runs/parity/llm_on_paper_I0` (30 MB, gitignore).
- `scripts/verify_ref_freeze.py`: sha256 ảnh `selected/` so với manifest (local: 196 file, 0 lỗi).
- `scripts/hpc/` (env, setup_env, fetch_models, preflight, gen/llm/eval.sbatch, submit_parity, submit_pilot) + `docs/hpc_runbook.md`;
  `.gitattributes` giữ LF cho `.sh`/`.sbatch`. Chưa chạy thử trên cụm (chỉ kiểm cú pháp bash).

**Lưu ý**
- Kết quả paper do phiên bản code trước sinh ra (transcript dùng trường `buoc`, `giay`, `_loi`), nên so với paper chỉ là
  kiểm tra hợp lý, không phải cổng chặn; tương đương code dựa vào test.

**Mở**
- Trên cụm: setup_env → fetch_models (cần chấp nhận license Mistral, FLUX.1-dev) → rsync ảnh + runs/parity → submit_parity.
- Sau parity: khóa protocol P1-pilot rồi `submit_pilot.sh`.

**Quyết định** (tối 18/11)
- **Đổi sang hybrid HPC + vast.ai.** HPC chỉ còn ~25 GB đĩa, không có thêm quota (chỉ có thể trống thêm khi cụm dọn đĩa
  chung, không biết lúc nào). Vừa: venv (~6 GB) + SDXL bản fp16 (~10,5 GB). Không vừa: Mistral 48 GB, FLUX 36 GB, Qwen 17 GB
  (kích thước lấy từ API HF). HPC chạy gen0/gen1 SDXL; vast.ai (1 GPU 80 GB) chạy llm cho cả 6 run dir, FLUX, eval.
  Lý do: tận dụng HPC miễn phí cho phần vừa đĩa; Mistral trên 1 GPU 80 GB giống paper hơn 2 × 40 GB.
- **SDXL nạp file fp16** thay vì fp32 rồi ép xuống (paper). Lý do: một nửa dung lượng; mẫu 36 tensor (12 mỗi file unet,
  text_encoder, text_encoder_2) trùng từng bit với fp32 ép xuống fp16. Chưa kiểm toàn bộ.

**Đã làm**
- `SDXLGen(variant=...)`: mặc định không truyền thêm tham số nào cho `from_pretrained` (test kiểm). `run_staged.py gen0
  --sdxl-variant fp16` ghi vào `run.json`; gen1 đọc lại; chạy tiếp thư mục cũ với bộ trọng số khác bị từ chối. 18/18 test qua.
- `fetch_models.sh <nhóm>`: `sdxl-fp16`, `sdxl`, `mistral`, `flux`, `qwen`; kiểm đĩa trước mỗi nhóm; chỉ hỏi token cho nhóm
  gated. Bỏ `pytorch_model.bin` trùng của image encoder IP-Adapter (−2,5 GB).
- `scripts/check_sdxl_fp16.py`: so toàn bộ tensor qua HTTP range, không ghi đĩa.
- `submit_parity.sh` chỉ còn phần generator; `submit_pilot.sh gen0|gen1` chỉ còn SDXL; preflight nhận `MIN_FREE_GB`
  (job gen: 3 GB). Runbook, protocol P1-pilot cập nhật theo hybrid.

**Mở**
- HPC: setup_env → `fetch_models.sh sdxl-fp16` → `check_sdxl_fp16.py` (toàn bộ) → submit_parity.
- Chưa xác minh: diffusers nạp được SDXL khi chỉ có file fp16 trong cache ở chế độ offline (lần chạy parity đầu là lần kiểm).
- Thuê vast.ai: chưa; hỏi người dùng (giá, số giờ) trước.

## 2026-11-25

**Đã làm**
- Người dùng cho Claude vào login node qua `ssh hpc` (chỉ đọc; xóa và nộp job do người dùng tự làm). Kiểm trạng thái:
  repo ở `7c4197a`, venv `venv-cu126` đã dựng (torch 2.11.0+cu126, diffusers 0.43.0, transformers 5.23.0), chưa tải model,
  không có job. **`/media02` chỉ còn 7 GB trống cho cả cụm** (NFS chung 5 TB, 100%).
- `scripts/vast/`: `common.sh` (dùng lại `env.sh` + `preflight.sh` của HPC với gốc `/workspace/savier-multi`, đòi GPU ≥ 80 GB,
  ghi log + nhật ký GPU), `parity.sh`, `pilot.sh [gen0 llm gen1 eval]`. Runbook viết lại cho vast; protocol P1-pilot cập nhật.

**Quyết định**
- **Phase 1 chạy hết trên một máy vast.ai 1 × GPU 80 GB** (thay cho hybrid ngày 18/11). Lý do: 7 GB không đủ cả nhóm SDXL
  fp16 (~12,5 GB kể cả dư), và tải về sẽ làm đầy đĩa chung; chờ cụm dọn đĩa thì không biết bao lâu. Cùng cấu hình paper
  (Mistral bf16 trên 1 GPU, SDXL fp32 ép fp16) nên bỏ được hai điểm khác paper của phương án hybrid.
- SDXL dùng lại trọng số fp32 như paper; cờ `--sdxl-variant fp16` và `scripts/check_sdxl_fp16.py` giữ lại nhưng pilot không dùng.

**Mở**
- Thuê vast.ai: chờ người dùng đồng ý (giá, số giờ).
- Venv cũ trên HPC (6,1 GB trên đĩa chung): người dùng tự quyết có xóa không.
