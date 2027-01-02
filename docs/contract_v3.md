# Contract v3 — đánh giá theo thực thể cho prompt phức

File: `data/multi/contracts_v3_dev15.json` (= bản nháp `contracts_v3_dev15_draft.json` + review, sinh từ `scripts/build_contracts_v3.py`).
Công cụ chấm: `scripts/eval_multi.py` + `savier_m/` · test: `tests/test_eval_multi.py`.
Chỉ dùng để **đánh giá**, không dùng lúc inference. Phải duyệt và đóng băng trước khi sinh ảnh.

C008 và C019 được viết lại còn 4 thực thể ngày 2027-01-01. File đóng băng ở trên giữ câu cũ (dùng cho P1-pilot); contract nháp cho câu mới ở
`data/multi/contracts_v3_c008_c019_draft.json` (`scripts/build_contracts_v3_revised.py`).

35 prompt còn lại: `data/multi/contracts_v3_test35_draft.json` (`scripts/build_contracts_v3_test35.py`), đủ 35 bản nháp.
Trang duyệt chung với C008 và C019: `python -X utf8 scripts/review_contracts_html.py --split test35`. Trang Wikipedia cho Curator được chốt theo tên thực thể
trước khi viết contract (`data/multi/wiki_pages_test35.json`). Thống kê các file contract: `scripts/contract_stats.py`.
Ghép review vào bản nháp: `python -X utf8 scripts/merge_review_test35.py` → `contracts_v3_test35.json` và `contracts_v3_c008_c019.json`.
Mức duyệt ghi ở `verification.review_level`: `full` (một người đọc đủ contract), `marked_items` (chỉ duyệt mục được đánh dấu), `none` (chưa có người đọc). Chỉ `full` mới được
ghi `verified`; `validate --require-verified` vẫn đòi mọi contract phải `verified`. Bản tiếng Việt để đọc hai nhóm sau: `python -X utf8 scripts/export_contracts_vi.py`.
Bản nháp có thể đổi trong lúc duyệt: trang giữ tiến độ trong trình duyệt và nêu mục nào đổi sau khi duyệt; prompt có mục đổi mà chưa bấm "Đã xem thay đổi"
thì lệnh ghép ghi là `llm_draft`. Mốc so cho tiến độ lưu từ bản trang đầu tiên: `contracts_v3_test35_review_base.json`.

## Đóng băng (2027-01-02)
Bốn file `contracts_v3_test35.json`, `contracts_v3_c008_c019.json`, `contracts_v3_dev15.json` và `prompts_complex.json` đã đóng băng; sha256 ở `data/multi/contract_freeze_manifest.json`,
kiểm bằng `python -X utf8 scripts/verify_contract_freeze.py` (và một test). Với C008 và C019, contract đang dùng là bản mới; bản trong file dev15 chỉ ứng với câu cũ của P1-pilot.

**Đóng băng khác với đã được người đọc đủ.** Trong 37 contract mới: 8 đọc đủ (`verified`), 13 chỉ duyệt mục được đánh dấu, 16 chưa có người đọc. `validate --require-verified` vẫn từ chối, đúng như vậy.

Sau mốc này chỉ sửa bằng **phiên bản mới** (file mới và manifest mới), có lý do ghi lại, và **trước khi sinh ảnh của test35**.

## Khác v2
v2 có một thực thể cho mỗi prompt. v3 tách prompt thành nhiều thực thể, mỗi thực thể có cue riêng, rồi thêm
quan hệ (ai mặc/cầm/chơi gì, cái gì ở đâu), kiểm tra rò rỉ thuộc tính và vài sự kiện không văn hóa của P0.
Câu hỏi vẫn là nguyên tử kiểu DSG: một ảnh + một câu → YES / PARTIAL / NO, judge không thấy prompt hay nhánh.

## Schema (mỗi prompt)
| Trường | Ý nghĩa |
|---|---|
| `entities[]` | `eid`, `name_vi` (khớp `prompts_complex.json`), `kind`, `evaluable` (`direct` hoặc `contextual`), `carrier` (ai/cái gì mang thực thể trong cảnh), `presence` (câu kiểm tra tồn tại, trung tính văn hóa), `required[]` (cue), `confusables[]`, `from_v2` |
| `required[]` | `id`, `statement` (tự đủ nghĩa), `importance` 1–3, `scoring` (`required` tính điểm, `conditional` chỉ báo cáo), `source`, `from_v2` nếu lấy từ v2 |
| `relations[]` | `group` `binding` (gán thuộc tính) hoặc `spatial`; `depends_on` = các thực thể phải có mặt |
| `leaks[]` | thuộc tính hiện trên sai người/vật (YES = xấu); `depends_on` |
| `scene[]` | sự kiện không văn hóa của P0 (màu, giờ, bối cảnh) |
| `verification` | `status` (`llm_draft` → `verified`), `reviewed_by`, `notes_vi` |

Thực thể `contextual` (sự kiện như hội Lim, lễ hội Katê) không nhìn thấy trực tiếp: vẫn chấm nhưng báo riêng, không vào E-VCFS/ESR/AllEnt.

## Metric (định nghĩa đầy đủ trong `savier_m/metrics.py`)
| Metric | Cách tính | Tốt khi |
|---|---|---|
| E-VCFS | trung bình E_e trên thực thể direct; E_e = trung bình có trọng số của cue `required`, bằng 0 nếu presence = NO | cao |
| ESR / AllEnt | tỉ lệ thực thể có E_e ≥ τ (mặc định 0.75) / cả prompt đạt hết | cao |
| BIND / REL | quan hệ binding / spatial, bằng 0 nếu thiếu thực thể phụ thuộc | cao |
| LEAK | tỉ lệ rò rỉ thuộc tính; không tính rò rỉ nếu thiếu thực thể | thấp |
| CCR | tỉ lệ look-alike văn hóa khác | thấp |
| SCENE, E-cond, E-ctx | sự kiện P0, cue conditional, thực thể contextual | cao |
| REG / FIX | giữa hai nhánh cùng seed: thực thể đạt → hỏng / hỏng → đạt | REG thấp |

Gộp: trung bình qua seed trong từng prompt trước, rồi bootstrap theo prompt (giống `eval_metrics.py`).

## Nội dung bản nháp dev15
| | Số lượng |
|---|---:|
| Thực thể | 50 (2 contextual) |
| Cue `required` / `conditional` | 112 / 26 |
| Cue tái dùng từ v2 (đã người duyệt) | 44 / 138 |
| Confusable | 80 |
| Quan hệ binding / spatial | 28 / 21 |
| Leak / scene | 6 / 8 |
| Câu hỏi judge cho 1 ảnh mỗi prompt | 331 |

Mọi URL nguồn (108) đã kiểm tra là tồn tại trên Wikipedia. Nội dung cue chưa được người duyệt.

## Hai mức xác minh (đừng gộp làm một)
- `verification.status = "verified"` ở mức **prompt**: người đã đọc và duyệt toàn bộ contract. Nó **không** có nghĩa
  mọi cue đều có nguồn xác nhận.
- `source_unverified: true` ở mức **cue**: nguồn trích dẫn không xác nhận đặc điểm đó (viết theo hiểu biết chung,
  hoặc nguồn chỉ là trang thay thế). Danh sách nằm trong `UNVERIFIED` của `scripts/build_contracts_v3.py`, cộng các thay
  đổi trong file review. Danh sách này gồm các trường hợp đã biết lúc soạn và duyệt, **chưa phải** một lần kiểm toàn bộ cue.
- Cue do người duyệt thêm mà không ghi nguồn tự động bị đánh dấu `source_unverified`.
- `source: "prompt"` (test35): đặc điểm có sẵn trong câu prompt, không cần trang nguồn và không tính là chưa kiểm chứng.

Metric chính (E-VCFS, ESR, AllEnt) vẫn tính mọi cue `required`. Bản `*-sv` tính lại chỉ với cue có nguồn;
thực thể không còn cue `required` nào có nguồn bị loại khỏi bản `*-sv` (không tính 0).
Khi viết bài: báo cả hai. Nếu kết luận giữa các nhánh đổi giữa hai bản, kết luận đó dựa vào cue chưa kiểm chứng.

## Cần người duyệt kỹ (nguồn yếu hoặc viết theo hiểu biết chung)
- **C005 trống bản**: không có trang Wikipedia riêng.
- **C010 áo dài Chăm, khăn matra**: không có nguồn cho "matra"; cue dựa vào mô tả khăn/áo nam Chăm trong trang Người Chăm.
- **C019 đàn đáy (hộp hình thang), trống chầu**: trang "Trống chầu" là trang định hướng, dùng tạm Trống đế.
- **C021 áo nâu**: không có trang riêng.
- **C043 thuyền buồm cánh dơi**: trang Thuyền buồm không tả buồm cánh dơi.
- **C044 quạt mo**: trang Múa lân tả Ông Địa cầm quạt giấy, khác prompt.
- Ghi chú chi tiết từng prompt nằm trong `verification.notes_vi`.

## Quy trình duyệt

### Sửa ở đâu
Duyệt trên trang HTML, không sửa JSON bằng tay.

1. Sinh trang (file bị gitignore): `python -X utf8 scripts/review_contracts_html.py` → mở
   `data/multi/review_contracts_v3.html` bằng Chrome/Edge. Trang không hiện ảnh tham chiếu (cố ý).
2. Nhập tên người duyệt, sửa trực tiếp; tiến độ tự lưu trong trình duyệt. Tick "Đã duyệt xong prompt này" cho từng prompt.
3. Bấm "Tải review JSON", lưu thành `data/multi/contracts_v3_dev15_review.json`.
4. Chạy `python -X utf8 scripts/build_contracts_v3.py`: script ghi bản nháp `contracts_v3_dev15_draft.json`
   và bản cuối `contracts_v3_dev15.json` = nháp + review (`savier_m/review.py`), rồi validate.
5. `python -X utf8 -m pytest tests/test_eval_multi.py -q`.

Bản nháp và file review được lưu riêng, nên mọi thay đổi của người duyệt đều truy được (`verification.changes_vi`).
Muốn duyệt tiếp trên máy khác: sinh lại trang (trang tự nạp review đã có) hoặc dùng "Nạp review JSON".

### Thứ tự
1. Sáu chỗ nguồn yếu ở mục trên (C005, C010, C019, C021, C043, C044).
2. Cue mới (không có `from_v2`): khoảng 94 cue.
3. Cue lấy từ v2: chỉ kiểm xem còn hợp với prompt complex không (ví dụ "the woman" có đúng người trong cảnh mới không).
4. Relation và leak: so với câu prompt tiếng Việt.

### Câu hỏi cho từng loại mục
- **presence**: câu có trung tính văn hóa không (không chứa tên thực thể)? Một ảnh đúng có chắc chắn trả YES không?
  Presence = NO sẽ làm cả thực thể về 0, nên câu này phải dễ đạt.
- **cue `required`**: thiếu cue này thì người Việt có còn nhận ra thực thể không? Nếu vẫn nhận ra → hạ importance
  hoặc chuyển `conditional`. Cue có đúng với mọi biến thể hợp lệ (vùng miền, thời kỳ) không? Nếu không → `conditional`.
- **importance**: 3 = thiếu thì không còn là thực thể đó; 2 = đặc trưng thường gặp; 1 = chi tiết phụ.
- **statement**: một ý mỗi câu, nhìn thấy được trong ảnh, tự đủ nghĩa (nêu rõ người/vật mang nó), không nhắc tên văn hóa.
- **confusable**: có thật là thứ T2I hay vẽ nhầm không? Mô tả có đặc điểm nhìn thấy mà thực thể đúng *không có* không?
  Nếu mô tả cũng khớp với thực thể đúng (ví dụ guzheng và đàn tranh) thì sửa lại, nếu không CCR sẽ phạt oan.
- **relation**: có đúng như prompt không, và có thừa ý prompt không nói không? `depends_on` có đủ thực thể không?
- **leak**: có phải lỗi T2I thật sự hay gặp không? Mỗi leak phải chắc chắn sai khi YES.
- **contextual**: chỉ dùng cho thứ không nhìn thấy trực tiếp (hội Lim, lễ hội Katê).

### Không được làm
- Không viết hay sửa cue dựa trên ảnh `selected/` hoặc ảnh sinh. Cue phải đến từ nguồn và hiểu biết văn hóa;
  nếu chỉnh theo ảnh tham chiếu thì nhánh có ảnh được lợi oan (cùng lý do với user study).
- Không xem ảnh sinh của bộ complex trước khi đóng băng.
- Không thêm cue chỉ để làm khó một hệ cụ thể.

### Đóng băng
```bash
python -X utf8 scripts/eval_multi.py validate --require-verified
```
Lệnh này báo `NOT READY TO FREEZE` cho tới khi cả 15 prompt có `status="verified"`. Khi qua, commit:
commit đó là mốc đóng băng contract trước Phase 1.
