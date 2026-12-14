---
name: video-quality-check
description: Soát chất lượng video đã dựng bằng số đo của máy (khung hình, đứng hình, giật, âm lượng, nháy sáng, vùng an toàn của chữ) cộng lưới ảnh 1 khung/giây để mô hình tự xem, rồi chấm điểm 0–10 theo từng tiêu chí và ghi lỗi theo giây vào soat.json. Dùng khi người dùng nói "soát video", "chấm video giúp tôi", "kiểm tra video trước khi đăng", "video này đạt chưa", hoặc ngay sau khi một skill dựng xuất xong file.
---

# video-quality-check: đo bằng máy, nhìn bằng mắt, chấm có bằng chứng

Máy đo những gì đo được. Mô hình xem ảnh lưới và chấm phần còn lại. Mọi điểm dưới 8 đều phải kèm lỗi theo giây, nên người dùng và skill `video-refine` biết sửa đúng chỗ nào.

Quy ước: **`<S>`** = thư mục chứa SKILL.md này; **`<DA>`** = thư mục dự án; **`<tên>`** = tên video không có đuôi. Mac gõ `python3`, Windows gõ `python`. Một lệnh một lúc.

**Đường dẫn `<S>` phải đúng nguyên văn, không rút gọn, không đoán.** Lấy từ dòng đường dẫn của skill này trong danh sách skill (dạng `.../skills/<tên-skill>`). Trước lệnh đầu tiên của skill, chạy `ls "<S>/scripts"`; không thấy file script thì dừng, lấy lại đường dẫn đúng rồi mới chạy. Đường dẫn bị từ chối quyền hoặc không tồn tại là dấu hiệu bạn gõ sai, không phải lý do để thử đường khác.

## Luật cứng
- **Không kết thúc lượt bằng lời hứa** ("tôi sẽ…", "ngay sau đây…"). Còn việc thì làm ngay trong lượt này; hết việc thì báo kết quả có số liệu. Dừng giữa chừng chỉ khi cần người dùng trả lời, và khi đó hỏi rõ câu hỏi.
- Phải MỞ XEM mọi ảnh `luoi-1fps-NN.jpg` và `luoi-dau-NN.jpg`. Điền đúng số ảnh đã xem vào `so_anh_luoi_da_xem`; sai số thì script từ chối.
- Chấm theo cái thấy trên ảnh, không theo cái kế hoạch định làm.
- Không chấm đẹp cho xong. Soát chữ từng thẻ: đúng dấu, không mất chữ, không đè mặt hay cơ thể người. Soát từng giây đầu: có cử chỉ lạ không, có thấy tay cầm điện thoại không.
- Điểm cuối do script tính theo trọng số, mô hình không tự cộng.

## Các bước
1. Đo: `python "<S>/scripts/do.py" "<DA>/xuat/<tên>.mp4" --du-an "<DA>"`. Loại video được đọc từ `xuat/<tên>.dung.json`; nếu thiếu file đó, thêm `--loai the-chu` (hoặc `tuong-thuat`, `chill-tua-cham`). Ra thư mục `<DA>/soat/<tên>/` với `ky-thuat.txt`, `freeze-black.txt`, `lap-khung.txt`, `am-luong.txt`, `lang.txt`, `sang.txt`, `vung-chu.txt`, các ảnh lưới, `do.json` (số đo + điểm máy gợi ý) và `soat-mau.json`.
2. MỞ XEM từng ảnh lưới: `luoi-dau-NN.jpg` (3 giây đầu, mỗi 0,25 giây một ô) rồi `luoi-1fps-NN.jpg` (mỗi giây một ô, nhãn vàng là giây).
3. Chép `soat-mau.json` thành `soat.json` trong cùng thư mục, rồi điền. Điểm máy đã điền sẵn cho các tiêu chí đo được (K1–K7, C2, N1, N3, S2–S4); bạn kiểm lại bằng mắt và chỉ nâng điểm khi có bằng chứng.
4. Cách chấm mỗi tiêu chí (0–10):
   - 10: không thấy lỗi. 8–9: có lỗi rất nhỏ. 5–7: lỗi rõ nhưng video vẫn xem được. 0–4: hỏng.
   - Điểm dưới 8 BẮT BUỘC có `loi: [{"giay": số, "mo_ta": "thấy gì, ít nhất 8 ký tự"}]`.
   - `diem: null` chỉ cho C1–C6, K6, M3, T2 khi video không có phần đó (không chữ, không tiếng nói, không số), kèm `ghi_chu` nêu lý do.
5. Tiêu chí:
   - K, kỹ thuật: K1 khung 1080x1920 30 fps, K2 độ dài, K3 đen/đứng hình, K4 giật và mối nối, K5 âm lượng, K6 lỗ câm, K7 nháy sáng, K8 màu.
   - C, chữ: C1 chính tả, C2 vùng an toàn, C3 chữ đè mặt, C4 cỡ chữ đọc được, C5 nhịp chữ, C6 font và màu.
   - N, nhịp và cảnh: N1 nhịp cắt, N2 cảnh dùng được, N3 cảnh trùng, N4 đa dạng góc, N5 động tác tự nhiên, N6 3 giây đầu.
   - M, âm thanh: M1 trộn nhạc và lời, M2 chọn nhạc, M3 tiếng thật sạch (tường thuật).
   - Chỉ video thẻ chữ: T1 chữ khớp cảnh, T2 số liệu đúng, T3 thẻ cuối có điểm dừng.
   - Chỉ video tường thuật: R1 cắt đúng câu, R2 hình khớp lời, R3 phụ đề theo cụm, R5 cắt 9:16 bám người, R6 cảnh phụ phù hợp.
   - Chỉ video chill: S1 cảnh đẹp, S2 tua chậm mượt, S3 tốc độ đúng, S4 chân không nhoè, S5 nhạc hợp nhịp chậm.
6. Lỗi loại thẳng (`loai_thang`, điểm cuối tối đa 4 dù mọi thứ khác tốt): L1 cử chỉ ra lệnh hay giơ tay chỉ vào máy, L2 cảnh cầm điện thoại ở đầu clip, L3 chạy chân đất, L4 lộ biển số xe hoặc số điện thoại đọc rõ, L5 chữ đè mặt, L6 nháy sáng, L7 nhắc tên thiết bị quay, L8 áo phao hoặc áo rộng phồng, L9 tư thế phi thực (đơ lơ lửng, nằm mà lưng không chạm giường), L10 số liệu hay chuyện cụ thể bịa. Mỗi mục: `{"ma": "L5", "giay": 14, "mo_ta": "…"}`. Máy thấy từ hai đỉnh nháy sáng trở lên mà bạn không ghi L6 thì script bắt lỗi: xem lưới quanh giây đó rồi ghi L6 hoặc giải thích trong `ghi_chu` của K7.
7. Điền `viec_phai_sua`: danh sách câu việc cụ thể ("Thẻ 6: nâng chữ lên trên đầu người chạy"); `[]` nếu đạt.
8. Kiểm và chấm: `python "<S>/scripts/kiem-soat.py" "<DA>/soat/<tên>/soat.json" --du-an "<DA>"`. In lỗi từng dòng thì sửa đúng dòng đó rồi chạy lại. Thành công sẽ in "ĐIỂM CUỐI" và ghi `ket-qua-soat.json`.
9. Kết quả: ≥ 8, không có loại thẳng và không có tiêu chí nào ≤ 4 là ĐẠT (một tiêu chí ≤ 4, ví dụ chân nhoè S4, thì chưa đạt dù điểm trung bình cao, phải sửa): báo người dùng điểm, ba lỗi nặng nhất (nếu có) và nơi file nằm. Chưa đạt: chuyển skill `video-refine`.

## Mẫu
`vi-du/soat-mau-da-dien.json`: soat.json đã điền đủ cho video thẻ chữ, có một lỗi loại thẳng L5.

## Dừng và hỏi người dùng khi
- `do.py` báo không đọc được file, hoặc video dài bất thường (dưới 5 giây, trên 3 phút).
- Hai tiêu chí cùng lúc không chấm được vì ảnh lưới quá tối hoặc bị lỗi.
- Bạn nghi video có lộ thông tin cá nhân (biển số, số điện thoại, khuôn mặt người lạ) nhưng ảnh nhỏ không đọc rõ: nói rõ giây nào, nhờ người dùng xem.
- Người dùng bảo "đạt rồi" khi điểm cuối < 8: ghi nhận lời họ vào báo cáo, không sửa điểm.
