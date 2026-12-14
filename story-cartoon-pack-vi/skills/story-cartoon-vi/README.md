# Hoạt hình kể chuyện từ ảnh: làm video truyện có giọng, phụ đề, nhạc, không tốn credit

Bộ skill này cho AI (Antigravity hoặc Claude Code) làm video dọc 1080x1920 kể chuyện từ **ảnh bạn tạo bằng ChatGPT**: AI viết kịch bản cảnh và in câu lệnh ảnh (dán vào ChatGPT, nhân vật giữ nguyên nhờ đoạn mô tả lặp ở đầu mọi câu), bạn thả ảnh vào thư mục, máy thêm **chuyển động (đẩy vào, lùi ra, lia, rung nhẹ, thở), lấp lánh/bụi bay, giọng đọc, phụ đề khớp từng từ, nhạc nền của bạn** rồi xuất MP4.

- Dựng chạy hoàn toàn trên máy bạn (Mac hoặc Windows): **không tốn credit**, không gửi video đi đâu.
- **Máy không tự tạo ảnh.** Ảnh do bạn tạo ở ChatGPT. Ảnh ChatGPT không có hình mờ (đo 06/12/2026); ảnh Google Flow và Gemini ở Việt Nam có hình mờ sao 4 cánh ở góc dưới phải. Máy chỉ **báo** hình mờ, **không xoá, không che, không cắt**.
- Không tạo nhạc AI, không hiệu ứng âm thanh: nhạc là bài bạn tải từ thư viện âm thanh của YouTube và thả vào `nhac/`.

## Cài một dòng (cách dễ nhất)
Mac (Terminal):
```
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon-vi.sh | bash
```
Windows (PowerShell):
```
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon-vi.ps1 | iex
```
Bộ cài tự lấy Python 3.12, Pillow, numpy, Playwright, ffmpeg (và một Chromium riêng nếu máy chưa có Chrome hoặc Edge) vào thư mục `~/.story-cartoon`; không cần mật khẩu quản trị; mặc định chỉ cài skill cho Antigravity; KHÔNG đè skill cùng tên đã có (gặp thì dừng, in dòng lệnh để bạn tự quyết). Mac: lần đầu nạp numpy/Pillow, macOS có thể kiểm chữ ký vài phút, đừng tắt cửa sổ. Cài xong mở lại Antigravity và gõ: "Dùng skill story-cartoon-vi, kiểm máy giúp tôi rồi làm video hoạt hình kể chuyện". Gỡ: xoá `~/.story-cartoon` và thư mục skill `story-cartoon-vi`.

Phần dưới là cách cài thủ công (khi bạn đã có Python/ffmpeg hoặc muốn tự làm từng bước).

## Cần có gì
| Thứ | Cách có | Bắt buộc |
|---|---|---|
| Python 3.9 trở lên | Mac: `brew install python`; Windows: python.org | có |
| Pillow, numpy, Playwright | xem dòng cài bên dưới | có |
| ffmpeg | Mac: `brew install ffmpeg`; Windows PowerShell: `winget install Gyan.FFmpeg` | có |
| Google Chrome (hoặc Edge có sẵn trên Windows) | tải từ google.com/chrome | có |
| ChatGPT (tài khoản của bạn, trình duyệt của bạn) | tạo ảnh | có (hoặc tự có ảnh khổ dọc 9:16) |
| whisper.cpp + một model | phụ đề khớp từng từ (không có thì máy ước lượng, lệch ~0,1-0,3 s) | không |
| OmniVoice / rembg | giọng AI **phi thương mại** / tách nền nhân vật | không |

Cài thư viện Python vào một thư mục riêng (không đụng Python của máy):
- Mac: `python3 -m venv ~/.story-cartoon/venv` rồi `~/.story-cartoon/venv/bin/python -m pip install pillow numpy playwright`
- Windows (PowerShell): `py -3 -m venv $HOME\.story-cartoon\venv` rồi `$HOME\.story-cartoon\venv\Scripts\python.exe -m pip install pillow numpy playwright`

Kiểm lại bất cứ lúc nào (không cài, không sửa gì): `python scripts/check.py` (dùng python của venv). Thiếu gì nó in dòng THIẾU và cách cài.

## Cài skill vào Antigravity hoặc Claude Code
Chép **cả thư mục `story-cartoon-vi`** (thư mục chứa SKILL.md này) vào thư mục skill của công cụ bạn dùng rồi mở lại công cụ:
- Antigravity: `~/.gemini/config/skills/` (hoặc `~/.gemini/antigravity/skills/`)
- Claude Code: `~/.claude/skills/`
Chép tay để bạn biết rõ cái gì được đặt ở đâu. Gỡ bằng cách xoá thư mục đó.

## Làm video đầu tiên
Mở Antigravity hoặc Claude Code, nói: **"Dùng skill story-cartoon-vi, làm cho tôi video hoạt hình kể chuyện về ..."**. AI sẽ:
1. Hỏi ý tưởng, nhân vật, độ dài, và **kênh có kiếm tiền không** (để chọn cách lấy giọng đúng giấy phép).
2. Viết kịch bản và **dừng cho bạn đọc lại** (AI có thể bịa số liệu).
3. In **câu lệnh ảnh** từng cảnh để bạn dán vào ChatGPT (từ cảnh 2 đính ảnh cảnh 1); bạn tải ảnh về `anh/`.
4. **Kiểm hình mờ** bốn góc ảnh (chỉ báo) và kiểm thư mục.
5. Tạo giọng (hoặc bảo bạn thu giọng), **bạn nghe thử bằng tai**; bạn thả nhạc vào `nhac/`.
6. Chụp thử vài khung, dựng MP4, tự xem lưới ảnh, chấm điểm, sửa tới khi đạt, rồi đưa bạn đường dẫn `xuat/phim-1.mp4` kèm **thời gian từng bước, credit đã tốn (0), giấy phép từng thành phần**.

Tự thử không qua AI: `vi-du/ngua-van.json` là kịch bản mẫu "Vì sao ngựa vằn có sọc?" (8 cảnh). Tạo thư mục dự án, chép JSON thành `kich-ban.json`, chạy `python scripts/prompts.py kich-ban.json` để lấy câu lệnh ảnh; skill KHÔNG kèm ảnh mẫu (không rõ có đặt công khai được không), bạn tạo ảnh của bạn.

## Video ngang cho YouTube
Mặc định video dọc 1080x1920 (TikTok, Shorts, Reels). Muốn video ngang 1920x1080 cho YouTube thường, thêm `"khung": "ngang"` vào kich-ban.json và dùng ảnh khổ ngang 16:9 (`prompts.py` tự in câu lệnh ảnh khổ ngang). Khung ngang mới thử với ảnh cắt từ ảnh dọc, chưa thử với ảnh 16:9 thật.

## Thư mục dự án
```
du-an/
  kich-ban.json      kịch bản (lời, mô tả ảnh, chuyển động)
  anh/               a1.png, a2.png ... (tên bất kỳ, sắp theo số tự nhiên); a3.lop.png = lớp nhân vật tách nền (tuỳ chọn)
  giong/             cau-01.wav ... (mỗi cảnh một tệp; voice.py tạo hoặc chuẩn hoá)
  nhac/              bài nhạc của bạn + nguon.txt (tên bài, dòng ghi nguồn)
  xuat/              phim-1.mp4, lưới ảnh, soat.json, giấy phép
```

## Giọng đọc: chọn theo giấy phép
| Cách | Giá | Điều cần biết |
|---|---|---|
| **Tự thu giọng mình** (khuyên dùng) | miễn phí | Giọng của bạn, không dính giấy phép ai. **Nên chọn khi kênh kiếm tiền.** |
| **OmniVoice** (chạy trên máy hoặc Colab) | miễn phí | Mã Apache-2.0 nhưng **trọng số model là CC-BY-NC: cấm dùng thương mại.** Chỉ để học, thử, video không kiếm tiền. |
| **Gemini TTS bậc miễn phí** | miễn phí có điều kiện | Khoá lấy từ dự án Google AI Studio **không gắn thanh toán**; ~10 lượt/ngày/model; Google có thể dùng chữ bạn gửi để cải thiện sản phẩm. Đường gọi chưa được thử ở bản này. |

## Lưu ý Windows và macOS
- Windows PowerShell: nếu chuyển kết quả của script ra tệp (`> log.txt`) mà chữ tiếng Việt bị hỏng, chạy trước `[Console]::OutputEncoding=[Text.Encoding]::UTF8`. Chạy trực tiếp trên cửa sổ không bị.
- Mac: lần đầu một thư viện Python (numpy, Pillow) được nạp, macOS có thể kiểm chữ ký rất lâu (đo được 12 phút trên một máy đang tải nặng) rồi mọi lần sau nhanh; đừng giết tiến trình sớm.
- whisper.cpp có thể cài rồi mà chạy lỗi (đo thật: bản Windows trên một máy báo `GGML_ASSERT(buffer)`); khi đó máy tự ước lượng mốc từ và báo.

## Thời gian dựng (đo thật 07/12/2026, video 47 giây, 8 cảnh, 1080x1920, 30 khung/giây)
| Máy | Tổng một lần dựng | Ghi chú |
|---|---|---|
| Mac M1 Pro 10 nhân | khoảng 100 giây | máy có người dùng, tải cao; vẽ 1407 khung bằng Chrome mất 70 giây |
| Windows 11, Ryzen 5 3500 (6 nhân), GTX 1660 SUPER | khoảng 156 giây | máy có người dùng; whisper.cpp trên máy này lỗi nên phụ đề dùng mốc ước lượng |
Đây chỉ là mức tham khảo, máy của bạn có thể chậm hơn hoặc nhanh hơn. Ảnh phóng, giọng và nhạc ghép thêm khoảng 5 đến 10 giây.

## Hỏi nhanh
- **Máy treo giữa chừng?** Chạy lại đúng lệnh; khung đã vẽ được giữ, chỉ vẽ tiếp phần thiếu.
- **Ảnh mềm?** Ảnh nhỏ hơn 1080x1920 phải phóng; máy phóng bằng Lanczos và làm nét nhẹ. Ảnh càng lớn càng nét.
- **Nhân vật không nháy mắt, không cử động tay chân?** Đúng: nguồn là ảnh tĩnh. Có chuyển động máy quay, hạt lấp lánh, và (tuỳ chọn, có tách lớp) nhún/thở theo giọng.
- **Ảnh bị báo có hình mờ?** Máy chỉ báo. Hãy tạo lại ảnh bằng ChatGPT; đừng xoá hình mờ.
- **Muốn nhạc khác?** `"nhac": {"tep": "nhac/ten.mp3"}`; ghi tên bài và điều kiện ghi nguồn vào `nhac/nguon.txt`.

## Giấy phép các thành phần
Phông Be Vietnam Pro (SIL OFL 1.1, `khung/font/OFL.txt`). Mã dựng và chuyển động trong bộ này do người làm bộ viết. Ảnh, giọng, nhạc là của bạn, theo điều khoản của công cụ/thư viện bạn dùng (máy in bảng giấy phép sau mỗi lần dựng).

## Thay đổi
- **Bản 1.1 (07/12/2026):** hình và kịch bản y như bản 1.0. Ba chỗ sửa sau lần chạy thật trên Windows 11: (1) bộ cài nâng cấp được từ bản 1.0 (skill chưa sửa tay được nâng lên, bản cũ cất ở `~/.story-cartoon/sao-luu-skill`; skill sửa tay thì dừng như cũ, mã thoát 3); dấu vân tay thư mục sắp theo đường dẫn dạng chữ POSIX nên giống nhau ở Mac và Windows; (2) lần dựng đầu sau khi mở Chrome mới có thể mở đầu bằng vài khung đen mà vẫn báo XONG: nay máy khởi động nóng trước khung 0, kiểm từng khung chụp, chụp lại khung đen/trống hoặc ảnh chụp báo lỗi (tối đa 4 lần), vẫn hỏng thì báo LỖI, thoát mã 2, không xuất video; (3) dòng "Thời gian" của bộ cài tính cả bước chép skill. Dựng cùng đầu vào vẫn ra đúng cùng một tệp MP4 trên Mac (đo: ba lần dựng cùng md5); trên Windows có GPU độ sáng có thể lệch nhẹ giữa các lần dựng.
