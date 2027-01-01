# P1-pilot — ghi chú sau khi chạy

Chỉ ghi kiểm judge và các chỗ lệch so với `protocol.md`. Kết quả theo nhánh chưa được viết ở đây.

## Kiểm judge
Judge Qwen2.5-VL-7B **không đạt cổng**: khớp 126/160 = 0,79 (cần ≥ 0,80), Cohen κ = 0,57 (cần ≥ 0,40). Ngưỡng giữ nguyên.
Nó vẫn là judge chính, vì số của bài hội nghị dùng nó. Mọi bảng dùng số của judge này phải ghi rõ là judge trượt cổng.
Judge thứ hai (Qwen3-VL-8B) dùng để kiểm độ vững, không thay judge chính.

## Sai lệch so với protocol
1. **Đi tiếp dù judge không đạt cổng.** Protocol đòi chấm tay thêm hoặc thử judge khác trước khi quyết nhánh theo số của judge. Hướng đi tiếp
   không còn chọn theo bảng quyết định của protocol.
2. **Bỏ bước "Xác nhận hồi quy"** (tối đa 80 cặp ảnh), vì không còn làm sửa cục bộ. Không có REG_confirmed nên không gọi nhãn cho H3.
   `analyze_pilot.py` chạy với `--allow-unlabeled`; kết luận cơ học trong bảng là tạm.
3. **Trang chấm tay có thêm bản dịch tiếng Việt giữa chừng** (2027-01-01, khoảng 22:35). Câu gốc, mẫu 240 câu và thứ tự không đổi.
4. **Jaccard identity cue ở phần parity LLM** trên máy chạy pilot là 0,75, không phải 0,42 (số 0,42 trong protocol đo ở máy khác).

## Đầu vào
Câu C008 và C019 được viết lại sau pilot. Các bảng của pilot dùng câu cũ, lưu ở `inputs/`.
