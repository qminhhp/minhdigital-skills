# do-luong.md: thời gian xử lý và hạn mức AI mỗi video

Máy tự ghi mười cột đầu sau mỗi lần dựng. **Bạn (AI) điền hai cột cuối** (`hạn mức trước`, `hạn mức sau`) dạng `tuần% / 5 giờ%`:
chạy Antigravity bằng dòng lệnh thì gõ `agy usage`; chạy trong app thì nhờ người dùng mở View Usage và đọc cả hai số.

| ngày giờ | tên | phong cách | khổ | giây video | giây xử lý | giây xử lý / giây video | khung vẽ/giây | máy | LUFS | hạn mức trước (tuần% / 5 giờ%) | hạn mức sau (tuần% / 5 giờ%) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-17 | bong bóng | stick-world | dọc 1080x1920 | 31,5 | 123,4 | 3,92 | n/a | Mac M1 Max, đang bận (tải 7-20) | -14,2 | 83 / 100 | 81 / 97 |
| 2026-12-17 | bút bi | xray-cutaway | dọc 1080x1920 | 33,1 | 162,3 | 4,90 | n/a | Mac M1 Max, đang bận (tải 7-20) | -14,1 | 81 / 97 | 80 / 95 |
| 2026-12-17 | ong và mật | whiteboard-marker | dọc 1080x1920 | 32,0 | 108,8 | 3,40 | n/a | Mac M1 Max, đang bận (tải 7-20) | -14,1 | 80 / 95 | 80 / 94 |

Ba dòng trên là số đo của tác giả (Antigravity, model Gemini 4 Hydrogen Medium, tài khoản **Pro**, mỗi phong cách một video, hạn mức đọc sai số ±1%). "giây xử lý" chỉ là phần dựng hình (giọng thêm 26 giây ở video đầu). Đây KHÔNG phải số của gói miễn phí. Máy rảnh, ưu tiên thường thì nhanh gấp vài lần (máy có card đồ hoạ rời dựng loại video này khoảng 3 giây cho mỗi giây video).
Mỗi lần dựng bạn tự ghi thêm một dòng vào `do-luong.md` trong thư mục dự án.
