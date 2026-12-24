---
name: auto-subtitles
description: "Tạo phụ đề tiếng Việt từ lời đã bóc (file .srt hoặc .json có mốc giây) và in thẳng vào video dọc 9:16: chia dòng đúng nhịp, font đủ dấu, chữ nằm trong vùng an toàn. Có 5 kiểu phụ đề khác nhau (viền đen, hộp đen, nền màu, bóng mềm, karaoke chạy từng từ), nhấn từ khoá bằng màu (gõ có dấu hay không dấu đều khớp), xem thử cả 5 kiểu trên một khung hình trước khi in, và soát chữ trước khi in (mốc thời gian sai, chữ vỡ mã hoá, ký tự font không vẽ được, phụ đề chồng nhau hoặc quá nhanh, lặp từ, mất dấu; liệt kê số liệu và tên riêng để người đối chiếu). Dùng khi người dùng nói: thêm phụ đề, in phụ đề vào video, phụ đề tiếng Việt chữ to dễ đọc, chia lại dòng phụ đề, chữ ra ô vuông, phụ đề kiểu TikTok, phụ đề có nền, phụ đề karaoke, nhấn mạnh từ khoá trong phụ đề, kiểm tra chữ phụ đề trước khi in, xem thử các kiểu phụ đề."
---

# Thêm phụ đề tiếng Việt

`SKILL_DIR` là thư mục chứa file này (chỗ trợ lý vừa mở SKILL.md ra), thường là `$HOME/.claude/skills/auto-subtitles` trên Mac và `$env:USERPROFILE\.claude\skills\auto-subtitles` trong PowerShell trên Windows. KHI CHẠY phải thay `SKILL_DIR` bằng đường dẫn đầy đủ thật của máy này, và đưa cả video lẫn tệp lời bằng đường dẫn đầy đủ (không gõ tên trần vì thư mục đang đứng có thể không phải thư mục của clip). Mọi lệnh ví dụ dưới đây viết sẵn theo kiểu đó (Mac, `$HOME` tự thành đường dẫn đầy đủ), với `$HOME/Videos/clip.mp4` và `$HOME/Videos/clip.srt` là video và lời của người dùng; trên Windows đổi `$HOME` thành `$env:USERPROFILE`, dấu `/` thành `\`, và `python3` thành `python`. Python: Mac gõ `python3`, Windows gõ `python` (hoặc `py -3`). Mac báo "externally-managed-environment" khi cài Pillow thì tạo môi trường riêng `~/skill-venv`, cài `yeu-cau.txt` vào đó, rồi mọi lệnh gõ `~/skill-venv/bin/python` thay cho `python3`. Chữ được vẽ bằng Pillow thành ảnh rồi chồng lên video, nên không cần ffmpeg có `drawtext` hay `libass`. Video gốc không bị ghi đè. Không gọi API trả phí, không gửi gì đi đâu.

## Luật bắt buộc
1. Làm hết phần đã chắc, rồi mới hỏi phần thiếu. Có video và tệp lời thì soát chữ luôn (và xem thử kiểu nếu người dùng chưa chốt kiểu); chỉ hỏi những thứ máy không biết: người dùng thích kiểu nào (sau khi cho xem ảnh), từ khoá nào cần nhấn.
2. Thứ tự: soát chữ, rồi xem thử kiểu NẾU người dùng chưa chốt kiểu, rồi in. Người dùng đã nói rõ kiểu (hoặc đã chọn ở lượt trước) thì bỏ qua xem thử, soát xong in luôn; `xem-kieu` là bước tuỳ chọn, chạy lại nó không có nghĩa là phải chọn lại kiểu. Lệnh `ghi` tự soát trước; còn lỗi chặn in thì KHÔNG tạo video. Đừng thêm `--bo-qua-soat` trừ khi người dùng nói rõ muốn bỏ soát.
3. Video đã in phụ đề luôn nằm ở thư mục RIÊNG `phu-de-ket-qua/`, không bao giờ thả vào thư mục chứa clip nguồn. Lệnh `ghi` không có `-o` tự ra `phu-de-ket-qua/<tên clip>-phu-de-<kiểu>.mp4` trong thư mục đang đứng (đang đứng trong thư mục skill thì ra ở thư mục nhà của người dùng); máy in đường dẫn đầy đủ của tệp ra. Nên chạy lệnh khi đã đứng trong thư mục làm việc của người dùng, hoặc đưa `-o` bằng đường dẫn đầy đủ.
4. Sửa chữ: sửa CHÍNH tệp lời người dùng đã đưa (ví dụ `$HOME/Videos/clip.srt`), không sửa bản `--ra-sach`, không sửa tệp nào trong `phu-de-ket-qua/`. Sửa xong chạy lại `soat`, hết lỗi chặn thì chạy lại `ghi`. Muốn dùng bản chữ đã chuẩn hoá thì tự chép `--ra-sach` đè lên tệp lời gốc sau khi người dùng đồng ý, rồi soát lại.
5. Mỗi lúc chỉ một ffmpeg trên máy. Lệnh `ghi` chạy ba ffmpeg nối tiếp (không nối ống). Clip dài chạy lâu: đặt hạn giờ lớn nhất công cụ cho phép, không kết thúc lượt khi lệnh còn chạy nền.
6. Mọi con số báo cho người dùng (bao nhiêu phụ đề, bao nhiêu lỗi, bao nhiêu từ được nhấn) chép từ khối `DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG` máy in. Không tự đếm.
7. Sau khi in, TỰ trích vài khung hình và nhìn thật (xem mục Kiểm bằng mắt). Máy đo vị trí và màu, không thay được việc nhìn chữ có che mặt, che sản phẩm, đè lên nền rối.
8. Chữ trong tệp lời do máy bóc thì máy soát không biết đúng hay sai. Số liệu, tên riêng, mã, địa chỉ mà máy liệt kê ở mục `HỎI NGƯỜI` phải đưa cho người dùng đối chiếu với nguồn; không tự sửa, không bịa.
9. Chỉ in phụ đề cho video của người dùng hoặc video họ được phép dùng. Font phải có bản quyền rõ ràng: kiểu dùng font hệ thống của máy người dùng (Arial, Tahoma, Verdana, Georgia, Times New Roman); thiếu thì dùng font mà `phu_de.py` tự tìm được hoặc font miễn phí như Be Vietnam Pro.

## Cài đặt (một lần)

### Cài vào dự án hay cài chung
Đây là hai cách khác nhau, làm một trong hai:

| | Cài vào dự án | Cài chung bằng `cai-dat.sh` / `cai-dat.ps1` |
|---|---|---|
| Làm gì | Chép thư mục `skills/auto-subtitles` (trong zip) thành `<dự án>/.agents/skills/auto-subtitles` (Claude Code: `<dự án>/.claude/skills/auto-subtitles`) | Script chép skill vào thư mục chung trong thư mục người dùng (`~/.gemini`, `~/.claude`, `~/.codex`, cái nào đang có) |
| Dùng được ở đâu | Chỉ trong dự án đó | Mọi dự án trên máy |
| Đụng gì ngoài dự án | Không chép skill ra ngoài | Có: ghi vào các thư mục chung kể trên |

`cai-dat.sh` và `cai-dat.ps1` KHÔNG cài vào dự án. Muốn cài vào dự án thì đừng chạy chúng; nhờ AI: "Chép skills/auto-subtitles vào .agents/skills của chính dự án này, không cài vào thư mục dùng chung." Khi cài vào dự án, thay `$HOME/.claude/skills/auto-subtitles` trong các lệnh mẫu bằng đường dẫn đầy đủ của thư mục skill trong dự án.

### Những thứ cần có

| Thứ | Mac | Windows |
|---|---|---|
| ffmpeg (có kèm ffprobe) | `brew install ffmpeg` | `winget install Gyan.FFmpeg` rồi mở lại cửa sổ lệnh |
| Python 3.10+ | `brew install python` | python.org (tick "Add Python to PATH") |
| Pillow | `pip3 install -r yeu-cau.txt` (hoặc `pip3 install pillow`) | `pip install -r yeu-cau.txt` (hoặc `pip install pillow`) |
| Font đủ dấu tiếng Việt | Arial, Tahoma, Verdana, Georgia, Times New Roman có sẵn trong máy | có sẵn trong máy |

Kiểm font: `python3 "$HOME/.claude/skills/auto-subtitles/scripts/phu_de.py" font` (vẽ `font-thu.png`). Tải Be Vietnam Pro (OFL) về nếu thiếu font: `python3 "$HOME/.claude/skills/auto-subtitles/scripts/phu_de.py" font --tai-font` (cần mạng).

## Cơ bản: một kiểu, không soát (`phu_de.py`)
- In vào video: `python3 "$HOME/.claude/skills/auto-subtitles/scripts/phu_de.py" ghi "$HOME/Videos/clip.mp4" "$HOME/Videos/clip.srt" -o "$HOME/Videos/phu-de-ket-qua/clip-phu-de.mp4"` (tuỳ chỉnh `--co 0.056`, `--vi-tri 0.70`, `--rong 0.84`, `--max-dong 2`, `--font duong-dan.ttf`).
- Chỉ xuất `.srt` chia dòng: `python3 "$HOME/.claude/skills/auto-subtitles/scripts/phu_de.py" srt "$HOME/Videos/clip.srt" -o "$HOME/Videos/phu-de-ket-qua/clip-chia.srt" --max-ky-tu 30`.
- Tệp `.json` làm lời: `[{"bat_dau": 0.3, "ket_thuc": 3.0, "chu": "Xin chào"}]`. Mẫu `vi-du/loi-mau.srt`.
- `phu_de.py` không tự tạo thư mục ra: tạo `$HOME/Videos/phu-de-ket-qua/` trước (`phu_de_mo_rong.py` thì tự tạo).
- `phu_de.py` lặng lẽ bỏ phụ đề có mốc hỏng. Khi cần an toàn dùng lệnh `phu_de_mo_rong.py` bên dưới.

## P3. Soát chữ trước khi in
Khi nào dùng: luôn chạy trước khi in; hoặc khi người dùng muốn kiểm tệp lời.
1. `python3 "$HOME/.claude/skills/auto-subtitles/scripts/phu_de_mo_rong.py" soat "$HOME/Videos/clip.srt" --video "$HOME/Videos/clip.mp4" --kieu hop-den` (`--kieu` để máy dùng đúng font của kiểu sẽ in; `--ra-sach loi-sach.srt` ghi bản chữ đã chuẩn hoá; `--bao-cao soat.json` ghi kết quả máy đọc được).
2. Ba mức in ra:
   - `LỖI` (chặn in): `L-DOC` khối không có dòng thời gian hoặc sai khuôn; `L-GIO` mốc kết thúc không sau mốc bắt đầu; `L-MA` chữ vỡ mã hoá (Ã, á», �); `L-FONT` ký tự font của kiểu không vẽ được (sẽ hiện ô vuông); `L-NGOAI` phụ đề bắt đầu sau khi video đã hết; `L-DAI` một từ dài hơn bề ngang cho phép.
   - `CẢNH BÁO` (không chặn, nên xem): `W-CHONG` chồng thời gian lên phụ đề trước; `W-NGAN` hiện dưới 0,6 giây; `W-NHANH` trên 20 ký tự mỗi giây; `W-CAT` kết thúc quá độ dài video; `W-LAP` lặp từ liền nhau hoặc giống phụ đề liền trước; `W-KHONG-DAU` câu dài không dấu trong khi các câu khác có dấu; `W-LA` ký tự lạ; `W-RONG` chữ rỗng.
   - `HỎI NGƯỜI`: `H-SO` số liệu, tiền, phần trăm, nêu nguyên cụm số kèm đơn vị (`3,5 ký`, `4 triệu 900 nghìn đồng`, `30 phần trăm`); `H-TEN` từ viết hoa giữa câu (nghi tên riêng); `H-MA` mã, email, địa chỉ web (mã như `KP215` chỉ nêu ở đây, không nêu lại ở số liệu hay tên riêng). Đây là việc người đối chiếu với nguồn, máy không biết đúng sai.
3. Máy tự chuẩn hoá hai thứ vô hại: dấu tổ hợp rời thành dấu dựng sẵn, khoảng trắng thừa và dấu cách trước dấu câu. Số phụ đề được chuẩn hoá nằm trong khối tóm tắt. Nội dung chữ không bị đổi.
4. Mã thoát: 0 không có lỗi chặn; 1 có lỗi chặn. Dán nguyên khối tóm tắt cho người dùng. Có lỗi thì nêu từng lỗi kèm số thứ tự phụ đề, đề nghị sửa tệp lời (hoặc sửa giúp nếu người dùng đồng ý và cách sửa chắc chắn, như khôi phục mã hoá UTF-8), rồi soát lại. Không in khi còn lỗi.
5. Việc soát này chỉ đọc chữ. Nghe lại tiếng nói để bắt chữ máy bóc sai là việc của skill `caption-proofread` (nếu người dùng có cài), hoặc của người dùng.

## P4. Xem thử 5 kiểu trên khung hình thật
`python3 "$HOME/.claude/skills/auto-subtitles/scripts/phu_de_mo_rong.py" xem-kieu "$HOME/Videos/clip.mp4" "$HOME/Videos/clip.srt" --ra xem-kieu --nhan "ưu đãi, giảm"`
Bước này TUỲ CHỌN: chỉ làm khi người dùng chưa biết chọn kiểu nào; đã chốt kiểu thì bỏ qua. Ra `xem-kieu/kieu-<tên>.png` cho từng kiểu và `xem-kieu/xem-kieu.png` (tờ ghép cả 5). Mặc định lấy phụ đề dài nhất, thêm `--cau N` để chọn phụ đề khác. Mở các ảnh, cho người dùng xem, hỏi kiểu nào rồi in. Máy in sẵn lệnh `Bước tiếp theo` với đường dẫn đầy đủ (chỉ cần thay `TÊN` bằng kiểu đã chọn); người dùng chọn rồi thì không chạy lại xem-kieu chỉ để đổi kiểu. Tự nhìn trước: chữ có đọc được trên nền video này không (nền sáng thì kiểu hộp đen hoặc nền màu đọc tốt hơn bóng mềm).

## P1. Năm kiểu phụ đề
`python3 "$HOME/.claude/skills/auto-subtitles/scripts/phu_de_mo_rong.py" kieu` liệt kê kiểu và font máy đang dùng. In vào video:
`python3 "$HOME/.claude/skills/auto-subtitles/scripts/phu_de_mo_rong.py" ghi "$HOME/Videos/clip.mp4" "$HOME/Videos/clip.srt" --kieu hop-den`
| Kiểu | Diện mạo | Hợp với |
|---|---|---|
| `vien-den` | chữ trắng viền đen dày, từ khoá vàng, Arial Bold, tâm chữ ở 70% chiều cao | mọi nền, video ngắn |
| `hop-den` | chữ trắng trên hộp đen bo góc trong suốt, từ khoá vàng, Tahoma Bold, 72% | tin tức, hướng dẫn |
| `nen-mau` | mỗi dòng một dải nền vàng chữ đen, từ khoá thành nhãn đỏ chữ trắng, Verdana Bold, 66% | quảng cáo, mẹo nhanh |
| `bong-mem` | chữ trắng, không viền, chỉ bóng đổ mềm, từ khoá cam, Georgia Bold, 72% | video kể chuyện, nền tối vừa |
| `karaoke` | từng từ đổi từ trắng sang vàng theo nhịp đọc, viền xanh than, Times New Roman Bold, 58% | lời hát, đọc theo |
Karaoke chia thời gian từng từ theo độ dài chữ trong phụ đề, KHÔNG phải mốc từng từ thật (lời bóc chỉ có mốc theo câu). Nói rõ điều này với người dùng nếu họ cần khớp từng từ.
Tuỳ chỉnh chung: `--co` (cỡ chữ theo bề ngang khung), `--rong 0.84`, `--vi-tri`, `--max-dong 2`, `--font duong-dan.ttf` (dùng một font cho kiểu đang chọn; font phải đủ dấu tiếng Việt, máy kiểm). Không tìm thấy font riêng của kiểu thì máy dùng font thay và ghi `W-FONT-THAY` trong cảnh báo: kiểu vẫn khác nhau nhưng nói với người dùng.
Chia dòng: ưu tiên ngắt ở dấu câu và khoảng lặng, tránh tách từ ghép ("công việc", "dặn đi dặn lại"); có khi hiện thêm một lượt phụ đề để khỏi tách từ. Số đi liền đơn vị (`3,5 ký`, `30 phần trăm`, `4 triệu 900 nghìn đồng`, `1.500.000đ`) và phần còn lại của số không bị ngắt giữa hai dòng khi khung đủ rộng; cụm số quá rộng so với khung thì máy tách ở chỗ đơn vị chạm số kế (`4 triệu | 900 nghìn đồng`), rồi mới đến từng từ. Giữ cụm số nguyên có thể làm một câu dài hơn bị chia thành thêm một lượt phụ đề; tóm tắt sau khi in nêu rõ `N phụ đề trong tệp, hiện thành M lượt vì K câu dài được chia`.
Chữ luôn kẹp trong vùng an toàn: cách mép trên ít nhất 5%, mép dưới trên 20% chiều cao, hai bên mỗi bên 8%.

## P2. Nhấn từ khoá
Thêm vào lệnh `ghi` (và `xem-kieu`): `--nhan "ưu đãi, giảm, quà tặng"` (cách nhau bằng dấu phẩy; cụm nhiều từ nhấn đúng cụm), `--nhan-tep tu-khoa.txt` (mỗi dòng một từ khoá, dòng bắt đầu `#` bỏ qua), `--nhan-so` (nhấn mọi từ có chữ số). Gõ có dấu hay không dấu, hoa hay thường đều khớp. Khối tóm tắt sau khi in nêu `Từ khoá: X chỗ khớp cụm từ khoá, Y từ được nhấn màu`; dòng `Từ có chữ số (--nhan-so): Z từ được nhấn thêm` chỉ xuất hiện khi có `--nhan-so`; không có từ khoá lẫn `--nhan-so` thì máy ghi `Không nhấn từ nào`. Từ khoá không có trong lời bị liệt kê `CẢNH BÁO` trong khối tóm tắt; báo cho người dùng, đừng bỏ qua. Cụm từ khoá bị tách đôi sang hai phụ đề (câu dài chia nhiều phần) thì không nhấn được. Hỏi người dùng từ khoá nếu họ chưa nêu; không tự chọn bừa.

## Kiểm bằng mắt (bắt buộc sau khi in)
Trích khung (một ffmpeg mỗi lần): `ffmpeg -ss 5 -i "video-phu-de.mp4" -frames:v 1 khung.png`. Xem ít nhất ba khung ở các phụ đề khác nhau: chữ có tràn mép không, dấu có đủ không (ư, ơ, ă, â, ê, ô, đ), có che mặt hoặc sản phẩm không, từ khoá có đúng màu không. Phát hiện lỗi thì nói thật với người dùng, đừng báo "xong".

## Bộ kiểm của gói
`python3 "$HOME/.claude/skills/auto-subtitles/kiem/kiem.py"` chạy thật mọi tính năng trên clip mẫu trong `vi-du/` (in cả 5 kiểu, trích khung và đo) và in ĐẠT, CHƯA ĐẠT hoặc BỎ QUA từng mã. Thêm `--giu` để giữ video và ảnh khung ở thư mục tạm cho người dùng tự xem.

## Giới hạn
- Chỗ ngắt được chọn theo bề rộng chữ, dấu câu, khoảng lặng trong tiếng của video (chỉ lệnh `ghi`) và danh sách từ ghép `scripts/tu-ghep.txt` (thêm cụm của ngành bạn vào đó). Máy không hiểu ngữ nghĩa: từ ghép không có trong danh sách vẫn có thể bị tách, một số chỗ ngắt chưa đẹp. Lời chỉ có mốc theo câu nên vị trí khoảng lặng là ước lượng.
- Mỗi phụ đề phải nằm trong thời lượng video; phần vượt quá bị bỏ (soát chữ cảnh báo trước).
- Mỗi lần `ghi` chạy lần lượt ba ffmpeg (tách tiếng để tìm khoảng lặng, dựng lớp chữ, chồng lên video), không nối ống. Video dài thì chạy lâu và tệp lớp chữ tạm lớn.
- Soát chữ không nghe tiếng nói, không biết chữ đúng hay sai nghĩa; không dịch, không sửa tên riêng.
- Màu nhấn cố định theo từng kiểu (chưa cho chọn màu).

## Lưu ý
- Đã chạy thật trên cả Mac và Windows (mã P5, P5L, P6): số liệu nêu đủ cụm số và đơn vị, chia dòng không ngắt giữa số và đơn vị, video ra thư mục `phu-de-ket-qua/` riêng, đường dẫn đầy đủ ở bước tiếp theo.
- Đã chạy thật trên Mac: cả 5 kiểu in vào video mẫu 540x960 có tiếng (giọng máy Piper tiếng Việt), trích khung hình và đo vị trí, màu, nhấn từ khoá, karaoke; soát chữ trên tệp sạch và tệp hỏng; xem thử kiểu. Đã chạy cùng bộ kiểm trên Windows, phông Arial, Tahoma, Verdana, Georgia, Times New Roman của máy; ảnh khung hình đã được nhìn bằng mắt trên cả Mac và Windows.
- Chưa thử: video 1080x1920 thật (mới thử ảnh vẽ cỡ 1080x1920), video dài hơn 15 giây, hiển thị trong ứng dụng TikTok, Reels, Shorts (vùng an toàn theo quy ước chung, chưa đối chiếu giao diện từng ứng dụng), máy không có phông Arial, Tahoma, Verdana, Georgia hoặc Times New Roman (máy dùng phông thay và báo, chưa thử trên máy như vậy).
- Soát chữ chỉ đọc chữ; không nghe tiếng nói.
