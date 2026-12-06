# do-luong.md: đo lường thời gian xử lý / processing-time measurements

Đo ngày 07/12/2026 (bản dựng cuối, sau khi làm lại hậu kỳ 5 phong cách và thêm máy quay cận). Máy đo: **MacBook Pro M1 Pro 10 nhân CPU, 16 nhân GPU, 32 GB RAM, macOS 26.6.2** (Mac cũ), Chrome thật 158 chạy ẩn qua Playwright (WebGL qua ANGLE/Metal), một Chrome và một ffmpeg mỗi lúc, chạy ở mức ưu tiên thấp (`nice -n 15`). Không có số đo trên Windows hay máy không GPU: **chưa đo, đừng suy ra**. Một lần đo mỗi dòng (n=1), không lấy trung bình.
Measured 2026-12-07 on one machine (MacBook Pro M1 Pro, macOS 26.6.2, real Chrome headless, one Chrome and one ffmpeg at a time, `nice -n 15`). Nothing measured on Windows or on a computer without GPU. One run per row (n=1).

## Bảng đo / measurements
| Video | Khổ | Phong cách | Giây video | Khung | Vẽ khung (s) | Khung vẽ/giây | Tiếng + nhạc (s) | ffmpeg (s) | Tổng xử lý (s) | Giây xử lý / giây video |
|---|---|---|---|---|---|---|---|---|---|---|
| Cảnh chuẩn có giọng | dọc 1080x1920 | low_poly | 12,0 | 360 | 27,3 | 13,2 | 0,8 | 3,9 | 32,1 | 2,68 |
| Cảnh chuẩn có giọng | dọc | toon | 12,0 | 360 | 27,9 | 12,9 | 0,8 | 4,1 | 32,9 | 2,74 |
| Cảnh chuẩn có giọng | dọc | dat_set (đất sét) | 12,0 | 360 | 28,9 | 12,5 | 0,8 | 6,2 | 35,9 | 2,99 |
| Cảnh chuẩn có giọng | dọc | giay_cat (giấy cắt) | 12,0 | 360 | 28,8 | 12,5 | 0,8 | 4,7 | 34,4 | 2,87 |
| Cảnh chuẩn có giọng | dọc | tay_ve (tay vẽ) | 12,0 | 360 | 33,4 | 10,8 | 0,8 | 9,0 | 43,3 | 3,61 |
| Cảnh chuẩn có giọng | ngang 1920x1080 | low_poly | 12,0 | 360 | 27,3 | 13,2 | 0,8 | 3,9 | 32,1 | 2,68 |
| Truyện 8 cảnh có giọng vi (đã có mốc từ) | dọc | toon | 39,0 | 1169 | 65,0 | 18,0 | 2,2 | 10,1 | 77,4 | 1,98 |
| Truyện 8 cảnh có giọng vi, LẦN ĐẦU (cộng whisper 18,8 s) | dọc | toon | 39,0 | 1169 | 65,1 | 18,0 | 2,2 | 10,3 | 96,4 | 2,47 |
| Truyện 8 cảnh có giọng en (đã có mốc từ) | dọc | toon | 39,3 | 1178 | 65,5 | 18,0 | 2,9 | 10,0 | 78,5 | 2,00 |
| Demo 16 hành động, 3 nhân vật, không giọng | ngang | toon | 19,0 | 570 | 37,9 | 15,0 | 0,9 | 3,6 | 42,5 | 2,24 |

- Bước "mốc từng từ + chia cụm phụ đề" bằng whisper.cpp mất thêm 12 đến 19 s ở lần đầu của mỗi bản giọng (kết quả được lưu lại; các dòng cảnh chuẩn đã có sẵn). Đã cộng vào cột Tổng xử lý của dòng "LẦN ĐẦU".
- **Ước nhanh trên máy này: 2,0 đến 3,6 giây xử lý cho mỗi giây video** (đo sau khi thêm bước hậu kỳ nhiều lớp của 5 phong cách); tạm tính 1 phút video khoảng 2,5 phút. Tạo giọng OmniVoice (trên máy này, GPU Metal) mất thêm khoảng 30 giây cho 8 câu (31 giây tiếng), chưa tính trong bảng.
- Cảnh phức tạp (sofa, kệ sách, cây, đồ chơi, hậu kỳ nhiều lớp) vẽ 10,8 đến 13,2 khung/giây ở khổ dọc cảnh chuẩn; truyện 8 cảnh lên 18 khung/giây.
- Chụp thử 3 khung (`--thu`) mất khoảng 12 s (chủ yếu mở Chrome).
- Kích thước MP4 (12 giây): 6,9 MB (low_poly), 10,3 MB (toon), 15,1 MB (đất sét), 14,1 MB (giấy cắt), 51,2 MB (tay vẽ: nhiễu giấy và nét run làm tăng bit rate); truyện 39 giây khoảng 32 MB. Chưa tối ưu bitrate.

## Máy tự ghi thêm
Tệp này là số đo gốc đi kèm skill. Sau mỗi lần dựng xong, `render.py` ghi một dòng vào một tệp `do-luong.md` MỚI trong thư mục dự án của bạn (ngày giờ, tên, phong cách, khổ, giây video, giây xử lý, giây xử lý/giây video, khung vẽ/giây, máy, LUFS), để bạn so máy của bạn với bảng trên.
This file is the original measurement shipped with the skill. After every render, `render.py` appends one row to a NEW `do-luong.md` in your project folder so you can compare your machine with the table above.
