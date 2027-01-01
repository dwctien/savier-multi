# Đầu vào của P1-pilot, giữ nguyên như lúc chạy

Bản sao của bốn file trong `data/` ở commit khóa `601249a`. Ngày 2027-01-01 câu C008 và C019 trong `data/multi/prompts_complex.json` được viết lại
còn 4 thực thể, kéo theo ánh xạ ảnh và trang Wikipedia. Contract dev15 đã đóng băng và ảnh pilot vẫn ứng với **câu cũ**, nên
`scripts/analyze_pilot.py` và `scripts/build_contracts_v3.py` đọc các bản ở đây. Không sửa thư mục này.

Muốn sinh lại ảnh pilot thì checkout `601249a` (expansion cũ của C008 và C019 cũng ở đó).
