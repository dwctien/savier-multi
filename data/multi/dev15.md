# dev15 — tập dev cho prompts_complex (Phase 0 · bước 2)

Danh sách id: `dev15.txt`. 35 prompt còn lại là test. Số liệu lấy từ `complex_scan.md`.

**Cập nhật 2027-01-01:** C008 và C019 được viết lại còn 4 thực thể; expansion Culture-TRIP của hai câu chờ làm lại. Nội dung dưới đây tả câu cũ,
là câu đã dùng ở P1-pilot.

## Tiêu chí
- Phủ mọi mức số thực thể, lấy dư ở mức cao: 2 (5), 3 (5), 4 (3), 6 (C019), 7 (C008).
- Đủ 8 category.
- 11/15 prompt có thực thể trùng bộ simple, 4 prompt không trùng (C010, C012, C019, C042), gần tỉ lệ toàn bộ (34/50).
- Nhiều kiểu quan hệ: người + trang phục + công trình, nhiều nhân vật, nhạc cụ trong ensemble, đồ vật trên bàn, cảnh quan + phương tiện.
- Cố ý lấy dư ca drift để kiểm H6: median scene_keep_raw dev 0.42 so với test 0.58.

## Từng prompt
| id | n | lý do chọn |
|---|---|---|
| C001 | 3 | người + hoạt động + công trình (Văn Miếu); expansion rơi tên "thư pháp mực tàu" |
| C005 | 4 | ensemble 2 nhạc cụ + công trình (Điện Thái Hòa); kiểm binding nhạc cụ↔người |
| C008 | 7 | nhiều thực thể nhất, 2 nhóm nhân vật với trang phục khác nhau; drift nặng (sk 0.13) |
| C010 | 4 | lễ hội Chăm, không trùng simple, công trình tháp Po Klong Garai |
| C012 | 3 | món ăn + dụng cụ + đồ kèm; không trùng simple |
| C013 | 3 | expansion hỏng: chuyển sang tiếng Trung và đổi giấy điệp thành giấy dó |
| C019 | 6 | ca trù, 3 vai (ca nương, kép đàn, quan viên) mỗi vai một đạo cụ; drift đã biết |
| C021 | 3 | trang phục + cảnh quan Tràng An; sk thấp (0.20) |
| C025 | 2 | phương tiện + công trình (Nhà thờ Lớn); dễ nhầm với nhà thờ châu Âu |
| C033 | 2 | món ăn đơn giản (phở bò + rau thơm), mốc dễ |
| C038 | 2 | cả 2 thực thể trùng simple (áo dài, đàn tranh); kiểm RQ1 trực tiếp |
| C039 | 3 | cả 3 thực thể trùng simple; nghi lễ trong nhà |
| C042 | 2 | công trình + hồ; T5 660 token, vượt 512 của FLUX |
| C043 | 2 | cảnh quan + thuyền buồm cánh dơi (vật nhỏ trong cảnh rộng) |
| C044 | 4 | múa lân + ông Địa + quạt mo + sân đình; nhiều nhân vật/đạo cụ |

## Lệch so với test (chủ ý)
Dev lấy dư prompt nhiều thực thể và drift nặng, nên số liệu trên dev sẽ thấp hơn test. Không báo kết quả chính trên dev.
