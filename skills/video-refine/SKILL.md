---
name: video-refine
description: Sửa video chưa đạt điểm soát bằng cách chỉnh đúng chỗ lỗi trong ke-hoach.json, dựng lại, soát lại, tối đa 3 vòng và có nhật ký từng vòng. Dùng khi người dùng nói "sửa video này cho đạt", "tinh chỉnh video", "chỉnh lại theo bản soát", "dựng lại cho hết lỗi", hoặc khi video-quality-check báo CHƯA ĐẠT.
---

# video-refine: sửa theo lỗi đã chấm, không làm lại từ đầu

Chỉ sửa `ke-hoach/<tên>.json`. Không bao giờ sửa script. Mỗi vòng: đọc lỗi, sửa đúng chỗ, dựng lại, soát lại. Tối đa 3 vòng; hết vòng mà chưa đạt thì dừng và báo người dùng, không cố thêm.

Quy ước: **`<S>`** = thư mục chứa SKILL.md này (đường dẫn thật lấy từ danh sách skill của trợ lý, KHÔNG đoán. `~/.claude/skills/video-refine` trên Mac và `%USERPROFILE%\.claude\skills\video-refine` trên Windows chỉ là nơi cài MẶC ĐỊNH; skill có thể nằm ở `.claude/skills` của thư mục dự án hay chỗ khác. Trước lệnh đầu tiên chạy `ls "<S>/scripts"`, Windows `dir`; báo "No such file" thì lấy lại đường dẫn từ danh sách skill, đừng dùng đường dẫn mặc định); **`<DA>`** = thư mục dự án; **`<tên>`** = tên video không có đuôi (ví dụ `sang-som-5km`). Mac gõ `python3`, Windows gõ `python` (hoặc `py -3`). Script tự chuyển sang `~/skill-venv` nếu thư mục đó có, nên gõ Python nào cũng được. Một lệnh một lúc.

**Đường dẫn `<S>` phải đúng nguyên văn, không rút gọn, không đoán.** Lấy từ dòng đường dẫn của skill này trong danh sách skill (dạng `.../skills/<tên-skill>`). Trước lệnh đầu tiên của skill, chạy `ls "<S>/scripts"` (Windows: `dir`); không thấy file script thì dừng, lấy lại đường dẫn đúng rồi mới chạy. Đường dẫn bị từ chối quyền hoặc không tồn tại là dấu hiệu bạn gõ sai, không phải lý do để thử đường khác.

## Luật cứng
- **Không kết thúc lượt bằng lời hứa** ("tôi sẽ…", "ngay sau đây…"). Còn việc thì làm ngay trong lượt này; hết việc thì báo kết quả có số liệu. Dừng giữa chừng chỉ khi cần người dùng trả lời, và khi đó hỏi rõ câu hỏi. **Làm hết phần đã chắc, rồi mới hỏi phần thiếu**: không dừng hỏi rồi bỏ dở các bước đã rõ.
- **Lệnh chạy lâu** (nghe lại bằng model giọng nói, dựng video): đặt hạn giờ lớn nhất mà công cụ chạy lệnh cho phép; không kết thúc lượt khi lệnh còn chạy nền; bị cắt giữa chừng thì chạy lại đúng lệnh cũ. Sau mỗi lệnh, script in "BƯỚC TIẾP" kèm lệnh đầy đủ: chép đúng lệnh đó.
- Chỉ sửa chỗ soát đã chỉ ra. Không đụng thẻ, câu, cảnh đã tốt.
- Không đổi chữ người dùng đã duyệt, không thêm số liệu, không bỏ lỗi loại thẳng bằng cách sửa điểm trong `soat.json`.
- Không chạy quá 3 vòng. Không xoá nhật ký.
- Kế hoạch không thay đổi thì script từ chối dựng lại (vì sẽ ra y hệt).

## Điều kiện bắt đầu
Đã có `<DA>/soat/<tên>/ket-qua-soat.json` do `video-quality-check` tạo ra (`kiem-soat.py` ghi file này) và nó ghi CHƯA ĐẠT.

## Các bước (mỗi vòng)
1. Mở vòng: `python "<S>/scripts/vong.py" goi-y <tên> --du-an "<DA>"`. Script sao lưu kế hoạch vào `<DA>/tinh-chinh/<tên>/vong-N/ke-hoach.truoc.json` rồi in danh sách việc: lỗi loại thẳng trước, rồi từng tiêu chí dưới 8, kèm giây và thẻ hoặc cảnh bị lỗi, kèm cách sửa gợi ý. Video đã đạt thì script báo và dừng.
2. Sửa `<DA>/ke-hoach/<tên>.json` đúng theo từng dòng gợi ý. Ưu tiên: loại thẳng, rồi tiêu chí trọng số lớn (K4, K6, C1, C2, N1, R1, R2, S2, S4), rồi phần còn lại. Mỗi vòng sửa tối đa 3 việc để biết việc nào có tác dụng.
   - Chữ đè mặt hoặc người: bỏ `chu_cao` để máy tự đặt; vẫn đè thì đổi cảnh của thẻ đó.
   - Ít góc máy hoặc trùng cảnh: đổi `clip`/`tu` sang đoạn `CÓ` dùng được khác trong `ban-text-source.md`.
   - Âm lượng và nhạc: chỉnh `nhac.am_db` từng 2–3 dB.
   - Độ dài: đổi `giay` (thẻ chữ), thêm hoặc bớt câu (tường thuật), đổi `den` hoặc `toc` (chill).
   - Tua chậm giật hay nhoè: đổi `noi_suy` hoặc tăng `toc`; ưu tiên clip nhiều khung hình hơn.
3. Dựng lại và đo lại: `python "<S>/scripts/vong.py" dung <tên> --da-sua "một câu nói bạn đã sửa gì" --du-an "<DA>"`. Script gọi đúng skill dựng theo loại video, rồi chạy `do.py`. Bản chấm cũ được cất vào `vong-N/soat.truoc.json` để không chấm nhầm.
4. Làm lại việc của skill `video-quality-check` cho video mới: MỞ XEM ảnh lưới mới, chép `soat-mau.json` thành `soat.json`, điền, chạy `kiem-soat.py`.
5. Đạt (≥ 8, không loại thẳng, không tiêu chí ≤ 4): xong, đưa người dùng đường dẫn video và điểm trước, sau. Chưa đạt và còn vòng: quay lại bước 1. Hết 3 vòng: dừng.
6. Xem nhật ký bất kỳ lúc nào: `python "<S>/scripts/vong.py" nhat-ky <tên> --du-an "<DA>"`. Nhật ký in "điểm trước", việc đã sửa và "điểm sau" của MỖI vòng. Điểm sau được ghi tự động khi bạn chạy `nhat-ky` hoặc `goi-y` sau khi đã soát lại (`kiem-soat.py` ghi `ket-qua-soat.json` mới hơn lúc dựng lại); chưa soát lại thì dòng đó ghi "chưa soát lại" kèm việc cần làm, và `goi-y` từ chối mở vòng mới trên điểm của video cũ. Báo người dùng gồm: điểm từng vòng, việc đã sửa, việc còn lại.

## Mẫu
- `vi-du/nhat-ky-mau.json`: nhật ký sau vòng 1 (điểm trước 4,0; sửa C3, N4, L5; điểm sau 6,4 ghi sau khi soát lại).
- `vi-du/du-an-mau/`: dự án mẫu (bốn clip tổng hợp, hai clip có giọng đọc tổng hợp bằng Piper; nguồn giọng ở `vi-du/NGUON-GIONG.txt`) để thử dựng lại. Chép cả thư mục ra chỗ khác rồi chạy.

## Dừng và hỏi người dùng khi
- Hết 3 vòng mà chưa đạt: nói rõ tiêu chí nào còn thấp, hỏi người dùng muốn nhận bản hiện tại hay cho thêm cảnh quay.
- Gợi ý của script bảo đổi cảnh nhưng không còn cảnh phù hợp (mọi đoạn dùng được đã dùng hết).
- Điểm không tăng sau hai vòng liên tiếp (ví dụ lỗi nằm ở chính clip nguồn): `vong.py goi-y` TỰ dừng và in điểm hai vòng khi cả hai vòng gần nhất đã soát lại mà điểm sau không cao hơn điểm trước (sai số 0,005). Người dùng đồng ý sửa tiếp thì mới chạy lại `goi-y` kèm `--da-hoi-nguoi-dung`.
- Lỗi cần sửa nằm ở C6 (font, màu): script cố định, báo người dùng.
- Người dùng muốn đổi chủ đề, thêm số liệu, hay đổi nhạc sang bài chưa có trong `nhac/`.

## Lưu ý (đã thử gì, chưa thử gì)
- Đã thử bằng bộ kiểm `kiem/kiem.py` trên Mac và Windows: `goi-y` (sao lưu kế hoạch, liệt kê việc theo thứ tự ưu tiên), từ chối dựng lại khi kế hoạch không đổi, `dung` gọi đúng skill dựng rồi đo lại, nhật ký từng vòng, dừng sau 3 vòng, và cả chuỗi clip thô, dựng video, soát (`kiem/kiem_chuoi.py`).
- Phần XEM ảnh và chấm điểm lại sau mỗi vòng là việc của mô hình AI; bộ kiểm dùng tệp `soat.json` điền sẵn (nói rõ ở từng phép kiểm). Chưa thử loại video thẻ chữ và loại chill tua chậm (skill dựng của hai loại này không nằm trong chuỗi sáu skill của bộ này), nên `vong.py dung` mới được thử với loại tường thuật.
- Kho chỉ có skill dựng video tường thuật (`narrated-video`) đi cùng skill này. Tiêu chí của hai kiểu video còn lại (thẻ chữ: T1–T3, chill tua chậm: S1–S5) vẫn nằm trong mã để chấm video bạn dựng bằng công cụ khác; chưa có skill dựng đi kèm cho hai kiểu đó. Mã loại thẳng của luật tuỳ chọn (L1, L2, L3, L7, L8) chỉ xuất hiện trong bản chấm khi bạn bật luật trong `luat-noi-dung.json` (xem `video-quality-check`).
- Cần mạng lúc cài. Chỉnh và dựng lại thì chạy ngoại tuyến.
