# P1-pilot — SAVIER-naive trên dev15 (protocol)

**Trạng thái: NHÁP.** Khi khóa: điền mục "Khóa", đổi dòng này thành `**Trạng thái: KHÓA**` (script nộp job kiểm dòng này),
commit, rồi mới chạy. Không sửa file này sau khi bắt đầu chạy.

## Câu hỏi
SAVIER như trong paper (không sửa gì cho đa thực thể) hoạt động thế nào trên prompt phức? Nếu đã tốt → nhánh dự phòng
(journal = đánh giá mở rộng + RQ1). Nếu hỏng → giả thuyết nào trong H1–H6 (`../../findings.md`) giải thích, để thiết kế SAVIER-M.

## Thiết kế
| | |
|---|---|
| Prompt | dev15 (`data/multi/dev15.txt`) — **không báo kết quả chính trên dev** |
| Generator | SDXL 1.0 (IP-Adapter Plus, ≤2 ảnh, scale 0.5; nạp file trọng số fp16 `--sdxl-variant fp16`, xem dưới) · FLUX.1-dev (XLabs IP-Adapter, 1 ảnh, scale 0.6, CPU offload) |
| Seed | 5000, 5001, 5002 |
| Nhánh | A (P0) · I0 (P0 + expansion Culture-TRIP) · refs-only (I0 prompt + ảnh tham chiếu, không agent) · SAVIER-naive (I1) |
| LLM | Mistral-Small-3.1-24B-Instruct-2503, bf16, greedy (như paper); 1 GPU 80 GB trên vast.ai (`device_map="auto"`) |
| Nơi chạy | Hybrid, pipeline tách giai đoạn (`docs/hpc_runbook.md`): **HPC Khoa** = gen0/gen1 SDXL; **vast.ai** = llm (cả 6 run dir), gen0/gen1 FLUX, eval. Lý do: HPC chỉ còn ~25 GB đĩa (2026-11-18) |
| Đầu vào Curator | `data/wiki_curated/complex_dev15.json` (một trang/thực thể, chọn theo tên; `data/multi/wiki_pages_dev15.json`) |
| Từ khóa cắt trích đoạn | tên thực thể + từ > 3 ký tự của prompt tiếng Việt; **`--contracts none`** (contract v3 chỉ để đánh giá) |
| Ảnh tham chiếu | `data/reference_images_complex/selected/` đã đóng băng; chọn bằng `reference_images()` gốc (2 file đầu theo tên) |
| Chấm | `scripts/eval_multi.py` + `data/multi/contracts_v3_dev15.json` (đóng băng `da0cfce`), judge Qwen2.5-VL-7B; báo cả `*-sv` |

Lệnh (mỗi generator × seed; `scripts/hpc/submit_pilot.sh gen0|gen1` nộp phần SDXL trên HPC):
```bash
python scripts/run_staged.py gen0 --out runs/p1/sdxl_s5000 --backend sdxl --seed 5000 --ids-file data/multi/dev15.txt \
  --prompts data/multi/prompts_complex.json --wiki data/wiki_curated/complex_dev15.json --contracts none \
  --refs-dir data/reference_images_complex --refs-only-arm --sdxl-variant fp16          # FLUX: bỏ --sdxl-variant
python scripts/run_staged.py llm --llm-device auto --out runs/p1/sdxl_s5000 ...   # vast.ai, 1 GPU 80 GB, mọi run dir trong một job
python scripts/run_staged.py gen1 --out runs/p1/sdxl_s5000
```
Nhánh refs-only sinh ở gen0 (P_ct + ảnh tham chiếu, cùng seed, không agent), như ablation của paper.

Khác paper về cách chạy (ghi lại để đọc kết quả):
- **SDXL fp16 variant.** Paper nạp file fp32 rồi ép xuống fp16; pilot nạp thẳng file `.fp16.safetensors` (một nửa dung
  lượng). Mẫu 36 tensor trùng từng bit (2026-11-18); kiểm toàn bộ bằng `scripts/check_sdxl_fp16.py` trước khi khóa.
- **Hai nơi chạy.** Mistral trên 1 GPU 80 GB (như paper) nhưng ở máy khác paper; SDXL và FLUX chạy ở hai cụm khác nhau.
  Host/GPU/torch/diffusers của từng giai đoạn nằm trong `run.json`.

## Dữ kiện đầu vào đã biết (tính tĩnh, chưa chạy)
**Ngân sách văn bản Curator** (4.000 ký tự, chia theo thứ tự trang; số ký tự mỗi trang nhận được):

| prompt | trang → ký tự |
|---|---|
| C001 | Ông đồ 2164 · Thư pháp 1835 · Văn Miếu 0 |
| C005 | Nhã nhạc 3986 · Đàn nguyệt 0 · Điện Thái Hòa 0 |
| C008 | Hội Lim 3812 · Quan họ, Áo tứ thân, Ba tầm, Áo ngũ thân, Khăn vấn 0 |
| C010 | Lễ hội Katé 1173 · Người Chăm 2825 · Tháp Po Klong Garai 0 |
| C012 | Bánh xèo 3990 · Bếp 0 · Rau sống 0 |
| C013 | Tranh Đông Hồ 3957 · Khắc gỗ 0 · Giấy điệp 0 |
| C019 | Ca trù 3991 · Phách, Đàn đáy, Áo dài, Khăn vấn 0 |
| C021 | Nón lá 3388 · Tràng An 612 |
| C025 | Xích lô 3972 · Nhà thờ Lớn 0 |
| C033 | Phở 3988 · Rau thơm 0 |
| C038 | Áo dài 3972 · Đàn tranh 0 |
| C039 | Áo ngũ thân 1873 · Văn tế 2127 · Thờ cúng tổ tiên 0 |
| C042 | Tháp Rùa 2119 · Hồ Hoàn Kiếm 1856 |
| C043 | Vịnh Hạ Long 3993 · Thuyền buồm 0 |
| C044 | Múa lân 3978 · Đình 0 |

**Thực thể được ảnh tham chiếu phủ** (theo `ref_entity_map.json`):

| prompt | n | ảnh SDXL lấy | phủ SDXL | phủ FLUX | phủ nếu dùng hết selected | thiếu ở SDXL |
|---|---:|---|---:|---:|---:|---|
| C001 | 3 | 01.jpg, 02.jpg | 2/3 | 2/3 | 3/3 | Văn Miếu - Quốc Tử Giám |
| C005 | 4 | 01.jpg, 02.webp | 2/4 | 2/4 | 4/4 | đàn nguyệt, trống bản |
| C008 | 7 | 01.jpg, 02.jpg | 7/7 | 7/7 | 7/7 | – |
| C010 | 4 | 01.jpg, 02.webp | 3/4 | 3/4 | 4/4 | tháp Po Klong Garai |
| C012 | 3 | 01.webp, 02.jpeg | 2/3 | 2/3 | 3/3 | rau sống |
| C013 | 3 | 01.jpg, 02.jpeg | 2/3 | 2/3 | 3/3 | ván khắc gỗ |
| C019 | 6 | 01.jpg, 02.webp | 6/6 | 6/6 | 6/6 | – |
| C021 | 3 | 01.webp, 02.webp | 2/3 | 1/3 | 2/3 | áo nâu |
| C025 | 2 | 01.jpg, 02.webp | 2/2 | 2/2 | 2/2 | – |
| C033 | 2 | 01.jpg, 02.jpg | 2/2 | 2/2 | 2/2 | – |
| C038 | 2 | 01.webp, 02.jpg | 2/2 | 2/2 | 2/2 | – |
| C039 | 3 | 01.jpg, 02.webp | 3/3 | 2/3 | 3/3 | – |
| C042 | 2 | 01.jpg, 02.jpeg | 2/2 | 2/2 | 2/2 | – |
| C043 | 2 | 01.jpg, 02.webp | 2/2 | 2/2 | 2/2 | – |
| C044 | 4 | 01.jpg, 02.jpg | 3/4 | 3/4 | 3/4 | sân đình |
| **tổng** | 50 | | **42/50** | **40/50** | 48/50 | |

## Dự đoán (để kiểm, viết trước khi chạy)
- H1: E-VCFS theo thực thể của SAVIER-naive thấp hơn ở thực thể **không** nhận được chữ từ Curator và **không** có ảnh tham chiếu.
- H2: LEAK ở refs-only và SAVIER-naive cao hơn I0.
- H3: REG(I0→I1) tăng theo số thực thể của prompt.
- H5: có prompt mà E-VCFS tăng trong khi BIND/LEAK xấu đi.

## Tiêu chí quyết định
- SAVIER-naive ≥ refs-only và REG thấp trên cả hai generator → nhánh dự phòng.
- Ngược lại → ablation để tách đóng góp của H1–H3 (thứ tự trang, ảnh theo thực thể, sửa cục bộ).
- Kết luận phải giữ nguyên ở bản `*-sv`; nếu không, ghi rõ là phụ thuộc cue chưa kiểm chứng.

## Việc phải xong trước khi khóa
- [x] Chọn nơi chạy: HPC Khoa, tách giai đoạn (2026-11-18). Tương đương với `run()` gốc: `tests/test_staged.py`.
- [x] Đổi sang hybrid HPC + vast.ai vì HPC thiếu đĩa (2026-11-18).
- [ ] `scripts/check_sdxl_fp16.py` (toàn bộ tensor) ra `IDENTICAL`; ghi vào log. Nếu không → SDXL chạy fp32 trên vast.
- [ ] Thuê vast.ai (hỏi người dùng trước: giá, số giờ).
- [x] Nhánh refs-only: `--refs-only-arm` ở gen0.
- [ ] Dựng môi trường + tải model trên cụm; chạy `scripts/hpc/submit_parity.sh`, đọc báo cáo `parity_paper.py compare`, ghi log.
- [ ] Ghi commit hash vào mục "Khóa" (node, GPU, build torch được ghi tự động trong `run.json` của từng lần chạy).

## Ước tính tài nguyên (từ transcript paper, `D:\Projects\SAVIER\results`, GPU 80 GB; chưa đo trên dev15 hay A100 40 GB)
- Một lượt (prompt × seed) SAVIER: median 119 s (SDXL), 148 s (FLUX), gồm sinh A, I0, I1 và mọi lời gọi Mistral.
- 90 lượt SAVIER ≈ 3,3 h; nhân 1,3 cho prompt nhiều thực thể ≈ 4,3 h. refs-only: 90 ảnh ≈ 0,5 h. Chấm Qwen
  (~360 ảnh × ~22 câu ≈ 8.000 lời gọi): ≈ 1 h [chưa đo]. Tổng ≈ 6–7 GPU-giờ, chưa tính tải trọng số và chờ hàng đợi.
- HPC (SDXL): gen0/gen1 mỗi job 1 GPU, 3 seed song song; `--time` gen0 1h30, gen1 45'.
- vast.ai (1 GPU 80 GB, tuần tự): FLUX gen0 3 × ≤3h30, llm ~4–5 h, FLUX gen1 3 × ≤1h30, eval 1–3 h. Đây là giới hạn dư,
  chưa đo.

## Khóa
(để trống cho tới khi khóa: ngày, commit, nơi chạy, GPU/node, build torch)
