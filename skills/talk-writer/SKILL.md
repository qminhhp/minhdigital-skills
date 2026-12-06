---
name: talk-writer
description: "Soạn bài thuyết trình, bài nói sân khấu, workshop, bài giảng, buổi đào tạo bằng tiếng Việt theo hộp đồ nghề 52 kỹ thuật có tên (sợi chỉ xuyên suốt, vòng mở, quy tắc ba, gọi lại, 4C, 90/20/8, Presentation Zen…); có máy chấm bài và trang đọc HTML; xuất mỗi slide thành ảnh PNG 1920x1080 chữ to có dấu, đặt trên ảnh nền của bạn hoặc nền màu trơn; dựng video tập nói 16:9 (slide + giọng đọc + câu phải thuộc + đồng hồ phút); ba bộ bài mẫu đầy đủ (workshop 60 phút, giới thiệu 5 phút, đào tạo nội bộ 30 phút). Dùng khi người dùng nói: soạn bài thuyết trình, viết bài nói, bài giảng, kịch bản workshop, slide cho buổi họp/đào tạo, nói sao cho hấp dẫn, chấm giúp bài nói này, sửa bài nói có sẵn, làm ảnh slide từ kịch bản, làm video tập nói, video để tôi tập theo, cho tôi bài mẫu workshop."
---

# Soạn bài nói và bài giảng

SKILL_DIR là thư mục chứa file này. Kết quả ghi vào thư mục làm việc của người dùng, không ghi vào SKILL_DIR. Lệnh `python` không chạy được thì thử `py -3` hoặc `python3`.

## Mỗi bài một thư mục riêng
Mỗi bài nói nằm trong thư mục riêng `bai-noi/<tên-bài>/` (trong thư mục làm việc của người dùng, KHÔNG phải trong SKILL_DIR; `chep_mau.py` chạy khi đang đứng trong SKILL_DIR tự chuyển về `~/bai-noi/`), ví dụ `bai-noi/gioi-thieu-5/` và `bai-noi/workshop-60/`. Trong đó có `noidung.py` (kịch bản) và mọi thứ sinh ra từ nó:
```
bai-noi/
  gioi-thieu-5/
    noidung.py          kịch bản (người dùng sửa)
    bai-noi.html        trang đọc (xem_bai.py)
    anh/                ảnh nền người dùng đặt: <khoá>.png|jpg
    slide/              ảnh slide, mo-ta-hinh.md, bo-cuc.json (tao_slide_anh.py)
    tap-noi/            video, bao-cao-video.json, giong/<id phần>.mp3 (dung_tap_noi.py)
  workshop-60/
    noidung.py ...      (cùng cấu trúc)
```
Mọi lệnh nhận đường dẫn tới `noidung.py` của bài và ghi kết quả cạnh tệp đó, nên nhiều bài không đè lên nhau. Người dùng nói "bài giới thiệu", "bài workshop" thì hỏi hoặc suy ra thư mục bài đang nói tới. Tuyệt đối không dùng chung một `slide/` hay `tap-noi/` cho hai bài.

## Cài đặt
- Python 3.10 trở lên. Mac `python3`, Windows `python` hoặc `py -3`.
- Phần cơ bản (soạn, chấm, trang đọc): chỉ cần thư viện chuẩn.
- Phần slide ảnh, video tập nói cần thêm (ghi trong `yeu-cau.txt`):
  - `pillow` (slide ảnh, video) và `edge-tts` (giọng đọc máy, chỉ khi không tự đưa tệp giọng): `python3 -m pip install -r yeu-cau.txt` (Windows: `py -3 -m pip install -r yeu-cau.txt`). Mac có Python không cho cài gói thẳng ("externally-managed") thì dùng môi trường riêng tên đúng `~/skill-venv`: `python3 -m venv ~/skill-venv` rồi `~/skill-venv/bin/python -m pip install -r SKILL_DIR/yeu-cau.txt`, và chạy mọi lệnh bằng `~/skill-venv/bin/python` thay cho `python3`. Nếu `~/skill-venv` đã có sẵn (do skill khác tạo) thì vẫn phải cài thêm gói của skill này vào đó bằng đúng lệnh `~/skill-venv/bin/python -m pip install -r SKILL_DIR/yeu-cau.txt`.
  - `ffmpeg` và `ffprobe` (video): Mac `brew install ffmpeg`; Windows `winget install Gyan.FFmpeg` rồi mở lại cửa sổ lệnh. Không tìm thấy trong PATH thì đặt biến môi trường `FFMPEG` và `FFPROBE` trỏ tới file chạy.
  - Phông chữ có dấu tiếng Việt: tự tìm trên máy (Arial, Tahoma, Segoe UI...). Không có thì tải Be Vietnam Pro hoặc Noto Sans và chỉ bằng `--font`.
- Cài skill bằng cách chép thư mục skill vào `~/.claude/skills/`. Nơi cài mặc định là `~/.claude/skills/talk-writer` (Windows `%USERPROFILE%\.claude\skills\talk-writer`), nhưng skill có thể nằm chỗ khác (ví dụ trong thư mục dự án). Khi chạy lệnh LUÔN dùng SKILL_DIR là thư mục chứa SKILL.md đang đọc, không tự đoán `~/.claude/skills`.

## Ví dụ câu gõ
- "Soạn giúp tôi bài thuyết trình 15 phút về an toàn lao động."
- "Chấm giúp bài nói này, chỗ nào dài hoặc thiếu nhịp tương tác?"
- "Làm ảnh slide từ kịch bản này." / "Dựng video tập nói cho bài này."
- "Cho tôi bài mẫu workshop 60 phút để sửa."

## Luật bắt buộc
1. Thiếu thông tin thì hỏi (mục 0). Không tự bịa chuyện của người nói, con số, năm, thâm niên, kết quả. Chỗ nào chưa có thì để khối `fill`.
2. Không được báo "xong" khi chưa chạy `cham_bai.py`. Dán NGUYÊN VĂN bảng chấm cho người dùng. Dòng cuối `CHƯA ĐẠT` thì sửa kịch bản và chạy lại (tối đa 3 vòng).
3. Mọi khẳng định về công cụ, số liệu, sự kiện: phải có nguồn hoặc đã tự kiểm. Không chắc thì bỏ câu đó hoặc đưa vào `fill` cho người nói tự kiểm.
4. Không sửa file gốc của người dùng, không gửi file đi đâu.
5. Các tính năng slide ảnh, video, bộ mẫu không tự gọi dịch vụ vẽ ảnh nào. Giọng đọc máy là tính năng duy nhất gọi mạng, và chỉ khi không có tệp giọng sẵn.

## 0. Hỏi trước khi viết (đủ thì thôi, không hỏi lại thứ đã biết)
- Ai nghe, bao nhiêu người, họ đã biết gì rồi.
- Mục đích: **thuyết trình** (truyền cảm hứng, đổi niềm tin) hay **bài giảng** (người học làm được việc gì sau buổi).
- Thời lượng, nơi nói, có máy chiếu và wifi không.
- Người nói tự viết chuyện thật của mình, hay để trống cho họ điền sau.
- Sau buổi, người nghe nên nhớ đúng một câu nào, làm đúng một việc nào.

## 1. Chọn chế độ

| | Thuyết trình | Bài giảng / workshop |
|---|---|---|
| Khung | Sợi chỉ xuyên suốt + 3 phần + vòng mở/đóng | 4C (Kết nối → Khái niệm → Thực hành cụ thể → Kết luận) |
| Nhịp tương tác | ≤10′ một lần (giơ tay, đoán, câu hỏi) | **≤8′ một lần** (90/20/8): đổi hoạt động mỗi ~20′ |
| Bằng chứng | 1 chuyện thật có chi tiết mỗi phần | Làm mẫu → cùng làm → tự làm; cho đoán trước rồi mới nói đáp án |
| Kết | Khẩu quyết + gọi lại đồ vật mở đầu + 1 việc làm ngay | Người học tự nhớ lại (retrieval) + việc làm ngay tối nay |

## 2. Hộp đồ nghề (đọc trước khi viết)
- `tham-khao/do-nghe-1.md`: cấu trúc, mở bài và giữ chân, kể chuyện, ngôn từ (kỹ thuật 1–27).
- `tham-khao/do-nghe-2.md`: thuyết phục, giọng và sân khấu, bài giảng, slide, luyện tập (28–52).
- Mỗi kỹ thuật có: là gì, khi nào dùng, hai ví dụ tiếng Việt.

**Luật:** mỗi phần trong kịch bản phải ghi cột `techs` = tên kỹ thuật đã dùng (đúng tên trong hộp đồ nghề) và dùng ở câu nào. Không dùng kỹ thuật để trang trí; mỗi kỹ thuật phải phục vụ sợi chỉ xuyên suốt.

## 3. Viết kịch bản
1. Tạo thư mục bài `bai-noi/<tên-bài>/` và chép mẫu vào: `SKILL_DIR/may/noidung-mau.py` thành `bai-noi/<tên-bài>/noidung.py` (không ghi đè nếu đã có). Muốn bắt đầu từ một bài đầy đủ thì dùng bộ mẫu (mục P3), mặc định chép vào `bai-noi/<tên mẫu>/`. Định dạng kịch bản ghi ngay đầu file mẫu.
2. Viết một câu sợi chỉ xuyên suốt trước, rồi dàn phần (t0/t1/extra), rồi mới viết lời.
3. Câu `hoc` = câu người nói học thuộc nguyên văn (mở bài, chuyển phần, chốt, câu đùa có nhịp). Câu `y` = nói theo ý. Câu ≤25 từ, nói được một hơi.
4. Chuyện thật của người nói: KHÔNG bịa. Để khối `fill` ghi rõ cần chuyện gì, dài bao lâu, cần chi tiết nào.
5. Mọi con số, năm, thâm niên, kết quả thử: hỏi người nói hoặc đối chiếu nguồn trước khi viết.
6. Viết xong, tự đọc to một lượt: câu nào hụt hơi thì cắt đôi, chữ nào sáo rỗng ("trong thời đại ngày nay", "không thể phủ nhận") thì bỏ.

## 4. Chấm trước khi giao
```
python SKILL_DIR/may/cham_bai.py bai-noi/<tên-bài>/noidung.py --che-do thuyet-trinh --phut 15
```
`--che-do` là `thuyet-trinh` hoặc `bai-giang`; `--phut` là thời lượng cả bài.

- Lỗi cứng (phải sửa): vượt thời lượng >10%, mở bài 30 giây yếu, slide không được bật hoặc bật slide không có, bài giảng có khoảng >8′ không tương tác.
- Cảnh báo (xem lại): lệch thời lượng từng phần, slide >7 từ, chưa đóng vòng, không có câu chốt lặp lại, phần ghi <3 kỹ thuật, câu >32 từ.
- Máy chỉ đo được cái đếm được. Tự đọc thêm: sợi chỉ có xuyên suốt không, mỗi chuyện có chi tiết cụ thể không, câu đùa có nhịp dừng không.

## 5. Trang đọc
```
python SKILL_DIR/may/xem_bai.py bai-noi/<tên-bài>/noidung.py
```
Ra `bai-noi/<tên-bài>/bai-noi.html`, bấm đúp để mở bằng trình duyệt (cũng in được). Mỗi phần có phút, số từ, kỹ thuật và lời; câu học thuộc in đậm, chỉ dẫn sân khấu in nghiêng, chỗ người nói phải tự điền tô vàng. Báo cho người dùng đường dẫn file.

## 6. Gợi ý slide
Nguyên tắc chung (chi tiết trong kỹ thuật 47–49):
- Mỗi slide một ý. Chữ to ≤7 từ + một hình. Người nói không đọc lại chữ trên slide.
- Hình không có chữ trong hình; chữ đặt sau để tiếng Việt có dấu luôn đúng (mục P1 làm việc này).
- Với mỗi slide, viết sẵn trong kịch bản: `(khoá, chữ trên slide, mô tả hình)`.
- Phần slide mở đầu nên có một đồ vật cụ thể, để phần kết gọi lại đúng đồ vật đó.
- Muốn file PowerPoint: dùng skill `slide-decks` (nếu đã cài). Chữ slide lấy từ cột chữ ≤7 từ, lời nói đặt vào ghi chú người trình bày.
- Trước khi dựng slide hay video, cho người nói duyệt lời và vài slide mẫu trước.

## 7. Luyện tập
- Nói to cả bài một lượt, bấm giờ. Lệch quá 10% so với khung thì cắt hoặc thêm `extra`.
- Câu `hoc` phải thuộc đến mức không nhìn giấy. Phần `y` chỉ cần nhớ ý.
- Cuối cùng nhắc người nói: chỗ `fill` chưa điền thì chưa nên lên sân khấu.

---

# Tính năng mở rộng (P1 đến P3)

## P1. Slide ảnh từ kịch bản
**Khi nào dùng:** kịch bản đã qua `cham_bai.py` và người nói muốn có ảnh slide 16:9 để chiếu, chèn vào PowerPoint hay Google Slides, hoặc làm nguyên liệu cho video.

```
python SKILL_DIR/may/tao_slide_anh.py bai-noi/<tên-bài>/noidung.py [--ra bai-noi/<tên-bài>/slide] [--anh bai-noi/<tên-bài>/anh]
       [--bang-mau xanh-dem|rung|tim-dat|cam-dat|xam-than|"#14213d,#1d3557"] [--font duong/dan/phong.ttf]
```
- Đầu vào: cột `slides` của kịch bản (khoá, chữ trên slide, mô tả hình).
- Mỗi slide ra một ảnh PNG 1920x1080: `bai-noi/<tên-bài>/slide/NN-<khoá>.png` (NN là số thứ tự). Chữ to, có dấu, tự xuống dòng, cỡ chữ tự chọn lớn nhất mà vẫn vừa khung. Ngắt dòng ưu tiên chỗ dấu ngăn (`·`, `-`, `–`, `/`, `|`, `,`) và bỏ dấu ngăn ở chỗ ngắt; không dòng nào bắt đầu hoặc kết thúc bằng dấu ngăn; các dòng cân nhau.
- Quá 7 từ: in CẢNH BÁO (vẫn vẽ). Báo cho người dùng rút ngắn.
- Ảnh nền của người dùng: đặt ở `bai-noi/<tên-bài>/anh/<khoá>.png` (hoặc .jpg, .jpeg, .webp). Máy cắt cho vừa khung 16:9, phủ lớp tối, chữ trắng viền đen. Chưa có ảnh: nền màu trơn, mỗi phần của bài một màu trong bảng màu.
- `bai-noi/<tên-bài>/slide/mo-ta-hinh.md`: câu nhờ vẽ ảnh cho từng slide còn thiếu ảnh (ghi sẵn "không có chữ, không logo"). Đưa cho người dùng dán vào công cụ vẽ ảnh họ chọn rồi lưu ảnh vào `bai-noi/<tên-bài>/anh/<khoá>.png`, chạy lại lệnh. Skill KHÔNG gọi dịch vụ vẽ ảnh.
- `bai-noi/<tên-bài>/slide/bo-cuc.json`: số đo từng slide (máy kiểm dùng).
- Phông: tự tìm phông có đủ dấu tiếng Việt (Mac: Arial, Tahoma, Verdana; Windows: Segoe UI, Arial, Tahoma). Không thấy thì lệnh dừng với mã 3 và nói rõ cách xử lý. Đừng thay phông thiếu dấu.
- Bước kiểm (tự chạy ở cuối lệnh, chạy riêng được): `python SKILL_DIR/may/kiem_slide.py bai-noi/<tên-bài>/noidung.py bai-noi/<tên-bài>/slide`. Kiểm: đủ số ảnh, đúng 1920x1080, chữ không tràn vùng an toàn (đo bằng Pillow và bằng điểm ảnh), không dòng nào bắt đầu hoặc kết thúc bằng dấu ngăn, slide nào được bật trong lời dẫn cũng có ảnh. Dán nguyên kết quả cho người dùng. Mã thoát 2 thì sửa chữ slide trong kịch bản rồi chạy lại.
- Đầu ra: thư mục `bai-noi/<tên-bài>/slide/`. Báo đường dẫn.

## P2. Video tập nói
**Khi nào dùng:** người nói muốn xem và nghe bài của mình để tập theo.

```
python SKILL_DIR/may/dung_tap_noi.py bai-noi/<tên-bài>/noidung.py --thu        # xem nhanh: 2 phần đầu có lời
python SKILL_DIR/may/dung_tap_noi.py bai-noi/<tên-bài>/noidung.py              # cả bài
   [--giong bai-noi/<tên-bài>/tap-noi/giong] [--giong-may vi-VN-HoaiMyNeural|vi-VN-NamMinhNeural] [--toc-do -10%]
   [--phut 60] [--slide bai-noi/<tên-bài>/slide] [--ra bai-noi/<tên-bài>/tap-noi] [--giu-tam]
```
- Luôn chạy `--thu` trước và cho người dùng xem, rồi mới dựng cả bài.
- Video 1920x1080, 25 khung/giây. Mỗi phần của kịch bản hiện slide của phần đó (đổi slide đúng chỗ `{s:khoá}`), giọng đọc đọc mọi câu `say` (không đọc chỉ dẫn sân khấu và khối `fill`: chỗ người nói tự kể), câu `hoc` hiện chữ ở dưới màn hình lúc đọc tới, góc phải trên có đồng hồ "Phút x / tổng" theo khung t0..t1 của kịch bản (`--phut` đổi tổng).
- Cuối lệnh, nếu có khối `fill` bị bỏ qua, lệnh in thêm dòng "Lưu ý: video này dài ... giây ..., còn bài dự kiến N phút theo kịch bản; M khối fill ... chưa có trong video". Nói lại dòng này cho người dùng: video không phải bản đủ thời lượng của cả bài.
- **Video chỉ có phần lời đã viết.** Chỗ người nói tự kể (khối `fill`) không có trong video, nên video ngắn hơn bài thật. Lệnh in "Bỏ qua N khối fill (chỗ bạn tự kể): ..." và ghi danh sách vào `bao-cao-video.json`; nhắc người dùng điều này khi giao video.
- Chưa có ảnh slide thì tự tạo (cùng cách với P1, dùng `anh/` cạnh `noidung.py` nếu có).
- Giọng đọc:
  - Mặc định là giọng máy tiếng Việt của thư viện `edge-tts`: **CẦN MẠNG**, gửi lời của kịch bản tới dịch vụ đọc văn bản qua mạng. Báo người dùng điều này trước khi chạy nếu kịch bản có nội dung nhạy cảm. Mỗi phần tự thử lấy giọng 4 lần (`--lan-thu` đổi số lần); vẫn không được thì lệnh dừng với mã thoát 4 và nói rõ: các phần đã có tệp giọng được GIỮ LẠI trong thư mục giọng, chạy lại ĐÚNG lệnh cũ thì chỉ lấy tiếp phần còn thiếu, và đường không cần mạng (tự thu giọng, đặt vào thư mục giọng).
  - Mỗi lần lấy giọng hỏng, lệnh in một dòng "Giọng phần <id>: lần thử 2/4 (lỗi mạng: ...)"; số lần thử từng phần ghi trong `bao-cao-video.json` (`so_lan_thu_giong`, 0 nghĩa là dùng tệp có sẵn). Lấy giọng chậm bất thường (hàng chục giây) là dấu hiệu đang thử lại.
  - **Luật cho trợ lý:** lỗi lấy giọng (mã 4) thì chạy lại đúng lệnh cũ, tối đa 2 lần; vẫn lỗi mới báo người dùng, kèm đường không cần mạng (tệp giọng tự thu).
  - Không cần mạng: người dùng tự thu hoặc tự tạo tệp giọng từng phần, đặt vào `--giong` với tên `<id phần>.mp3` (hoặc .wav, .m4a, .ogg...), `id` là `id="..."` của phần trong kịch bản. Phần nào có tệp thì dùng tệp, không gọi mạng. Giọng máy đã tạo cũng nằm ở thư mục này; thay tệp rồi chạy lại là dùng bản của người dùng.
  - Mốc từng câu (để hiện câu `hoc`, đổi slide, đồng hồ) là ước lượng theo số chữ rồi kéo về chỗ ngắt hơi trong tiếng; có thể lệch vài phần giây.
- ffmpeg: mỗi lúc chỉ một ffmpeg, dựng từng phần rồi nối, mọi lệnh có hạn giờ.
- Đầu ra: `bai-noi/<tên-bài>/tap-noi/tap-noi.mp4` (`tap-noi-thu.mp4` khi `--thu`) và `bao-cao-video.json` (`bao-cao-video-thu.json` khi `--thu`).
- Bước kiểm (tự chạy ở cuối lệnh, chạy riêng được): `python SKILL_DIR/may/kiem_video.py <video> <bao-cao-video.json>`. Kiểm: đúng 1920x1080, có tiếng, thời lượng xấp xỉ tổng giọng, không có đoạn câm từ 3 giây. Dán nguyên kết quả. Mã thoát 2 thì báo lỗi và dừng, không giao video.
- Nhận xét nội dung (lời, nhịp, đoạn nào cần tập lại) vẫn do người nghe tự làm; máy kiểm chỉ đo được kỹ thuật.

## P3. Ba bộ bài mẫu
**Khi nào dùng:** người dùng muốn một bài đầy đủ để sửa thay vì viết từ đầu.

```
python SKILL_DIR/may/chep_mau.py --ds                       # liệt kê
python SKILL_DIR/may/chep_mau.py workshop-60                # chép vào bai-noi/workshop-60/ (noidung.py, danh-sach-slide.md)
python SKILL_DIR/may/chep_mau.py gioi-thieu-5               # bài thứ hai nằm cạnh, ở bai-noi/gioi-thieu-5/
python SKILL_DIR/may/chep_mau.py dao-tao-30 --den bai-noi/buoi-nhan-vien-moi   # hoặc tự đặt tên thư mục
```
| Tên | Nội dung | Chấm bằng |
|---|---|---|
| `workshop-60` | Workshop 60 phút: viết email công việc ngắn, rõ, dễ được trả lời (20 slide) | `--che-do bai-giang --phut 60` |
| `gioi-thieu-5` | Bài giới thiệu 5 phút: bảng việc chung ba cột cho nhóm (5 slide) | `--che-do thuyet-trinh --phut 5` |
| `dao-tao-30` | Buổi đào tạo nội bộ 30 phút: nhân viên mới học quy trình đề nghị thanh toán (12 slide) | `--che-do bai-giang --phut 30` |

- Mỗi bài một thư mục riêng nên làm nhiều bài cùng lúc không đè nhau. Chép không ghi đè: tệp đã có thì lệnh dừng (mã 1) và không đổi gì.
- Cả ba đã qua `cham_bai.py` với kết quả ĐẠT, `techs` ghi đúng tên kỹ thuật trong hộp đồ nghề. Đề tài trung tính; không có số liệu hay chuyện thật nào. Mọi chỗ cần chuyện hay thông tin riêng (câu uy tín của người nói, chuyện thật, biểu mẫu và hạn nộp của công ty) nằm trong khối `fill`; chỗ nào còn `fill` thì chưa nên lên sân khấu.
- Sau khi người dùng sửa xong: chạy lại `cham_bai.py` và dán bảng chấm. Các "thư mẫu" và "phiếu mẫu" trong bài là ví dụ giả để người dạy tự chuẩn bị.
- Không phải kịch bản bán hàng.

## Ví dụ làm hai bài cùng lúc
```
python SKILL_DIR/may/chep_mau.py gioi-thieu-5          # bai-noi/gioi-thieu-5/noidung.py
python SKILL_DIR/may/chep_mau.py workshop-60           # bai-noi/workshop-60/noidung.py
python SKILL_DIR/may/cham_bai.py bai-noi/gioi-thieu-5/noidung.py --che-do thuyet-trinh --phut 5
python SKILL_DIR/may/cham_bai.py bai-noi/workshop-60/noidung.py --che-do bai-giang --phut 60
python SKILL_DIR/may/tao_slide_anh.py bai-noi/gioi-thieu-5/noidung.py   # bai-noi/gioi-thieu-5/slide/
python SKILL_DIR/may/tao_slide_anh.py bai-noi/workshop-60/noidung.py    # bai-noi/workshop-60/slide/
python SKILL_DIR/may/dung_tap_noi.py bai-noi/gioi-thieu-5/noidung.py --thu
```
Mỗi bài có `slide/`, `anh/`, `tap-noi/` riêng ngay trong thư mục bài của nó.

## Lưu ý
- Máy chấm chỉ đo được thứ đếm được (thời lượng, độ dài câu, số lần tương tác, số chữ trên slide). Chất lượng nội dung vẫn do người nói tự đọc và quyết.
- Skill không bịa chuyện thật, số liệu hay thâm niên của người nói; chỗ chưa có để khối `fill`.
- Dựng file PowerPoint dùng skill `slide-decks`; vẽ hình dùng skill `chatgpt-images` (xem cảnh báo trong skill đó). Hai skill đó là skill riêng, không nằm trong thư mục này.
- Đã thử trên Mac và Windows bằng `kiem/kiem.py`: chấm bài, trang đọc, slide ảnh (có và không có ảnh nền), video tập nói chế độ `--thu` bằng giọng máy và bằng tệp giọng có sẵn, ba bộ mẫu.
- Mọi script đặt `sys.dont_write_bytecode` nên không để lại `__pycache__` trong thư mục skill hay cạnh `noidung.py`; bộ kiểm có phép thử riêng cho việc này.
- Chưa thử: dựng video cả bài dài (mới thử `--thu`, 2 phần), Linux, các phông Be Vietnam Pro và Noto Sans, giọng nam `vi-VN-NamMinhNeural`, ảnh nền định dạng webp.
- Giọng máy phụ thuộc dịch vụ qua mạng: có thể chập chờn hoặc đổi điều khoản; khi đó dùng tệp giọng tự đưa.
- Video có giọng do máy tạo ra thì bật nhãn nội dung AI theo yêu cầu của nền tảng khi đăng lên mạng.
