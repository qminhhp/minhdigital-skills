---
name: chill-slowmo-video
description: Dựng video dọc 9:16 kiểu chill, ưu tiên cận chân và giày lúc chạy cùng cảnh có người rõ, MỌI cảnh tua chậm 0,25–0,5 lần (0,1 lần chỉ cho đoạn dưới 1 giây từ nguồn 120 khung/giây), nhạc nền khớp độ dài có tắt dần, chữ ngắn tuỳ chọn. Dùng khi người dùng nói "dựng video chill", "làm video quay chậm", "tua chậm cảnh chạy", "video slow motion có nhạc", "video thư giãn buổi chiều", sau khi source đã được phân tích.
---

# chill-slowmo-video: cảnh đẹp, chậm, nhạc êm

Mô hình chỉ chọn cảnh, đoạn giây, tốc độ và (tuỳ ý) một dòng chữ ngắn. Script tự tính độ dài trên màn, nội suy khung hình khi cần, đo độ nét vùng chân để cảnh báo nhoè, khớp nhạc vào độ dài và chuẩn hoá âm lượng.

**Các luật dưới đây do `dung.py --chi-kiem` ép bằng script (kế hoạch vi phạm bị từ chối, không có cách bỏ qua):**
1. **Cận chân và giày chiếm ≥ 60% thời lượng.** Máy đếm cảnh có `goc_may` = `can-chan` trong `phan-tich` và đối chiếu bằng máy dò người: cận chân là chân/giày làm chủ thể, hoặc cận cảnh mất đầu, hoặc người gọn trong khung quay bên hông/bám theo mà cao ≥ 45% khung (giày thấy rõ). Người chạy cao dưới 45% khung không tính. Loại video này tên là "tua chậm cận chân": đừng dựng một chuỗi cảnh phong cảnh.
2. **Cảnh đầu phải có người hoặc chân** (không mở bằng cảnh trời, hồ, toà nhà).
3. **Mọi cảnh đều tua chậm** (`toc` từ 0,1 đến 0,5; không có cảnh 1,0x).
4. **Ưu tiên nguồn khung cao.** Nếu bộ source có clip ≥ 60 fps thì ≥ 30% thời lượng phải lấy từ các clip đó. Từ 120 fps dùng `toc` 0,25; `toc` 0,1 chỉ cho đoạn nguồn dưới 1 giây. Nguồn 30 fps mà muốn chậm thì `noi_suy` là `mci`, không dùng `blend`.
5. **Độ dài mỗi cảnh trên màn 2,5–4 giây, không đều nhau**: ít nhất 3 độ dài khác nhau, cảnh dài nhất hơn cảnh ngắn nhất ≥ 0,6 giây, hai cảnh liền nhau không dài bằng nhau.
6. Không dùng đoạn có `cu_chi_tay` (giơ/vẫy tay). Chữ ngắn (nếu có) KHÔNG được nằm trên người: máy dò người trên đúng khung cắt, cấm CẢ HỘP NGƯỜI (kể cả cận cảnh cắt mất đầu; nới 15% chiều cao người lên trên, 4% hai bên), đỉnh chữ không cao hơn y = 0,10; không đặt được thì báo lỗi, chuyển dòng chữ sang cảnh khác (cảnh cận chân người gọn trong khung, cảnh có chỗ trống).
7. **Mặt không được bị khung cắt ngang** (Mốc 3c): máy dò tư thế trên khung cắt; thấy mũi/cằm sát mép trên mà mất mắt hoặc trán ở từ 2 mốc trở lên thì báo lỗi. Cận chân hợp lệ là mất hẳn đầu hoặc thấy trọn đầu.
8. **Vạt áo không được chiếm quá 40% khung** (cảnh quay chúi xuống thân áo, nhất là áo rộng): đo bằng khớp hông và hộp người khi không thấy đầu; trung bình ≥ 30% hoặc một mốc ≥ 40% thì báo lỗi.
9. **Người quá nhỏ (cao dưới 25% khung) không tính là cảnh người rõ** và cũng không phải cận chân; loại cảnh này tối đa 35% thời lượng (cảnh phong cảnh người nhỏ từ clip khung cao vẫn được dùng để đạt mức 60 fps, nhưng không thay được cận chân). Cảnh đầu phải có người cao ≥ 25% khung hoặc cận chân.
10. **Chọn cận chân đúng kiểu**: ưu tiên quay bên hông hoặc bám theo (từ sau lưng, từ bên) mà người gọn trong khung; hạn chế cảnh tự quay chúi xuống chân khi áo rộng phủ nửa khung (`ly_do_loai` có `ao-rong` thì không chọn).

Quy ước: **`<S>`** = thư mục chứa SKILL.md này; **`<DA>`** = thư mục dự án (đã có `ban-text-source.md`). Mac gõ `python3`, Windows gõ `python`. Chỉ chạy MỘT lệnh dựng mỗi lúc.

## Điều cần hiểu về tua chậm
- Số khung THẬT mỗi giây sau khi chậm = fps nguồn × `toc`. Từ 29,5 trở lên thì mượt. Thấp hơn thì phải làm giả thêm khung, hoặc nhìn thấy giật.
- Nguồn 60 fps: chậm 0,5 lần cho 30 khung thật, mượt, không cần nội suy (`noi_suy`: `"khong"`).
- Nguồn 30 fps: chậm 0,5 lần chỉ còn 15 khung thật. Dùng `"mci"` (nội suy theo chuyển động, đẹp nhất nhưng chân có thể nhoè), hoặc `"khong"` (giật). **Không dùng `"blend"` cho cảnh có người chạy**: blend trộn hai khung nên bắp chân và giày hiện hai ảnh chồng (bóng ma, đã đo ở Mốc 3: điểm chân 3/10); `blend` chỉ hợp cảnh phong cảnh không có người. Tốt nhất chọn cảnh nguồn 60 fps trở lên cho mọi cảnh có người; chỉ chọn cảnh 30 fps khi không có lựa chọn khác, và khi đó dùng `"mci"` rồi đọc cảnh báo độ nét.
- Nguồn 120 fps: `toc` 0,25 cho 30 khung thật, mượt. `toc` 0,1 chỉ còn 12 khung thật, chắc chắn hơi giật. Chỉ dùng 0,1 cho cảnh ngắn (dưới 1 giây nguồn) và nói thật với người dùng.
- `toc` dưới 0,25 chỉ được dùng khi clip quay từ 100 fps trở lên (script chặn).

**Đường dẫn `<S>` phải đúng nguyên văn, không rút gọn, không đoán.** Lấy từ dòng đường dẫn của skill này trong danh sách skill (dạng `.../skills/<tên-skill>`). Trước lệnh đầu tiên của skill, chạy `ls "<S>/scripts"`; không thấy file script thì dừng, lấy lại đường dẫn đúng rồi mới chạy. Đường dẫn bị từ chối quyền hoặc không tồn tại là dấu hiệu bạn gõ sai, không phải lý do để thử đường khác.

## Luật cứng
- **Không kết thúc lượt bằng lời hứa** ("tôi sẽ…", "ngay sau đây…"). Còn việc thì làm ngay trong lượt này; hết việc thì báo kết quả có số liệu. Dừng giữa chừng chỉ khi cần người dùng trả lời, và khi đó hỏi rõ câu hỏi.
- Chỉ chọn đoạn `CÓ` dùng được trong `ban-text-source.md`. Cảnh tối chỉ khi chủ đề là đêm.
- Chữ (tuỳ chọn) ≤ 30 ký tự, tiếng Việt đủ dấu, không số trừ khi người dùng đã đưa (ghi vào `so_cho_phep`), không nhắc tên thiết bị quay.
- Nhạc chỉ lấy từ `<DA>/nhac/`.

## Các bước
1. Mở `<DA>/ban-text-source.md` và `so-source.csv`. Ghi lại cột `fps` của từng clip: đây là cái quyết định tốc độ chậm nào dùng được.
2. Chọn 5–9 cảnh. Việc đầu tiên: lập danh sách đoạn `can-chan` trong `ban-text-source.md` (ưu tiên giày, cẳng chân đang chạy, cận cảnh), rồi thêm cảnh có người rõ từ clip khung cao (≥ 60 fps). Cảnh đầu tiên phải có người hoặc chân. Mỗi cảnh một clip hoặc một đoạn khác nhau; không lấy hai đoạn chồng giây. KHÔNG nối liền hai đoạn của cùng một clip (đoạn sau bắt đầu đúng chỗ đoạn trước dừng) vì trên màn thành một cảnh dài quá 4 giây; script từ chối. Cảnh phong cảnh chỉ để chen vào, không quá 40%.
3. Với mỗi cảnh quyết `tu`, `den` (giây nguồn) và `toc` (0,1–1,0). Độ dài trên màn = (`den` − `tu`) ÷ `toc`, phải 2,5–4 giây và các cảnh dài khác nhau. Tổng 8–60 giây (hoặc đặt `dai_muc_tieu` và tổng không lệch quá 10%). Ví dụ video 25 giây: 8 cảnh dài 3,6 / 2,8 / 3,2 / 3,8 / 2,6 / 3,4 / 2,9 / 3,0 giây.
4. Chép `vi-du/ke-hoach-chill-mau.json` thành `<DA>/ke-hoach/<tên>.json` rồi sửa:
   - `loai` luôn `"chill-tua-cham"`; `ten` chữ thường không dấu.
   - `nhac`: `{"file": "nhac/tên", "tu_giay": 0, "am_db": -1, "fade_ra": 2.0}`. Nhạc ngắn hơn video thì script lặp, dài hơn thì cắt; luôn có fade vào và fade ra.
   - `canh`: danh sách `{clip, tu, den, toc, noi_suy (tuỳ chọn), chu (tuỳ chọn)}`.
5. Kiểm: `python "<S>/scripts/dung.py" "<DA>/ke-hoach/<tên>.json" --du-an "<DA>" --chi-kiem`. Sửa từng lỗi theo dòng.
6. Dựng: bỏ `--chi-kiem`. Nội suy `mci` rất chậm với video 4K, có thể mất nhiều phút mỗi cảnh. Ra `<DA>/xuat/<tên>.mp4` và `.dung.json` (có `ty_le_net_chan`: độ nét vùng chân so với chạy bình thường, dưới 0,8 là nhoè).
6b. Đo thật trên clip cận chân 30 fps (q003): nội suy `mci` ở 0,5 lần cho ảnh mượt nhưng bàn chân đang đạp nhanh có thể bị nhoè/bóng ma nhẹ ở vài khung. Chọn đoạn nguồn có chân bước đều, tránh khung đá chân nhanh, và để cảnh nguồn 60/120 fps (không cần nội suy) chiếm phần còn lại. `ty_le_net_chan` < 0,8 hoặc khung phóng to thấy bóng ma thì thay đoạn khác, đừng giữ.
7. Đọc các dòng `CẢNH BÁO` và báo người dùng nguyên văn. Đọc dòng "Đo:": `1080x1920, 30.00 fps`, `I` quanh -14 LUFS.
8. Chạy skill `video-quality-check`. Với video chill, tiêu chí S2 (độ mượt) và S4 (độ nét chân) thường là chỗ yếu.

## Mẫu
`vi-du/ke-hoach-chill-mau.json`: 7 cảnh, đủ ba kiểu chậm (0,5 không nội suy, 0,5 nội suy `mci`, 0,25 từ nguồn 120 fps), độ dài 2,5–3,8 giây không đều. Tên clip trong mẫu chỉ minh hoạ: dùng đúng tên clip trong `phan-tich` của bạn.

## Dừng và hỏi người dùng khi
- Không có clip 60 fps trở lên mà người dùng muốn chậm hơn 0,5 lần: nói thẳng "cảnh sẽ giả khung hoặc giật", hỏi họ chọn `mci` hay `khong`.
- Bộ source không đủ cận chân để đạt 60% (kế hoạch bị từ chối vì thiếu cận chân): nói thẳng với người dùng cần thêm clip cận chân, đừng đổi nhãn `can-chan` để lách.
- Báo cáo độ nét chân dưới 0,8 ở hai cảnh trở lên.
- Không có nhạc trong `nhac/`.
- Người dùng muốn video dài hơn 60 giây.
