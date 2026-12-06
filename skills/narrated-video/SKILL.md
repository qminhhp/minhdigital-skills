---
name: narrated-video
description: Dựng video dọc 9:16 từ lời nói thật của người quay: cắt đúng theo câu đã bóc lời, ghép lại, phụ đề theo cụm từ có nhấn từ khoá, chèn cảnh phụ cho đỡ đơn điệu, nhạc nền tự hạ khi có tiếng nói, âm lượng -14 LUFS. Dùng khi người dùng nói "dựng video tường thuật", "dựng video có giọng tôi", "cắt lời nói thành video", "làm video kể lại một buổi làm việc có phụ đề", sau khi đã bóc lời và phân tích source.
---

# narrated-video: giọng thật, phụ đề, cảnh phụ

Mô hình KHÔNG viết lời. Chỉ chọn những câu người dùng đã nói thật (id trong `phan-tich/<clip>.loi.json`), chọn từ nhấn, chọn cảnh phụ. Script tự tính mốc cắt từng từ (cắt ở đáy năng lượng giữa hai từ), phụ đề, cắt khung 9:16 bám khuôn mặt, trộn nhạc và chuẩn hoá âm lượng.

Quy ước: **`<S>`** = thư mục chứa SKILL.md này (đường dẫn thật lấy từ danh sách skill của trợ lý, KHÔNG đoán. `~/.claude/skills/narrated-video` trên Mac và `%USERPROFILE%\.claude\skills\narrated-video` trên Windows chỉ là nơi cài MẶC ĐỊNH; skill có thể nằm ở `.claude/skills` của thư mục dự án hay chỗ khác. Trước lệnh đầu tiên chạy `ls "<S>/scripts"`, Windows `dir`; báo "No such file" thì lấy lại đường dẫn từ danh sách skill, đừng dùng đường dẫn mặc định); **`<DA>`** = thư mục dự án (đã có `ban-text-source.md` và `phan-tich/*.loi.json`). Mac gõ `python3`, Windows gõ `python` (hoặc `py -3`). Script tự chuyển sang `~/skill-venv` nếu thư mục đó có, nên gõ Python nào cũng được. Chỉ chạy MỘT lệnh dựng mỗi lúc.

**Đường dẫn `<S>` phải đúng nguyên văn, không rút gọn, không đoán.** Lấy từ dòng đường dẫn của skill này trong danh sách skill (dạng `.../skills/<tên-skill>`); Windows dùng `dir` thay `ls`. Trước lệnh đầu tiên của skill, chạy `ls "<S>/scripts"` (Windows: `dir`); không thấy file script thì dừng, lấy lại đường dẫn đúng rồi mới chạy. Đường dẫn bị từ chối quyền hoặc không tồn tại là dấu hiệu bạn gõ sai, không phải lý do để thử đường khác.

## Cài đặt (một lần)
Chép thư mục skill vào `~/.claude/skills/` (Windows `%USERPROFILE%\.claude\skills\`). Cần Python 3.10+ và ffmpeg (Mac `brew install ffmpeg`, Windows `winget install Gyan.FFmpeg`). Cài thư viện bằng `pip install -r "<S>/yeu-cau.txt"`; Mac báo `externally-managed-environment` thì tạo `python3 -m venv ~/skill-venv` rồi chạy `~/skill-venv/bin/python -m pip install -r "<S>/yeu-cau.txt"`. Font Be Vietnam Pro, model dò người và model dò tư thế do `python "<S>/scripts/cai-dat.py"` tải (cần mạng); model nhận giọng: `python "<S>/scripts/cai-dat.py" --chi-tai-model small`. Kiểm máy: `python "<S>/scripts/cai-dat.py" --chi-kiem`.

## Luật cứng
- **Báo cáo cuối lượt phải nhắc mục chưa xác nhận.** Mục nghi vấn bạn đã nêu mà người dùng CHƯA trả lời (một chữ nghe lạ trong khối chữ sẽ in, tiêu đề không dấu, từ whisper không chắc...) phải được nhắc lại trong báo cáo sau khi dựng là "còn chưa xác nhận", kèm chữ và giây hoặc câu. Không viết "chữ đúng 100%" hay câu tương đương: máy và bạn chỉ chứng minh được chữ khớp lời nghe lại, phần còn lại do người dùng xác nhận.
- **Hình không khớp điều người dùng mô tả KHÔNG phải lý do dừng.** Không thấy sản phẩm, không có người, hình trông như hình thử: chọn câu và lên kế hoạch theo cái thấy trong `ban-text-source.md`, làm hết các bước còn lại, rồi nêu nhận xét đó trong báo cáo cuối lượt. Không suy đoán nguồn gốc clip (của ai quay, quay ở đâu, có phải hình thử không), chỉ ghi cái nhìn thấy.
- **Không kết thúc lượt bằng lời hứa** ("tôi sẽ…", "ngay sau đây…"). Còn việc thì làm ngay trong lượt này; hết việc thì báo kết quả có số liệu. Dừng giữa chừng chỉ khi cần người dùng trả lời, và khi đó hỏi rõ câu hỏi. **Làm hết phần đã chắc, rồi mới hỏi phần thiếu**: không dừng hỏi rồi bỏ dở các bước đã rõ.
- **Lệnh chạy lâu** (nghe lại bằng model giọng nói, dựng video): đặt hạn giờ lớn nhất mà công cụ chạy lệnh cho phép; không kết thúc lượt khi lệnh còn chạy nền; bị cắt giữa chừng thì chạy lại đúng lệnh cũ. Sau mỗi lệnh, script in "BƯỚC TIẾP" kèm lệnh đầy đủ: chép đúng lệnh đó.
- Chỉ dùng câu trong `loi.json` có `nghi_bia: false`. Không ghép câu từ hai chỗ để tạo ý mới mà người dùng chưa nói. Không thêm lời, không lồng giọng khác.
- Từ whisper không chắc (`tu_nghi_van`) KHÔNG được tự sửa. Đưa danh sách cho người dùng, họ sửa, bạn mới ghi vào `sua_tu`.
- Không bịa số liệu: phụ đề đúng lời nói. Số dính đơn vị ("21km", "80kg") script tự tách khi in lên hình ("21 km", "80 kg"); mã số kiểu "P845" giữ nguyên.
- Nhạc (nếu có) chỉ lấy từ `<DA>/nhac/`.
- **Mối nối giữa hai câu liền nhau trong cùng clip phải sạch**: script cắt đuôi câu trước và đầu câu sau tại cùng một điểm, là đáy năng lượng nằm giữa khoảng lặng, theo mốc từ whisper. Hai câu không được chồng đoạn tiếng. Sau khi tạo giọng ghép, script nghe lại bằng whisper vùng ±1 giây quanh từng mối nối; từ cuối câu trước lặp lại đúng ở đầu câu sau (ví dụ "cần" "cần") thì báo lỗi và dừng TRƯỚC khi dựng hình. Bị báo lỗi này thì đổi cặp câu (bỏ một câu, hoặc dùng `tu_tu`/`den_tu` để bỏ từ trùng ở mối nối), không chỉnh mốc bằng tay.
- **Luật nội dung tuỳ chọn, mặc định TẮT; bật bằng `luat-noi-dung.json`.** Chép `vi-du/luat-noi-dung-mau.json` vào `<DA>/luat-noi-dung.json` rồi đổi `false` thành `true` ở luật kênh bạn cần (không có tệp thì cả ba tắt). Tắt thì máy không dò, không báo lỗi, không đòi cảnh phụ che.
  - `gio_tay`: đoạn người giơ/vẫy tay phải được `canh_phu` che trọn (còn lộ ≥ 0,2 s thì `--chi-kiem` báo lỗi kèm `o_giay`, `d` gợi ý). Gồm nhãn `cu_chi_tay` của bản phân tích và máy dò tay bằng mô hình tư thế (YOLOv8n-pose, 4 mốc/giây trong đúng đoạn cắt; cổ tay cao hơn khuỷu ≥ 10% chiều cao người, không thấp hơn vai quá 12%, thấy ở ≥ 2 mốc liền).
  - `ao_rong`: cảnh quay chúi xuống thân áo (người nói không thấy đầu, vạt áo trên 30% khung ở ≥ 2 mốc liền, 3 mốc/giây trên đúng khung cắt 9:16) phải được `canh_phu` che trọn (còn lộ ≥ 0,5 s thì báo lỗi).
  - `ten_thiet_bi`: `tieu_de` không được chứa từ nào trong `<DA>/tu-cam.txt` (mỗi dòng một từ).
- **Đoạn trùng báo rõ từng chỗ**: cảnh phụ (hoặc câu) lấy đoạn clip đã dùng ở chỗ khác thì `--chi-kiem` ghi dạng "cảnh phụ thứ k của câu i lấy đoạn clip X giây a–b, trùng lời của câu j (a'–b', gồm đệm 0.10 giây trước từ đầu và 0.12 giây sau từ cuối)". Đoạn của câu j LÀ đoạn lời cộng đệm 0,10 giây đầu và 0,12 giây cuối (hoặc điểm cắt ở đáy năng lượng khi hai câu liền nhau), nên cảnh phụ sát lời nói vài phần mười giây cũng bị tính là trùng: đổi `tu` của cảnh phụ ra xa lời ít nhất 0,2 giây.
- **Độ dài theo đề bài**: người dùng nói độ dài (ví dụ "khoảng 40 giây") thì BẮT BUỘC ghi `"dai_muc_tieu": 40` (giây) vào kế hoạch. Tổng các câu lệch quá 10% thì `--chi-kiem` báo "ĐỘ DÀI LỆCH ĐỀ BÀI" và gợi ý thêm/bớt bao nhiêu giây. Thiếu thì chọn thêm câu chưa dùng (không bị loại, không nghi bịa); khi người dùng bỏ câu thì phải bù câu khác cho đủ giờ.

- **3 giây đầu của video phải có mặt người hoặc cảnh đẹp** (luật chung, luôn bật): nếu hình người nói của câu đầu trong 3 giây đầu chỉ thấy thân áo (không thấy đầu) mà chưa có `canh_phu` che thì báo lỗi "3 GIÂY ĐẦU". Chọn câu đầu có mặt người nói hoặc phủ `canh_phu` 3 giây đầu bằng cảnh đẹp. Vì vậy máy vẫn dò tư thế cho 3 giây đầu của câu đầu (cần model dò tư thế do `cai-dat.py` tải), kể cả khi `gio_tay` và `ao_rong` tắt.
- **`tra_loi` ĐỔI chữ in thật**: câu trả lời của người dùng cho từ máy hỏi ghi vào `tra_loi` thì video in ĐÚNG chữ đó. Ví dụ trả lời "KP215" cho hai từ "KP" và "215" (ghi `"KP": "KP215", "215": "KP215"`) thì phụ đề in liền "KP215", không phải "KP 215"; trả lời "3,5 kg" cho "3,5" thì in "3,5 kg" (nếu từ "kg" đã nằm kế bên thì gộp, không in hai lần). Thứ tự ưu tiên: `sua_cau`, `sua_tu`, rồi `tra_loi`. `--chi-kiem` in từng chỗ `tra_loi` đổi chữ ("tra_loi ĐỔI CHỮ IN ở câu N") và báo khoá không khớp từ nào trong chữ sẽ in. Giá trị `giữ nguyên` hoặc chính từ đó thì không đổi gì.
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
   - `sua_tu`: `{"từ whisper nghe sai": "từ đúng"}` chỉ theo lời người dùng; `da_xac_nhan_chinh_ta`: true chỉ sau khi `caption-proofread` đã chạy và người dùng đã trả lời các mục cần hỏi. Khi mới viết kế hoạch thì chưa đặt trường này. `tra_loi`: `{"từ": "cách viết đúng"}` ghi NGUYÊN VĂN người dùng đã trả lời cho từng từ `caption-proofread` hỏi; không tự điền. Người dùng trả lời gộp ("các chữ khác theo bản nghe lại") thì ghi đúng câu họ nói vào `tra_loi_chung` (chữ, ít nhất 4 ký tự): áp cho các mục chưa trả lời riêng, và lệnh dựng in rõ mục nào theo trả lời riêng, mục nào theo trả lời gộp.
7. Kiểm: `python "<S>/scripts/dung.py" "<DA>/ke-hoach/<tên>.json" --du-an "<DA>" --chi-kiem`.
   - Nếu in "CẦN NGƯỜI DÙNG XÁC NHẬN CHÍNH TẢ" mà kế hoạch không còn lỗi nào khác: CHƯA hỏi người dùng. Chạy ngay skill `caption-proofread` (lệnh in sẵn ở "BƯỚC TIẾP"), rồi gom MỘT lần hỏi người dùng: khối TOÀN BỘ CHỮ SẼ IN cùng các mục cần hỏi của caption-proofread (đã gồm các từ whisper không chắc). Không đặt `da_xac_nhan_chinh_ta` bằng true khi người dùng chưa đọc khối đó và trả lời.
   - Lỗi khác: mỗi lỗi một dòng, sửa đúng câu được nêu, kiểm lại. `--chi-kiem` chỉ kiểm kế hoạch (vài giây, chưa tạo giọng, chưa dựng). Việc tạo giọng ghép rồi nghe lại các mối nối bằng whisper `small` chạy ở lệnh dựng thật, trước khi dựng hình; bị báo "LẶP TỪ Ở MỐI NỐI" thì sửa kế hoạch rồi chạy lại lệnh dựng.
   - Chỉ MỘT đường đi: kế hoạch qua `--chi-kiem` (hoặc chỉ còn mục CẦN XÁC NHẬN) thì chuyển sang skill **`caption-proofread`**: nghe lại từng câu bằng model lớn hơn, chép `de_nghi_sua_cau` vào `sua_cau` từng câu, chạy lại `caption-proofread` (lần hai nhanh vì có bộ nhớ đệm); sau đó hỏi người dùng MỘT lần (khối TOÀN BỘ CHỮ SẼ IN + các mục `can_hoi_nguoi_dung`). Lệnh dựng thật từ chối nếu chưa chạy `caption-proofread`, và từ chối nếu chữ sắp in đã khác khối caption-proofread in ra lần cuối (sửa `sua_cau`, `sua_tu`, `tra_loi` làm đổi chữ thì chạy lại caption-proofread và đưa người dùng đọc khối mới).
8. Dựng: bỏ `--chi-kiem`. Ra `<DA>/xuat/<tên>.mp4` và `.dung.json` (có mốc phụ đề từng cụm).
9. Đọc dòng "Đo:": phải là `1080x1920, 30.00 fps`, `I` quanh -14 LUFS. Rồi chạy skill `video-quality-check`. Với video tường thuật, soát kỹ chính tả phụ đề, khớp hình với lời, khuôn mặt có bị cắt mất đầu không.

## Mẫu
- `vi-du/du-an-mau/`: dự án mẫu đã qua `footage-manager` và `footage-analysis` (bốn clip tổng hợp, hai clip có giọng đọc tổng hợp bằng Piper, nguồn và giấy phép giọng ghi ở `vi-du/NGUON-GIONG.txt`), có `nhac/nhac-mau.mp3` (nhạc tự tổng hợp bằng mã, không có bản quyền) và `ke-hoach/`. Chép cả thư mục này ra chỗ khác rồi chạy, đừng chạy ngay trong thư mục skill.
- `vi-du/ke-hoach-tuong-thuat-mau.json`: kế hoạch mẫu cho dự án trên: 7 câu, một câu có cảnh phụ, một câu có `sua_cau`, hai chỗ `tra_loi` "giữ nguyên".
- `vi-du/luat-noi-dung-mau.json`: tệp công tắc luật nội dung tuỳ chọn (mặc định tắt) kèm chú thích tiếng Việt; chép vào `<DA>/luat-noi-dung.json` để bật.

## Dừng và hỏi người dùng khi
- Không có clip nào có tiếng nói đủ (ít hơn 3 câu dùng được).
- Chính tả còn nghi ngờ sau khi người dùng đã trả lời một lần.
- Muốn ghép câu để đổi nghĩa, hoặc người dùng nhờ viết thêm lời (skill này không viết lời).
- Cảnh phụ phù hợp không có (mọi cảnh còn lại đều bị loại hoặc giống nhau).
- Khuôn mặt người nói ra ngoài khung 9:16 ở nhiều câu (clip quay quá xa hoặc lệch).

## Lưu ý (đã thử gì, chưa thử gì)
- Đã thử bằng bộ kiểm `kiem/kiem.py` trên Mac và Windows: kiểm kế hoạch (bắt lỗi từng loại), ghép giọng từ mốc từng từ, nghe lại mối nối bằng whisper `small`, phụ đề theo cụm có nhấn từ khoá, cảnh phụ, nhạc hạ theo giọng, âm lượng -14 LUFS, khung 1080x1920 30 fps, từ chối dựng khi chưa soát chữ.
- **Soát chữ trên khung hình thật sau mỗi lần dựng**: dung.py lấy khung ở giữa MỖI cụm phụ đề (và nhãn tiêu đề ở đầu, giữa, cuối), vẽ lại đúng chữ đó rồi so điểm ảnh với khung video. Thiếu chữ ở giây nào thì in "THIẾU CHỮ" kèm giây, đổi tên video thành `<tên>.CHU-LOI.mp4`, thoát mã 2 và KHÔNG ghi sổ dựng "ok". Giới hạn: chỉ so các điểm ảnh đặc của chữ (viền và nét), không phân biệt chữ bị chồng thêm bởi chữ khác giống hệt, cần đúng phông chữ do `cai-dat.py` cài, và đo theo giây nên mốc thời gian ghi sai cũng bị báo thiếu. Lỗi gốc đã gặp (video mất mọi chữ từ khoảng giây 5 do hai cảnh nguồn khác thẻ màu) đã sửa ở mã dựng cảnh; phép đo này là lớp chặn cuối nếu còn lỗi khác cùng kiểu.
- **Màu của cảnh nguồn khác thẻ màu**: mã dựng cảnh (`render_canh`) ĐỔI THẬT ma trận màu về bt709 (nguồn bt470bg, smpte170m hoặc không gắn thẻ được hiểu là BT.601), rồi mới gắn thẻ bt709 cho mọi cảnh. Chỉ gắn thẻ mà không đổi thì màu clip cũ bị lệch (xanh lá thuần đo từ 200 xuống 169 trên thang 255). `kiem/kiem.py` mã P16 đo màu mảng thuần sau khi dựng (ngưỡng 10 trên 255, bản đổi thật đo được 1) và chứng minh bản chỉ dán thẻ bị bắt. Chưa thử clip điện thoại HDR (bt2020) hay clip xoay hình.
- Giọng trong dữ liệu mẫu là giọng máy tổng hợp. Chưa thử với giọng người thật nhiều tạp âm, chưa thử clip điện thoại có xoay hình.
- Bộ dò khuôn mặt (cắt 9:16 bám mặt) và bộ dò tư thế (3 giây đầu; giơ tay và áo rộng khi bật luật) chạy trên hình tổng hợp không có người, nên bộ kiểm chỉ chứng minh chúng chạy và không báo bậy; chưa chứng minh chúng bắt đúng người thật. Bộ kiểm thử cả hai chiều công tắc (tắt: không bắt, không dò tay; bật: bắt như trước).
- Cần mạng lúc cài (thư viện, font, model). Dựng thật thì chạy ngoại tuyến.
