---
name: footage-analysis
description: Bóc lời nói có mốc giây từng từ (nhận diện câu bịa ở đoạn chỉ có gió hoặc nhạc), tạo lưới ảnh 1 khung/giây để mô hình tự xem, viết phân tích từng đoạn giây (cảnh, góc máy, mặt người, đoạn dùng được) rồi gộp thành ban-text-source.md. Dùng khi người dùng nói "phân tích source", "bóc lời clip", "xem hết clip giúp tôi", "lập bản text cho source", sau khi đã quản lý source. Là bước thứ hai của chuỗi sáu skill dựng video có máy soát.
---

# footage-analysis: biến clip thành văn bản mà mô hình đọc được

Mục đích: các skill dựng không mở video để đoán. Chúng đọc `ban-text-source.md` và `phan-tich/*.json`. Skill này tạo ra các file đó. Model nhỏ làm tốt việc này nếu làm đúng từng bước và để script kiểm.

Quy ước: **`<S>`** = thư mục chứa SKILL.md này (đường dẫn thật lấy từ danh sách skill của trợ lý, KHÔNG đoán. `~/.claude/skills/footage-analysis` trên Mac và `%USERPROFILE%\.claude\skills\footage-analysis` trên Windows chỉ là nơi cài MẶC ĐỊNH; skill có thể nằm ở `.claude/skills` của thư mục dự án hay chỗ khác. Trước lệnh đầu tiên chạy `ls "<S>/scripts"`, Windows `dir`; báo "No such file" thì lấy lại đường dẫn từ danh sách skill, đừng dùng đường dẫn mặc định); **`<DA>`** = thư mục dự án đã có `so-source.csv` (từ skill `footage-manager`). Mac gõ `python3`, Windows gõ `python` (hoặc `py -3`); script tự chuyển sang `~/skill-venv` nếu có. Mỗi lúc chỉ chạy MỘT lệnh bóc lời (rất nặng máy), đợi xong mới chạy lệnh khác.

**Đường dẫn `<S>` phải đúng nguyên văn, không rút gọn, không đoán.** Lấy từ dòng đường dẫn của skill này trong danh sách skill. Trước lệnh đầu tiên của skill, chạy `ls "<S>/scripts"` (Windows: `dir "<S>\scripts"`); không thấy file script thì dừng, lấy lại đường dẫn đúng rồi mới chạy. Sau mỗi lệnh, script in "BƯỚC TIẾP" hoặc "LÔ TIẾP THEO" kèm lệnh đầy đủ: chép đúng lệnh đó.

## Cài đặt (một lần)
Chép thư mục skill vào `~/.claude/skills/` (Windows `%USERPROFILE%\.claude\skills\`). Cần Python 3.10+ và ffmpeg (Mac `brew install ffmpeg`, Windows `winget install Gyan.FFmpeg`). Cài thư viện bằng `pip install -r "<S>/yeu-cau.txt"`; Mac báo `externally-managed-environment` thì tạo `python3 -m venv ~/skill-venv` rồi chạy `~/skill-venv/bin/python -m pip install -r "<S>/yeu-cau.txt"`. Kiểm máy: `python "<S>/scripts/cai-dat.py" --chi-kiem`; model giọng nói tải bằng `python "<S>/scripts/cai-dat.py" --chi-tai-model small` (cần mạng).

## Chạy nhanh và chắc: chia lô, nối tiếp, chỉ dùng bản xem nhẹ
- **Chỉ làm việc trên bản xem nhẹ 540p** (`xem-nhe/`, do `footage-manager` tạo). `luoi.py` và `boc-loi.py` tự dùng bản này, KHÔNG bao giờ giải mã clip gốc. Chưa có `xem-nhe/` thì quay lại `footage-manager` chạy `--xem-nhe` trước. Đừng tự mở clip gốc bằng ffmpeg hay công cụ khác để "xem thêm".
- **Mỗi lượt tối đa 4 clip.** Bắt đầu mỗi lượt bằng `python "<S>/scripts/tien-do.py" --du-an "<DA>"`: nó in clip nào đã xong lời, lưới, mô tả và lệnh cụ thể của LÔ TIẾP THEO. Làm đúng lô đó (bóc lời, lưới, xem ảnh, viết mô tả, kiểm) rồi BÁO TIẾN ĐỘ bằng một dòng ("đã xong X/Y clip, còn clip …"). Nếu người dùng vẫn đang chờ cả quá trình, chạy tiếp lô sau trong cùng lượt; nếu máy chậm (lô trước mất quá 10 phút) thì dừng sau lô này và nói người dùng gõ "làm tiếp" cho lô sau.
- **Nối tiếp, không làm lại.** `boc-loi.py` và `luoi.py` bỏ qua clip đã có kết quả (`--lam-lai` mới làm lại) và mặc định chỉ làm 4 clip mỗi lệnh (`--toi-da N`), rồi in "CÒN … CLIP". Chạy lại lệnh sẽ tự làm tiếp phần chưa xong. Mỗi bước ghi file kết quả riêng trong `phan-tich/` nên bị ngắt giữa chừng vẫn giữ được phần đã xong; gặp ngắt thì chạy `tien-do.py` rồi làm tiếp từ lô chưa xong.
- **Lệnh chạy lâu** (bóc lời, làm lưới): đặt hạn giờ lớn nhất mà công cụ chạy lệnh cho phép; không kết thúc lượt khi lệnh còn chạy nền; bị cắt thì chạy lại đúng lệnh cũ.
- **Hướng dẫn người dùng khi máy chậm:** nếu bạn thấy lượt bị cắt hoặc máy rất chậm, nói người dùng chia đề bài thành từng bước nhỏ: "quản lý source", rồi "bóc lời 4 clip đầu", "làm lưới và mô tả 4 clip đầu", "làm tiếp", cuối cùng "dựng video". Mỗi bước nhỏ chạy gọn trong vài phút.

## Luật cứng
- **Hình không khớp điều người dùng mô tả KHÔNG phải lý do dừng.** Không thấy sản phẩm, không có người, hình trông như hình thử: mô tả ĐÚNG cái thấy, làm hết các bước còn lại, rồi nêu nhận xét đó trong báo cáo cuối lượt. Không suy đoán nguồn gốc clip (của ai quay, quay ở đâu, có phải hình thử không), chỉ ghi cái nhìn thấy.
- **Không kết thúc lượt bằng lời hứa** ("tôi sẽ…", "ngay sau đây…"). Còn việc thì làm ngay trong lượt này; hết việc thì báo kết quả có số liệu. **Làm hết phần đã chắc, rồi mới hỏi phần thiếu**: không dừng hỏi rồi bỏ dở các clip đã rõ.
- Phải MỞ XEM từng ảnh lưới bằng công cụ xem ảnh. Không được viết phân tích khi chưa xem. Số ảnh đã xem ghi vào `so_anh_luoi_da_xem` và script đối chiếu.
- Chỉ mô tả cái nhìn thấy. Không đoán địa điểm, tên người, số liệu. Không bịa lời nói: lời nói lấy từ `loi.json`, không tự gõ lại.
- `dung_duoc=false` khi: mờ, rung, tay cầm máy hoặc điện thoại vào khung, đứng im giơ tay chỉnh máy, thấy biển số xe hay số điện thoại đọc rõ, tay che ống kính, quá tối, người lạ sát ống kính. Lý lẽ loại theo luật nội dung tuỳ chọn (`dung-im-gio-tay`, `cam-dien-thoai`, `chan-dat`, `ao-rong`) là luật tuỳ chọn, mặc định tắt: chỉ dùng được khi bật bằng `<DA>/luat-noi-dung.json` (chép `vi-du/luat-noi-dung-mau.json`); tắt mà vẫn ghi thì `gop.py kiem` báo "luật này đang tắt". Lý do phải nằm trong danh sách của script (xem `vi-du/phan-tich-mau.json`).
- Mọi con số báo người dùng chép từ khối "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG" mà `gop.py gop` in.
- Mã thoát khác 0 là có lỗi thật (một clip hỏng, thiếu model): các clip khác vẫn được làm xong.

## Các bước
0. Chạy `python "<S>/scripts/tien-do.py" --du-an "<DA>"` (không có tham số gì khác) để biết lô hôm nay.
1. Đọc `<DA>/so-source.csv`. Clip có `co_tieng_noi` = `co` hoặc `nghi` cần bóc lời; `khong` thì bỏ bước 2.
2. Bóc lời (chạy từng clip một): `python "<S>/scripts/boc-loi.py" TÊN-CLIP --du-an "<DA>"`. Cần model giọng nói `small` (khoảng 460 MB, tải bằng `python "<S>/scripts/cai-dat.py" --chi-tai-model small`; báo người dùng chờ). Cả sổ: `--tat-ca` (vẫn chỉ 4 clip mỗi lệnh, chạy lại để làm tiếp). Model tốt hơn nhưng chậm gấp 3 lần: `--model medium`. Ra `phan-tich/TÊN.loi.json`.
   - Câu có `nghi_bia: true` (whisper bịa ở đoạn không có người nói) sẽ bị bỏ qua khi dựng. Không sửa tay.
   - Từ có `p` thấp nằm trong `tu_nghi_van`: skill dựng tường thuật sẽ buộc người dùng xác nhận chính tả.
3. Làm lưới ảnh: `python "<S>/scripts/luoi.py" TÊN-CLIP --du-an "<DA>"` (hoặc `--tat-ca`). Ra `phan-tich/luoi/TÊN/luoi-01.jpg…` và `phan-tich/TÊN.do.json` (độ sáng, độ nét, số mặt mỗi giây).
4. MỞ XEM tất cả ảnh `luoi-NN.jpg` của clip (nhãn vàng ở góc ô là giây; ô đọc trái sang phải, trên xuống dưới). Đọc kèm `muc-luc.json` để biết ảnh phủ giây nào.
5. Viết `phan-tich/TÊN.json` theo đúng `vi-du/phan-tich-mau.json`:
   - Chia clip thành các đoạn giây phủ kín từ 0 đến hết, mỗi đoạn ≤ 20 giây, đổi đoạn khi cảnh, góc máy hoặc chuyển động đổi.
   - `canh`: 8–200 ký tự, nói cảnh gì, ở đâu, ánh sáng gì.
   - `goc_may`: `sau-lung`, `ben-hong`, `phia-truoc`, `tren-cao`, `goc-thap`, `can-chan`, `canh-rong`, `tu-quay`. `can-chan` (cận cảnh thân dưới) CHỈ khi phần thân dưới là chủ thể, chiếm phần lớn khung (đầu và vai không vào khung); người nhỏ ở xa KHÔNG phải `can-chan`. Người cao dưới 25% khung chỉ là cảnh nền.
   - `chuyen_dong`: `chay`, `di-bo`, `dung-im`, `canh-tinh`. `do_sang`: `toi`, `vua`, `sang`.
   - `co_nguoi`, `co_mat`, `dung_duoc`: true hoặc false. `cu_chi_tay` (true nếu trong đoạn người GIƠ tay, vẫy tay, chỉ tay vào máy, dang tay, ngửa lòng bàn tay) chỉ bắt buộc khi bật luật `gio_tay` trong `luat-noi-dung.json`; tắt (mặc định) thì bỏ trường này cũng qua kiểm, và bảng `ban-text-source.md` không có cột Tay. Bật thì xem kỹ TỪNG ô ảnh lưới, tách đoạn có cử chỉ thành đoạn riêng (có thể ngắn 1–2 giây), đánh `cu_chi_tay`: true: skill dựng sẽ che đoạn này. `ly_do_loai`: `[]` nếu dùng được, ngược lại ít nhất một lý do: `mo, rung, cam-dien-thoai, dung-im-gio-tay, chan-dat, bien-so, so-dien-thoai, tay-che-may, ao-rong, toi, nguoi-la-sat-may, khac` (`khac` phải kèm `ghi_chu`; bốn lý do `cam-dien-thoai`, `dung-im-gio-tay`, `chan-dat`, `ao-rong` thuộc luật tuỳ chọn như trên).
6. Kiểm: `python "<S>/scripts/gop.py" kiem TÊN-CLIP --du-an "<DA>"`. Có lỗi thì sửa đúng dòng được nêu rồi chạy lại. Script đối chiếu lời bạn viết với số đo máy: ghi `sang` mà máy đo tối thì bị bắt lỗi. Dòng "chú ý" chỉ để xem lại, không bắt buộc sửa.
7. Lặp bước 2–6 cho các clip còn lại. Với clip có nhiều ảnh lưới (dài hơn 1 phút) làm xong từng ảnh rồi viết dần, đừng dồn.
8. Khi mọi clip đã đúng: `python "<S>/scripts/gop.py" gop --du-an "<DA>"`. Ra `<DA>/ban-text-source.md` và thêm cột `da_phan_tich, so_doan, giay_dung_duoc, giay_bi_loai, goc_may_chinh, loi_noi_ky_tu` vào `so-source.csv`. Script in khối "DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG".
9. Báo người dùng bằng đúng khối đó (tổng giây dùng được, số câu nói dùng được, clip bị loại nhiều), rồi đề nghị dựng video từ lời nói thật bằng skill `narrated-video` (skill dựng thẻ chữ và dựng chill không nằm trong bộ này).

## Dừng và hỏi người dùng khi
- Boc-loi báo thiếu RAM, thiếu model, hoặc chạy quá 30 phút cho một clip ngắn.
- Clip có lời nói nhưng mọi câu đều `nghi_bia` (có thể là giọng nhỏ hoặc ngôn ngữ khác).
- Thấy cảnh nhạy cảm hoặc mặt trẻ em rõ nét: hỏi người dùng có dùng được không, đừng tự quyết.
- Không chắc một đoạn có "dùng được" hay không: ghi `dung_duoc=false` kèm lý do rồi hỏi, đừng đoán.

## Mẫu
- `vi-du/du-an-mau/`: dự án mẫu sau bước `footage-manager` (bốn clip tổng hợp, bản xem nhẹ, `so-source.csv`).
- `vi-du/phan-tich-da-dien/`: bản phân tích `phan-tich/TÊN.json` đã điền sẵn cho bốn clip mẫu (phần này do trợ lý AI viết sau khi xem ảnh lưới; bộ kiểm dùng tệp điền sẵn).
- `vi-du/phan-tich-mau.json`: một bản phân tích mẫu có ghi chú các trường.
- `vi-du/luat-noi-dung-mau.json`: tệp công tắc luật nội dung tuỳ chọn (mặc định tắt) kèm chú thích tiếng Việt; chép vào `<DA>/luat-noi-dung.json` để bật.

## Lưu ý (đã thử gì, chưa thử gì)
- Đã thử bằng `kiem/kiem.py` trên Mac và Windows: bóc lời (model small, CPU), làm lưới và số đo, tiến độ và nối tiếp, kiểm và gộp, bắt lỗi phân tích sai.
- Phần trợ lý AI tự xem ảnh lưới rồi viết `phan-tich/TÊN.json` không chạy tự động được: bộ kiểm dùng bản điền sẵn và chỉ kiểm phần script (máy đối chiếu số đo, bắt lỗi). Chưa đo chất lượng mô tả của từng trợ lý AI.
- Quy tắc bắt câu bịa: thử bằng đoạn chỉ có gió (kết quả thật) và bằng model giả đưa vào câu bịa quen thuộc (kiểm luật, không phải model thật). Chưa thử trên clip quay thật có nhạc nền lớn.
- Máy dò mặt (OpenCV Haar) chỉ thử trên hình tổng hợp không có mặt người nên chỉ biết là chạy không lỗi.
- Whisper chỉ thử với giọng đọc tổng hợp tiếng Việt; giọng thật có tiếng ồn cho kết quả khác.
- Tách câu: hai từ liền nhau cách quá 0,7 giây thì `boc-loi.py` tách thành hai câu (whisper hay gộp nhiều câu có ngắt hơi thành một đoạn dài). Ngưỡng này thử với giọng đọc tổng hợp ngắt 0,9 giây; giọng thật ngắt hơi ngắn hơn thì có thể vẫn dính thành một câu dài, và câu sát cuối clip (kết thúc cách đuôi clip dưới 0,12 giây) không dựng được vì hình ngoài phần đã phân tích.
- Máy chỉ có CPU (đã thử trên Windows): chạy chậm hơn nhiều, nhưng ra cùng kết quả.
