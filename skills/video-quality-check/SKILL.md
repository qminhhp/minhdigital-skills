---
name: video-quality-check
description: Soát chất lượng video đã dựng bằng số đo của máy (khung hình, đứng hình, giật, âm lượng, nháy sáng, vùng an toàn của chữ) cộng lưới ảnh 1 khung/giây để mô hình tự xem, rồi chấm điểm 0–10 theo từng tiêu chí và ghi lỗi theo giây vào soat.json. Dùng khi người dùng nói "soát video", "chấm video giúp tôi", "kiểm tra video trước khi đăng", "video này đạt chưa", hoặc ngay sau khi một skill dựng xuất xong file.
---

# video-quality-check: đo bằng máy, nhìn bằng mắt, chấm có bằng chứng

Máy đo những gì đo được. Mô hình xem ảnh lưới và chấm phần còn lại. Mọi điểm dưới 8 đều phải kèm lỗi theo giây, nên người dùng và skill `video-refine` biết sửa đúng chỗ nào.

Quy ước: **`<S>`** = thư mục chứa SKILL.md này (đường dẫn thật lấy từ danh sách skill của trợ lý, KHÔNG đoán. `~/.claude/skills/video-quality-check` trên Mac và `%USERPROFILE%\.claude\skills\video-quality-check` trên Windows chỉ là nơi cài MẶC ĐỊNH; skill có thể nằm ở `.claude/skills` của thư mục dự án hay chỗ khác. Trước lệnh đầu tiên chạy `ls "<S>/scripts"`, Windows `dir`; báo "No such file" thì lấy lại đường dẫn từ danh sách skill, đừng dùng đường dẫn mặc định); **`<DA>`** = thư mục dự án; **`<tên>`** = tên video không có đuôi. Mac gõ `python3`, Windows gõ `python` (hoặc `py -3`). Script tự chuyển sang `~/skill-venv` nếu thư mục đó có, nên gõ Python nào cũng được. Một lệnh một lúc.

**Đường dẫn `<S>` phải đúng nguyên văn, không rút gọn, không đoán.** Lấy từ dòng đường dẫn của skill này trong danh sách skill (dạng `.../skills/<tên-skill>`). Trước lệnh đầu tiên của skill, chạy `ls "<S>/scripts"` (Windows: `dir`); không thấy file script thì dừng, lấy lại đường dẫn đúng rồi mới chạy. Đường dẫn bị từ chối quyền hoặc không tồn tại là dấu hiệu bạn gõ sai, không phải lý do để thử đường khác.

## Luật cứng
- **Không kết thúc lượt bằng lời hứa** ("tôi sẽ…", "ngay sau đây…"). Còn việc thì làm ngay trong lượt này; hết việc thì báo kết quả có số liệu. Dừng giữa chừng chỉ khi cần người dùng trả lời, và khi đó hỏi rõ câu hỏi. **Làm hết phần đã chắc, rồi mới hỏi phần thiếu**: không dừng hỏi rồi bỏ dở các bước đã rõ.
- **Lệnh chạy lâu** (nghe lại bằng model giọng nói, dựng video): đặt hạn giờ lớn nhất mà công cụ chạy lệnh cho phép; không kết thúc lượt khi lệnh còn chạy nền; bị cắt giữa chừng thì chạy lại đúng lệnh cũ. Sau mỗi lệnh, script in "BƯỚC TIẾP" kèm lệnh đầy đủ: chép đúng lệnh đó.
- Phải MỞ XEM mọi ảnh `luoi-1fps-NN.jpg` và `luoi-dau-NN.jpg`. Điền đúng số ảnh đã xem vào `so_anh_luoi_da_xem`; sai số thì script từ chối.
- Chấm theo cái thấy trên ảnh, không theo cái kế hoạch định làm.
- Không chấm đẹp cho xong. Soát chữ từng thẻ: đúng dấu, không mất chữ, không đè mặt hay cơ thể người. Soát từng giây đầu: có cử chỉ lạ không.
- Điểm cuối do script tính theo trọng số, mô hình không tự cộng.

## Các bước
1. Đo: `python "<S>/scripts/do.py" "<DA>/xuat/<tên>.mp4" --du-an "<DA>"`. Loại video được đọc từ `xuat/<tên>.dung.json`; nếu thiếu file đó, thêm `--loai the-chu` (hoặc `tuong-thuat`, `chill-tua-cham`). Ra thư mục `<DA>/soat/<tên>/` với `ky-thuat.txt`, `freeze-black.txt`, `lap-khung.txt`, `am-luong.txt`, `lang.txt`, `sang.txt`, `vung-chu.txt`, các ảnh lưới, `do.json` (số đo + điểm máy gợi ý) và `soat-mau.json`.
2. (Lưu ý về ảnh lưới) Mỗi ô là MỘT khung ở đúng giây ghi trên nhãn (nhãn "15s" = khung ở 15,0 giây); một khung mỗi giây nên cụm phụ đề ngắn (dưới 1 giây) có thể rơi giữa hai ô và không hiện ở ô nào. Bằng chứng chữ có hay không lấy theo các dòng "chữ thật ... CÓ/THIẾU" trong `vung-chu.txt` (máy đo ở giữa từng cụm), không theo việc ô lưới có thấy chữ hay không; ô lưới không thấy chữ mà `vung-chu.txt` ghi CÓ thì không trừ điểm chữ.
   MỞ XEM từng ảnh lưới: `luoi-dau-NN.jpg` (3 giây đầu, mỗi 0,25 giây một ô) rồi `luoi-1fps-NN.jpg` (mỗi giây một ô, nhãn vàng là giây).
3. Chép `soat-mau.json` thành `soat.json` trong cùng thư mục, rồi điền. Điểm máy đã điền sẵn cho các tiêu chí đo được (K1–K7, C2, N1, N3, S2–S4); bạn kiểm lại bằng mắt và chỉ nâng điểm khi có bằng chứng.
4. Cách chấm mỗi tiêu chí (0–10):
   - 10: không thấy lỗi. 8–9: có lỗi rất nhỏ. 5–7: lỗi rõ nhưng video vẫn xem được. 0–4: hỏng.
   - Điểm dưới 8 BẮT BUỘC có `loi: [{"giay": số, "mo_ta": "thấy gì, ít nhất 8 ký tự"}]`.
   - `diem: null` chỉ cho C1–C6, K6, M3, T2 khi video không có phần đó (không chữ, không tiếng nói, không số), kèm `ghi_chu` nêu lý do.
   - `diem: null` cho M1, M2 (kế hoạch không có khối `nhac`) và N5, R5 (máy không thấy người ở 10 khung mẫu, cần model dò người do `cai-dat.py` tải) CHỈ khi `do.py` đã xác nhận: lúc đó `do.json` có mục `khong_ap_dung`, `soat-mau.json` đã ghi sẵn `diem: null` kèm lý do, và `do.py` in dòng "KHÔNG ÁP DỤNG". Máy không xác nhận mà bạn đặt null thì `kiem-soat.py` từ chối ("máy KHÔNG xác nhận"). Tiêu chí không áp dụng bị bỏ khỏi điểm cuối và trọng số của các tiêu chí còn lại tự chia lại (khối tóm tắt ghi "trọng số còn lại"). Ảnh lưới có người mà máy báo không có thì chấm số, không giữ null.
   - **Lỗ câm** (K6, M3): `do.json` ghi `lo_cam` là danh sách TỪNG lỗ `{"tu", "den", "dai"}` (giây) và `do.py` in "N lỗ câm: giây a–b (dài x s); ...", `soat-mau.json` có `ghi_chu_may` nhắc lại. Mỗi lỗ là một khoảng riêng; hai lỗ cách nhau 2 giây KHÔNG phải một khoảng mất tiếng 2 giây. Chấm K6, M3 theo độ dài từng lỗ. Trường cũ `lo_cam_giay` (chỉ mốc bắt đầu) vẫn còn cho công cụ cũ; `lang_chi_tiet` là danh sách từng đoạn lặng cùng dạng.
   - **Chữ thật trên khung hình**: với video có `.dung.json`, `do.py` lấy khung ở giữa MỖI cụm phụ đề và nhãn tiêu đề, so điểm ảnh với chữ vẽ lại. `vung-chu.txt` chỉ ghi "chữ thật … CÓ" khi thấy chữ; thiếu thì ghi "THIẾU CHỮ TRÊN KHUNG HÌNH" kèm giây, hạ điểm máy của C2 và C4, và `kiem-soat.py` không cho chấm C4 cao hơn máy mà không có bằng chứng ở ảnh lưới. Giới hạn: chỉ nhìn các điểm ảnh đặc của chữ, cần đúng phông chữ do `cai-dat.py` cài, đo theo giây.
5. Tiêu chí:
   - K, kỹ thuật: K1 khung 1080x1920 30 fps, K2 độ dài, K3 đen/đứng hình, K4 giật và mối nối, K5 âm lượng, K6 lỗ câm, K7 nháy sáng, K8 màu.
   - C, chữ: C1 chính tả, C2 vùng an toàn, C3 chữ đè mặt, C4 cỡ chữ đọc được, C5 nhịp chữ, C6 font và màu.
   - N, nhịp và cảnh: N1 nhịp cắt, N2 cảnh dùng được, N3 cảnh trùng, N4 đa dạng góc, N5 động tác tự nhiên, N6 3 giây đầu.
   - M, âm thanh: M1 trộn nhạc và lời, M2 chọn nhạc, M3 tiếng thật sạch (tường thuật).
   - Chỉ video thẻ chữ: T1 chữ khớp cảnh, T2 số liệu đúng, T3 thẻ cuối có điểm dừng.
   - Chỉ video tường thuật: R1 cắt đúng câu, R2 hình khớp lời, R3 phụ đề theo cụm, R5 cắt 9:16 bám người, R6 cảnh phụ phù hợp.
   - Chỉ video chill: S1 cảnh đẹp, S2 tua chậm mượt, S3 tốc độ đúng, S4 chuyển động không nhoè, S5 nhạc hợp nhịp chậm.
6. Lỗi loại thẳng (`loai_thang`, điểm cuối tối đa 4 dù mọi thứ khác tốt). Luôn bật: L4 lộ biển số xe hoặc số điện thoại đọc rõ, L5 chữ đè mặt, L6 nháy sáng, L9 tư thế phi thực (đơ lơ lửng, nằm mà lưng không chạm giường), L10 số liệu hay chuyện cụ thể bịa. **Luật tuỳ chọn, mặc định tắt; bật bằng `<DA>/luat-noi-dung.json`** (chép `vi-du/luat-noi-dung-mau.json`): L1 cử chỉ ra lệnh hay giơ tay chỉ vào máy (`gio_tay`), L2 cảnh cầm điện thoại ở đầu clip (`cam_dien_thoai_dau_clip`), L3 cảnh chân đất (`chan_dat`), L7 nhắc tên thiết bị quay (`ten_thiet_bi`), L8 áo phao hoặc áo rộng phồng (`ao_rong`). Luật tắt mà vẫn ghi mã của nó thì `kiem-soat.py` báo "luật này đang tắt trong luat-noi-dung.json; bật lên nếu kênh bạn cần, hoặc bỏ mục này". Mỗi mục: `{"ma": "L5", "giay": 14, "mo_ta": "…"}`. Máy thấy từ hai đỉnh nháy sáng trở lên mà bạn không ghi L6 thì script bắt lỗi: xem lưới quanh giây đó rồi ghi L6 hoặc giải thích trong `ghi_chu` của K7.
7. Điền `viec_phai_sua`: danh sách câu việc cụ thể ("Thẻ 6: nâng chữ lên trên đầu người nói"); `[]` nếu đạt.
8. Kiểm và chấm: `python "<S>/scripts/kiem-soat.py" "<DA>/soat/<tên>/soat.json" --du-an "<DA>"`. In lỗi từng dòng thì sửa đúng dòng đó rồi chạy lại. Thành công sẽ in "ĐIỂM CUỐI" và ghi `ket-qua-soat.json`.
9. Kết quả: ≥ 8, không có loại thẳng và không có tiêu chí nào ≤ 4 là ĐẠT (một tiêu chí ≤ 4, ví dụ S4 (chỉ video chill), thì chưa đạt dù điểm trung bình cao, phải sửa): báo người dùng điểm, ba lỗi nặng nhất (nếu có) và nơi file nằm. Chưa đạt: chuyển skill `video-refine`.

## Mẫu
- `vi-du/soat-mau-da-dien.json`: soat.json đã điền đủ cho video thẻ chữ, có một lỗi loại thẳng L5.
- `vi-du/tao-video-mau.py`: tạo hai video thử 10 giây bằng ffmpeg (hình màu tổng hợp, tiếng bíp tổng hợp, không dùng nhạc hay giọng của ai): một video sạch và một video cố ý có lỗi (đoạn đen, đứng hình, nháy sáng, lặng), để chứng minh máy đo bắt đúng. Bộ kiểm dùng chính script này.

## Dừng và hỏi người dùng khi
- `do.py` báo không đọc được file, hoặc video dài bất thường (dưới 5 giây, trên 3 phút).
- Hai tiêu chí cùng lúc không chấm được vì ảnh lưới quá tối hoặc bị lỗi.
- Bạn nghi video có lộ thông tin cá nhân (biển số, số điện thoại, khuôn mặt người lạ) nhưng ảnh nhỏ không đọc rõ: nói rõ giây nào, nhờ người dùng xem.
- Người dùng bảo "đạt rồi" khi điểm cuối < 8: ghi nhận lời họ vào báo cáo, không sửa điểm.

## Lưu ý (đã thử gì, chưa thử gì)
- Đã thử bằng bộ kiểm `kiem/kiem.py` trên Mac và Windows: các số đo của `do.py` (khung hình, đoạn đen, đứng hình, lặp khung, âm lượng, lặng, nháy sáng, vùng an toàn của chữ), lưới ảnh 1 khung/giây và 0,25 giây, điểm máy gợi ý, bắt lỗi trong `soat.json` do người điền (thiếu bằng chứng, sai số ảnh đã xem, sót L6), tính điểm cuối theo trọng số và lỗi loại thẳng.
- Việc XEM ảnh lưới và chấm điểm là việc của mô hình AI, bộ kiểm không chạy được phần này; bộ kiểm dùng tệp `soat.json` điền sẵn (nói rõ ở từng phép kiểm). Chất lượng chấm phụ thuộc mô hình AI bạn dùng.
- Kho chỉ có skill dựng video tường thuật (`narrated-video`) đi cùng skill này. Tiêu chí của hai kiểu video còn lại (thẻ chữ: T1–T3, chill tua chậm: S1–S5) vẫn nằm trong mã để chấm video bạn dựng bằng công cụ khác; chưa có skill dựng đi kèm cho hai kiểu đó.
- Ô "máy xác nhận không có người" (N5, R5) dựa vào model dò người ngưỡng 0,35 trên 10 khung đều nhau; người nhỏ, xa hoặc bị che có thể bị bỏ sót, nên ảnh lưới có người thì phải chấm số. Bộ kiểm chỉ thử trên hình tổng hợp không có người (xác nhận được) và ca kế hoạch có nhạc/không nhạc.
- Bộ dò khuôn mặt và tư thế chạy trên hình tổng hợp không có người nên chưa chứng minh được độ đúng trên người thật.
- Cần mạng lúc cài. Soát thì chạy ngoại tuyến.
