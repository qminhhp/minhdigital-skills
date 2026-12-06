---
name: video-edit
description: Dựng video ngắn dọc 9:16 từ clip quay thô bằng ffmpeg và Python, gồm cắt clip, ghép cảnh, chữ lên hình, phụ đề, nhạc nền, chỉnh màu, xuất MP4 cho TikTok/Reels/Shorts. Chạy cả chuỗi bảy bước (đo clip, lưới khung hình, phiếu nháp, dựng, kiểm bản xuất, ảnh xem nhanh) bằng MỘT lệnh, dừng ở "cổng" khi cần mắt hoặc cần người quyết (chiều xoay, chữ, thứ tự cảnh), chạy lại thì làm tiếp từ chỗ dở. Có 5 mẫu kế hoạch video (giới thiệu sản phẩm, mẹo, kể chuyện, tuyển dụng, trước và sau). Dùng khi người dùng gõ /video-edit, hoặc xin dựng/ghép/làm video, cắt clip, thêm phụ đề, thêm chữ lên hình, làm video giới thiệu sản phẩm, video mẹo, video kể chuyện, video tuyển dụng, video trước và sau, "chạy cả chuỗi dựng video", hoặc đưa một thư mục quay lộn xộn nhờ xử lý.
---

# Dựng video ngắn bằng ffmpeg

Skill này làm hộ phần máy làm được của "bảy bước" bằng MỘT lệnh, và dừng ở những chỗ cần mắt hoặc cần người quyết. Có 5 mẫu kế hoạch video (giới thiệu sản phẩm, mẹo, kể chuyện, tuyển dụng, trước và sau). Phần dựng tay từng bước (`dung.py` với phiếu viết tay) nằm ở nửa sau tệp này và dùng được riêng.

Thư mục của skill này (nơi có `SKILL.md`) gọi là `<skill>`. Sau khi cài: Mac `~/.claude/skills/video-edit`, Windows `%USERPROFILE%\.claude\skills\video-edit`. Python: Mac gõ `python3` (nếu phải dùng môi trường riêng thì `~/skill-venv/bin/python`), Windows gõ `python`.

Ví dụ lệnh bằng đường dẫn đầy đủ (Mac):

```
python3 ~/.claude/skills/video-edit/scripts/chuoi.py chay ~/Movies/clip-tho --mau gioi-thieu-san-pham --ra ~/Movies/kq-gioi-thieu
```

Windows PowerShell (dòng bắt đầu bằng `&` là đúng; cmd thì bỏ dấu `&`):

```
& python "$env:USERPROFILE\.claude\skills\video-edit\scripts\chuoi.py" chay "$env:USERPROFILE\Videos\clip-tho" --mau gioi-thieu-san-pham --ra "$env:USERPROFILE\Videos\kq-gioi-thieu"
```

Sau MỖI lệnh, chương trình in dòng `Bước tiếp:` với đường dẫn đầy đủ, có nháy kép, đúng trình Python vừa dùng. **Chép nguyên dòng đó mà chạy**, đừng tự ghép lại lệnh.

## 8 luật cho trợ lý (đọc trước khi làm)

1. **Thứ tự hỏi: ba điều đầu hỏi trước, phần còn lại hỏi sau, ở cổng.** Chỉ hỏi trước những điều máy cần để chạy (thư mục clip, mẫu, nhạc hoặc `.srt`; mục 1 bên dưới), gọn trong một lần. Rồi chạy `chay` ngay: máy tự đo, làm lưới ảnh, lập phiếu nháp và dừng ở cổng. Chữ lên hình và clip lạc đề hỏi SAU, ở cổng, gom MỘT câu cho mọi cảnh, vì cần nhìn cảnh trước khi hỏi cho đúng.
2. **Máy không bịa chữ, không đoán chiều xoay, và trợ lý cũng không tự đổi chữ của người dùng.** Chữ lên hình do người dùng đưa; chưa có thì hỏi. Máy chặn hoặc báo lỗi chữ của họ thì đọc câu báo (nêu số dòng, số ký tự) rồi HỎI LẠI người dùng; KHÔNG tự bỏ chữ, tự rút ngắn hay tự sửa chữ để chiều máy. Chiều xoay và thứ tự cảnh phải NHÌN ảnh lưới rồi mới xác nhận. Không xác nhận khi chưa mở ảnh.
3. **Dừng ở cổng không phải lỗi.** Mã thoát 3 nghĩa là "cần người hoặc trợ lý làm gì đó", không phải hỏng. Làm theo các dòng `Lệnh:` in ra, rồi chạy lại đúng lệnh cũ.
4. **Lệnh `chay` có thể chạy lâu** (dựng video). Đặt hạn giờ lớn nhất công cụ cho phép; không kết thúc câu trả lời khi lệnh còn chạy nền. Bị cắt thì chạy lại ĐÚNG lệnh cũ: máy làm tiếp từ chỗ dở (clip đã đo, ảnh lưới đã làm không làm lại).
5. **Sửa bằng lệnh, không sửa JSON bằng tay**: `chu`, `xoay`, `doi-cho`, `bo-canh`, `doi-clip`, `cat`, `tuy-chon`, `xac-nhan` (bảng bên dưới). Mỗi lệnh có `--thu` để xem trước. **Chạy các lệnh sửa phiếu LẦN LƯỢT** (xong lệnh này mới chạy lệnh kế, đừng phát nhiều lệnh cùng một lượt): máy có khoá tệp nên chạy song song cũng không mất sửa, nhưng các lệnh phải xếp hàng chờ nhau, và chờ quá 30 giây thì báo bận (mã 2, không ghi gì).
6. **Tối đa 2 vòng sửa.** Sửa rồi dựng lại, soát lại; vòng ba vẫn sai thì dừng và nói người dùng đang vướng gì. Máy đếm vòng và nhắc.
7. **Trước khi báo xong phải MỞ ảnh xem nhanh** (`anh-xem-nhanh.jpg`, mỗi cảnh một khung có nhãn vai) bằng công cụ đọc ảnh, nhìn từng ô và nói thật điều thấy: chữ đủ dấu không, tràn mép không, che hình không, đúng vai cảnh không. Máy chỉ kiểm được cái đo được; hình có đúng chủ đề hay không là việc của mắt.
8. **Câu trả lời cuối phải dán NGUYÊN khối** giữa `=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===` và `=== HẾT KHỐI ===` (không tóm lại, không đổi số), rồi thêm vài câu nói thật điều bạn thấy trong ảnh xem nhanh. Mọi con số báo người dùng chép từ khối đó.

Đăng lên mạng không thuộc skill này (dùng skill `video-edit-and-post`).

## Việc cần làm, theo thứ tự

1. **Hỏi gọn trước khi chạy** (tối đa 3 câu, một lần): clip nằm ở thư mục nào; video làm để làm gì (chọn mẫu, xem bảng mẫu ở dưới); có nhạc nền hoặc file phụ đề `.srt` không. Chưa rõ mẫu thì cho người dùng xem: `chuoi.py mau`. Chữ lên hình KHÔNG hỏi ở bước này: để máy chạy tới cổng chữ rồi hỏi một lần (bước 4).
2. **Xem trước kế hoạch, không ghi gì** (chạy được ở mọi trạng thái):
   `python3 <skill>/scripts/chuoi.py chay <thư mục clip> --mau <mã mẫu> --thu`
   In bảng: clip nào vào vai nào, cắt đoạn nào, cổng nào sẽ dừng. Thiếu clip hay thừa clip thì nói rõ ngay ở đây.
3. **Chạy thật:** bỏ `--thu`. Máy làm bước 1 đến 4 rồi DỪNG ở cổng (mã thoát 3) với phần việc còn lại. Kết quả ghi vào thư mục `--ra` (mặc định `./ket-qua-dung-video/<tên thư mục clip>-<mẫu>`), KHÔNG ghi vào thư mục clip.
4. **Làm cổng:** mở các ảnh lưới máy nêu (`luoi-tong-quan-1.jpg`, mỗi hàng một clip), nhìn; hỏi người dùng chữ lên hình (một câu gom đủ các cảnh); chạy các lệnh `xac-nhan`, `xoay`, `chu` máy in ra.
5. **Chạy lại ĐÚNG dòng `Bước tiếp:`.** Máy dựng, kiểm bản xuất, làm ảnh xem nhanh, in khối dán.
6. **Nhìn ảnh xem nhanh, dán khối, nói thật điều thấy.**
7. **Người dùng muốn sửa:** dùng lệnh sửa rồi chạy lại dòng `Bước tiếp:` (chỉ dựng lại khi phiếu đổi). Hết 2 vòng thì dừng.

## Bảy bước: máy làm gì, chỗ nào là cổng

| Bước | Máy làm gì |
|---|---|
| 1 Nhìn nguyên liệu | MÁY làm: đo từng clip (khung, giây, tiếng, độ sáng, hình đứng im, cờ xoay), lưới khung hình 1 khung mỗi giây, ảnh tổng quan. Phần ĐỌC ảnh là của trợ lý (cổng). |
| 2 Tách nhóm | KHÔNG tự động. Máy xếp clip vào vai theo quy tắc, còn clip nào lạc đề hay thứ tự có hợp không thì người nhìn lưới rồi `xac-nhan --thu-tu` (cổng 1). |
| 3 Lời nói, kịch bản | KHÔNG tự động: nghe ra chữ cần Whisper (tuỳ chọn, cú pháp đổi theo bản). Có sẵn `.srt` thì đưa `--phu-de`. Không bóc lời hộ, không bịa chữ. |
| 4 Viết phiếu | MÁY lập phiếu nháp theo mẫu (clip vào vai, đoạn cắt). Chiều xoay (cổng 2) và chữ lên hình (cổng 3) do người và trợ lý điền bằng lệnh. |
| 5 Kiểm font rồi dựng | MÁY làm: kiểm font đủ dấu, dựng bằng `dung.py` (máy dựng chính), có hạn giờ. |
| 6 Nhìn thành phẩm | MÁY kiểm (khung, codec, độ dài, khung đen, mất tiếng, chữ chính có hiện và có chạm mép không), làm ảnh xem nhanh. Trợ lý MỞ ảnh và nói thật điều thấy. |
| 7 Sửa rồi dựng lại | Lệnh sửa từng ô, chạy lại dòng `Bước tiếp:`; máy đếm vòng sửa. |

## Ba cổng

- **Cổng thứ tự** (`thu-tu`): máy xếp clip vào vai, nhưng không biết clip nào lạc đề. Nhìn lưới rồi `xac-nhan <kq> --thu-tu`. Sai thì `doi-cho`, `doi-clip`, `bo-canh`; mỗi lần đổi thứ tự, cổng này mở lại.
- **Cổng chiều xoay** (`xoay`): nhìn xem hình trong mỗi clip đã đứng thẳng chưa. Thẳng hết: `xac-nhan <kq> --xoay-dung-het`. Clip nghiêng: `xoay <kq> <cảnh hoặc tên clip> <khong|trai|phai|180>`. `phai` = xoay 90 độ theo chiều kim đồng hồ (dùng khi đỉnh đầu người trong hình đang chỉ sang TRÁI); `trai` = ngược chiều kim đồng hồ (đỉnh đầu chỉ sang PHẢI). Clip điện thoại có cờ xoay trong tệp thì ffmpeg đã tự xoay, thường để `khong`.
- **Cổng chữ** (`chu`): cảnh nào mẫu yêu cầu chữ mà chưa viết, hoặc còn chữ gợi ý hoặc chữ giữ chỗ (`[[...]]`, `<<...>>`, `...`, `XXX`), hoặc chữ dài quá 2 dòng, thì máy DỪNG và nêu tên cảnh, tên clip, lý do kèm số đo (mấy dòng, một dòng chứa khoảng bao nhiêu ký tự). Máy không in chữ giữ chỗ lên video. Chữ chính 2 dòng kèm chữ phụ 1 hoặc 2 dòng là ca thường gặp và DỰNG ĐƯỢC: máy dựng tự đẩy chữ phụ xuống theo chiều cao thật của chữ chính (khe 8 px), chữ chính 1 dòng thì chữ phụ vẫn ở chỗ cũ. Nếu vẫn có ca thật sự không đủ chỗ, câu báo nêu rõ số dòng và số ký tự tối đa; khi đó hỏi lại người dùng, đừng tự bỏ hay tự rút chữ của họ. Lệnh `chu` còn in `CẢNH BÁO` (chữ quá dòng, quá rộng, không đủ chỗ, còn chữ gợi ý) vẫn GHI chữ vào phiếu, nhưng nói rõ "đã ghi, nhưng cổng chữ sẽ chặn khi dựng cho tới khi sửa", và dòng `Bước tiếp:` lúc đó là lệnh sửa chữ của cảnh đó (chữ trong ngoặc nhọn là chỗ phải thay), KHÔNG phải lệnh chạy: hỏi người dùng rồi đặt lại chữ trước, chỉ chạy `chay` khi hết `CẢNH BÁO`.
  Cảnh mà mẫu KHÔNG bắt buộc chữ (bảng mẫu: chữ tuỳ chọn) thì để trống là được, không cần lệnh gì. `chu <kq> <cảnh> --bo-chinh` (hoặc `--bo-phu`) chỉ dùng khi mẫu bắt buộc chữ ở cảnh đó mà người dùng cố ý không muốn có chữ.

## Quy tắc xếp clip vào vai (máy làm đúng quy tắc này, không tự lặp clip)

1. Clip lấy theo thứ tự: `--clip a.mp4 b.mp4 ...` hoặc `--danh-sach tep.txt` (mỗi dòng một clip; dòng trống và dòng bắt đầu bằng `#` bỏ qua; clip không có thật thì dừng và nêu số dòng), không có thì theo thứ tự tên tệp. Cách sắp đúng như mã: tên tệp được cắt thành từng đoạn số và đoạn chữ; đoạn số so như số nguyên (`clip-2` đứng trước `clip-10`), đoạn chữ so KHÔNG phân biệt hoa thường (A và a như nhau; chữ có dấu đứng sau chữ không dấu). Ví dụ `quay-ngang.mp4` đứng TRƯỚC `VID_20261110_081502.mp4` vì q đứng trước v. Muốn thứ tự khác thì dùng `--danh-sach` hoặc `--clip`.
2. `--gan vai=clip` chỉ định clip cho một vai (ví dụ `--gan ket=06.mp4`); vai đó luôn được giữ.
3. Vừa đủ: clip thứ k vào vai thứ k theo thứ tự vai trong mẫu.
4. THIẾU clip: bỏ trước vai có số ưu tiên lớn nhất (ít quan trọng nhất); cảnh mở và cảnh kết bỏ sau cùng. Máy ghi "THIẾU CLIP: đã bỏ vai ...". Dưới mức tối thiểu của mẫu thì DỪNG (mã 3), nêu cách xử lý.
5. THỪA clip: các vai cho phép thêm cảnh (ví dụ Điểm nổi bật) nhận thêm theo thứ tự vai; hết chỗ thì clip thừa KHÔNG được dùng và được liệt kê tên.
6. Đoạn cắt: lấy từ giây 0 đến hết độ dài tối đa gợi ý của vai (clip ngắn hơn thì dùng cả clip). Đoạn hay nằm chỗ khác thì dùng `cat`.

## 5 mẫu kế hoạch (xem chi tiết: `chuoi.py mau <mã>`)

| Mã | Dùng cho | Cảnh (theo thứ tự) | Nhạc |
|---|---|---|---|
| `gioi-thieu-san-pham` | giới thiệu một sản phẩm, 15 đến 28 giây | mở, điểm nổi bật (thêm được 3), dùng thật, chi tiết, chốt | nền 0,15 |
| `meo-nhanh` | một mẹo, 14 đến 26 giây | hook, vấn đề, bước làm (thêm được 3), kết quả, kết | nhỏ 0,08 |
| `ke-chuyen` | kể chuyện có đầu có cuối, 28 đến 45 giây | mở, bối cảnh, sự cố, diễn biến (thêm được 3), cao trào, bài học | rất nhỏ 0,05 |
| `tuyen-dung` | tìm người, 24 đến 40 giây, nhiều chữ phụ | vị trí, nơi làm, việc phải làm (thêm được 2), quyền lợi, yêu cầu, ứng tuyển | không nhạc |
| `truoc-sau` | so sánh thay đổi, 12 đến 22 giây, ít cảnh nhất | trước, quá trình (tuỳ chọn), sau, chốt | nền 0,12 |

Mẫu là khung phiếu: số cảnh, vai từng cảnh, độ dài gợi ý, chữ chính và chữ phụ bắt buộc hay tuỳ chọn, nhạc. Mẫu để TRỐNG chữ nội dung, chỉ có gợi ý "viết gì ở đây". **Vị trí chữ do máy dựng đặt, người dùng không đổi được:** chữ chính màu vàng có tâm ở 20 phần trăm chiều cao khung, chữ phụ màu trắng ở 30 phần trăm (nửa trên, tránh vùng nút bấm của ứng dụng). Khi chữ chính cao 2 dòng chạm chữ phụ thì chữ phụ tự đẩy xuống (nếu không đẩy thì hai hộp chữ chạm nhau). Mẫu khác nhau ở cảnh nào có chữ nào, chữ nào bắt buộc, và độ dài.

## Lệnh sửa phiếu nháp (đều in `Bước tiếp:`; thêm `--thu` để xem trước, không ghi)

| Việc | Lệnh |
|---|---|
| Đặt chữ | `chuoi.py chu <kq> <cảnh> --chinh "..." --phu "..."` (cảnh = số, mã vai hoặc tên clip) |
| Cảnh không có chữ | `chuoi.py chu <kq> <cảnh> --bo-chinh` (hoặc `--bo-phu`) |
| Chiều xoay | `chuoi.py xoay <kq> <cảnh hoặc tên clip> khong|trai|phai|180` |
| Đổi chỗ clip hai cảnh | `chuoi.py doi-cho <kq> <cảnh A> <cảnh B>` |
| Bỏ một cảnh | `chuoi.py bo-canh <kq> <cảnh>` |
| Đặt clip khác vào cảnh | `chuoi.py doi-clip <kq> <cảnh> <tên clip>` |
| Đổi đoạn cắt | `chuoi.py cat <kq> <cảnh> --tu 1 --den 4` |
| Nhạc, phụ đề, font | `chuoi.py tuy-chon <kq> --nhac f.m4a --am-luong 0.1 --phu-de loi.srt --font f.ttf` (bỏ: `--khong-nhac`, `--khong-phu-de`) |
| Xác nhận đã nhìn | `chuoi.py xac-nhan <kq> --thu-tu --xoay-dung-het` |
| Xem đang ở bước nào | `chuoi.py trang-thai <kq>` |
| Kiểm lại bản đã dựng | `chuoi.py kiem <kq>` |

`<kq>` là thư mục `--ra` của lệnh `chay`. Sửa xong, phiếu đổi nên lần `chay` kế tiếp dựng lại; không đổi gì thì máy giữ nguyên video và không dựng lại.

## Mã thoát

0 xong (cũng là mã của `--thu` và của các lệnh sửa); 1 lỗi thật (dựng lỗi, quá hạn, kiểm CHƯA ĐẠT, có clip không đọc được); 2 sai tham số hoặc thiếu đầu vào (không thấy thư mục, thiếu ffmpeg, chưa chọn mẫu, đang có lệnh `chay` khác trong thư mục kết quả, lệnh sửa phiếu khác đang giữ khoá quá 30 giây); 3 DỪNG Ở CỔNG, không phải lỗi.

## Máy kiểm bản xuất những gì

Có tệp và ảnh xem nhanh; khung 1080x1920, H.264, yuv420p, 30 khung/giây, có đường tiếng; độ dài khớp tổng các cảnh; không có khung đen từ 0,8 giây (nêu cảnh nào); không mất tiếng (và cảnh báo đoạn im dài bất thường trong cảnh có tiếng); chữ chính và chữ phụ có hiện trong khung giữa mỗi cảnh và không tràn mép. Mỗi dòng nêu tên cảnh và tên clip kèm lỗi ngắn.
Cách kiểm chữ: (1) "tràn mép" tính từ hình học thật: bề rộng dòng chữ đo bằng đúng font và đúng cỡ máy dựng dùng, so với bề rộng khung; (2) "chữ có hiện" so khung hình thật với hình chữ máy dựng đã vẽ, đúng vị trí: các điểm tô phải đúng màu chữ VÀ các điểm viền phải tối. Nền vàng, cam, trắng không làm sai vì viền đen chỉ có khi chữ thật sự có mặt. Chữ mất hoặc chữ tràn thì ghi CHƯA ĐẠT kèm số đo.
Khi máy KHÔNG so được chắc (khung hình khác cỡ, chữ quá nhỏ, chỉ khớp một phần), dòng in là `CẢNH BÁO  Chữ lên hình: KHÔNG CHẮC, cần mắt`: đây KHÔNG tính CHƯA ĐẠT và không đổi mã thoát thành lỗi. Khi thấy dòng này: mở ảnh xem nhanh, nhìn chữ tận mắt, nói thật điều thấy; đừng sửa phiếu theo dòng đó.
Máy KHÔNG kiểm được: hình có đúng chủ đề, chữ có đúng nghĩa, chữ có đọc rõ trên nền cụ thể không (cần mắt), chiều xoay (do người xác nhận). Luôn mở ảnh xem nhanh.

## Nhạc, phụ đề, lời nói

- `--nhac f.m4a` (hoặc mp3, wav); máy tự trộn nhỏ tiếng dưới tiếng gốc, mờ dần cuối. Mẫu nào gợi ý "có nhạc" mà chưa đưa `--nhac` thì máy ghi chú và dựng không nhạc. Mẫu `tuyen-dung` gợi ý không nhạc.
- **Clip câm** (quay màn hình, clip tắt tiếng): clip không có đường tiếng được thay bằng tiếng lặng, video ra vẫn có đường tiếng AAC. Nếu MỌI clip đều câm và không có nhạc thì video ra không có tiếng (lặng), máy bỏ qua bước chuẩn hoá âm lượng, và khối kết quả ghi "video không có tiếng (mọi clip đều câm, không có nhạc)": báo người dùng điều này, muốn có tiếng thì thêm nhạc (`tuy-chon <kq> --nhac f.m4a`). Kiểm bản xuất không coi đó là mất tiếng khi phiếu không có nguồn tiếng nào; nhưng clip CÓ tiếng mà video ra câm thì vẫn bị bắt (CHƯA ĐẠT).
- `--phu-de loi.srt` đốt phụ đề vào hình (phụ đề nằm khoảng 74 phần trăm chiều cao). Chưa có `.srt` thì nghe ra chữ bằng Whisper theo bước 3 của phần dựng tay ở dưới; đọc lại bằng mắt trước khi dùng.
- Skill không kèm nhạc, font, giọng đọc nào. Giọng đọc hay nhạc của bên thứ ba: dùng đúng quyền của bạn.

## Lưu ý

- Bộ kiểm `kiem/kiem.py` có 23 phép (mã P0 đến P18, L1, L2, H1), dựng video thật từ clip mẫu. Kết quả: 23 ĐẠT trên Mac (bằng Python thường và bằng Python của môi trường ảo) và 23 ĐẠT trên Windows. Đã thử: chạy chuỗi một lệnh tới cổng; qua cổng bằng lệnh rồi chạy đúng dòng `Bước tiếp:`; chạy lại làm tiếp (kể cả khi bị cắt vì quá hạn); 5 mẫu dựng ra video; xếp clip (thứ tự tệp, danh sách, `--gan`, thiếu, thừa); chữ giữ chỗ và chữ quá 2 dòng bị chặn, chữ chính 2 dòng kèm chữ phụ dựng được và không chồng (đo bằng hộp chữ và bằng điểm ảnh); kiểm chữ trên nền vàng, cam, trắng không báo nhầm và bắt được chữ mất, chữ tràn; 6 lệnh `chu` chạy song song không mất sửa nào; clip câm ra video có đường tiếng lặng, còn mất tiếng thật vẫn bị bắt; `chu` còn CẢNH BÁO thì `Bước tiếp:` là lệnh sửa chữ; chiều xoay (đặt đúng thì hình đứng thẳng, đặt sai thì lệch); lệnh sửa; kiểm bản xuất bắt lỗi cài sẵn; quét bỏ qua thư mục kết quả; xem trước ở mọi trạng thái; tên có dấu và dấu cách; clip hỏng. Dòng `Bước tiếp:` trên Windows dạng `& "...\python.exe" "...\chuoi.py" ...` đã chạy nguyên văn trong PowerShell.
- Dữ liệu mẫu trong `vi-du/` là clip tổng hợp (màu, vạch chạy), nhạc tổng hợp bằng sóng sin, một giọng đọc máy Piper (ghi nguồn ở `vi-du/NGUON-GIONG.txt`). Không người thật nào.
- CHƯA thử: clip dài quay thật từ điện thoại (nhiều phút, 4K, 10-bit quay phẳng); video trên 60 giây; nền có hoa văn rất dày trùng đúng màu chữ và màu viền (chưa biết máy phản ứng ra sao, luôn mở ảnh xem nhanh); hai máy cùng chạy `chay` trên một thư mục kết quả chia sẻ qua mạng. Trên một máy, hai lệnh `chay` cùng một thư mục kết quả không chạy chồng nhau: lệnh sau bị từ chối (mã 2, nói PID của lệnh đang chạy; tệp khoá `khoa-chay.json` của tiến trình đã chết thì máy tự bỏ qua).
- Mức "ưu tiên", độ dài và nhạc của 5 mẫu là gợi ý theo kinh nghiệm dựng video ngắn, chưa đo hiệu quả trên nền tảng nào. Sửa mẫu ở `<skill>/mau/*.json` được (giữ đúng khung).
- Mỗi lúc chỉ một ffmpeg (máy tự chạy tuần tự). Nếu máy của bạn đang chạy ffmpeg khác nặng, bước dựng có thể chậm: tăng `--han`.
- Video có hình hoặc giọng do AI tạo ra thì bật nhãn nội dung AI theo yêu cầu của nền tảng khi đăng.

---

# Phần dựng tay từng bước (dùng được riêng)

## Cần cài (một lần)

| Thứ | Để làm gì | Cài |
|---|---|---|
| **ffmpeg** (kèm `ffprobe`) | cắt, ghép, chỉnh màu, trộn nhạc, xuất file | Mac: `brew install ffmpeg` · Windows: `winget install Gyan.FFmpeg` · Linux: `apt install ffmpeg` |
| **Python 3.10+** | chạy script dựng | python.org |
| **Pillow** | vẽ chữ và phụ đề thành ảnh PNG | `pip install pillow` |
| Font có đủ dấu tiếng Việt | chữ lên hình | Be Vietnam Pro hoặc Noto Sans (Google Fonts, miễn phí) |
| *(tuỳ chọn)* Whisper | nghe clip ra chữ, tạo phụ đề | `pip install faster-whisper` hoặc `pip install openai-whisper` |
| *(tuỳ chọn)* edge-tts | giọng đọc tiếng Việt miễn phí | `pip install edge-tts` |

Cài thư viện Python của skill: `pip install -r yeu-cau.txt` (chạy trong thư mục skill). Mac báo "externally-managed-environment" thì tạo môi trường riêng `~/skill-venv`, cài vào đó và gõ `~/skill-venv/bin/python` thay cho `python3`.

Kiểm: gõ `ffmpeg -version` và `python3 -c "import PIL"`; cả hai không báo lỗi là đủ.

Skill này kèm sẵn một "máy dựng mini": `scripts/dung.py`. Nó đọc một **phiếu** JSON (danh sách cảnh, chữ, nhạc, phụ đề)
rồi dựng ra video 1080×1920. Nó **không** cần ffmpeg có `drawtext` hay `libass` — chữ được vẽ bằng Pillow rồi chồng lên,
nên chạy được trên mọi bản ffmpeg. Muốn làm gì ngoài khả năng của nó, đọc mục "Khi cần tự viết script" bên dưới.

## Chia việc: máy làm phần ĐO ĐƯỢC, người (và AI) làm phần CẦN MẮT

Máy đo được: clip mờ, rung, tối, cháy, quá ngắn, hình đứng im, có tiếng nói hay không, độ sáng, nhịp cắt.

Máy **không** làm được, phải nhìn: chiều xoay clip, chữ viết gì, clip nào lạc đề, cảnh nào nên mở, cảnh nào nên chốt.
Đừng đoán bừa mấy thứ này — trích lưới khung hình ra rồi ĐỌC bằng công cụ đọc ảnh.

## Bảy bước

1. **Nhìn nguyên liệu trước.** Mỗi clip một dải khung hình (1 khung/giây, 6 ô một hàng), rồi đọc ảnh:
   ```bash
   ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,duration -of csv=p=0 clip.mp4
   ffmpeg -y -i clip.mp4 -vf "fps=1,scale=240:-2,tile=6x4" -frames:v 1 xem-clip.jpg
   ```
   Ghi lại: clip nào nghiêng, clip nào lạc đề, sản phẩm/chủ đề là gì. Lấy một khung đúng mốc giây cần soi:
   `ffmpeg -y -ss 12.5 -i clip.mp4 -frames:v 1 -q:v 2 khung.jpg`

2. **Tách nhóm nếu một thư mục có nhiều kịch bản.** Một buổi quay thường chứa hai ba video khác nhau. Xếp clip
   theo chủ đề sau khi xem lưới, đặt tên rõ (`01-mo-dau.mp4`, `02-chi-tiet.mp4`…).

3. **Có kịch bản thì dùng; không có thì suy từ tiếng nói.** Có lời thoại trong clip thì nghe ra chữ:
   ```bash
   whisper clip.mp4 --model small --language vi --output_format srt     # openai-whisper; faster-whisper dùng cú pháp Python
   ```
   (Cú pháp Whisper đổi theo phiên bản — xem `whisper --help` của bản bạn cài.) Đọc lại bản chữ bằng mắt, sửa tên riêng
   và số liệu, rồi dùng làm phụ đề hoặc làm lời kể.

4. **Viết phiếu.** Sao chép khung dưới thành `phieu.json`, đặt `xoay` cho đúng (`khong`/`trai`/`phai`/`180`), điền
   `chu_chinh` và `chu_phu` cho từng cảnh — chữ phải khớp đúng hình của cảnh đó. Cảnh mở và cảnh chốt nên là cảnh toàn.
   ```json
   {
     "ra": "ket-qua/video.mp4",
     "khung": [1080, 1920], "fps": 30,
     "font": "/duong/dan/BeVietnamPro-Bold.ttf",
     "kieu_nen": "mo",
     "chinh_mau": {"sang": 0.0, "tuong_phan": 1.05, "dam_mau": 1.1},
     "nhac": {"file": "nhac.mp3", "am_luong": 0.15},
     "phu_de": "loi.srt",
     "canh": [
       {"file": "01-mo-dau.mp4", "tu": 0, "den": 5, "chu_chinh": "TÊN SẢN PHẨM", "chu_phu": "Điểm nổi bật nhất"},
       {"file": "02-chi-tiet.mp4", "tu": 2, "den": 5, "xoay": "trai"},
       {"file": "03-chot.mp4", "chu_chinh": "GIÁ / LỜI KÊU GỌI", "giu_tieng": false}
     ]
   }
   ```
   Mọi khoá trừ `ra` và `canh` đều tuỳ chọn. Đường dẫn trong phiếu tính từ thư mục chứa file phiếu.

5. **Kiểm font rồi dựng.**
   ```bash
   python3 scripts/dung.py phieu.json --thu-font     # vẽ thu-font.png: mở ra xem chữ Ờ Ở Ặ Ỗ có đủ dấu không
   python3 scripts/dung.py phieu.json                # dựng cả video
   ```
   Kết quả: `ket-qua/video.mp4` và ảnh `ket-qua/video-xem.jpg` (6 khung hình để soát). Từng cảnh đã xử lý nằm ở
   `.tam-dung/canhNN.mp4` — muốn sửa tay tiếp trong CapCut / DaVinci / Premiere thì kéo các file này vào phần mềm.

6. **Nhìn thành phẩm.** **Đọc từng khung trong ảnh xem nhanh**, rồi mở video xem thật. Kiểm: chữ có tràn mép không,
   có che sản phẩm không, sản phẩm có rơi xuống một phần tư dưới không (chỗ đó thường bị nút và biểu tượng của ứng dụng
   che), màu có bệt không, có chỗ giật hay mất tiếng không.

7. **Sai thì sửa phiếu rồi dựng lại cảnh đó:** `python3 scripts/dung.py phieu.json --canh 3` (đếm từ 1; các cảnh khác
   giữ nguyên). Tối đa 2 vòng sửa; vòng ba vẫn sai thì dừng, báo người dùng đang vướng gì.

## Các lệnh ffmpeg lẻ (đã chạy thử)

Dùng khi bạn muốn làm tay một bước, hoặc khi AI cần tự viết script.

```bash
# Cắt một đoạn (đặt -ss TRƯỚC -i cho nhanh), nén lại cho chuẩn
ffmpeg -ss 3 -t 5 -i vao.mp4 -c:v libx264 -crf 19 -preset fast -c:a aac out.mp4

# Chuẩn hoá một clip thành 1080x1920: clip nằm giữa, nền là chính nó làm mờ (không cắt mất hình)
ffmpeg -i vao.mp4 -filter_complex "[0:v]split=2[bg][fg];[bg]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:5[b];[fg]scale=1080:1920:force_original_aspect_ratio=decrease[f];[b][f]overlay=(W-w)/2:(H-h)/2,fps=30,format=yuv420p[v]" -map "[v]" -map "0:a?" -c:v libx264 -crf 20 -c:a aac -ar 48000 -ac 2 chuan.mp4

# Clip câm mà cần ghép cùng clip có tiếng: thêm đường tiếng im lặng
ffmpeg -i cam.mp4 -f lavfi -i anullsrc=r=48000:cl=stereo -shortest -c:v copy -c:a aac cam-co-tieng.mp4

# Ghép nhiều clip ĐÃ cùng khung/fps/codec: danh sách rồi copy (không nén lại, rất nhanh)
printf "file 'c1.mp4'\nfile 'c2.mp4'\n" > ds.txt
ffmpeg -f concat -safe 0 -i ds.txt -c copy ghep.mp4

# Chữ lên hình (ảnh PNG trong suốt, hiện từ giây 0 tới giây 3, giữa ngang, cao 20%)
ffmpeg -i vao.mp4 -i chu.png -filter_complex "[0][1]overlay=(W-w)/2:H*0.20-h/2:enable='between(t,0,3)'" -c:a copy ra.mp4

# Chỉnh màu nhẹ (sáng -1..1, tương phản 1 = giữ nguyên, đậm màu 1 = giữ nguyên)
ffmpeg -i vao.mp4 -vf "eq=brightness=0.03:contrast=1.08:saturation=1.15" -c:a copy ra.mp4

# Trộn nhạc nền nhỏ tiếng dưới tiếng gốc, lặp nhạc cho đủ dài, mờ dần cuối, chuẩn hoá âm lượng
ffmpeg -i video.mp4 -stream_loop -1 -i nhac.mp3 -filter_complex "[1:a]volume=0.15,atrim=0:40,afade=t=out:st=38:d=2[m];[0:a][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]" -map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -t 40 ra.mp4

# Xuất chuẩn đăng mạng (H.264 + AAC, mở nhanh)
ffmpeg -i vao.mp4 -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart ra.mp4

# Đo
ffmpeg -i clip.mp4 -af silencedetect=noise=-35dB:d=0.5 -f null -     # chỗ im lặng (xem dòng silence_start)
ffmpeg -i clip.mp4 -vf "scdet=t=10" -f null -                         # chỗ đổi cảnh
ffmpeg -i clip.mp4 -af volumedetect -f null -                         # âm lượng trung bình/đỉnh
```

**Phụ đề:** có hai đường. (1) Ffmpeg của bạn có bộ lọc `subtitles` (kiểm: `ffmpeg -filters | grep subtitles`) thì
`ffmpeg -i vao.mp4 -vf "subtitles=loi.srt:force_style='FontName=Be Vietnam Pro,FontSize=14,Outline=2'" ra.mp4`.
(2) Không có (bản ffmpeg tải qua Homebrew thường thiếu) thì dùng `scripts/dung.py` với khoá `"phu_de": "loi.srt"` —
mỗi câu được vẽ thành ảnh rồi chồng đúng giờ, chạy trên mọi máy.

## Khi cần tự viết script (AI đọc kỹ phần này)

Phiếu và `dung.py` lo được 90% việc. Khi yêu cầu vượt ra ngoài (làm hiệu ứng chuyển cảnh, thêm logo góc, chữ chạy,
nhiều bản xuất từ một nguồn…), AI **tự viết thêm script Python ngắn** theo đúng nếp này:

1. **Mỗi cảnh xử lý riêng ra một file trung gian có cùng thông số** (cùng khung, fps, codec, âm thanh 48 kHz stereo),
   rồi ghép bằng `concat ... -c copy`. Lỗi một cảnh thì dựng lại đúng cảnh đó, không dựng lại cả video.
2. **Gọi ffmpeg bằng `subprocess.run([...], capture_output=True)` với danh sách tham số**, không ghép chuỗi lệnh
   (đường dẫn có dấu cách và tiếng Việt sẽ hỏng). Đọc `stderr` khi lỗi và in ra phần cuối.
3. **Chữ lên hình = Pillow vẽ PNG trong suốt + `overlay`.** Chữ có viền (`stroke_width`) để đọc được trên mọi nền;
   chừa thêm khoảng trống phía trên PNG vì dấu chồng của tiếng Việt (Ồ, Ổ, Ặ) dễ bị cắt.
4. **Mọi thông số nằm trong file phiếu JSON**, không viết cứng trong mã — để người dùng sửa phiếu chứ không sửa mã.
5. **Luôn trích khung thành phẩm ra ảnh và ĐỌC** trước khi báo xong.
6. Không dùng `drawtext`/`subtitles` mà không kiểm `ffmpeg -filters` trước: nhiều bản ffmpeg không có.
7. Thêm tính năng mới vào bản sao của `dung.py`, đừng sửa đè bản gốc khi chưa chạy thử trên clip ngắn.

## Luật nhịp và chữ (kinh nghiệm từ nhiều video ngắn đã đăng; chỉnh theo thực tế của bạn)

- **Nhịp**: mở dài → thân nhanh → chốt dài. Bản dọc không lời: mở ~5 giây · thân ~3 giây mỗi cảnh · chốt ~7 giây · tổng ~40 giây.
  Bản dọc có lời: mở ~8 · thân ~3 · chốt ~12 · tổng ~45 giây. Bản ngang có lời dài hơn (~100 giây).
- **Ba kiểu chữ, không phải một**: chữ vàng đậm hai tầng ở nửa trên (đặc điểm chính) · chữ trắng mảnh to căn giữa ở
  khoảng 22% chiều cao (con số, kích thước) · thẻ chốt giá/lời kêu gọi ở khoảng 20% chiều cao.
- **Chữ chính rộng khoảng 45–70% chiều ngang khung**, xuống tối đa hai dòng.
- **Chữ quan trọng đặt nửa trên**; một phần tư dưới thường bị nút và biểu tượng của ứng dụng che.
- **Chỉnh màu**: đo từng clip rồi chỉnh, đừng đặt một công thức cho tất cả. Nguồn 8-bit thường phải rút màu xuống,
  nguồn 10-bit quay phẳng (log) phải đẩy màu lên — hai hướng ngược nhau.
- **Quay lại nhiều lần thì lấy lần cuối**; lần cuối hỏng thì lùi về lần sạch gần nhất.
- **Lỗi dính quá nửa số clip trong thư mục là phong cách, không phải lỗi** (video cận cảnh, mảng phẳng chính là nội dung).
- **Clip tiếng to mà hình đứng im** là clip thu lời đọc — không lấy làm hình.
- **Không cắt cúp nguồn ngang sang khung dọc.** Để `kieu_nen: "mo"`. Clip quay bằng cách xoay máy dọc thì đặt `xoay`.

## Đừng làm

- Đừng báo xong khi chưa nhìn khung hình thành phẩm.
- Đừng viết chữ theo thứ tự mà không nhìn hình. Đã sai thật: gán "CHÂN GỖ TIỆN" lên cảnh không thấy chân,
  "LƯNG CAO" lên cảnh gối tựa.
- Đừng tin mốc giây gán sẵn là đúng cảnh, kể cả mốc đã "sửa" trước đó. Kịch bản cắt từ video dài hay tái dùng nhầm
  đoạn mở đầu (giây 0–10 thường là sảnh/cửa ra vào) hoặc một đoạn hội thoại chung chung cho nhiều câu khác nhau.
  Trước khi chốt câu + mốc giây, **trích khung hình thật tại đúng mốc giây đó rồi nhìn**.
- Đừng ép mốc giây có sẵn cho khớp câu thoại đã viết khi không có cảnh thật khớp. Quét rộng đoạn video gốc quanh
  đúng chỗ đó (mỗi 8–15 giây một khung, ghép lưới ảnh rồi đọc) để tìm cảnh thật. Không có thì viết lại câu theo đúng
  cái đang thấy — đừng giữ câu bịa chỉ vì nghe hay.
- Đừng dùng nhạc, hình, clip của người khác khi chưa có quyền; nhạc nền nên lấy từ thư viện cho phép dùng thương mại.

## Chỗ hay vướng

- *"Chữ ra ô vuông hoặc mất dấu"* → font thiếu dấu tiếng Việt. Dùng Be Vietnam Pro / Noto Sans, chạy `--thu-font` để xem.
  Một số font hệ thống (kiểu Arial Black) thiếu dấu và vẽ ô vuông mà không báo lỗi.
- *Nguồn 10-bit (quay log)* → mọi chỗ đọc hình phải có `format=yuv420p`; ghi JPEG thì thêm `-pix_fmt yuvj420p`.
- *Clip điện thoại bị nằm ngang dù quay dọc* → thông tin xoay nằm trong file; ffmpeg tự xoay khi nén lại, nhưng nếu
  vẫn lệch thì đặt `xoay` trong phiếu sau khi nhìn lưới khung hình.
- *Hai clip khác fps hoặc khác tần số âm thanh ghép bị lệch tiếng* → chuẩn hoá từng clip về cùng fps và 48 kHz trước
  khi ghép (`dung.py` đã làm).
- Whisper **bịa chữ khi clip câm** (hay ra câu kiểu "Hãy đăng ký kênh…"). Chỉ nghe clip có tiếng: kiểm bằng
  `silencedetect` hoặc `volumedetect` trước; lọc những câu bịa quen thuộc ra khỏi kết quả.
- *Giọng đọc máy báo lỗi kết nối* → dịch vụ giọng chập chờn, chờ rồi chạy lại.

## Lưu ý khi dựng tay
- Chỉ dựng từ clip, hình, nhạc của bạn hoặc bạn được phép dùng. Skill không kèm nhạc, font hay clip nào.
- Skill này chỉ dựng và xuất file; không đăng lên mạng xã hội, không điều khiển trình duyệt. Muốn dựng rồi đăng thì dùng skill `video-edit-and-post` (có cảnh báo riêng về tự động hoá giao diện web).
- Whisper và edge-tts là tuỳ chọn; edge-tts gọi dịch vụ giọng qua mạng, có thể chập chờn hoặc đổi điều khoản.
- Video có hình hoặc giọng do AI tạo ra thì bật nhãn nội dung AI theo yêu cầu của nền tảng khi đăng.
- Máy dựng `scripts/dung.py` đã chạy thật trên Mac và Windows; xem mục "Lưu ý" ở đầu tệp.
