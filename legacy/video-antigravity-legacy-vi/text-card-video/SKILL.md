---
name: text-card-video
description: Dựng video dọc 9:16 dài 8–25 giây gồm cảnh chạy bộ nối nhau, thẻ chữ vàng hiện từng câu ngắn và nhạc nền, xuất MP4 chuẩn 1080x1920, 30 fps, -14 LUFS. Dùng khi người dùng nói "dựng video thẻ chữ", "làm video chữ chạy bộ", "video câu nói ngắn trên cảnh chạy", "làm video 15 giây có chữ và nhạc", sau khi source đã được phân tích.
---

# text-card-video: video cảnh chạy + thẻ chữ + nhạc

Mô hình chỉ chọn cảnh và viết chữ vào MỘT file `ke-hoach/<tên>.json`. Script `dung.py` kiểm kế hoạch, tự dò người trên đúng khung cắt 9:16 rồi đặt chữ tránh mặt và người, vẽ chữ, trộn nhạc, chuẩn hoá âm lượng. Không tự sửa script.

Quy ước: **`<S>`** = thư mục chứa SKILL.md này; **`<DA>`** = thư mục dự án (đã có `ban-text-source.md` từ `footage-analysis`). Mac gõ `python3`, Windows gõ `python`. Chỉ chạy MỘT lệnh dựng mỗi lúc.

**Đường dẫn `<S>` phải đúng nguyên văn, không rút gọn, không đoán.** Lấy từ dòng đường dẫn của skill này trong danh sách skill (dạng `.../skills/<tên-skill>`). Trước lệnh đầu tiên của skill, chạy `ls "<S>/scripts"`; không thấy file script thì dừng, lấy lại đường dẫn đúng rồi mới chạy. Đường dẫn bị từ chối quyền hoặc không tồn tại là dấu hiệu bạn gõ sai, không phải lý do để thử đường khác.

## Luật cứng
- **Không kết thúc lượt bằng lời hứa** ("tôi sẽ…", "ngay sau đây…"). Còn việc thì làm ngay trong lượt này; hết việc thì báo kết quả có số liệu. Dừng giữa chừng chỉ khi cần người dùng trả lời, và khi đó hỏi rõ câu hỏi.
- Chữ tiếng Việt đủ dấu, mỗi thẻ ≤ 30 ký tự, tối đa 2 dòng. Không có số trong chữ trừ số người dùng đã nói với bạn (ghi vào `so_cho_phep`, ví dụ `["5"]`). Không bịa quãng đường, thời gian, pace.
- Không nhắc tên thiết bị quay hay thương hiệu trong chữ.
- Nhạc: chỉ dùng file người dùng đã chép vào `<DA>/nhac/` (họ chịu trách nhiệm bản quyền). Không có nhạc thì dừng và hỏi.
- Cảnh chọn từ đoạn `dung_duoc` = CÓ trong `ban-text-source.md`. Thẻ đầu và thẻ cuối không dùng cảnh đứng im.
- **Chữ không được đè lên người** (đầu, thân, chân). Script dò người trên từng thẻ, cấm CẢ HỘP NGƯỜI (kể cả cận cảnh cắt mất đầu; nới lên trên 15% chiều cao người và hai bên 4%), rồi tự chọn chỗ đặt và cỡ chữ ngoài vùng đó. Cảnh có mặt bị khung cắt ngang (thấy cằm/miệng mà mất mắt hoặc trán) hoặc vạt áo chiếm quá 40% khung bị `--chi-kiem` từ chối. **Đỉnh chữ không cao hơn y = 0,10 của khung hình** (không sát mép trên). Không đặt được thì `--chi-kiem` báo "KHÔNG ĐẶT ĐƯỢC chữ" kèm gợi ý giây `tu` khác trong cùng clip: bạn đổi `tu` theo gợi ý hoặc đổi sang cảnh có người nhỏ hơn, không được ép `chu_cao` để lách.
- Không dùng đoạn có cột "Tay" = GIƠ/VẪY TAY trong `ban-text-source.md` (script báo lỗi nếu thẻ giao đoạn đó).

## Các bước
1. Mở `<DA>/ban-text-source.md` và `<DA>/so-source.csv`. Nhìn các đoạn `CÓ` dùng được, ghi chú góc máy khác nhau. Hỏi người dùng chủ đề (một câu, ví dụ "buổi chạy sáng sớm") và số liệu thật nếu muốn có số. Số dính đơn vị trên thẻ ("21km") script tự in tách ("21 km").
2. Viết 5–9 câu chữ ngắn, đúng chủ đề, giọng đời thường. Mỗi câu một ý, một nhịp thở. Không hứa hẹn, không số bịa.
3. Chọn cảnh cho từng câu: `clip` (tên chuẩn trong sổ), `tu` (giây bắt đầu), `giay` (độ dài thẻ). Thẻ giữa 2–3,2 giây, thẻ đầu và cuối 2–5 giây, tổng 8–25 giây. Đoạn `tu` đến `tu+giay` phải nằm trọn trong một đoạn dùng được. Không dùng cùng clip cho hai thẻ liền nhau, mỗi clip tối đa 2 thẻ. Chữ nói đêm thì chọn cảnh `toi`, chữ nói bình minh hoặc nắng thì chọn cảnh `sang`.
4. Chép `vi-du/ke-hoach-the-chu-mau.json` thành `<DA>/ke-hoach/<tên>.json` rồi sửa. Trường:
   - `loai`: luôn `"the-chu"`; `ten`: chữ thường không dấu, gạch ngang, ví dụ `sang-som-5km`.
   - `so_cho_phep`: danh sách chuỗi số được phép in; `[]` nếu không có.
   - `nhac`: `{"file": "nhac/tên-file", "tu_giay": giây trong bài nhạc để bắt đầu, "am_db": chỉnh to nhỏ từ -6 đến 3}`.
   - `sfx`: true thì thêm tiếng chuyển nhẹ giữa thẻ. `the`: danh sách `{chu, giay, clip, tu}`; `chu_cao` (0.10–0.62) chỉ thêm khi muốn ép vị trí chữ, mặc định bỏ để máy dò người; nếu ép mà chạm vùng người, script vẫn báo lỗi.
5. Kiểm: `python "<S>/scripts/dung.py" "<DA>/ke-hoach/<tên>.json" --du-an "<DA>" --chi-kiem`. Mỗi lỗi một dòng có số thẻ: sửa đúng chỗ đó, chạy lại cho đến khi in "Kế hoạch ĐÚNG". Lần đầu chạy có thể mất vài chục giây vì dò người trên từng thẻ.
5b. Chạy skill **`caption-proofread`** cho kế hoạch này (kiểm dấu, chính tả từng thẻ). Lệnh dựng thật từ chối nếu chưa chạy.
6. Dựng: bỏ `--chi-kiem`. Máy yếu có thể mất vài phút, đừng ngắt giữa chừng. Ra `<DA>/xuat/<tên>.mp4` và `<DA>/xuat/<tên>.dung.json`.
7. Đọc dòng "Đo:" cuối cùng: phải là `1080x1920, 30.00 fps`, độ dài khớp, `I` quanh -14 LUFS, `TP` không quá -1 dBFS. Lệch thì báo, đừng giấu.
8. Chuyển sang skill `video-quality-check` cho file vừa xuất. Chưa soát thì chưa giao cho người dùng.

## Mẫu
`vi-du/ke-hoach-the-chu-mau.json` (6 thẻ, 16,4 giây, chủ đề chạy sớm 5 km).

## Dừng và hỏi người dùng khi
- Không có nhạc trong `nhac/`, hoặc mọi cảnh dùng được đều là một góc giống nhau (dưới 3 clip khác nhau).
- Muốn dùng số liệu (km, pace, thời gian) mà người dùng chưa đưa.
- Script báo chữ "quá dài" sau hai lần bạn rút (đưa câu cho người dùng chọn).
- Lỗi của script lặp lại ba lần với cùng một dòng.
- Tổng độ dài ngoài 8–25 giây vì người dùng muốn video dài hơn: giải thích rồi hỏi có tách thành hai video không.
