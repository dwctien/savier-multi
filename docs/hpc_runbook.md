# Chạy SAVIER trên HPC Khoa (tách giai đoạn)

Quy định cụm và thông tin đăng nhập: `docs/gpu/` (tài liệu riêng, không có trong git). File này chỉ dùng
`$USER` và đường dẫn mẫu; **chưa chạy thử trên cụm** — lần chạy đầu tiên là lần kiểm.

## Vì sao tách giai đoạn
Mọi GPU trên cụm là A100 40 GB; Mistral-Small-3.1-24B bf16 cần ~48 GB. Pipeline gốc để LLM và generator trên một GPU 80 GB.
Bản tách giai đoạn (`savier_m/staged.py`, `scripts/run_staged.py`) gọi đúng các hàm của `savier.pipeline.run()` theo
cùng thứ tự; `tests/test_staged.py` chứng minh kết quả trùng từng trường và từng byte ảnh với `run()` (LLM và generator giả, tất định).

| Giai đoạn | GPU | Làm gì | Ra |
|---|---|---|---|
| gen0 | 1 | A = G(P0), I0 = G(P_ct), refs-only = G(P_ct, ảnh) | `<pid>/stage0.json` |
| llm | 2 | Curator → Observer(I0) → Refiner → P1 (Mistral bf16, `device_map="auto"`) | `<pid>/stage1.json`, transcript |
| gen1 | 1 | I1 = G(P1, ảnh) nếu có action, không thì I1 = I0 | `<pid>/unit.json`, `savier.json` |
| eval | 1 | `scripts/eval_multi.py` (Qwen2.5-VL-7B, contract v3) | `metrics_multi.{md,json}` |

Mỗi giai đoạn bỏ qua prompt đã xong, nên job hết giờ thì nộp lại đúng lệnh cũ là chạy tiếp.
Cấu hình của một lần chạy nằm trong `<out>/run.json` (ghi ở gen0, giai đoạn sau đọc lại; mỗi giai đoạn thêm host, GPU,
torch, commit vào `stages`).

## Một lần duy nhất (login node)
```bash
mkdir -p /media02/$USER/savier-multi && cd /media02/$USER/savier-multi
git clone <url repo> repo
bash repo/scripts/hpc/setup_env.sh        # uv + Python 3.12 + torch 2.11.0+cu126 (~10-15 phút)
bash repo/scripts/hpc/fetch_models.sh     # ~120 GB, nhập token HF chỉ đọc (Mistral, FLUX.1-dev cần chấp nhận license trước)
```

Từ máy local, chép những gì không có trong git (đường dẫn đích theo repo trên cụm):
```bash
rsync -av data/reference_images_complex/selected/ <login>:/media02/<user>/savier-multi/repo/data/reference_images_complex/selected/
rsync -av runs/parity/llm_on_paper_I0/ <login>:/media02/<user>/savier-multi/repo/runs/parity/llm_on_paper_I0/
```
Trên cụm kiểm ảnh đúng bộ đã đóng băng: `python scripts/verify_ref_freeze.py` (phải ra `0 problems`).

## Bước 1 — kiểm khớp với paper (~1-2 giờ GPU)
```bash
bash scripts/hpc/submit_parity.sh
# xong thì (CPU, cần kết quả paper: chép results/sdxl của repo SAVIER lên hoặc kéo runs/parity về máy local)
python scripts/parity_paper.py compare --paper <SAVIER>/results/sdxl --llm-run runs/parity/llm_on_paper_I0 \
       --gen-run runs/parity/gen_sdxl_s5000 -o runs/parity/report.md
```
Kết quả paper do phiên bản code trước sinh ra, nên **không kỳ vọng trùng tuyệt đối**. Đọc báo cáo để biết mức lệch;
ghi vào `research/log.md`. Đây không phải cổng chặn, nhưng lệch lớn bất thường (ví dụ P1 rỗng, actions toàn bộ khác,
ảnh I0 khác hẳn) thì dừng lại tìm nguyên nhân trước khi chạy pilot.

## Bước 2 — pilot (sau khi khóa protocol)
1. Điền mục "Khóa" và đổi dòng trạng thái thành `**Trạng thái: KHÓA**` trong `research/experiments/P1-pilot/protocol.md`, commit, `git pull` trên cụm.
2. `bash scripts/hpc/submit_pilot.sh` — nộp cả chuỗi với `--dependency`: 6 gen0 → 1 llm (2 GPU) → 6 gen1 → eval.
   Script từ chối chạy nếu protocol chưa khóa. Giới hạn 4 GPU/người do Slurm tự xếp hàng.
3. Theo dõi: `squeue -u $USER`; log ở `/media02/$USER/savier-multi/slurm_logs/`; nhật ký dùng GPU `gpu-<jobid>.csv`.
4. Kết quả (`runs/` không vào git): kéo `runs/p1/metrics_multi/` về, viết `analysis.md`.

## Lưu ý vận hành (từ nội quy cụm)
- Không chạy gì nặng ở login node; đóng SSH khi xong.
- `--time` trong các script là ước tính + dư; job đầu tiên trên NFS lạnh có thể mất ~20 phút chỉ để nạp model.
- Job giữ GPU rảnh 60 phút bị giải phóng: không để job chờ tương tác.
- Preflight ở đầu mỗi job: git sạch, driver ≥ 525, CUDA/bf16, đĩa trống, và (job có ảnh tham chiếu) sha256 khớp manifest.
