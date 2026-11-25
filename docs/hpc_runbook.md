# Chạy SAVIER: vast.ai (một GPU 80 GB), pipeline tách giai đoạn

**Chưa chạy thử**: lần chạy đầu tiên là lần kiểm. Thuê máy chỉ sau khi người dùng đồng ý (giá, số giờ).

## Vì sao vast.ai, không phải HPC Khoa
- HPC: mọi GPU là A100 40 GB, Mistral-Small-3.1-24B bf16 cần ~48 GB → phải chia 2 GPU hoặc tách giai đoạn.
- Quan trọng hơn: `/media02` là NFS **dùng chung** 5 TB đã đầy (18/11 còn ~25 GB, 25/11 còn 7 GB cho cả cụm), không có
  thêm quota. Không đủ chỗ cho trọng số (~118 GB), kể cả chỉ SDXL bản fp16 (~10,5 GB + dư).
- Nên Phase 1 chạy hết trên **một máy vast.ai 1 × GPU 80 GB**: giống cấu hình paper (Mistral bf16 trên 1 GPU 80 GB, SDXL
  nạp fp32 rồi ép fp16), không phải chép `runs/` giữa hai nơi.
- Các script `scripts/hpc/` vẫn giữ (dùng lại khi cụm có chỗ); `scripts/vast/` dùng lại `env.sh`/`preflight.sh` của chúng.
  Cờ `--sdxl-variant fp16` vẫn có nhưng **pilot không dùng**.

Pipeline tách giai đoạn (`savier_m/staged.py`, `scripts/run_staged.py`) vẫn được dùng trên vast: một lần nạp Mistral
phục vụ cả 6 run dir, và mỗi giai đoạn chạy tiếp được khi bị ngắt. `tests/test_staged.py` chứng minh kết quả trùng
từng trường và từng byte ảnh với `savier.pipeline.run()` (LLM và generator giả, tất định).

| Giai đoạn | Làm gì | Ra |
|---|---|---|
| gen0 | A = G(P0), I0 = G(P_ct), refs-only = G(P_ct, ảnh) | `<pid>/stage0.json` |
| llm | Curator → Observer(I0) → Refiner → P1 (Mistral bf16) | `<pid>/stage1.json`, transcript |
| gen1 | I1 = G(P1, ảnh) nếu có action, không thì I1 = I0 | `<pid>/unit.json`, `savier.json` |
| eval | `scripts/eval_multi.py` (Qwen2.5-VL-7B, contract v3) | `metrics_multi.{md,json}` |

Cấu hình của một lần chạy nằm trong `<out>/run.json` (ghi ở gen0); mỗi giai đoạn thêm host, GPU, torch, diffusers, commit
vào `stages`. Log của mỗi lần gọi script: `$SAVIER_ROOT/slurm_logs/<script>-<thời điểm>.log` và `gpu-*.csv`.

## Thuê máy
- 1 × A100 80 GB hoặc H100 80 GB (script từ chối GPU < 80 GB), driver ≥ 525, đĩa **≥ 200 GB**
  (trọng số ~118 GB, venv ~6 GB với đỉnh ~12 GB khi cài, ảnh vài GB), RAM ≥ 64 GB (FLUX dùng CPU offload).
- Template Ubuntu có CUDA bất kỳ (torch tự mang CUDA runtime cu126). Đăng nhập SSH.

## Dựng môi trường (một lần, trên máy vast)
```bash
export SAVIER_ROOT=/workspace/savier-multi          # mặc định của scripts/vast; đặt lại trong mỗi shell mới
mkdir -p $SAVIER_ROOT && cd $SAVIER_ROOT
git clone https://github.com/<owner>/savier-multi repo   # repo private: fine-grained token chỉ đọc, hạn ngắn
curl -LsSf https://astral.sh/uv/install.sh | sh && export PATH="$HOME/.local/bin:$PATH"
tmux new -s savier                                  # mọi thứ dưới đây chạy trong tmux
bash repo/scripts/hpc/setup_env.sh                  # ~10-15 phút
bash repo/scripts/hpc/fetch_models.sh sdxl mistral flux qwen   # ~118 GB; token HF chỉ đọc (license Mistral, FLUX.1-dev)
```

Từ máy local, chép những gì không có trong git. `vast` là một host trong `~/.ssh/config` của máy local trỏ tới máy thuê
(HostName, Port, User root, từ trang instance):
```bash
rsync -av data/reference_images_complex/selected/ vast:/workspace/savier-multi/repo/data/reference_images_complex/selected/
rsync -av runs/parity/llm_on_paper_I0/ vast:/workspace/savier-multi/repo/runs/parity/llm_on_paper_I0/
```
Trên máy vast: `cd $SAVIER_ROOT/repo && source $SAVIER_ROOT/venv-cu126/bin/activate && python scripts/verify_ref_freeze.py`
(phải ra `0 problems`).

## Bước 1 — kiểm khớp với paper (~1-2 giờ GPU)
```bash
bash repo/scripts/vast/parity.sh      # gen0 SDXL S001-S010 seed 5000, rồi llm trên I0 của paper
```
Kéo `runs/parity/` về máy local rồi so (CPU):
```bash
python scripts/parity_paper.py compare --paper D:/Projects/SAVIER/results/sdxl --llm-run runs/parity/llm_on_paper_I0 \
       --gen-run runs/parity/gen_sdxl_s5000 -o runs/parity/report.md
```
Kết quả paper do phiên bản code trước sinh ra, nên **không kỳ vọng trùng tuyệt đối**. Đọc báo cáo để biết mức lệch;
ghi vào `research/log.md`. Đây không phải cổng chặn, nhưng lệch lớn bất thường (ví dụ P1 rỗng, actions toàn bộ khác,
ảnh I0 khác hẳn) thì dừng lại tìm nguyên nhân trước khi chạy pilot. Trong lúc đọc báo cáo có thể giữ máy (tốn tiền theo
giờ) hoặc tắt máy nhưng giữ đĩa (vast tính phí lưu trữ riêng, rẻ hơn): xem giá lúc thuê.

## Bước 2 — pilot (sau khi khóa protocol)
1. Điền mục "Khóa" và đổi dòng trạng thái thành `**Trạng thái: KHÓA**` trong `research/experiments/P1-pilot/protocol.md`,
   commit, push, `git pull` trên máy vast.
2. `bash repo/scripts/vast/pilot.sh` — chạy tuần tự gen0 (6 run) → llm (một lần nạp, 6 run) → gen1 → eval.
   Bị ngắt thì chạy lại đúng lệnh; hoặc chỉ một số giai đoạn: `bash repo/scripts/vast/pilot.sh gen1 eval`.
3. Kéo `runs/p1/` về máy local (`runs/` không vào git), viết `analysis.md`. **Tắt và hủy máy vast** khi đã kéo đủ dữ liệu.

## Lưu ý
- Script dừng ngay nếu git không sạch, GPU < 80 GB, driver < 525, đĩa trống < 20 GB, hoặc (pilot) ảnh tham chiếu lệch manifest.
- Trên máy thuê, token HF và token GitHub là của người dùng: dùng token chỉ đọc, hạn ngắn, thu hồi sau khi xong.
- HPC Khoa: venv cũ `venv-cu126` (6,1 GB) nằm trên đĩa chung đã đầy; người dùng tự quyết có xóa không.
