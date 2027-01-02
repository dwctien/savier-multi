# P1-pilot — ghi chú sau khi chạy

Chỉ ghi kiểm judge và các chỗ lệch so với `protocol.md`. Kết quả theo nhánh chưa được viết ở đây.

## Kiểm judge
Judge Qwen2.5-VL-7B **không đạt cổng**: khớp 126/160 = 0,79 (cần ≥ 0,80), Cohen κ = 0,57 (cần ≥ 0,40). Ngưỡng giữ nguyên.
Nó vẫn là judge chính, vì số của bài hội nghị dùng nó. Mọi bảng dùng số của judge này phải ghi rõ là judge trượt cổng.
Judge thứ hai (Qwen3-VL-8B) dùng để kiểm độ vững, không thay judge chính.

Judge thứ hai, cùng 240 câu, cùng ảnh và cùng lời hỏi (`scripts/judge_second.py`): cũng **không đạt cổng**. Mỗi ô: tỉ lệ khớp với chấm tay / κ.

| loại câu | n | Qwen2.5-VL-7B (chính) | Qwen3-VL-8B (thứ hai) |
|---|---:|---:|---:|
| cue | 100 | 0,76 / 0,49 | 0,73 / 0,40 |
| relation | 60 | 0,83 / 0,67 | 0,80 / 0,60 |
| presence | 40 | 0,72 / 0,38 | 0,80 / 0,57 |
| confusable | 30 | 0,70 / 0,13 | 0,70 / 0,04 |
| leak | 10 | 1,00 / – | 1,00 / – |
| **cue + relation (cổng)** | 160 | **0,79 / 0,57** | **0,76 / 0,49** |

Trên 160 câu của cổng: chỉ judge chính đúng 17 câu, chỉ judge thứ hai đúng 12 câu (McNemar chính xác p = 0,46), nên mẫu này không phân được judge nào tốt hơn.
Judge chính sai kiểu YES thừa 21 câu, YES thiếu 13 câu; judge thứ hai 13 và 26. Hai judge khớp nhau 131/160 (κ 0,63); trong 131 câu đó, 109 câu đúng với chấm tay (0,83).
Nhãn tay do một người chấm.

### Phân tích thêm sau khi thấy kết quả (không đổi kết luận trượt cổng)
Cổng so "YES" với "không phải YES", nên PARTIAL của người chấm tính là không phải YES. Người chấm dùng PARTIAL 53/240 câu, Qwen2.5-VL 6, Qwen3-VL 13.
Trên 125 câu của cổng có nhãn tay dứt khoát (YES hoặc NO), judge chính khớp 106 (0,85) và judge thứ hai khớp 96 (0,77).
Nhãn tay do một người chấm nên cũng có sai số; không sửa nhãn đã chấm, việc kiểm độc lập làm sau.

## Judge thứ hai trên toàn bộ câu hỏi (quy tắc viết trước khi chạy, 2027-01-02)
- Qwen2.5-VL-7B vẫn là judge chính; không đổi judge sau khi thấy kết quả.
- Một kết luận giữa hai nhánh chỉ gọi là **"vững"** khi hai judge cùng chiều **và** KTC 95% của judge chính không chứa 0.
- CCR giữ trong bảng với ghi chú độ tin cậy thấp (câu confusable: κ 0,13 và 0,04, n = 30); không rút kết luận từ nó.

## Sai lệch so với protocol
1. **Đi tiếp dù judge không đạt cổng.** Protocol đòi chấm tay thêm hoặc thử judge khác trước khi quyết nhánh theo số của judge. Hướng đi tiếp
   không còn chọn theo bảng quyết định của protocol.
2. **Bỏ bước "Xác nhận hồi quy"** (tối đa 80 cặp ảnh), vì không còn làm sửa cục bộ. Không có REG_confirmed nên không gọi nhãn cho H3.
   `analyze_pilot.py` chạy với `--allow-unlabeled`; kết luận cơ học trong bảng là tạm.
3. **Trang chấm tay có thêm bản dịch tiếng Việt giữa chừng** (2027-01-01, khoảng 22:35). Câu gốc, mẫu 240 câu và thứ tự không đổi.
4. **Jaccard identity cue ở phần parity LLM** trên máy chạy pilot là 0,75, không phải 0,42 (số 0,42 trong protocol đo ở máy khác).

## Đầu vào
Câu C008 và C019 được viết lại sau pilot. Các bảng của pilot dùng câu cũ, lưu ở `inputs/`.
