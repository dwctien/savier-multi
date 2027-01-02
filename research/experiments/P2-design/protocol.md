# P2-design — chọn thiết kế SAVIER-M trên dev15 (protocol)

**Trạng thái: KHÓA** (2027-01-02, xem mục "Khóa"). Khóa trước khi sinh ảnh đầu tiên. Không sửa file này nữa; mọi thay đổi ghi ở "Sai lệch so với protocol" trong `analysis.md`.

## Câu hỏi
1. Prompt cuối nên mang bao nhiêu phần mở rộng của Culture-TRIP: đủ, rút gọn, hay bỏ hẳn?
2. Nên đưa ảnh tham chiếu vào thế nào cho từng generator?
3. SAVIER-M có hơn nhánh đơn giản "câu gốc + ảnh tham chiếu" không?

Đây là thí nghiệm **chọn thiết kế trên dev**. Số của thiết kế được chọn sẽ hơi lạc quan vì đã chọn bản tốt nhất; không dùng làm kết quả chính, không kết luận có ý nghĩa thống kê từ đây.

## Thiết kế chung
| | |
|---|---|
| Prompt | dev15 (`data/multi/dev15.txt`), câu C008 và C019 bản mới, contract đã đóng băng |
| Seed | SDXL 5000, 5001, 5002 · FLUX 5000, 5001 |
| Generator, LLM, môi trường | như P1-pilot |
| Chấm | contract v3 đóng băng, judge Qwen2.5-VL-7B (đã **không đạt** cổng ở P1-pilot: khớp 0,79, κ 0,57) |
| Ảnh tham chiếu | curated reference setting; ánh xạ ảnh → thực thể ở `ref_entity_map.json` |

Không nhánh nào đọc contract lúc sinh ảnh. Tên tiếng Anh của thực thể lấy từ Preservation Card, không lấy từ contract.

## SAVIER-M (phần cố định, giống nhau ở mọi biến thể)
- Một Preservation Card cho cả prompt; thuộc tính gắn với thực thể, quan hệ liệt kê riêng.
- Một Evidence Card cho mỗi thực thể: tối đa 2 identity cue, 1 mô tả phân biệt; trích dẫn phải nằm trong đoạn văn của chính thực thể đó. Cue chỉ lặp lại tên thực thể hoặc câu prompt bị loại.
- Thực thể không có trang riêng: dùng các câu nhắc tới nó trong những trang đã lấy của cùng prompt; không có thì card rỗng.
- Observer không đổi, không thấy prompt.
- Số action K = min(5, số thực thể + 2). Thứ tự: thực thể thiếu → quan hệ hoặc chi tiết prompt thiếu → identity cue thiếu. Không thực thể nào nhận action văn hóa thứ hai khi còn thực thể thiếu cue chưa được nhận. Action nêu tên thực thể.
- Prompt cuối: `P0 → action → phần mở rộng`. Không có câu "Preserve the current subject…", vì generator không nhìn thấy ảnh trước.

## Vòng 1: phần mở rộng (ảnh tham chiếu giữ như hiện tại)
| Biến thể | Phần mở rộng |
|---|---|
| T-full | toàn bộ, trừ các cụm Refiner bỏ |
| **T-short** (mặc định) | tối đa 1 câu cho mỗi thực thể, chép nguyên văn từ phần mở rộng |
| T-none | không có |

Ba biến thể dùng **cùng** card, action và seed.

## Vòng 2: ảnh tham chiếu (prompt là bản thắng vòng 1)
| Biến thể | SDXL | FLUX |
|---|---|---|
| R-a | hai ảnh đầu (lấy lại từ vòng 1) | ảnh đầu (lấy lại từ vòng 1) |
| R-b | một ảnh chứa nhiều thực thể nhất, cắt sát các thực thể | như SDXL |
| R-c (mặc định SDXL) | mỗi thực thể một ảnh, bỏ ảnh trùng | – |
| R-d (mặc định FLUX) | – | ảnh của thực thể có điểm cue thấp nhất trên I0 |
| R-none | không ảnh (chỉ báo cáo, không được chọn) | như SDXL |

Bộ tiền xử lý CLIP của SDXL cắt giữa ảnh thành hình vuông: với hai ảnh đầu của 50 prompt, trung bình mất 29% cạnh dài. R-a giữ nguyên hành vi đó vì là bản hiện tại.
R-c và R-d co cả ảnh về hình vuông để không mất hai bên. R-b cắt sát rồi đưa về vuông. Vì vậy R-b khác R-c ở cả số ảnh lẫn việc cắt; nếu R-b thắng thì không tách được hai lý do.

Tổng scale giữ 0,5 (SDXL) và 0,6 (FLUX). Với nhiều ảnh trong cùng một IP-Adapter, token của các ảnh nối lại và chia nhau một phép softmax (đã đọc mã diffusers 0.40.0), nên không chia scale thêm.

## Vòng 3: nhánh đối chứng
**Z** = câu gốc P0 + cách dùng ảnh thắng vòng 2, không phần mở rộng, không agent.

Nhánh để đối chiếu: A, I0, refs_only, I1 (SAVIER-naive) của P1-pilot cho 13 prompt không đổi câu; chạy lại cho C008 và C019.

## Số đo
Tính trên từng ảnh, trung bình qua seed trong prompt, rồi trung bình qua prompt.
- **RFS**: trung bình có trọng số của mọi quan hệ (binding và spatial), bằng 0 nếu thiếu thực thể phụ thuộc.
- **S = (E-VCFS + RFS) / 2**, số đo duy nhất dùng để chọn.
- Báo kèm: ESR, AllEnt, BIND, REL, SCENE, LEAK, CCR (độ tin cậy thấp), presence, số action bị cắt.

## Quy tắc chọn (đăng ký trước)
1. **Vòng 1:** lấy S trung bình của hai generator. Bản cao nhất chỉ thắng nếu hơn T-short **từ 3 điểm**; không thì giữ T-short. Một thiết kế dùng chung cho cả hai generator.
2. **Vòng 2:** chọn riêng từng generator. Bản cao nhất chỉ thắng nếu hơn bản mặc định **từ 3 điểm**; không thì giữ bản mặc định. Nếu R-none cao hơn hoặc bằng bản được chọn thì ghi "ảnh không giúp ở generator này" và bàn trước khi đi tiếp.
3. **Vòng 3**, với Δ = S(SAVIER-M) − S(Z) của từng generator:
   - **Đi tiếp**: Δ ≥ 3 ở ít nhất một generator và Δ > −3 ở generator còn lại.
   - **Dừng để bàn**: Δ ≤ 0 ở cả hai.
   - **Không rõ**: còn lại; bàn trước khi chạy bộ chính.

Ngưỡng 3 điểm nhỏ hơn nhiễu của 15 prompt (ở P1-pilot, KTC 95% của một hiệu rộng cỡ ±5 đến ±9 điểm). Nó chỉ là quy tắc chọn để khỏi tùy tiện, không phải bằng chứng.

## Điều kiện kỹ thuật
- Dừng nếu quá 20% unit có `_error`.
- Ở FLUX, T-short và T-none phải có 0 action bị cắt.
- Expansion mới của C008 và C019 không chạy được thì làm với 13 prompt còn lại và ghi vào sai lệch.

## Diễn giải
Cách hiểu các chỗ quy tắc ở trên chưa nói rõ, chốt trước khi sinh ảnh.
- **Hòa và ngưỡng:** hòa ở đầu bảng thì lấy bản đứng trước trong bảng của vòng đó; hơn đúng 3 điểm vẫn tính là thắng.
- **Thực thể yếu nhất (R-d):** thực thể có một cue điểm thấp nhất trên I0. Không có điểm cue nào thì dùng ảnh đầu.
  Hai thực thể cùng điểm thấp nhất thì theo thứ tự trong prompt; thực thể yếu nhất không có ảnh thì lấy thực thể yếu kế tiếp.
- **K:** đếm mọi thực thể trong danh sách của prompt, kể cả loại theo sự kiện.
- **Expansion mới:** một trong hai bản (C008, C019) hỏng thì bỏ cả hai prompt. Culture-TRIP có hai trần riêng: 30 phút cho phần cài đặt, 30 phút cho phần chạy; quá một trong hai trần thì coi như expansion mới hỏng.
- **Hạn chế biết trước:** R-c chỉ có 1 ảnh ở 8/15 prompt, và ở đúng 8 prompt đó R-d trùng R-a. Vòng 2 chủ yếu so việc cắt và co ảnh.
  T-short gần như trùng T-full ở C010, C013, C039, C044: số câu mở rộng bằng số thực thể, riêng C013 chỉ có 1 câu.
- **Z và vòng 3:** Z không có agent **trong prompt**, và dùng đúng ảnh của bản thắng vòng 2. Vòng 3 chỉ đo phần chữ do agent viết, không đo lợi ích của việc agent chọn ảnh. Nếu FLUX chọn R-d (ảnh chọn theo điểm cue của agent) thì Z vẫn hưởng ảnh đó.
- **Khác SAVIER gốc ở prompt cuối:** bỏ cả câu "Keep clearly visible…" lẫn câu "Preserve the current subject…". Giữ dòng "Make these additions clearly visible:" trước các action.
- **Câu giữ lại ở T-short:** LLM được dặn không chọn câu trái với câu gốc, máy không kiểm được điều này; máy chỉ loại câu không nguyên văn, quá 40 từ hoặc chứa cụm Refiner bỏ. Người phụ trách đọc P1 của C005, C039, C042 trước khi sinh ảnh.
- **Evidence Card:** mô tả phân biệt cũng phải có trích dẫn nguyên văn. Không dùng conditional cue.
- **Thực thể không có trang riêng:** tìm theo tên đầy đủ, rồi bỏ dần âm tiết ở đầu hoặc cuối, tối thiểu 2 âm tiết, lấy mọi cụm cùng độ dài. Hạn chế: cụm ngắn có thể khớp câu lạc đề.
- **Action:** action đạt từ 8 điểm trên I0 thì loại, như SAVIER gốc. Action không thuộc thực thể nào chỉ được nhận nếu là chi tiết của prompt.
- **Đếm `_error`:** card dùng chung cho 5 unit của một prompt (3 seed SDXL, 2 seed FLUX), nên lỗi ở card tính là lỗi của cả 5 unit.

## Khóa
Commit code: `ab35199` (sau đó chỉ file này đổi)  ·  Ngày: 2027-01-02  ·  Người duyệt: người phụ trách (dwctien)
