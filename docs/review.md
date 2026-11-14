# Tóm tắt review: SAVIER → đa thực thể → journal

## 1. Hệ thống hiện tại (một đoạn)
Xem `CLAUDE.md`. Pipeline sửa prompt 1 lượt, 3 agent, sinh lại 1 lần cùng seed kèm ảnh tham chiếu. Metric: VCFS, CCR, NRG,
CAIRE-VN/CN, VQAScore; judge Qwen2.5-VL-7B; bootstrap theo prompt; 1 seed.
Kết quả chính: VCFS SDXL 55.6→69.6, FLUX 59.1→67.3 so với Culture-TRIP. Ablation refs-only: 72.3 (SDXL) / 65.3 (FLUX)
⇒ ảnh tham chiếu mang phần lớn lợi ích. Nhiễu 1 seed lớn (dao động 26–33 điểm/prompt khi đổi text nhẹ).
Paper nêu rõ prompt đa thực thể chưa được đánh giá.

## 2. Grounding thực chất
- URL Wikipedia chọn tay trong `contracts_v2.json`; `fetch_wiki.py` lấy trang, `cut_passage` ≤4000 ký tự theo từ khóa.
- Ảnh tham chiếu = 3 ảnh chọn tay/prompt từ ~20 `candidates/`; candidates chỉ dùng cho evaluator.
- Contract do LLM nháp, người xác minh, đóng băng trước khi sinh; chỉ dùng để đánh giá.
- Mô tả §3.1 của paper (web/Commons search + VLM filter/crop + CLIP ranking) khác thực tế "KB tay" ghi trong CTIG HANDOFF.
  Hướng xử lý: nói là *curated reference setting*; thêm nhánh tự động (CLIP top-k / random từ candidates) và baseline ImageRAG.
  Cần hỏi nhóm: ảnh có được đóng băng trước khi sinh không?

## 3. Vì sao đa thực thể có thể hỏng (giả thuyết, chưa kiểm chứng)
- H1 Ngân sách: nhiều thực thể chia nhau token/slot ảnh tham chiếu.
- H2 Concept bleeding: IP-Adapter toàn cục trộn đặc trưng giữa các thực thể (SDXL ≤2 ảnh, FLUX 1 ảnh).
- H3 Sinh lại toàn ảnh làm hồi quy: thực thể đúng ở I0 có thể bị hỏng ở I1, xác suất ~(1−r)^k.
- H4 Một báo cáo Observer không gắn thuộc tính với từng thực thể.
- H5 VCFS mù với gán sai thuộc tính (misbinding).
- H6 Baseline Culture-TRIP bị nhiễu do drift/độ dài expansion.

## 4. Đề xuất SAVIER-M
M0 entity graph + evidence card cache theo thực thể + ngân hàng ảnh theo thực thể →
M1 Observer neo vùng nhưng vẫn không thấy prompt (danh từ chung + box; Qwen2.5-VL grounding hoặc GroundingDINO+SAM) →
M2 ghép thực thể↔vùng, gán trạng thái →
M3 kế hoạch sửa có ngân sách (đóng băng thực thể đúng; chọn kênh text hay ảnh) →
M4 thực thi: E-global (mask vùng; SDXL qua diffusers, FLUX regional prompting — cần kiểm chứng), E-local (inpaint, tham khảo
CTIG `ctig/agents/inpaint.py`), tùy chọn E-multiref (Qwen-Image-Edit).

Câu hỏi nghiên cứu: RQ1 mức giảm khi ghép thực thể (39 thực thể dùng chung) · RQ2 giá trị của ảnh tham chiếu toàn cục ·
RQ3 hồi quy khi sửa cục bộ · RQ4 khi nào sửa bằng text thêm giá trị.
Nhánh dự phòng: nếu SAVIER-naive đã đủ tốt trên complex, journal = đánh giá mở rộng + RQ1.

## 5. Đánh giá bổ sung
Contract v3 hai tầng (thực thể + quan hệ, câu hỏi nguyên tử kiểu DSG). Metric: E-VCFS, ESR/AllEnt, BIND, CCR, LEAK, REG.
≥3 seed, tách dev/test, nhãn người ở mức cue×entity để kiểm judge (CTIG HANDOFF ghi position bias 0.42 của Mistral và
lỗi judge ảnh thật vs ảnh sinh), judge thứ hai. Baseline: A, I0, refs-only, SAVIER-naive, ImageRAG (cùng candidate pool),
các biến thể SAVIER-M, ablation nguồn ảnh (người chọn / CLIP top-k / random).

## 6. Related work đã ghi nhận
MS-Diffusion, MIP-Adapter, XVerse, FreeGraftor, FreeFuse, LoRAShop, Regional Prompting FLUX, RPG, OmniGen2,
Qwen-Image-Edit-2509/2511, UNO, DreamOmni2, MICo-150K, MultiBanana, ImageRAG (ICLR 2026), Marmot, SLD, DSG,
When Cultures Meet / MosAIG, CULTIVate/AHEaD, Re-Imagen (truy xuất tự động, huấn luyện), RDM.
Lưu ý license: ImageRAG, Culture-TRIP, GenArtist không có LICENSE (chỉ tham khảo ý tưởng); SLD, FAGER, T2I-Copilot, RPG, MosAIG MIT/Apache.

## 7. Chưa xác minh
- Drift của Culture-TRIP mới đọc 3/50 file complex (C008, C019 + 1).
- Chưa đếm token T5; chưa thử regional IP-Adapter trên FLUX.
- Chưa biết ảnh tham chiếu có đóng băng trước khi sinh hay không; chưa rõ vị trí ảnh thật.
- Tất cả giả thuyết H1–H6 chưa được kiểm chứng bằng thí nghiệm.
