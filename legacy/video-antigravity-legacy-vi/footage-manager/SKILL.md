---
name: footage-manager
description: Quét thư mục clip quay thô, đặt tên theo giờ quay, lập sổ so-source.csv, tạo bản xem nhẹ 540p và (nếu người dùng muốn) đẩy lên Google Drive. Dùng khi người dùng nói "quản lý source", "quét clip", "đặt tên lại clip quay", "lập sổ clip", "đẩy source lên Drive", "kiểm tra clip đã lên Drive chưa".
---

# footage-manager: gom clip thô vào một dự án có sổ

Việc của skill này: biến một thư mục clip lộn xộn thành dự án gọn: `source/` (tên chuẩn `NĂM-THÁNG-NGÀY_GIỜPHÚTGIÂY`), `so-source.csv` (sổ), `xem-nhe/` (bản 540p). Không dựng video, không xem nội dung (việc của `footage-analysis`).

Quy ước đường dẫn: **`<S>`** là thư mục chứa file SKILL.md này. **`<DA>`** là thư mục dự án (thư mục mới người dùng chọn, ví dụ `Videos/chay-bo-thang-1`). Mac gõ `python3`, Windows gõ `python`. Lệnh nào cũng chạy ở một cửa sổ, đợi xong mới chạy lệnh kế tiếp.

**Đường dẫn `<S>` phải đúng nguyên văn, không rút gọn, không đoán.** Lấy từ dòng đường dẫn của skill này trong danh sách skill (dạng `.../skills/<tên-skill>`). Trước lệnh đầu tiên của skill, chạy `ls "<S>/scripts"`; không thấy file script thì dừng, lấy lại đường dẫn đúng rồi mới chạy. Đường dẫn bị từ chối quyền hoặc không tồn tại là dấu hiệu bạn gõ sai, không phải lý do để thử đường khác.

## Luật cứng
- **Không kết thúc lượt bằng lời hứa** ("tôi sẽ…", "ngay sau đây…"). Còn việc thì làm ngay trong lượt này; hết việc thì báo kết quả có số liệu. Dừng giữa chừng chỉ khi cần người dùng trả lời, và khi đó hỏi rõ câu hỏi.
- KHÔNG xoá, KHÔNG đổi tên, KHÔNG ghi đè file gốc. Mặc định script CHÉP sang `<DA>/source/`.
- Chỉ xoá bản trên máy khi (a) md5 trên Drive khớp sổ và (b) người dùng nói đồng ý bằng lời trong cuộc trò chuyện này.
- Không đọc, không hỏi, không ghi lại mật khẩu hay mã đăng nhập Drive. Người dùng tự gõ lúc cấu hình rclone.
- Không tự chạy `cai-dat.py --cai-rclone`, `winget`, `brew` hay bất kỳ lệnh cài phần mềm nào để sửa lỗi thiếu rclone hoặc thiếu remote Drive (Mốc 5: model trên Windows từng tự cài rclone bằng winget). Thiếu rclone thì chỉ báo và đưa `drive.py huong-dan` cho người dùng; việc cài do người dùng đồng ý bằng lời.

## Các bước
1. Hỏi người dùng hai việc: thư mục clip gốc ở đâu, và `<DA>` đặt ở đâu. Dừng và hỏi người dùng khi họ chưa nói rõ thư mục gốc.
2. Kiểm máy: `python "<S>/scripts/cai-dat.py" --chi-kiem`. Thiếu ffmpeg hoặc thư viện thì chạy `python "<S>/scripts/cai-dat.py"` (cài vào venv riêng, không cài toàn máy). Dừng và hỏi người dùng nếu lệnh cài báo lỗi mạng hoặc quyền.
3. Chạy khô (không ghi gì): `python "<S>/scripts/quet.py" "<thư-mục-clip>" --du-an "<DA>" --chay-kho`. Đọc danh sách tên mới.
   - Cột `nguon_ngay` là `creation_time` thì giờ quay đáng tin. Là `ten-file` hoặc `gio-sua-file` thì giờ có thể sai.
   - Dừng và hỏi người dùng khi có clip `gio-sua-file`: "Các clip này không ghi giờ quay, tôi đặt tên theo giờ sửa file, có đúng ngày không?"
4. Quét thật, kèm bản xem nhẹ: `python "<S>/scripts/quet.py" "<thư-mục-clip>" --du-an "<DA>" --xem-nhe`. Thêm `--de-quy` nếu clip nằm trong thư mục con. Chạy lại lần hai không làm gì thêm (clip trùng md5 bị bỏ qua).
5. Đọc `<DA>/so-source.csv`, báo người dùng ngắn: số clip, tổng dung lượng, số clip không có âm thanh, số clip `co_tieng_noi` là `co` hoặc `nghi`, clip dài nhất và ngắn nhất, clip fps ≥ 100 (dùng được cho quay chậm sâu).
6. Chỉ khi người dùng muốn lưu Drive:
   1. `python "<S>/scripts/drive.py" huong-dan` rồi đưa nguyên văn hướng dẫn cho người dùng tự cấu hình rclone. Dừng và hỏi người dùng đến khi họ báo xong.
   2. `python "<S>/scripts/drive.py" kiem drive` (thay `drive` bằng tên remote họ đặt).
   3. Chạy thử: `python "<S>/scripts/drive.py" day drive:ten-thu-muc --du-an "<DA>" --thu`. Đọc kết quả, rồi chạy thật bỏ `--thu`.
   4. Đẩy sổ: `python "<S>/scripts/drive.py" day-so drive:ten-thu-muc --du-an "<DA>"` (Drive tự đổi CSV thành Google Sheet; chạy lại thì đẩy bản mới, nếu Drive hiện hai file cùng tên thì báo người dùng xoá bản cũ bằng tay).
   5. Xác minh: `python "<S>/scripts/drive.py" xac-minh drive:ten-thu-muc --du-an "<DA>"`. Cột `trang_thai_drive` của sổ thành `da-day-khop-md5` hoặc `LECH-md5`. Có `LECH-md5` thì đẩy lại clip đó, không được xoá.
7. Giải phóng ổ (không bắt buộc): `python "<S>/scripts/drive.py" giai-phong drive:ten-thu-muc --du-an "<DA>"` chỉ LIỆT KÊ. Đưa danh sách cho người dùng. Dừng và hỏi người dùng "Xoá các bản này trên máy?"; chỉ khi họ đồng ý rõ mới chạy lại thêm `--dong-y`.
8. Báo kết quả và đề nghị bước kế: skill `footage-analysis`.

## Mẫu
`vi-du/so-source-mau.csv`: hai dòng sổ mẫu với đủ 17 cột (`ten, ten_goc, ngay_quay, gio_quay, nguon_ngay, thoi_luong_giay, do_phan_giai, fps, codec, co_am_thanh, am_luong_db, co_tieng_noi, md5, dung_luong_mb, duong_dan_goc, trang_thai_drive, xem_nhe`).

## Dừng và hỏi người dùng khi
- Thư mục gốc không có clip nào, hoặc có dưới 3 clip.
- Có clip `gio-sua-file`, hoặc hai clip trùng giờ quay (script tự thêm `_2`, `_3` nhưng hãy báo).
- Ổ đích còn trống ít hơn tổng dung lượng clip (script báo).
- Mọi lệnh liên quan Drive trả lỗi `403`, `quota`, hay `token`.
- Người dùng yêu cầu xoá, đổi tên ngay trong thư mục gốc (chỉ làm với `--che-do doi-ten --dong-y`, và chỉ khi thư mục đó chính là `<DA>/source`).
