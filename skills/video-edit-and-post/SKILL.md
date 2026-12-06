---
name: video-edit-and-post
description: Dựng video dọc 9:16 từ clip quay thô (cắt, ghép cảnh, chữ lên hình, phụ đề, nhạc nền, xuất MP4 chuẩn) rồi, SAU KHI người dùng xem và nói "đăng đi", tự đăng lên YouTube Shorts, Facebook Reels và gửi vào nhóm hoặc người trên Zalo Web. Có kiểm trước khi hẹn (tệp có thật, đúng 9:16, độ dài và dung lượng theo từng nền tảng, tiêu đề và mô tả đủ và không quá dài, khai nhạc và nhãn AI, không trùng giờ, không trùng video) và lịch đăng 7 ngày (lập bảng lịch, người dùng duyệt, đến giờ máy tự đăng bằng lịch của Mac hoặc Windows). Dùng khi người dùng thả clip quay thô và nhờ "dựng video", "làm video dọc", "ghép clip", "thêm phụ đề", hoặc nhờ "đăng lên YouTube Shorts / Reels / Zalo", "gửi video vào nhóm Zalo", "đăng đi", "hẹn lịch đăng", "lên lịch đăng cả tuần", "kiểm video trước khi đăng", "đăng theo lịch". Chạy trên Mac và Windows, cần ffmpeg, Python 3.10+, Pillow, Playwright.
---

# Dựng video dọc và đăng YouTube Shorts, Facebook Reels, Zalo

Người dùng thả clip quay thô. Bạn dựng thành video dọc 1080×1920, cho họ xem, **xin duyệt**, rồi mới đăng.
Người dùng là người đi làm, không biết lập trình: nói ngắn gọn, từng bước, không dán đống lệnh dài vào câu trả lời.

Thư mục của skill này (nơi có file `SKILL.md`) gọi là `<skill>` bên dưới. Python: Mac gõ `python3`, Windows gõ `python`.

## 6 LUẬT, ĐỌC TRƯỚC KHI LÀM BẤT CỨ GÌ

1. **CHỈ ĐĂNG khi người dùng nói "đăng đi"** (hoặc "đăng luôn", "OK đăng"), nói SAU KHI đã xem video. "Đẹp đấy", "ổn", "được", "tốt" = **CHƯA PHẢI lệnh đăng**: hỏi lại "đăng đi chưa?". Người dùng chỉ nhờ "dựng" thì **chỉ dựng**, không chạy lệnh đăng nào.
2. **YouTube mặc định RIÊNG TƯ.** Chỉ Công khai khi người dùng nói đúng chữ "công khai".
3. **Facebook:** in tên Trang/nick đang mang vai, người dùng xác nhận đúng rồi mới bấm Đăng.
4. **Zalo:** tên nhóm/người phải khớp từng chữ; lệch thì dừng, không gửi.
5. **CHƯA ĐĂNG NHẬP (lệnh đăng thoát mã 2) thì DỪNG NGAY.** Báo người dùng "chưa đăng nhập YouTube/Facebook/Zalo", rồi **hỏi** "anh/chị muốn em mở cửa sổ để tự đăng nhập không?". **Chưa được đồng ý thì KHÔNG chạy `dang-nhap`**, không mở cửa sổ trình duyệt nào. Không bao giờ nhập, hỏi, đọc mật khẩu, mã xác minh hay thư mục hồ sơ đã lưu.
6. **Đăng lỗi giữa chừng: kiểm bài đã lên chưa** trước khi chạy lại, kẻo đăng trùng.

Dựng video: **luôn dùng `dung.py`** (mục "Dựng"), không tự viết lệnh ffmpeg dài. Đăng: **luôn dùng `dang.py`**; thử bằng `--thu` trước. Hai file này chạy được ngay: **không cần đọc mã nguồn** của chúng, chỉ cần chạy lệnh theo mục bên dưới và đọc kết quả in ra.

## Cài đặt (một lần)

| Thứ | Mac | Windows |
|---|---|---|
| ffmpeg (kèm ffprobe) | `brew install ffmpeg` | tải `https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip`, giải nén vào `%LOCALAPPDATA%\Programs\ffmpeg`, thêm thư mục `bin` vào PATH, **mở lại** cửa sổ lệnh. (Windows 10 thường không có `winget`.) |
| Python 3.10+ | `brew install python` hoặc python.org | python.org (tick ô "Add Python to PATH" khi cài) |
| Pillow | `pip3 install pillow` | `pip install pillow` |
| Playwright | `pip3 install playwright` rồi `python3 -m playwright install chromium` | `pip install playwright` rồi `python -m playwright install chromium` |
| Trình duyệt | Chrome càng tốt (có thì tự dùng), không có thì dùng Chromium vừa tải ở dòng trên | như Mac |
| Font có đủ dấu tiếng Việt | Arial có sẵn; đẹp hơn: Be Vietnam Pro (Google Fonts) | như Mac |

Kiểm một lệnh: `python3 <skill>/scripts/dang.py kiem-tra` (Windows: `python`). Nó báo thiếu gì và cách cài.

`lich.py` (kiểm trước khi hẹn, lịch 7 ngày) chỉ cần Python 3.10+ và `ffprobe` (đi kèm ffmpeg); Pillow và Playwright dành cho dựng và đăng, cài bằng `pip install -r yeu-cau.txt` (chạy trong thư mục skill). Mac mà `pip` báo "externally-managed-environment": tạo môi trường riêng `~/skill-venv`, cài `yeu-cau.txt` vào đó rồi gõ `~/skill-venv/bin/python` thay cho `python3` ở MỌI lệnh (lịch của hệ điều hành ghi đúng trình Python đang chạy lệnh đặt lịch). Bộ kiểm của skill: `python3 <skill>/kiem/kiem.py` (không đăng gì, không mở trình duyệt).

## Luồng làm việc (đi đúng thứ tự)

### 1. Hỏi clip và mục đích
Hỏi gọn, tối đa 3 câu: clip ở đâu (thư mục)? Video để làm gì, đăng ở đâu (YouTube / Facebook / Zalo, hay chỉ dựng)? Có chữ, phụ đề, nhạc nền cần thêm không? Người dùng đã có sẵn lời/chữ thì dùng đúng chữ họ đưa; **không tự bịa nội dung hộ**.

### 2. Dựng
- Nhìn nguyên liệu trước (mục "Dựng" bên dưới), viết phiếu, chạy `dung.py`.
- Kết quả: `ket-qua/video.mp4` và ảnh `ket-qua/video-xem.jpg` (6 khung hình). **Đọc ảnh đó bằng công cụ đọc ảnh** và soát: chữ có tràn mép không, che hình không, có mất tiếng không. Sai thì sửa phiếu, dựng lại cảnh đó. Tối đa 2 vòng sửa; vòng ba vẫn sai thì dừng và báo người dùng đang vướng gì.
- Kiểm bằng ffprobe: khung 1080×1920, có đường tiếng, thời lượng đúng:
  `ffprobe -v error -show_entries stream=codec_type,width,height,duration -of csv=p=0 ket-qua/video.mp4`

### 3. Cho người dùng xem file ra
Nói rõ đường dẫn file và mở giúp: Mac `open "ket-qua/video.mp4"`, Windows PowerShell `Invoke-Item "ket-qua\video.mp4"` (cmd: `start "" "ket-qua\video.mp4"`). Gửi kèm ảnh xem nhanh nếu giao diện cho phép. Nói thời lượng.

### 4. HỎI DUYỆT trước khi đăng
Hỏi một câu duy nhất, đủ nghĩa, ghi rõ từng nơi sẽ đăng. Mẫu:

> Video dài 38 giây, file ở `ket-qua/video.mp4`. Anh/chị xem xong cho em biết: sửa gì nữa, hay **"đăng đi"**?
> Nếu đăng, em sẽ: YouTube Shorts (Riêng tư), Facebook Reels (bằng Trang nào?), Zalo (nhóm nào?).

Chỉ đi tiếp khi có "đăng đi". Người dùng muốn sửa thì quay lại bước 2. Chưa biết tên Trang Facebook, tên nhóm Zalo, tiêu đề, mô tả thì hỏi **ở bước này**, không để tới lúc đăng.

### 5. Đăng từng nền tảng, báo link
Đăng lần lượt, **mỗi nền tảng một lệnh**, báo kết quả sau từng cái. Nên chạy `--thu` trước mỗi nền tảng lần đầu (đi hết các bước, dừng trước nút đăng cuối, chụp ảnh) để chắc mọi thứ đúng, nhất là Facebook (xem vai) và Zalo (xem khung chat).
Báo lại: nền tảng nào xong, link (nếu có), nền tảng nào lỗi và vì sao. Không nói "xong" khi chưa thấy dòng `XONG` hoặc `LINK`.

### 6. Lần đầu: hướng dẫn đăng nhập
Chưa đăng nhập thì lệnh đăng tự dừng và báo **"chưa đăng nhập"** (mã thoát 2, không hiện cửa sổ nào). **Dừng lại ở đó**, trả lời người dùng và hỏi:
"Anh/chị chưa đăng nhập YouTube (hoặc Facebook, Zalo) trong hồ sơ của em. Anh/chị muốn em mở một cửa sổ để anh/chị tự đăng nhập không? Em không thấy mật khẩu; xong cửa sổ tự đóng, lần sau không phải đăng nhập lại."
**Chỉ khi người dùng trả lời đồng ý** mới chạy `dang.py dang-nhap <youtube|facebook|zalo>`. Lệnh này chờ người dùng nên **chạy nền** hoặc đặt hạn dài.

## Dựng (dung.py)

Máy dựng mini `scripts/dung.py` đọc một **phiếu** JSON rồi dựng video 1080×1920. Chữ và phụ đề được vẽ bằng Pillow rồi chồng lên, nên **không cần** ffmpeg có `drawtext`/`libass`. Mỗi lúc chỉ chạy **một** ffmpeg.

Cách nhanh nhất, ghép nguyên các clip theo thứ tự, không chữ:
```bash
python3 <skill>/scripts/dung.py clip1.mp4 clip2.mp4 clip3.mp4 --ra ket-qua/video.mp4
```

Có chữ, cắt đoạn, nhạc, phụ đề thì viết `phieu.json` (mẫu đầy đủ ở `vi-du/phieu-mau.json`):
```json
{
  "ra": "ket-qua/video.mp4",
  "kieu_nen": "mo",
  "nhac": {"file": "nhac.mp3", "am_luong": 0.15},
  "phu_de": "loi.srt",
  "canh": [
    {"file": "clip1.mp4", "tu": 0, "den": 5, "chu_chinh": "TIÊU ĐỀ CẢNH", "chu_phu": "Dòng phụ"},
    {"file": "clip2.mp4", "tu": 2, "den": 5, "xoay": "trai"},
    {"file": "clip3.mp4", "giu_tieng": false}
  ]
}
```
Mọi khoá trừ `canh` đều tuỳ chọn. Đường dẫn trong phiếu tính từ thư mục chứa phiếu. `xoay`: `khong` | `trai` | `phai` | `180`. `kieu_nen`: `mo` (clip nằm giữa, nền là chính clip làm mờ, không cắt mất hình; mặc định) hoặc `cat` (cắt đầy khung, chỉ dùng cho clip đã quay dọc).

```bash
python3 <skill>/scripts/dung.py phieu.json --thu-font    # vẽ thu-font.png: mở ra xem chữ Ờ Ở Ặ Ỗ có đủ dấu không
python3 <skill>/scripts/dung.py phieu.json               # dựng cả video
python3 <skill>/scripts/dung.py phieu.json --canh 3      # chỉ dựng lại cảnh số 3 (đếm từ 1)
```
Từng cảnh đã xử lý nằm ở `.tam-dung/canhNN.mp4`; muốn sửa tay tiếp trong CapCut, DaVinci, Premiere thì kéo các file đó vào phần mềm.

### Nhìn nguyên liệu trước khi viết phiếu
Máy đo được độ mờ, tối, dài ngắn; máy **không** biết chiều xoay đúng, chữ nào khớp hình nào. Phải nhìn:
```bash
ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,duration -of csv=p=0 clip.mp4
ffmpeg -y -i clip.mp4 -vf "fps=1,scale=240:-2,tile=6x4" -frames:v 1 xem-clip.jpg
```
Rồi đọc ảnh `xem-clip.jpg` bằng công cụ đọc ảnh. Muốn soi đúng một giây: `ffmpeg -y -ss 12.5 -i clip.mp4 -frames:v 1 -q:v 2 khung.jpg`.
Chữ lên hình phải khớp đúng cái đang thấy trong cảnh đó; không viết chữ theo thứ tự khi chưa nhìn hình.

### Phụ đề và lời nói
Có sẵn file `.srt` thì ghi `"phu_de": "loi.srt"`. Chưa có mà clip có tiếng nói thì nghe ra chữ bằng Whisper (cú pháp đổi theo phiên bản, xem `whisper --help`), **đọc lại bằng mắt**, sửa tên riêng và số liệu trước khi dùng. Whisper hay bịa chữ khi clip câm: chỉ nghe clip có tiếng (kiểm bằng `ffmpeg -i clip.mp4 -af volumedetect -f null -`).

### Quy tắc kỹ thuật chữ và khung
- Chữ chính rộng khoảng 45–70% chiều ngang, tối đa hai dòng. Chữ quan trọng đặt nửa trên khung; một phần tư dưới thường bị nút và biểu tượng của ứng dụng che.
- Font phải có đủ dấu tiếng Việt (Arial, Be Vietnam Pro, Noto Sans). Một số font (kiểu Arial Black của Mac) thiếu dấu và vẽ ô vuông mà không báo lỗi: luôn chạy `--thu-font` khi đổi font.
- Nguồn 10-bit (quay phẳng) thì mọi chỗ đọc hình phải có `format=yuv420p`; ghi JPEG thì thêm `-pix_fmt yuvj420p`.
- Hai clip khác fps hoặc khác tần số âm thanh thì chuẩn hoá về cùng fps và 48 kHz trước khi ghép (`dung.py` đã làm).
- Không dùng nhạc, hình, clip của người khác khi chưa có quyền. Nhạc nền nên lấy từ thư viện cho phép dùng thương mại.

### Khi cần tự viết thêm lệnh ffmpeg
- **Mỗi lúc chỉ một ffmpeg**, chạy tuần tự. Cấm nối nhiều ffmpeg qua ống vào nhau. Việc nặng: một ffmpeg ghi ra file tạm, bước tiếp theo đọc file tạm đó.
- Gọi bằng danh sách tham số (`subprocess.run([...])`), không ghép chuỗi lệnh: đường dẫn có dấu cách và tiếng Việt sẽ hỏng, nhất là trên Windows.
- Mỗi cảnh xử lý riêng ra file trung gian cùng thông số (khung, fps, h264, aac 48 kHz stereo) rồi ghép bằng `concat -c copy`. Lỗi một cảnh thì dựng lại đúng cảnh đó.
- Việc chạy lâu phải có hạn: Mac/Linux `perl -e 'alarm 600; exec @ARGV' ffmpeg ...`; Windows đặt `timeout=` trong `subprocess.run`. Quá hạn thì báo, không để treo âm thầm.
- Xuất chuẩn đăng mạng: `ffmpeg -i vao.mp4 -c:v libx264 -crf 20 -preset medium -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart ra.mp4`.

## Đăng (dang.py)

```bash
python3 <skill>/scripts/dang.py kiem-tra
python3 <skill>/scripts/dang.py dang-nhap youtube          # hoặc facebook, zalo
python3 <skill>/scripts/dang.py youtube  ket-qua/video.mp4 --tieu-de "Tiêu đề" --mo-ta "Mô tả" [--cong-khai] [--thu]
python3 <skill>/scripts/dang.py facebook ket-qua/video.mp4 --tieu-de "..." --mo-ta "..." --trang "Tên Trang hoặc nick" [--thu]
python3 <skill>/scripts/dang.py zalo     ket-qua/video.mp4 --nhom "Tên nhóm hoặc tên người" [--mo-ta "lời kèm"] [--thu]
```
(Windows: thay `python3` bằng `python`.) Cờ chung: `--thu` đi hết bước nhưng **dừng trước nút đăng cuối** và chụp ảnh vào `ket-qua/thu-<nền tảng>-<giờ>.png`; `--vi-tri=-4000,0` đẩy cửa sổ trình duyệt sang màn hình phụ (viết liền dấu bằng).

Mọi nền tảng: trình duyệt mở **có cửa sổ**, dùng hồ sơ riêng ở `~/.dung-dang-video/ho-so/<nền tảng>/` (Windows: thư mục người dùng), không đụng hồ sơ Chrome của người dùng. Chrome thật nếu máy có, không thì Chromium của Playwright. Mã thoát: 0 xong, 1 lỗi, 2 chưa đăng nhập. Lỗi ở bước nào thì in đúng bước đó và chụp ảnh vào `ket-qua/loi-<nền tảng>-<giờ>.png`: **đọc ảnh đó** rồi mới kết luận.

### YouTube Shorts
Luồng: `studio.youtube.com` → nút Tạo/Create → Tải video lên/Upload videos → chọn file → tiêu đề và mô tả (ô `#textbox`) → "Không, nội dung này không dành cho trẻ em" → Tiếp ×3 → chế độ hiển thị → Lưu/Xuất bản → lấy link.
- Mặc định **Riêng tư**; chỉ `--cong-khai` mới Công khai. Máy kiểm nút radio đã thật sự được chọn mới đi tiếp.
- Video dọc, tối đa 3 phút thì YouTube tự xếp vào Shorts; không cần thêm gì.
- `--thu` vẫn tải file lên thật: YouTube giữ nó là bản nháp riêng tư trong Studio. Nói người dùng xoá bản nháp nếu không cần.
- Tiêu đề tối đa 100 ký tự, mô tả tối đa 5000.

### Facebook Reels
Luồng: `facebook.com/reels/create` → chọn file → chờ nút Tiếp/Next → ô mô tả → Đăng/Publish.
- Facebook không có ô tiêu đề riêng cho Reels: máy ghép tiêu đề và mô tả thành một đoạn chữ.
- Máy mở `facebook.com/me`, đọc tên hồ sơ đang mang vai và **in ra dòng `>>> Đang mang vai: ...`**. Quy trình đúng:
  1. Chạy `facebook ... --thu` (chưa cần `--trang`), đọc dòng đó, hỏi người dùng "Đang mang vai X, đúng chưa?".
  2. Đúng thì chạy thật với `--trang "X"`. Máy đối chiếu tên; lệch thì tự thử chuyển vai, vẫn lệch thì **dừng, không đăng**.
  3. Đăng thật mà thiếu `--trang` thì máy từ chối.
- Muốn đăng bằng một Trang mà đang ở nick cá nhân: `dang-nhap facebook --giu`, người dùng tự chuyển sang Trang đó trong cửa sổ, rồi đóng cửa sổ.
- Facebook thường không trả link ngay sau khi đăng; báo người dùng xem ở tab Thước phim của Trang/nick.

### Zalo (chat.zalo.me)
Luồng: mở `chat.zalo.me` → ô tìm kiếm → gõ tên → bấm đúng kết quả trùng tên → kiểm tiêu đề khung chat đúng tên → đính kèm video → bấm Gửi → chờ tin mới hiện trong khung chat → (nếu có `--mo-ta`) gửi thêm một tin chữ.
- Không cần cài Zalo trên máy; dùng Zalo Web với hồ sơ riêng. Lần đầu quét mã QR bằng điện thoại.
- `--nhom` nhận cả tên nhóm lẫn tên người. Phải gõ **đúng từng chữ** như trong danh sách trò chuyện.
- `--thu` trên Zalo dừng **trước khi đính kèm file** (vì Zalo có thể gửi ngay khi chọn file); nó vẫn mở đúng khung chat, kiểm tên và tìm nút đính kèm, rồi chụp ảnh.
- Ô nhập tin đang có sẵn chữ thì máy dừng để khỏi gửi lẫn.

### Nếu trợ lý có công cụ trình duyệt riêng
Nếu bạn (Antigravity, Claude Code có Chrome, Codex có trình duyệt...) có công cụ trình duyệt riêng và dùng tiện hơn `dang.py`, **được dùng thay**, nhưng phải theo đúng các bước và **đúng luật bất di bất dịch** ở trên (duyệt "đăng đi", Riêng tư mặc định, kiểm vai Facebook, khớp tên Zalo, không đăng nhập hộ). Các bộ chọn trong `dang.py` nhận cả nhãn tiếng Việt lẫn tiếng Anh; làm tương tự.

## Kiểm trước khi hẹn và lịch đăng 7 ngày (lich.py)

Dùng khi người dùng muốn đăng NHIỀU video rải trong tuần ("hẹn lịch đăng", "lên lịch cả tuần", "kiểm video trước khi đăng", "đăng đúng giờ"). Đăng một video ngay thì dùng `dang.py` như trên. Mọi lệnh dưới đây không mở trình duyệt, trừ khi đến giờ máy gọi `dang.py` để đăng thật. Python: Mac `python3` (hoặc `~/skill-venv/bin/python` nếu phải dùng môi trường riêng), Windows `python`.

### Luật thêm cho lịch đăng (đọc cùng 6 luật ở trên)
7. **Hẹn lịch là đăng thật vào giờ đó.** Chỉ chạy `duyet ... --xac-nhan` sau khi người dùng đã xem từng video và đã xem bảng lịch bằng `xem`, rồi nói rõ **"duyệt lịch"** hoặc **"đăng đi"**. "Đẹp đấy", "ổn" chưa phải lệnh duyệt: hỏi lại. Chưa có câu đó thì dừng ở bước `xem`.
8. **Có hai chế độ thử khác nhau, đừng lẫn.** `--thu` của `dang.py` đi hết bước và VẪN mở trình duyệt thật (YouTube còn tải bản nháp lên). `--chay-kho` của `lich.py` KHÔNG mở trình duyệt, KHÔNG gọi `dang.py`, KHÔNG đổi trạng thái; chỉ ghi nhật ký lệnh sẽ chạy. Muốn thử lịch mà không đăng gì thì dùng `--chay-kho`.
9. **Làm hết phần đã chắc, rồi mới hỏi phần thiếu.** Tạo bảng, kiểm, in lỗi trước; sau đó gom MỘT câu hỏi các ô còn thiếu (tiêu đề, mô tả, nhạc, nhãn AI, tên Trang Facebook, tên nhóm Zalo). Không tự bịa chữ hộ; máy cũng để trống chứ không bịa.
10. **Bài lỗi hoặc treo KHÔNG tự chạy lại** (kẻo đăng trùng, luật 6). Báo người dùng kiểm bài trên nền tảng; họ nói bài đã lên hay chưa thì mới `danh-dau`.
11. **Sau khi chạy khô, chỉ được kết luận điều nhật ký chạy khô ghi.** Chạy `chay-toi-han lich-dang.csv --chay-kho` (thêm `--gia-dinh-luc "18/11/2026 19:35"` để giả định giờ), rồi MỞ ĐỌC `lich-dang.lich/nhat-ky-kho.csv` và dán nguyên khối máy đã in. Chỉ được nói "bài X đến giờ / chưa đến giờ / trễ quá hạn / chờ đăng tay / không qua kiểm" khi nhật ký có đúng dòng đó. Nhật ký trống là chưa chứng minh được gì. Chạy khô KHÔNG chứng minh đăng được (nó không gọi `dang.py`, không biết đã đăng nhập chưa).
12. **Không sửa, không viết lại tệp gốc của người dùng** (bảng Excel, `thong-tin.csv` của họ): không đổi tên cột, không đổi `;` thành `,`, không đổi "không/có" thành `khong/co`. Tên cột khác thì dùng `--cot` / `--bo-qua-cot`; muốn đổi lịch thì dùng `sua`, `bo-video`, `xep-lai` (bước 3b).

### Các bước
1. **Hỏi gọn** (tối đa 3 câu): video nằm ở đâu; đăng nơi nào (youtube, facebook, zalo); bắt đầu từ ngày nào, mấy giờ. Tên Trang Facebook, tên nhóm Zalo, tiêu đề, mô tả, nhạc nền và nhãn AI của từng video: hỏi ở bước này hoặc sau bước kiểm.
2. **Tạo bảng lịch.** Nếu người dùng đã có tiêu đề, mô tả: dùng nguyên tệp của họ làm `--thong-tin` (UTF-8, dấu `,` hoặc `;` đều đọc được). Máy tự nhận các tên cột quen (Tên file, Tiêu đề, Mô tả, Nhạc, Nguồn nhạc, Có AI không...) và hiểu "không/có" có dấu. Cột nào máy không nhận thì **dừng (mã 2) và nêu tên cột**: hỏi người dùng cột đó là gì rồi thêm `--cot "Tên cột của họ=tieu_de"`, hoặc nếu cố ý không dùng thì `--bo-qua-cot "Tên cột"`. Tệp gốc của họ không bị sửa (luật 12). Mẫu ở `vi-du/thong-tin.csv`. Rồi:
   `python3 <skill>/scripts/lich.py tao-bang --video-thu-muc video --nen-tang youtube,facebook --bat-dau ngay-mai --so-ngay 7 --khung-gio 08:00,12:30,19:30 --moi-ngay 1 --xep rai-deu --thong-tin thong-tin.csv --trang "Tên Trang" --ra lich-dang.csv`
   - **Cách xếp, mặc định `rai-deu`:** các video rải đều ra cả 7 ngày, nên 4 video vào 7 ngày sẽ có ngày không có bài. Người dùng nói "mỗi ngày một video" hoặc "ngày nào cũng có bài" thì dùng `--xep lien-ngay` (video thứ 1 ngày 1, thứ 2 ngày 2...). Video ít hơn số ngày thì các ngày cuối vẫn trống: lệnh in dòng `NGÀY TRỐNG (không có bài): ...` kèm lý do; **đọc dòng đó cho người dùng**, đừng im lặng.
   - Mỗi video một lần mỗi nền tảng; Facebook lùi 20 phút sau YouTube cùng ngày vì máy đăng từng bài một (lệnh in dòng "Giờ đăng: ..."). Video nào hết chỗ thì máy nói "CHƯA XẾP ĐƯỢC". Video không muốn đưa vào lịch: `--bo clip-x.mp4`. Zalo thêm `--nhom "Tên nhóm"`.
   - Máy lưu cách xếp ở `lich-dang.lich/xep.json` để `xep-lai` và `bo-video --xep-lai` xếp lại đúng kiểu đó.
3. **Kiểm trước khi hẹn (bắt buộc):** `python3 <skill>/scripts/lich.py kiem lich-dang.csv`. Máy kiểm từng dòng: tệp có thật, đúng khung dọc 9:16, độ dài và dung lượng theo nền tảng, tiêu đề và mô tả đủ và không quá dài, không còn ký hiệu giữ chỗ, khai nhạc và nhãn AI, giờ chưa qua và trong 7 ngày, không trùng giờ (cách nhau dưới 15 phút), không trùng video (kể cả khác tên, và video đã đăng ở bảng trước), tối đa 3 bài mỗi ngày mỗi nền tảng. **Dán NGUYÊN khối giữa `DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG` và `HẾT KHỐI` cho người dùng**, mọi con số chép từ đó. `KET QUA: KHONG DAT` thì sửa bảng (hoặc hỏi người dùng ô thiếu) rồi kiểm lại.
   - Khối dán nêu TÊN VIDEO và lỗi ngắn của từng dòng (ví dụ "dòng 1, 2: quay-ngang.mp4 - Không đúng khung dọc 9:16"); mã `[mã ...]` ở các dòng chi tiết chỉ để `danh-dau`.
   - Cột lạ trong bảng (người dùng đặt tên cột theo ý họ): lệnh dừng, mã thoát 2, nêu tên cột. Hỏi người dùng cột đó là gì, rồi dùng `--cot "Tên cột của họ=tieu_de"` hoặc, nếu cố ý không dùng, `--bo-qua-cot "Tên cột"`. Không tự bỏ qua, không sửa tệp của họ. Tên cột của skill: `video, nen_tang, gio_dang, tieu_de, mo_ta, trang, nhom, che_do, ten_nhac, nguon_nhac, nhan_ai`. Bảng dùng dấu `;` (Excel Việt Nam) cũng đọc được.
   - Khai `nhan_ai = co`: máy không bật được nhãn AI của nền tảng, nên dòng đó KHÔNG tự đăng; nó vào trạng thái `cho-tay` để người dùng đăng tay.
   - Mức giới hạn từng nền tảng nằm ở `scripts/gioi-han-nen-tang.json`; đó là mức do skill đặt, chưa đối chiếu với trang trợ giúp của nền tảng. Báo lỗi oan hoặc bỏ lọt thì sửa số ở tệp đó hoặc đưa tệp riêng bằng `--gioi-han`.
3b. **Sửa lịch không cần mở Excel** (mỗi lệnh mặc định CHỈ IN việc sẽ làm; thêm `--xac-nhan` mới ghi; ghi xong **bảng quay về CHƯA DUYỆT**, máy nói "PHẢI DUYỆT LẠI", nên phải `xem` rồi hỏi người dùng duyệt lại):
   - Đổi chữ của một video, áp cho MỌI nền tảng của video đó: `python3 <skill>/scripts/lich.py sua lich-dang.csv clip-a.mp4 --tieu-de "Tiêu đề mới" [--mo-ta "..."] [--ten-nhac ...] [--nguon-nhac ...] [--nhan-ai co|khong]`
   - Bỏ video (ví dụ video nằm ngang bị kiểm chặn) và lấp chỗ hở: `python3 <skill>/scripts/lich.py bo-video lich-dang.csv quay-ngang.mp4 --xep-lai` (rồi `--xac-nhan`).
   - Chỉ xếp lại giờ theo ý khác: `python3 <skill>/scripts/lich.py xep-lai lich-dang.csv --xep lien-ngay` (có thể thêm `--bat-dau`, `--khung-gio`, `--so-ngay`, `--moi-ngay`).
4. **Cho người dùng xem lịch:** `python3 <skill>/scripts/lich.py xem lich-dang.csv` (in theo ngày, có thứ; mã trong ngoặc vuông chỉ dùng cho `danh-dau`, không cần nhớ). **Dán NGUYÊN khối `DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG`**: khối đã có sẵn giờ đăng từng nền tảng (Facebook lùi 20 phút), YouTube mặc định Riêng tư, và câu cảnh báo "đến giờ máy sẽ ĐĂNG THẬT, chỉ sau khi bạn nói duyệt lịch và máy đặt lịch đăng thật". Gửi kèm đường dẫn từng video để họ xem lại. Cột `che_do` ghi `cong-khai` chỉ khi họ nói đúng chữ "công khai".
4b. **Thử lịch không đăng gì** (làm được cả khi bảng CHƯA duyệt): `python3 <skill>/scripts/lich.py chay-toi-han lich-dang.csv --chay-kho --gia-dinh-luc "18/11/2026 19:35"`. "Chạy khô" là chạy thử, không đăng gì, không mở trình duyệt. Máy in và ghi vào `lich-dang.lich/nhat-ky-kho.csv` bài nào ĐẾN GIỜ, bài nào CHƯA ĐẾN GIỜ (lúc nào), bài nào trễ quá hạn, và dòng `LƯU Ý: bảng chưa duyệt: nếu là lịch thật thì máy sẽ KHÔNG đăng bài nào`. `--gia-dinh-luc` chỉ dùng được cùng `--chay-kho` (đăng thật luôn theo giờ máy). Đọc nhật ký rồi mới kết luận (luật 11).
5. **Lần đầu với một Trang Facebook hoặc nhóm Zalo mới:** vì lịch chạy không có người nhìn, nên hỏi người dùng có đồng ý chạy thử một lần bằng `dang.py ... --thu` (có cửa sổ trình duyệt, xem mục Đăng) để chắc tên Trang, tên nhóm đúng và đã đăng nhập. Chưa đồng ý thì bỏ bước này và nói rõ rủi ro: sai tên thì lệnh đăng tự dừng, không đăng.
6. **Duyệt:** khi người dùng nói "duyệt lịch" hoặc "đăng đi" sau khi xem: `python3 <skill>/scripts/lich.py duyet lich-dang.csv --xac-nhan`. Máy ghi dấu bảng và mã băm từng video. Sửa bất cứ ô nào hoặc thay tệp video sau đó thì `chay-toi-han` dừng (mã thoát 3) cho tới khi duyệt lại.
7. **Đặt lịch của hệ điều hành** (Mac: launchd, Windows: Task Scheduler; cứ 10 phút máy gọi `chay-toi-han`, bài nào đến giờ thì đăng):
   `python3 <skill>/scripts/lich.py dat-lich-he-thong lich-dang.csv --ten tuan-1` (chỉ IN việc sẽ làm; cho người dùng xem), được đồng ý rồi thêm `--xac-nhan`. Bản in nói trình Python lịch sẽ dùng, cảnh báo nếu bảng nằm trong thư mục tạm (đừng đặt lịch khi còn cảnh báo; chuyển sang Documents), và nhắc: máy phải bật, đã đăng nhập, và đến giờ trình duyệt sẽ hiện cửa sổ. Lịch thật chỉ tạo được khi bảng đã duyệt.
   Muốn thử lịch mà không đăng gì: thêm `--chay-kho` vào lệnh trên (lịch chỉ ghi `lich-dang.lich/nhat-ky-kho.csv`, gồm cả bài đến giờ lẫn chưa đến giờ). Lịch chạy khô tạo được kể cả khi bảng chưa duyệt.
8. **Theo dõi:** `python3 <skill>/scripts/lich.py bao-cao lich-dang.csv` (trạng thái từng bài, việc cần người xử lý), `... ds-lich` (các lịch đang có). Gỡ lịch khi hết việc (bắt buộc sau 7 ngày): `... go-lich --ten tuan-1` (in trước), thêm `--xac-nhan` để gỡ thật. Dòng `ĐÃ GỠ` liệt kê đã xoá gì (Mac: bỏ nạp launchd và xoá tệp `.plist`; Windows: xoá tác vụ Task Scheduler và xoá cả tệp lệnh `chay-<tên>.cmd` cạnh bảng). Rồi chạy `ds-lich` xác nhận đã hết.

### Trạng thái từng bài và cách xử lý
| Trạng thái | Nghĩa | Việc cần làm |
|---|---|---|
| (chưa có) | Chưa đến giờ hoặc chưa chạy | Không |
| `da-dang` | Lệnh đăng báo XONG | Báo link nếu có (xem `lich-dang.lich/nhat-ky.csv`) |
| `chua-dang-nhap` | `dang.py` thoát mã 2, chưa đăng gì | Máy thử lại sau 60 phút nếu còn trong hạn trễ. Hỏi người dùng có muốn mở cửa sổ để TỰ đăng nhập không (luật 5); chưa đồng ý thì không chạy `dang-nhap` |
| `loi-can-kiem` | Lỗi hoặc treo giữa chừng, bài CÓ THỂ đã lên một phần | Người dùng kiểm trên nền tảng. Đã lên: `danh-dau lich-dang.csv <mã> da-dang`. Chưa lên: `danh-dau lich-dang.csv <mã> chua-dang` rồi máy đăng lại ở lần chạy tới (nếu còn trong hạn trễ) |
| `tre-qua-han` | Máy bật muộn hơn giờ hẹn quá 180 phút, không đăng | Dời giờ trong bảng rồi duyệt lại, hoặc đăng tay |
| `cho-tay` | Khai nhãn AI, máy không tự đăng | Đăng tay, rồi `danh-dau ... da-dang` |
| `khong-qua-kiem` | Đến giờ kiểm lại không đạt (ví dụ tệp đổi) | Sửa rồi duyệt lại |

Mã thoát của `chay-toi-han`: 0 ổn, 1 có bài lỗi hoặc chưa đăng nhập hoặc tệp đổi, 2 bảng sai cấu trúc, 3 chưa duyệt hoặc bảng đã đổi sau khi duyệt. Hai lần chạy cùng lúc không chồng nhau (khoá ở `lich-dang.lich/khoa.json`).

### Lịch đăng không làm
- Không bật nhãn AI của nền tảng, không đăng nhập hộ, không đổi YouTube sang Công khai khi người dùng chưa viết `cong-khai`.
- Không mở trình duyệt khi kiểm, khi xem, khi sửa, khi duyệt, khi chạy khô.
- Không gọi mạng, không gửi tin; không tự cập nhật.
- Lịch 7 ngày là để vài bài mỗi ngày. Nhiều bài hơn 3 mỗi ngày mỗi nền tảng bị chặn, vì tự động hoá đăng dồn dập dễ bị nền tảng hạn chế tài khoản.

## Lỗi hay gặp

| Triệu chứng | Cách xử lý |
|---|---|
| `Không tìm thấy ffmpeg` | Cài ffmpeg (bảng trên). Windows: mở lại cửa sổ lệnh sau khi cài. |
| `Thiếu thư viện Pillow` / `Chưa cài Playwright` | `pip install pillow playwright` rồi `python -m playwright install chromium`. |
| Chữ ra ô vuông hoặc mất dấu | Font thiếu dấu tiếng Việt. Chạy `dung.py phieu.json --thu-font`, đổi `"font"` trong phiếu sang Arial hoặc Be Vietnam Pro. |
| Clip điện thoại nằm ngang dù quay dọc | Đặt `"xoay": "trai"` hoặc `"phai"` cho cảnh đó sau khi nhìn ảnh khung. |
| Hai clip ghép bị lệch tiếng | Khác fps hoặc khác tần số âm thanh; `dung.py` chuẩn hoá sẵn. Tự viết lệnh thì chuẩn hoá về cùng fps, 48 kHz trước. |
| `CHƯA ĐĂNG NHẬP` | Chạy `dang-nhap <nền tảng>`, người dùng tự đăng nhập. |
| Google báo "trình duyệt không an toàn" khi đăng nhập YouTube | Cài Google Chrome thật (máy chỉ có Chromium của Playwright dễ bị chặn). Thử lại `dang-nhap youtube`. |
| Đăng nhập xong mà vẫn báo chưa đăng nhập | Chờ cửa sổ tự đóng (lệnh in "ĐÃ LƯU"), đừng tắt ngang. Đăng nhập lại, hoặc dùng `--giu` rồi tự đóng cửa sổ. |
| `Không mở được trình duyệt` / hồ sơ bận | Còn cửa sổ do `dang.py` mở trước đó chưa đóng: đóng nó rồi chạy lại. |
| YouTube: không thấy nút Tạo / hộp chi tiết | Tài khoản chưa có kênh, hoặc YouTube đang hiện hộp xác minh (số điện thoại). Xem ảnh `loi-youtube-*.png`, người dùng xử lý tay rồi chạy lại. |
| YouTube: `quá 25 phút chưa tải xong` | File quá lớn hoặc mạng yếu. Nén bớt (xuất chuẩn ở mục ffmpeg) rồi thử lại. |
| Facebook: `KHÔNG ĐĂNG: đang mang vai ...` | Đúng như thiết kế. Làm theo hướng dẫn chuyển vai bằng `dang-nhap facebook --giu`. |
| Facebook: không thấy ô mô tả / nút Đăng | Facebook đổi giao diện hoặc hiện hộp thoại chen ngang. Đọc ảnh `loi-facebook-*.png`, xử lý hộp thoại bằng tay rồi chạy lại. |
| Zalo: `Không thấy kết quả tên ĐÚNG` | Tên gõ lệch so với danh sách. Hỏi lại người dùng tên đúng từng chữ (dấu, khoảng trắng). |
| Zalo: không thấy nút đính kèm / tin mới | Đọc ảnh `loi-zalo-*.png`. Có thể Zalo đang hiện hộp thoại; đóng tay rồi chạy lại. Kiểm khung chat xem video đã gửi chưa trước khi chạy lại. |
| `Cần Python 3.10 trở lên` | Cài Python mới từ python.org. |

## Đừng làm
- Đừng báo xong khi chưa nhìn khung hình thành phẩm.
- Đừng đăng chỉ vì người dùng khen video. Phải có "đăng đi".
- Đừng tự đổi chế độ YouTube sang Công khai, đừng đoán tên Trang Facebook hay tên nhóm Zalo.
- Đừng chạy lại lệnh đăng khi chưa kiểm bài trước đã lên hay chưa.
- Đừng lưu hay in mật khẩu, mã xác minh, nội dung hồ sơ đăng nhập.

## Lưu ý
- **Phần tự đăng thật CHƯA được thử đăng thật** (cả `dang.py` lẫn lịch đăng): chưa có video nào được đăng lên YouTube Shorts, Facebook Reels hay Zalo trong lúc kiểm. Luôn chạy thử một video bằng tay (`dang.py ... --thu`, rồi đăng thật) trước khi tin lịch, và tự kiểm bài đã lên.
- **Tự động hoá giao diện Zalo Web, Facebook, YouTube Studio có thể trái điều khoản dịch vụ; tài khoản có thể bị hạn chế hoặc khoá.** `lich.py` chặn trên 3 bài mỗi ngày mỗi nền tảng nhưng không làm việc này an toàn hơn về mặt điều khoản. Chỉ dùng với tài khoản của người dùng, có người duyệt.
- Video có hình hoặc giọng do AI tạo ra thì bật nhãn nội dung AI theo yêu cầu của từng nền tảng. Skill không bật được nhãn này; dòng khai `nhan_ai = co` được để người dùng đăng tay.
- Chỉ dựng và đăng clip, nhạc, hình của bạn hoặc bạn được phép dùng. Skill không kèm file nhạc, font hay dữ liệu đăng nhập nào; hồ sơ đăng nhập nằm trong thư mục riêng trên máy bạn và không bao giờ được chia sẻ.
- Mức giới hạn độ dài, dung lượng, số chữ của từng nền tảng trong `scripts/gioi-han-nen-tang.json` do skill đặt, chưa đối chiếu với trang trợ giúp của nền tảng.
- **Đã thử và đạt trên cả Mac và Windows** (bộ kiểm `kiem/kiem.py`, mã P1, P1E, P1C, P2, P2L, P2S, P3D, P3U, P3K, P3, P3T, P4, L1, L2, H1): kiểm trước khi hẹn (bảng đúng, 14 loại lỗi cố ý, khối dán nêu tên video, cột lạ và ánh xạ cột, tên cột quen và "không/có" có dấu), lập bảng 7 ngày (rải đều và liền ngày, nêu ngày trống), sửa chữ, bỏ video, xếp lại, duyệt và khoá khi bảng hoặc video đổi, chạy khô (kể cả khi chưa duyệt, giả định giờ, hiện bài chưa đến giờ), đến giờ gọi đúng tham số lệnh đăng, bài lỗi không tự chạy lại, bài trễ bị bỏ, bài treo bị dừng đúng hạn, khoá chống chạy chồng, lịch của hệ điều hành (xem trước, tạo, kích chạy, liệt kê, gỡ sạch), `dang.py kiem-tra`, `dung.py` dựng video rồi `lich.py kiem` nhận video đó.
- **Phép thử dùng "lệnh đăng giả"** (một tệp Python nhỏ ghi lại tham số, không mở trình duyệt, không mạng) thay cho `dang.py` ở các phép kiểm P3 và P3T. Lịch của hệ điều hành chỉ được thử ở chế độ `--chay-kho`. Nên các việc sau là **chưa thử**: đăng thật theo lịch lên YouTube, Facebook, Zalo; `dang.py` chạy do lịch gọi (cửa sổ trình duyệt hiện lúc không ai ngồi máy); lịch chạy khi máy ngủ, tắt, khoá màn hình hoặc chưa đăng nhập; Task Scheduler Windows với tài khoản đặt mật khẩu bắt buộc; mức giới hạn từng nền tảng so với trang trợ giúp của họ.
- Video quay bằng điện thoại có cờ xoay (hình lưu ngang, hiển thị dọc) được đọc đúng khung dọc (đã thử một tệp xoay 90 độ trên Mac).

