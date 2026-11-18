# Chạy SAVIER: HPC Khoa + vast.ai (tách giai đoạn, hybrid)

Quy định cụm và thông tin đăng nhập: `docs/gpu/` (tài liệu riêng, không có trong git). File này chỉ dùng
`$USER` và đường dẫn mẫu; **chưa chạy thử trên cụm**: lần chạy đầu tiên là lần kiểm.

## Vì sao tách giai đoạn và vì sao hybrid
- Mọi GPU trên cụm là A100 40 GB; Mistral-Small-3.1-24B bf16 cần ~48 GB. Bản tách giai đoạn (`savier_m/staged.py`,
  `scripts/run_staged.py`) gọi đúng các hàm của `savier.pipeline.run()` theo cùng thứ tự; `tests/test_staged.py` chứng minh
  kết quả trùng từng trường và từng byte ảnh với `run()` (LLM và generator giả, tất định).
- **HPC chỉ còn ~25 GB đĩa** (18/11, không có thêm quota). venv ~6 GB + SDXL bản fp16 ~10,5 GB vừa; Mistral (48 GB),
  FLUX (36 GB), Qwen (17 GB) thì không. Nên:

| Giai đoạn | Nơi | Làm gì | Ra |
|---|---|---|---|
| gen0 SDXL | HPC, 1 GPU | A, I0, refs-only (`--sdxl-variant fp16`) | `<pid>/stage0.json` |
| gen0 FLUX | vast | như trên, FLUX | `<pid>/stage0.json` |
| llm | vast, 1 GPU 80 GB | Curator → Observer(I0) → Refiner → P1, mọi run dir trong một lần nạp model | `<pid>/stage1.json`, transcript |
| gen1 SDXL | HPC, 1 GPU | I1 = G(P1, ảnh) nếu có action, không thì I1 = I0 | `<pid>/unit.json`, `savier.json` |
| gen1 FLUX | vast | như trên, FLUX | như trên |
| eval | vast | `scripts/eval_multi.py` (Qwen2.5-VL-7B, contract v3) | `metrics_multi.{md,json}` |

Mỗi giai đoạn bỏ qua prompt đã xong, nên job hết giờ thì chạy lại đúng lệnh cũ. Cấu hình của một lần chạy nằm trong
`<out>/run.json` (ghi ở gen0, kể cả `sdxl_variant`; gen1 đọc lại nên luôn dùng cùng bộ trọng số). Mỗi giai đoạn thêm host,
GPU, torch, commit vào `stages`, nên việc chạy ở hai nơi hiện rõ trong `run.json`.

**SDXL fp16.** Paper nạp file fp32 rồi ép về fp16. `--sdxl-variant fp16` nạp thẳng file `.fp16.safetensors` của repo.
Mẫu 36 tensor trùng từng bit; trước job SDXL đầu tiên phải chạy kiểm toàn bộ (bên dưới).

## Một lần duy nhất trên HPC (login node)
```bash
mkdir -p /media02/$USER/savier-multi && cd /media02/$USER/savier-multi
git clone <url repo> repo                      # repo private: deploy key chỉ đọc hoặc fine-grained token
bash repo/scripts/hpc/setup_env.sh             # uv + Python 3.12 + torch 2.11.0+cu126 (~10-15 phút, ~6 GB)
bash repo/scripts/hpc/fetch_models.sh sdxl-fp16   # ~10,5 GB, không cần token HF; tự dừng nếu thiếu đĩa
cd repo && source scripts/hpc/env.sh && source $VENV/bin/activate
python scripts/check_sdxl_fp16.py              # ~20 GB qua mạng, không ghi đĩa, ~30 phút; phải ra "RESULT: IDENTICAL"
```
Chạy trong `tmux` để SSH rớt không mất việc. Nếu kiểm fp16 **không** ra IDENTICAL: dừng, SDXL chuyển sang vast với bản fp32
(`fetch_models.sh sdxl`, bỏ `--sdxl-variant`).

Từ máy local, chép những gì không có trong git:
```bash
rsync -av data/reference_images_complex/selected/ <login>:/media02/<user>/savier-multi/repo/data/reference_images_complex/selected/
```
Trên cụm kiểm ảnh đúng bộ đã đóng băng: `python scripts/verify_ref_freeze.py` (phải ra `0 problems`).

## Một lần trên vast.ai (chỉ sau khi người dùng đồng ý thuê)
1 GPU 80 GB (A100/H100), đĩa ≥ 150 GB, driver ≥ 525. Dùng lại các script của HPC với gốc khác:
```bash
export SAVIER_ROOT=/workspace/savier-multi      # env.sh mặc định /media02/$USER/...
mkdir -p $SAVIER_ROOT && cd $SAVIER_ROOT && git clone <url repo> repo
bash repo/scripts/hpc/setup_env.sh
bash repo/scripts/hpc/fetch_models.sh mistral flux qwen   # ~101 GB; cần token HF (license Mistral, FLUX.1-dev)
```
Chép `selected/` và `runs/parity/llm_on_paper_I0` lên như với HPC; chạy `verify_ref_freeze.py`. Trên vast không có Slurm:
chạy thẳng `python -u scripts/run_staged.py ...` trong `tmux`, sau `export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`.

Chuyển `runs/` giữa hai nơi đi qua máy local (`rsync -av` từng run dir); chỉ chép thư mục, không ghi đè `run.json` đã có
`stages` mới hơn.

## Bước 1 — kiểm khớp với paper
```bash
# HPC: phần generator (A, I0 của S001-S010, SDXL fp16, seed 5000)
bash scripts/hpc/submit_parity.sh
# vast: phần LLM, đọc I0 của paper
python -u scripts/run_staged.py llm --llm-device auto --out runs/parity/llm_on_paper_I0
# gom hai thư mục về local rồi (CPU)
python scripts/parity_paper.py compare --paper <SAVIER>/results/sdxl --llm-run runs/parity/llm_on_paper_I0 \
       --gen-run runs/parity/gen_sdxl_s5000 -o runs/parity/report.md
```
Kết quả paper do phiên bản code trước sinh ra, nên **không kỳ vọng trùng tuyệt đối**. Đọc báo cáo để biết mức lệch;
ghi vào `research/log.md`. Đây không phải cổng chặn, nhưng lệch lớn bất thường (ví dụ P1 rỗng, actions toàn bộ khác,
ảnh I0 khác hẳn) thì dừng lại tìm nguyên nhân trước khi chạy pilot.

## Bước 2 — pilot (sau khi khóa protocol)
1. Điền mục "Khóa" và đổi dòng trạng thái thành `**Trạng thái: KHÓA**` trong `research/experiments/P1-pilot/protocol.md`,
   commit, `git pull` ở cả HPC và vast.
2. Song song:
   - HPC: `bash scripts/hpc/submit_pilot.sh gen0` (3 job SDXL, seed 5000–5002).
   - vast: với mỗi seed s ∈ {5000, 5001, 5002}:
     ```bash
     python -u scripts/run_staged.py gen0 --out runs/p1/flux_s$s --backend flux --seed $s --ids-file data/multi/dev15.txt \
       --prompts data/multi/prompts_complex.json --wiki data/wiki_curated/complex_dev15.json --contracts none \
       --refs-dir data/reference_images_complex --refs-only-arm
     ```
3. Chép `runs/p1/sdxl_s*` từ HPC → local → vast. Trên vast, một lần nạp Mistral cho cả 6 thư mục:
   `python -u scripts/run_staged.py llm --llm-device auto --out runs/p1/sdxl_s5000 ... --out runs/p1/flux_s5002`
4. Song song:
   - Chép `runs/p1/sdxl_s*` (đã có `stage1.json`) về HPC; `bash scripts/hpc/submit_pilot.sh gen1`.
   - vast: `python -u scripts/run_staged.py gen1 --out runs/p1/flux_s$s` cho từng seed.
5. Chép `runs/p1/sdxl_s*` (đã có `unit.json`) lên vast, rồi eval trên vast:
   ```bash
   python scripts/run_staged.py manifest --out runs/p1/sdxl_s5000 ... --out runs/p1/flux_s5002 -o runs/p1/images.json
   python scripts/eval_multi.py --images runs/p1/images.json --pair I0:I1 --pair I0:refs_only -o runs/p1/metrics_multi
   ```
   Đường dẫn ảnh trong `unit.json` là tương đối với repo, nên chép giữ nguyên cấu trúc `runs/p1/...`.
6. Kéo `runs/p1/metrics_multi/` về, viết `analysis.md`. Tắt máy vast ngay khi xong (tính tiền theo giờ).

## Lưu ý vận hành (HPC, từ nội quy cụm)
- Không chạy gì nặng ở login node; đóng SSH khi xong. Tải trọng số và `check_sdxl_fp16.py` chỉ dùng mạng.
- `--time` trong các script là ước tính + dư; job đầu tiên trên NFS lạnh có thể mất ~20 phút chỉ để nạp model.
- Job giữ GPU rảnh 60 phút bị giải phóng: không để job chờ tương tác.
- Preflight ở đầu mỗi job: git sạch, driver ≥ 525, CUDA/bf16, đĩa trống (`MIN_FREE_GB`, job gen mặc định 3 GB, job khác
  20 GB), và (job có ảnh tham chiếu) sha256 khớp manifest.
