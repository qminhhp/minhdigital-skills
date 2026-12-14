---
name: caption-proofread
description: Soát chính tả chữ sẽ in lên video TRƯỚC khi dựng. Với video tường thuật, nghe lại từng câu đã chọn bằng model nhận dạng giọng nói lớn hơn (medium) rồi so với chữ model nhỏ đã bóc, đề nghị sửa từ nghe sai, và liệt kê mã số, số liệu, từ lạ để hỏi người dùng. Với video thẻ chữ, bắt chữ sai âm tiết tiếng Việt. Dùng khi người dùng nói "soát chính tả phụ đề", "kiểm lại chữ trên hình", "phụ đề có đúng lời mình nói không", và bắt buộc chạy trước lệnh dựng thật của narrated-video và text-card-video.
---

# caption-proofread: soát chữ trước khi in lên hình

Lý do tồn tại: model nhỏ bóc lời hay nghe sai ("chậm" thành "trậm", "các" thành "cá") mà vẫn tự tin, và người chấm video bắt từng lỗi như vậy. Skill này dùng một lượt nghe thứ hai bằng model lớn hơn để bắt lỗi, và buộc dừng hỏi người dùng ở chỗ máy không tự quyết được.

Quy ước: **`<S>`** = thư mục chứa SKILL.md này; **`<DA>`** = thư mục dự án; **`<tên>`** = tên kế hoạch (không đuôi). Mac gõ `python3`, Windows gõ `python`. Mỗi lúc chỉ chạy MỘT lệnh (nghe lại rất nặng máy).

**Đường dẫn `<S>` phải đúng nguyên văn, không rút gọn, không đoán.** Lấy từ dòng đường dẫn của skill này trong danh sách skill. Trước lệnh đầu tiên chạy `ls "<S>/scripts"`; không thấy `soat-chu.py` thì dừng, lấy lại đường dẫn đúng.

## Luật cứng
- Bạn không được tự quyết chữ đúng. Chỉ chép nguyên vào `sua_tu` những cặp script đã đề nghị trong mục `de_nghi_sua_tu`.
- **Mỗi từ trong `can_hoi_nguoi_dung` phải do người dùng trả lời.** Hỏi họ, dừng lượt, đợi. Câu trả lời của họ ghi NGUYÊN VĂN vào `tra_loi` của kế hoạch dạng `{"từ": "cách viết đúng"}` (giữ nguyên thì ghi lại chính từ đó). Họ chưa nói về từ nào thì từ đó chưa được ghi; hỏi tiếp, không đoán, không tự điền. Lệnh dựng từ chối nếu thiếu.
- **Chữ in phải khớp lời nghe lại** (Mốc 3c-v5): script so CHỮ SẼ IN (sau `sua_tu` và `sua_cau`) với bản medium từng từ. Từ thừa, từ thiếu (kể cả ở đầu/cuối câu, ví dụ "chúc mừng anh em" in thành "chúc mừng em") hay từ khác đều ghi vào `lech_loi`/`khac_do_dai` kèm `de_nghi_sua_cau`. Chép nguyên `de_nghi_sua_cau` vào `sua_cau` của từng câu (khoá là số thứ tự câu trong kế hoạch) rồi chạy lại caption-proofread (lần hai dùng bộ nhớ đệm, rất nhanh) cho tới khi `lech_loi` rỗng. Không dùng `da_xac_nhan_chinh_ta` để bỏ qua.
- **Người dùng trả lời "giữ nguyên" mà chữ lệch lời** (ghi `tra_loi` giá trị = chính từ đó): lệnh dựng dừng và ghi `canh_bao_giu_nguyen` vào `<tên>.soat-chu.json`. Hỏi lại người dùng đúng MỘT lần, nêu cả hai bản (chữ in và lời nói); họ vẫn giữ thì đặt `giu_nguyen_da_hoi_lai: true` trong kế hoạch (câu trả lời nằm trong `tra_loi`); không hỏi lần hai. Chữ do người dùng đã ĐỔI (`sua_tu` hoặc `tra_loi` khác từ gốc) không bị bắt lệch lời.
- **Nghe lần hai trên giọng đã cắt ghép** (Mốc 4): sau khi nghe từng câu (lần 1), script nghe lại CẢ giọng đã cắt ghép đúng như `dung.py` sẽ đưa vào video (cùng mốc cắt, cùng bộ lọc giọng, câu nối câu) bằng medium, có độ tin từng từ. Chỗ lần 1 khớp chữ in mà lần 2 nghe khác (ví dụ in "dứt mới", lần 2 nghe "rứt mới") được đưa vào `can_hoi_nguoi_dung` với lý do "HAI LẦN NGHE LỆCH NHAU", kèm cả hai bản và độ tin. Hỏi người dùng từ đúng như mọi mục khác, không tự chọn bản nào. `do_tin_thap` liệt kê từ in khớp lần 2 nhưng whisper chỉ tin dưới 0,5: chỉ báo, không chặn; nếu người dùng đang trả lời mục khác thì hỏi luôn họ có chắc các từ này không.
- Giới hạn đã biết: nếu cả hai lần nghe cùng nghe sai một từ có thật trong tiếng Việt với độ tin cao (ví dụ "chúc mời" thay vì "chúc mừng", cả hai lần đều tin 0,8+), script không bắt được; chỉ người nghe mới bắt được. Khi đưa danh sách hỏi, nhắc người dùng đọc lại cả câu in ra xem có nghe thuận tai không.
- Mục `phai_doi_cau` (câu nghe lại lệch nhiều): KHÔNG có cách giữ. Bỏ câu đó khỏi kế hoạch, chọn câu khác, chạy lại caption-proofread.
- Không đặt `da_xac_nhan_chinh_ta` bằng true khi chưa xử lý hết `can_hoi_nguoi_dung` và `khac_do_dai`.
- Không kết thúc lượt bằng lời hứa ("tôi sẽ…"). Còn việc thì làm; cần người dùng thì hỏi rõ câu hỏi.

## Các bước
1. Chạy khi kế hoạch đã viết xong và đã qua `--chi-kiem` của skill dựng: `python3 "<S>/scripts/soat-chu.py" "<DA>/ke-hoach/<tên>.json" --du-an "<DA>"` (Windows gõ `python`). Lần đầu tải model medium (khoảng 1,5 GB): script tự gọi `cai-dat.py --chi-tai-model medium` (Python trước, đứng 4 phút thì chuyển curl, tải tiếp được). Trên mạng chậm việc này mất 20 phút trở lên (một máy Windows đo 22 phút): báo người dùng chờ, chạy nền và đo tiến độ, không giết lệnh vì im lặng. Nên tải trước khi cần: `python "<đường-dẫn-quan-ly-source>/scripts/cai-dat.py" --chi-tai-model medium`. Video tường thuật mất khoảng 3 phút cho 10 câu (lần nghe thứ hai thêm khoảng 40 giây trên máy Mac M-series, lâu hơn trên máy CPU cũ).
2. Đọc phần in ra và file `<DA>/ke-hoach/<tên>.soat-chu.json`:
   - `de_nghi_sua_tu`: cặp {"từ nghe sai": "từ đúng"}. Chép nguyên vào `sua_tu` của kế hoạch.
   - `phai_doi_cau`: đổi câu như luật cứng.
   - `de_nghi_sua_cau`: {số câu: {vị trí từ: chữ đúng}} theo lời nghe lại. Chép nguyên vào `sua_cau` từng câu.
   - `lech_loi`/`khac_do_dai`: từng chỗ chữ in khác lời nghe lại (thừa/thiếu/khác từ). Xử lý bằng `sua_cau`; chỗ người dùng muốn giữ thì theo luật "giữ nguyên" ở trên.
   - `can_hoi_nguoi_dung` (gồm cả mục "HAI LẦN NGHE LỆCH NHAU"): mã số, số liệu, chữ lẫn số (`P845`, `76kg`), từ không phải âm tiết tiếng Việt, từ không có trong kho âm tiết (tên hiệu, từ mượn, hoặc cả hai model cùng nghe sai). Đưa NGUYÊN danh sách cho người dùng một lần, kèm số câu và câu chữ để họ nhận ra. Dừng và đợi.
3. Chạy lại bước 1 sau khi đổi câu. Khi mọi mục đã xử lý, đặt `"da_xac_nhan_chinh_ta": true` (tường thuật) rồi mới dựng thật. Lệnh dựng từ chối nếu `.soat-chu.json` thiếu, nếu bạn đổi câu/thẻ sau lần soát, nếu còn `phai_doi_cau`, hoặc nếu thiếu `tra_loi`. Sửa `sua_cau`, `sua_tu` hoặc đổi câu thì phải chạy lại caption-proofread (nhanh nhờ bộ nhớ đệm); chỉ sửa `tra_loi`, `da_xac_nhan_chinh_ta`, `giu_nguyen_da_hoi_lai` thì không cần.
4. Video thẻ chữ: script kiểm từng thẻ `chu` theo quy tắc âm tiết tiếng Việt và báo thẻ nghi sai dấu. Sửa đúng thẻ được nêu.

## Mẫu
`vi-du/soat-chu-mau.json`.

## Dừng và hỏi người dùng khi
- Có bất kỳ mục trong `can_hoi_nguoi_dung`, hoặc người dùng muốn giữ chữ lệch lời (cảnh báo một lần).
- Model medium không tải được (mạng) hoặc báo thiếu RAM.
