# Thí nghiệm

Mỗi thí nghiệm một thư mục `experiments/<id>-<tên>/` (ví dụ `P1-pilot/`).

```
protocol.md   viết và COMMIT TRƯỚC khi chạy (khóa thiết kế):
              câu hỏi / giả thuyết (H1–H6 nào) · dự đoán cụ thể · prompt (dev hay test) · nhánh · generator · seed ·
              config và commit hash · contract và judge dùng để chấm · metric chính · tiêu chí quyết định ·
              tài nguyên (HPC hay vast.ai, số GPU, ước tính giờ)
analysis.md   sau khi chạy: số đo (bảng từ metrics_multi.md), đúng dự đoán không, học được gì, việc tiếp theo
```

Quy tắc:
- Không sửa `protocol.md` sau khi bắt đầu chạy. Nếu phải đổi, ghi mục "Sai lệch so với protocol" trong `analysis.md`.
- Kết quả chính dùng ≥3 seed và tập test; dev chỉ để chọn thiết kế.
- Ghi tên node và thẻ build torch của mỗi lần chạy (kết quả có thể không giống từng bit giữa các node).
- Kết quả không đưa vào git (`results/`, `runs/` bị ignore); chỉ commit bảng tóm tắt và `analysis.md`.
- Sau khi viết `analysis.md`: cập nhật `../findings.md` và ghi nhật ký làm việc (riêng, không commit).
