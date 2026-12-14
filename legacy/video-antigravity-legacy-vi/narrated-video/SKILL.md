---
name: narrated-video
description: Dựng video dọc 9:16 từ lời nói thật của người quay: cắt đúng theo câu đã bóc lời, ghép lại, phụ đề theo cụm từ có nhấn từ khoá, chèn cảnh phụ cho đỡ đơn điệu, nhạc nền tự hạ khi có tiếng nói, âm lượng -14 LUFS. Dùng khi người dùng nói "dựng video tường thuật", "dựng video có giọng tôi", "cắt lời nói thành video", "làm video kể lại buổi chạy có phụ đề", sau khi đã bóc lời và phân tích source.
---

# narrated-video: giọng thật, phụ đề, cảnh phụ

Mô hình KHÔNG viết lời. Chỉ chọn những câu người dùng đã nói thật (id trong `phan-tich/<clip>.loi.json`), chọn từ nhấn, chọn cảnh phụ. Script tự tính mốc cắt từng từ (cắt ở đáy năng lượng giữa hai từ), phụ đề, cắt khung 9:16 bám khuôn mặt, trộn nhạc và chuẩn hoá âm lượng.

Quy ước: **`<S>`** = thư mục chứa SKILL.md này; **`<DA>`** = thư mục dự án (đã có `ban-text-source.md` và `phan-tich/*.loi.json`). Mac gõ `python3`, Windows gõ `python`. Chỉ chạy MỘT lệnh dựng mỗi lúc.

**Đường dẫn `<S>` phải đúng nguyên văn, không rút gọn, không đoán.** Lấy từ dòng đường dẫn của skill này trong danh sách skill (dạng `.../skills/<tên-skill>`). Trước lệnh đầu tiên của skill, chạy `ls "<S>/scripts"`; không thấy file script thì dừng, lấy lại đường dẫn đúng rồi mới chạy. Đường dẫn bị từ chối quyền hoặc không tồn tại là dấu hiệu bạn gõ sai, không phải lý do để thử đường khác.

## Luật cứng
- **Không kết thúc lượt bằng lời hứa** ("tôi sẽ…", "ngay sau đây…"). Còn việc thì làm ngay trong lượt này; hết việc thì báo kết quả có số liệu. Dừng giữa chừng chỉ khi cần người dùng trả lời, và khi đó hỏi rõ câu hỏi.
- Chỉ dùng câu trong `loi.json` có `nghi_bia: false`. Không ghép câu từ hai chỗ để tạo ý mới mà người dùng chưa nói. Không thêm lời, không lồng giọng khác.
- Từ whisper không chắc (`tu_nghi_van`) KHÔNG được tự sửa. Đưa danh sách cho người dùng, họ sửa, bạn mới ghi vào `sua_tu`.
- Không bịa số liệu: phụ đề đúng lời nói. Không nhắc tên thiết bị quay trong `tieu_de`. Số dính đơn vị ("21km", "80kg") script tự tách khi in lên hình ("21 km", "80 kg"); mã số kiểu "P845" giữ nguyên.
- Nhạc (nếu có) chỉ lấy từ `<DA>/nhac/`.
- **Mối nối giữa hai câu liền nhau trong cùng clip phải sạch**: script cắt đuôi câu trước và đầu câu sau tại cùng một điểm, là đáy năng lượng nằm giữa khoảng lặng, theo mốc từ whisper. Hai câu không được chồng đoạn tiếng. Sau khi tạo giọng ghép, script nghe lại bằng whisper vùng ±1 giây quanh từng mối nối; từ cuối câu trước lặp lại đúng ở đầu câu sau (ví dụ "cần" "cần") thì báo lỗi và dừng TRƯỚC khi dựng hình. Bị báo lỗi này thì đổi cặp câu (bỏ một câu, hoặc dùng `tu_tu`/`den_tu` để bỏ từ trùng ở mối nối), không chỉnh mốc bằng tay.
- **Không dùng đoạn giơ/vẫy tay làm hình chính.** `ban-text-source.md` có cột "Tay": đoạn đánh GIƠ/VẪY TAY thì phải phủ `canh_phu` che trọn đoạn đó (script báo lỗi và gợi ý `o_giay`, `d`), hoặc bỏ câu. Ngoài nhãn của phân tích, **máy tự dò tay bằng mô hình tư thế** (YOLOv8n-pose, 4 mốc/giây trong đúng đoạn cắt): cổ tay cao hơn khuỷu ≥ 10% chiều cao người và không thấp hơn vai quá 12%, thấy ở ≥ 2 mốc liền thì tính là giơ tay; đoạn đó không có `canh_phu` che trọn (còn lộ ≥ 0,2 s) thì `--chi-kiem` báo lỗi "MÁY DÒ THẤY người nói giơ/vẫy tay" kèm `o_giay` gợi ý. Máy dò trên toàn khung nguồn nên có thể báo cả cái vẫy nằm ngoài khung cắt 9:16; vẫn che bằng `canh_phu` cho chắc.
- **Độ dài theo đề bài**: người dùng nói độ dài (ví dụ "khoảng 40 giây") thì BẮT BUỘC ghi `"dai_muc_tieu": 40` (giây) vào kế hoạch. Tổng các câu lệch quá 10% thì `--chi-kiem` báo "ĐỘ DÀI LỆCH ĐỀ BÀI" và gợi ý thêm/bớt bao nhiêu giây. Thiếu thì chọn thêm câu chưa dùng (không bị loại, không nghi bịa, không đụng đoạn giơ tay); khi người dùng bỏ câu thì phải bù câu khác cho đủ giờ.

- **Không dùng cảnh quay chúi xuống / áo rộng làm hình chính** (Mốc 3c-v5). Máy dò tư thế trên đúng khung cắt 9:16, 3 mốc/giây: người nói không thấy đầu mà vạt áo (hộp người từ đỉnh tới hông) phủ trên 30% khung, thấy ở ≥ 2 mốc liền thì đoạn đó phải được `canh_phu` che trọn (còn lộ ≥ 0,5 s thì `--chi-kiem` báo lỗi "QUAY CHÚI XUỐNG/ÁO RỘNG" kèm `o_giay`, `d` gợi ý). Chọn cảnh phụ là cảnh người chạy rõ hoặc cảnh đẹp từ clip KHÁC.
- **3 giây đầu của video phải có mặt người hoặc cảnh đẹp**: nếu hình người nói của câu đầu trong 3 giây đầu chỉ thấy thân áo (không thấy đầu) mà chưa có `canh_phu` che thì báo lỗi "3 GIÂY ĐẦU". Chọn câu đầu có mặt người nói hoặc phủ `canh_phu` 3 giây đầu bằng cảnh đẹp.
- **Chữ phải đúng lời nói**: sửa chữ lệch lời bằng `sua_cau` (xem dưới), không bằng cách giữ chữ sai. Người dùng bảo "giữ nguyên" mà chữ khác lời nghe lại thì `caption-proofread` bắt cảnh báo lại một lần (xem skill `caption-proofread`).

## Các bước
1. Mở `<DA>/ban-text-source.md`, đọc mục "Lời nói" của từng clip. Mỗi dòng có id dạng ``2026-01-15_070015#5`` kèm câu chữ; từ có `[?]` là whisper không chắc.
2. Chọn 4–10 câu trọn ý, cùng nói về một chủ đề, theo thứ tự dễ hiểu (không nhất thiết theo thời gian quay). Mỗi câu ≥ 3 từ. Tổng ước 15–75 giây. Mỗi câu chỉ dùng một lần. Bỏ câu ngập ngừng, câu lặp từ, câu bị `nghi_bia`.
3. Nếu chỉ muốn lấy một phần câu: `tu_tu` và `den_tu` là số thứ tự từ trong câu (tính từ 1). Mặc định lấy cả câu.
4. Chọn `nhan_manh`: 1–2 từ khoá mỗi câu, viết đúng như trong câu. Phụ đề sẽ tô vàng.
5. Cảnh phụ (`canh_phu`): một đoạn hình khác che lên lúc người nói tiếp tục (tiếng thật vẫn chạy). Mỗi câu dài quá 4 giây bắt buộc có cảnh phụ, vì hình người nói không được đứng liền hơn 4 giây. Mỗi cảnh phụ `d` từ 0,8 đến 3,5 giây; phần hình còn lại quanh nó không ngắn hơn 0,7 giây. Chọn cảnh phụ từ đoạn `CÓ` dùng được của clip KHÁC câu đó, đúng ý lời nói (nói về đường thì cảnh đường, nói về ánh sáng thì cảnh trời).
6. Chép `vi-du/ke-hoach-tuong-thuat-mau.json` thành `<DA>/ke-hoach/<tên>.json` rồi sửa:
   - `loai` luôn `"tuong-thuat"`; `ten` chữ thường không dấu.
   - `nhac`: `{"file": "nhac/tên", "tu_giay": 0, "am_db": 0}` (có thể bỏ nhạc bằng cách xoá khối này).
   - `tieu_de` (tuỳ chọn, 3–40 ký tự): nhãn nhỏ ở đầu video.
   - `dai_muc_tieu`: số giây người dùng yêu cầu (bắt buộc nếu đề bài có nói độ dài).
   - `cau`: danh sách `{id, nhan_manh, zoom (1.0–1.3, tuỳ chọn), tu_tu, den_tu, canh_phu: [{o_giay, d, clip, tu}]}`; `o_giay` tính từ đầu câu.
   - `sua_cau` (tuỳ chọn, trong từng câu): `{"vị trí từ trong câu": "chữ đúng"}`, vị trí đánh số như `tu_tu`/`den_tu`; sửa ĐÚNG vị trí đó (cụm nhiều từ như "anh em" thay một từ; chữ rỗng bỏ từ). Chép nguyên `de_nghi_sua_cau` mà `caption-proofread` in ra, khoá là số thứ tự câu.
   - `sua_tu`: `{"từ whisper nghe sai": "từ đúng"}` chỉ theo lời người dùng; `da_xac_nhan_chinh_ta`: true chỉ sau khi `caption-proofread` đã chạy và người dùng đã trả lời các mục cần hỏi. Khi mới viết kế hoạch thì chưa đặt trường này. `tra_loi`: `{"từ": "cách viết đúng"}` ghi NGUYÊN VĂN người dùng đã trả lời cho từng từ `caption-proofread` hỏi; không tự điền.
7. Kiểm: `python "<S>/scripts/dung.py" "<DA>/ke-hoach/<tên>.json" --du-an "<DA>" --chi-kiem`.
   - Nếu in "CẦN NGƯỜI DÙNG XÁC NHẬN CHÍNH TẢ": DỪNG. Gửi người dùng danh sách từ (clip, từ, giây), đợi họ trả lời. Không đặt `da_xac_nhan_chinh_ta` bằng true khi chưa có trả lời của họ.
   - Lỗi khác: mỗi lỗi một dòng, sửa đúng câu được nêu, kiểm lại. `--chi-kiem` của skill này tạo giọng từng câu và nghe lại mối nối bằng whisper nên mất vài phút; chạy MỘT lần mỗi vòng sửa.
   - Khi kế hoạch qua `--chi-kiem` (hoặc chỉ còn lỗi CẦN XÁC NHẬN), chuyển sang skill **`caption-proofread`**: nghe lại từng câu bằng model lớn hơn, chép `de_nghi_sua_cau` vào `sua_cau` từng câu, chạy lại `caption-proofread` (lần hai nhanh vì có bộ nhớ đệm), hỏi người dùng các mục `can_hoi_nguoi_dung`. Lệnh dựng thật từ chối nếu chưa chạy `caption-proofread`.
8. Dựng: bỏ `--chi-kiem`. Ra `<DA>/xuat/<tên>.mp4` và `.dung.json` (có mốc phụ đề từng cụm).
9. Đọc dòng "Đo:": phải là `1080x1920, 30.00 fps`, `I` quanh -14 LUFS. Rồi chạy skill `video-quality-check`. Với video tường thuật, soát kỹ chính tả phụ đề, khớp hình với lời, khuôn mặt có bị cắt mất đầu không.

## Mẫu
`vi-du/ke-hoach-tuong-thuat-mau.json`: 4 câu, một câu có cảnh phụ, có `sua_tu`.

## Dừng và hỏi người dùng khi
- Không có clip nào có tiếng nói đủ (ít hơn 3 câu dùng được).
- Chính tả còn nghi ngờ sau khi người dùng đã trả lời một lần.
- Muốn ghép câu để đổi nghĩa, hoặc người dùng nhờ viết thêm lời (skill này không viết lời).
- Cảnh phụ phù hợp không có (mọi cảnh còn lại đều bị loại hoặc giống nhau).
- Khuôn mặt người nói ra ngoài khung 9:16 ở nhiều câu (clip quay quá xa hoặc lệch).
