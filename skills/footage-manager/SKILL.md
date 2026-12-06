---
name: footage-manager
description: Quét thư mục clip quay thô, đặt tên theo giờ quay, lập sổ so-source.csv, tạo bản xem nhẹ 540p và (nếu người dùng muốn) đẩy lên Google Drive qua rclone. Dùng khi người dùng nói "quản lý source", "quét clip", "đặt tên lại clip quay", "lập sổ clip", "đẩy source lên Drive", "kiểm tra clip đã lên Drive chưa". Là bước đầu của chuỗi sáu skill dựng video có máy soát (footage-manager, footage-analysis, narrated-video, caption-proofread, video-quality-check, video-refine).
---

# footage-manager: gom clip thô vào một dự án có sổ

Việc của skill này: biến một thư mục clip lộn xộn thành dự án gọn: `source/` (tên chuẩn `NĂM-THÁNG-NGÀY_GIỜPHÚTGIÂY`), `so-source.csv` (sổ), `xem-nhe/` (bản 540p). Không dựng video, không xem nội dung (việc của `footage-analysis`).

Quy ước đường dẫn: **`<S>`** là thư mục chứa file SKILL.md này (đường dẫn thật lấy từ danh sách skill của trợ lý, KHÔNG đoán. `~/.claude/skills/footage-manager` trên Mac và `%USERPROFILE%\.claude\skills\footage-manager` trên Windows chỉ là nơi cài MẶC ĐỊNH; skill có thể nằm ở `.claude/skills` của thư mục dự án hay chỗ khác. Trước lệnh đầu tiên chạy `ls "<S>/scripts"`, Windows `dir`; báo "No such file" thì lấy lại đường dẫn từ danh sách skill, đừng dùng đường dẫn mặc định). **`<DA>`** là thư mục dự án (thư mục mới người dùng chọn, ví dụ `Videos/du-an-thang-3`). Mac gõ `python3`, Windows gõ `python` (hoặc `py -3`). Script tự chuyển sang `~/skill-venv` nếu thư mục đó có, nên gõ Python nào cũng được. Lệnh nào cũng chạy ở một cửa sổ, đợi xong mới chạy lệnh kế tiếp.

**Đường dẫn `<S>` phải đúng nguyên văn, không rút gọn, không đoán.** Lấy từ dòng đường dẫn của skill này trong danh sách skill. Trước lệnh đầu tiên của skill, chạy `ls "<S>/scripts"` (Windows: `dir "<S>\scripts"`); không thấy file script thì dừng, lấy lại đường dẫn đúng rồi mới chạy. Sau mỗi lệnh, script tự in "BƯỚC TIẾP" kèm lệnh đầy đủ: chép đúng lệnh đó.

## Luật cứng
- **Không kết thúc lượt bằng lời hứa** ("tôi sẽ…", "ngay sau đây…"). Còn việc thì làm ngay trong lượt này; hết việc thì báo kết quả có số liệu. **Làm hết phần đã chắc, rồi mới hỏi phần thiếu**: không dừng hỏi rồi bỏ dở các bước đã rõ.
- **Lệnh chạy lâu** (bản xem nhẹ clip dài, đẩy Drive): đặt hạn giờ lớn nhất mà công cụ chạy lệnh cho phép; không kết thúc lượt khi lệnh còn chạy nền; bị cắt giữa chừng thì chạy lại đúng lệnh cũ (máy làm tiếp từ chỗ dở, không làm lại phần đã xong).
- KHÔNG xoá, KHÔNG đổi tên, KHÔNG ghi đè file gốc. Mặc định script CHÉP sang `<DA>/source/`.
- Chỉ xoá bản trên máy khi (a) md5 trên Drive khớp sổ và (b) người dùng nói đồng ý bằng lời trong cuộc trò chuyện này.
- Không đọc, không hỏi, không ghi lại mật khẩu hay mã đăng nhập Drive. Người dùng tự gõ lúc cấu hình rclone.
- Mọi con số báo người dùng chép từ khối "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" mà `quet.py` in; không tự đếm lại.
- Mã thoát khác 0 là có lỗi thật (ví dụ clip hỏng): các clip khác vẫn được làm xong; đọc dòng "LỖI …" rồi báo người dùng.

## Các bước
1. Hỏi người dùng hai việc: thư mục clip gốc ở đâu, và `<DA>` đặt ở đâu. Dừng và hỏi người dùng khi họ chưa nói rõ thư mục gốc.
2. Kiểm máy: `python "<S>/scripts/cai-dat.py" --chi-kiem`. Thiếu ffmpeg hoặc thư viện thì chạy `python "<S>/scripts/cai-dat.py"` (cài vào `~/skill-venv`, không cài toàn máy; thêm `--cai-ffmpeg` để tự cài ffmpeg), hoặc cài thư viện bằng `pip install -r "<S>/yeu-cau.txt"` (Mac báo `externally-managed-environment` thì dùng `~/skill-venv/bin/python -m pip install -r "<S>/yeu-cau.txt"` sau khi tạo `python3 -m venv ~/skill-venv`). Cần mạng ở bước này. Dừng và hỏi người dùng nếu lệnh cài báo lỗi mạng hoặc quyền.
3. Chạy khô (không ghi gì, kể cả không tạo thư mục dự án): `python "<S>/scripts/quet.py" "<thư-mục-clip>" --du-an "<DA>" --chay-kho`. Đọc danh sách tên mới.
   - Cột `nguon_ngay` là `creation_time` thì giờ quay đáng tin (đổi sang múi giờ của máy). Là `ten-file` hoặc `gio-sua-file` thì giờ có thể sai.
   - Dừng và hỏi người dùng khi có clip `gio-sua-file`: "Các clip này không ghi giờ quay, tôi đặt tên theo giờ sửa file, có đúng ngày không?"
   - Dòng "CHÚ Ý … KHÔNG được quét" là tệp đuôi lạ (ví dụ `.mxf`, `.3gp`): hỏi người dùng đó có phải clip không. Không bỏ qua lặng lẽ.
4. Quét thật, kèm bản xem nhẹ: `python "<S>/scripts/quet.py" "<thư-mục-clip>" --du-an "<DA>" --xem-nhe`. Thêm `--de-quy` nếu clip nằm trong thư mục con. Chạy lại lần hai không làm gì thêm (clip trùng md5 bị bỏ qua); chạy lại kèm `--xem-nhe` thì làm nốt bản xem nhẹ còn thiếu. Cuối lệnh in "Lệnh chạy lại".
5. Báo người dùng bằng đúng khối "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" (số clip, tổng dung lượng, clip không âm thanh, clip có tiếng nói, dài nhất, ngắn nhất, clip từ 100 khung/giây trở lên) và dòng cảnh báo `gio-sua-file` nếu có.
6. Chỉ khi người dùng muốn lưu Drive (tuỳ chọn, cần rclone đã cấu hình tài khoản của họ):
   1. `python "<S>/scripts/drive.py" huong-dan` rồi đưa nguyên văn hướng dẫn cho người dùng tự cấu hình rclone. Dừng và hỏi người dùng đến khi họ báo xong.
   2. `python "<S>/scripts/drive.py" kiem drive` (thay `drive` bằng tên remote họ đặt).
   3. Chạy thử: `python "<S>/scripts/drive.py" day drive:ten-thu-muc --du-an "<DA>" --thu`. Đọc kết quả, rồi chạy thật bỏ `--thu`.
   4. Đẩy sổ: `python "<S>/scripts/drive.py" day-so drive:ten-thu-muc --du-an "<DA>"` (Drive tự đổi CSV thành Google Sheet; chạy lại thì đẩy bản mới, nếu Drive hiện hai file cùng tên thì báo người dùng xoá bản cũ bằng tay).
   5. Xác minh: `python "<S>/scripts/drive.py" xac-minh drive:ten-thu-muc --du-an "<DA>"`. Cột `trang_thai_drive` của sổ thành `da-day-khop-md5` hoặc `LECH-md5` (mã thoát 1). Có `LECH-md5` thì đẩy lại clip đó, không được xoá.
7. Giải phóng ổ (không bắt buộc): `python "<S>/scripts/drive.py" giai-phong drive:ten-thu-muc --du-an "<DA>"` chỉ LIỆT KÊ. Đưa danh sách cho người dùng. Dừng và hỏi người dùng "Xoá các bản này trên máy?"; chỉ khi họ đồng ý rõ mới chạy lại thêm `--dong-y`.
8. Báo kết quả và đề nghị bước kế: skill `footage-analysis` (lệnh đầu tiên của nó là `tien-do.py`, script đã in sẵn).

## Mẫu
- `vi-du/clip-tho/`: bốn clip tổng hợp (hai clip có giọng đọc tổng hợp bằng Piper, nguồn và giấy phép giọng ghi ở `vi-du/NGUON-GIONG.txt`; một clip chỉ có tiếng gió, một clip không có đường tiếng và không ghi giờ quay) để thử `quet.py`.
- `vi-du/so-source-mau.csv`: sổ mẫu đủ 17 cột (`ten, ten_goc, ngay_quay, gio_quay, nguon_ngay, thoi_luong_giay, do_phan_giai, fps, codec, co_am_thanh, am_luong_db, co_tieng_noi, md5, dung_luong_mb, duong_dan_goc, trang_thai_drive, xem_nhe`). Tên trong sổ mẫu theo múi giờ của máy tạo mẫu; máy bạn có thể ra giờ khác.

## Dừng và hỏi người dùng khi
- Thư mục gốc không có clip nào, hoặc có dưới 3 clip.
- Có clip `gio-sua-file`, hoặc hai clip trùng giờ quay (script tự thêm `_2`, `_3` nhưng hãy báo).
- Có tệp đuôi lạ bị nêu trong dòng "CHÚ Ý".
- Ổ đích còn trống ít hơn tổng dung lượng clip (script báo).
- Mọi lệnh liên quan Drive trả lỗi `403`, `quota`, hay `token`.
- Người dùng yêu cầu xoá, đổi tên ngay trong thư mục gốc (chỉ làm với `--che-do doi-ten --dong-y`, và chỉ khi thư mục đó chính là `<DA>/source`).

## Lưu ý (đã thử gì, chưa thử gì)
- Đã thử bằng bộ kiểm `kiem/kiem.py` trên Mac và Windows: quét, đặt tên theo giờ quay, sổ 17 cột, chạy lại không làm thêm, bản xem nhẹ 540p, dò tiếng nói thô, bắt clip hỏng và đuôi lạ, các lệnh `drive.py`.
- Đẩy Drive: bộ kiểm chạy các lệnh `drive.py` với remote kiểu `local` của rclone (cùng lệnh rclone, không có tài khoản Google). Chưa thử với Google Drive thật (đăng nhập, hạn mức, đổi CSV thành Google Sheet). Mã P7 của bộ kiểm (remote kiểu `local`) đạt trên cả Mac và Windows.
- Chưa thử: clip quay từ điện thoại có xoay hình (đã có mã đọc thông tin xoay nhưng không có clip thật để thử), clip dài trên 10 phút.
- Cần mạng: lúc cài (thư viện, font, model). Dùng thật thì chạy ngoại tuyến, trừ bước Drive.
