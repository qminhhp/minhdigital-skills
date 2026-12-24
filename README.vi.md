English: [README.md](README.md)

# minhdigital-skills

**Tệp dự án (không phải skill):** `blender-noahs-ark-vi/` và `blender-noahs-ark-en/` có câu lệnh, `noah.py` và `assemble.py` do AI viết cho phim ngắn 3D "Nôê và con tàu" làm bằng Blender + AI (08/12/2026).

Bộ skill tiếng Việt cho trợ lý AI lập trình (Claude Code và các agent đọc được `SKILL.md`): làm việc văn phòng, dựng video ngắn, SEO và website, xử lý dữ liệu bằng AI. Mỗi skill là một thư mục tự chứa: một file `SKILL.md` hướng dẫn cho AI, kèm script Python và dữ liệu mẫu giả nếu cần.

Kho này do Quang Minh (minhdigital.com) biên soạn từ các việc đã làm thật hằng ngày, rồi làm sạch để chia sẻ. Mọi skill đều miễn phí, một bản duy nhất, đầy đủ tính năng. Dùng cho việc của riêng bạn; không được bán lại (xem LICENSE).

## Kho này là gì

- `skills/<tên>/SKILL.md`: hướng dẫn cho AI (khi nào dùng, các bước, luật bắt buộc, lưu ý), theo chuẩn Agent Skills.
- `skills/<tên>/scripts/`: script Python chạy được trên Python 3.10 trở lên. Lệnh nào chỉ chạy trên Mac đều ghi rõ "chỉ Mac".
- `skills/<tên>/vi-du/`: dữ liệu mẫu tự tạo để thử trước khi dùng dữ liệu thật.
- `practice-docs/`: tài liệu để tập, không phải skill (xem bên dưới).
- [`DOWNLOADS.vi.md`](DOWNLOADS.vi.md): zip của mọi skill, đính ở [GitHub Release](https://github.com/qminhhp/minhdigital-skills/releases).
- `legacy/`: bộ video đầu tiên đã đóng băng (`video-antigravity-legacy-vi`), giữ cho người đang dùng.
- `install/`: mã nguồn các bộ cài một dòng (`edit-videos*`, `stickman-3d*`, `video-3d-code*`, `story-cartoon*`, `video-styles*`, `blender-1-prompt*`), lấy thẳng từ kho này qua raw.githubusercontent.com (địa chỉ cũ minhdigital.com/install/ vẫn chạy).

Tên thư mục skill là tiếng Anh kiểu chữ thường nối gạch (đổi ngày 07/12/2026, xem "Đổi tên ngày 07/12/2026" bên dưới); skill trong các bộ tiếng Việt có đuôi `-vi`.

Mỗi `SKILL.md` có mục **Lưu ý** ghi rõ phần đã chạy thật, phần chưa thử thật, và các cảnh báo (điều khoản dịch vụ, bản quyền, quyền riêng tư).

## Cài một skill

### Vào Claude Code

Chép thư mục skill vào `~/.claude/skills/` (cho mọi dự án) hoặc `.claude/skills/` trong dự án (chỉ dự án đó), rồi mở lại Claude Code.

Mac hoặc Linux:
```bash
git clone https://github.com/qminhhp/minhdigital-skills.git
mkdir -p ~/.claude/skills
cp -R minhdigital-skills/skills/word-docs ~/.claude/skills/
```

Windows (PowerShell):
```powershell
git clone https://github.com/qminhhp/minhdigital-skills.git
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse minhdigital-skills\skills\word-docs "$env:USERPROFILE\.claude\skills\"
```

Cài tất cả: chép mọi thư mục con của `skills/`. Một số skill gọi skill khác (ví dụ `kb-style-design` dùng `chatgpt-images`), nên để chúng cạnh nhau trong cùng thư mục skill.

Sau khi chép, nói với AI một câu tự nhiên, ví dụ "Soạn công văn gửi đối tác về việc lùi lịch giao hàng". AI sẽ tự nạp skill phù hợp.

### Vào agent khác

Mọi agent đọc được `SKILL.md` (frontmatter có `name` và `description`, phần thân là hướng dẫn) đều dùng được: chép thư mục skill vào thư mục skill của agent đó (xem tài liệu của agent, ví dụ Codex dùng `~/.codex/skills/`), hoặc chỉ cho agent đường dẫn tới file `SKILL.md` và dặn "làm theo skill này". Script đều là Python thường, gọi được từ dòng lệnh, không phụ thuộc agent nào.

### Cần có

- Python 3.10 trở lên (Mac gõ `python3`, Windows gõ `python` hoặc `py -3`).
- Thư viện và công cụ theo từng skill (cột "Cần thêm" trong bảng và mục "Cài đặt" của `SKILL.md`): ví dụ `pip install python-docx openpyxl python-pptx`, `ffmpeg`, `playwright`.

## Danh sách skill

### Văn phòng

| Skill | Tên | Làm gì | Cần thêm |
|---|---|---|---|
| [`word-docs`](skills/word-docs/) | Làm Word | Soạn công văn, tờ trình, báo cáo dài có mục lục và bảng, hoặc điền vào file Word mẫu của công ty mà giữ nguyên logo và đầu trang. Có 14 loại văn bản (biên bản họp, quyết định, thư mời, báo cáo tuần/tháng…), điền hàng loạt từ CSV, soát khớp ghi chú gốc, xuất PDF. | Python |
| [`excel-workbooks`](skills/excel-workbooks/) | Làm Excel | Biến danh sách thô (CSV hoặc Excel) thành sổ có công thức thật, bảng tổng hợp theo nhóm và biểu đồ thật. Có so sánh hai kỳ, báo cáo lặp một lệnh, tám mẫu báo cáo dựng sẵn. | Python |
| [`slide-decks`](skills/slide-decks/) | Làm slide | Bộ slide PowerPoint gọn chữ, không tràn khung, có ghi chú cho người nói, dùng được file slide mẫu của công ty. | Python |
| [`bulk-quotes`](skills/bulk-quotes/) | Báo giá hàng loạt | Mỗi khách một file Word từ một mẫu và một danh sách khách. Tiền do code tính: thành tiền, VAT, tổng, số tiền bằng chữ. Có mẫu theo ngành, chạy lại chỉ khách lỗi hoặc mới, kiểm từng khách. | Python |
| [`contract-review`](skills/contract-review/) | Soát hợp đồng | So bản mình gửi với bản khách sửa để thấy chỗ thêm, bớt, đổi, rồi soát rủi ro theo 8 nhóm điều khoản. Không phải tư vấn pháp lý. Có checklist cho 6 loại hợp đồng, so ba bản, đọc hợp đồng scan. | Python |
| [`prompt-library`](skills/prompt-library/) | Câu lệnh mẫu | Thư viện câu lệnh tiếng Việt cho giấy tờ, số liệu, thư từ, họp hành, bán hàng, chăm sóc khách, nhân sự; cách giao việc cho AI và danh sách thứ không đưa cho AI. | Không cần gì thêm |
| [`talk-writer`](skills/talk-writer/) | Soạn bài thuyết trình | Soạn bài nói, workshop, bài giảng bằng hộp đồ nghề kỹ thuật nói; có máy chấm bài và xuất trang đọc. Có xuất slide thành ảnh và dựng video tập nói. | Python |
| [`mac-image-ocr`](skills/mac-image-ocr/) | Đọc chữ trong ảnh (Mac) | Đọc chữ trong ảnh chụp, ảnh scan, hoá đơn, bảng giá bằng bộ đọc chữ có sẵn của máy Mac (hỗ trợ tiếng Việt), ra văn bản. Ảnh không gửi lên mạng. | Máy Mac, công cụ lập trình của Apple (swift) |

### Video

| Skill | Tên | Làm gì | Cần thêm |
|---|---|---|---|
| [`video-edit`](skills/video-edit/) | Dựng video ngắn (bản gọn) | Từ clip quay thô ra video dọc 9:16: cắt, ghép, chữ lên hình, phụ đề, nhạc nền, chỉnh màu, xuất MP4 cho TikTok/Reels/Shorts; chạy cả chuỗi bảy bước bằng một lệnh. Phần đăng nằm ở `video-edit-and-post`. | ffmpeg, Python |
| [`video-edit-and-post`](skills/video-edit-and-post/) | Tự dựng và đăng video | Thả clip quay thô, AI dựng video dọc 9:16, bạn duyệt xong nói 'đăng đi' thì AI đăng lên YouTube Shorts, Facebook Reels và gửi vào nhóm Zalo. Có hẹn lịch đăng 7 ngày và kiểm tệp trước khi hẹn. | ffmpeg, Python, Playwright, tài khoản các nền tảng |
| [`video-transcribe`](skills/video-transcribe/) | Bóc lời video thành chữ | Bóc lời nói thành chữ có mốc giây cho clip trong thư mục hoặc link YouTube; tự chọn nguồn lời tốt hơn giữa phụ đề có sẵn và nhận giọng; bắt lỗi 'ảo giác' (model bịa câu trên nền nhạc). Có hàng chờ nhiều clip chạy tiếp được khi bị đứt, soát lại bằng model lớn hơn. | Python, ffmpeg, Whisper (mlx trên Mac hoặc faster-whisper) |
| [`auto-subtitles`](skills/auto-subtitles/) | Thêm phụ đề tiếng Việt | Từ lời đã bóc tạo phụ đề tiếng Việt in thẳng vào video 9:16 (chia dòng đúng nhịp, font hỗ trợ dấu, vùng an toàn của TikTok/Reels) hoặc xuất file .srt. Có 5 kiểu phụ đề (viền, hộp, nền màu, bóng, karaoke) và nhấn từ khoá. | ffmpeg, Pillow, Python |
| [`video-color-grade`](skills/video-color-grade/) | Chỉnh màu video | Chỉnh màu bằng ffmpeg theo 4 kiểu có sẵn (nhẹ, điện ảnh, mạnh, sáng), tự đẩy sáng cảnh tối không nhấp nháy, giữ màu da; xem ảnh thử và đoạn so trái/phải trước khi xuất cả video. Không đụng file gốc. | ffmpeg |
| [`music-mix-under-voice`](skills/music-mix-under-voice/) | Trộn nhạc nền không át giọng | Đặt nhạc nền vào video ở mức không lấn giọng nói (đo độ lớn theo LUFS, hạ nhạc khi có lời) và kiểm file thành phẩm xem nhạc có át giọng không. | ffmpeg, Python, file nhạc người dùng có bản quyền |
| [`voice-clone`](skills/voice-clone/) | Tạo giọng đọc bằng giọng của mình | Tạo giọng đọc từ chính giọng của bạn để lồng tiếng video theo từng câu; sửa một câu chỉ tạo lại câu đó; có bảng sửa từ cho chữ tiếng Việt đọc sai. Có bảng sửa từ nhiều định dạng, tự đọc số, ngày, tiền thành chữ. | Python, Mac Apple Silicon hoặc Windows, mẫu giọng 10–15 giây của chính mình |
| [`raw-clip-inspect`](skills/raw-clip-inspect/) | Soi clip quay thô trước khi dựng | Đo clip mờ, rung, tối, cháy sáng, che ống kính, quá ngắn, không có tiếng; ghép ảnh lưới có nhãn giây để AI hoặc bạn nhìn nhanh clip nào bỏ, clip nào xoay sai chiều. | ffmpeg, Python, Pillow |
| [`video-frame-reader`](skills/video-frame-reader/) | Đọc khung hình video | Mỗi giây lấy ít nhất một khung, đo điểm cắt cảnh, cú máy, chữ trên hình (OCR), có người hay không; AI mô tả từng đoạn; ra bảng nhãn. Dùng để 'xem' video thay người hoặc kiểm chất lượng. Mô tả cảnh bằng AI cho nhiều video một lệnh. | Python, ffmpeg, khoá API Claude hoặc gói Claude |

### Chuỗi dựng video có máy soát (sáu skill đi cùng nhau)

| Skill | Tên | Làm gì | Cần thêm |
|---|---|---|---|
| [`footage-manager`](skills/footage-manager/) | Quản lý clip quay thô | Quét thư mục clip, đặt tên theo giờ quay, lập sổ `so-source.csv`, tạo bản xem nhẹ 540p, tuỳ chọn đẩy lên Google Drive qua rclone. | ffmpeg, Python |
| [`footage-analysis`](skills/footage-analysis/) | Phân tích clip quay thô | Bóc lời có mốc giây từng từ (bắt câu "bịa" trên nền gió, nhạc), lưới ảnh 1 khung/giây để AI xem, phân tích từng đoạn rồi gộp thành một bản text. | ffmpeg, Python, Whisper |
| [`narrated-video`](skills/narrated-video/) | Dựng video tường thuật | Cắt theo câu đã bóc lời, phụ đề theo cụm có nhấn từ khoá, cảnh phụ, nhạc nền tự hạ khi có tiếng, -14 LUFS; từ chối dựng khi chưa soát chữ. | ffmpeg, Python, Whisper |
| [`caption-proofread`](skills/caption-proofread/) | Soát chữ trước khi dựng | Nghe lại từng câu bằng model lớn hơn, đối chiếu chữ sẽ in, liệt kê mã số, số liệu, từ lạ để hỏi người dùng; bắt chữ sai âm tiết cho video thẻ chữ. | Python, Whisper |
| [`video-quality-check`](skills/video-quality-check/) | Soát video thành phẩm | Số đo của máy (đứng hình, giật, âm lượng, nháy sáng, vùng an toàn của chữ) cộng lưới ảnh; chấm 0–10 theo tiêu chí, ghi lỗi theo giây. | ffmpeg, Python |
| [`video-refine`](skills/video-refine/) | Sửa video cho đạt | Sửa đúng chỗ lỗi trong kế hoạch, dựng lại, soát lại, tối đa 3 vòng, có nhật ký từng vòng. | ffmpeg, Python |

### Bộ dựng video v3 (Antigravity, Claude Code, Codex)

Hai bộ tự chứa, mỗi bộ có bộ cài riêng (`cai-dat.py`), font và mười skill; làm 4 loại video, mỗi loại ra khổ dọc 9:16 và ngang 16:9, tiết kiệm hạn mức gói miễn phí (script làm phần nặng, AI chỉ điền kế hoạch nhỏ). Giọng đọc: tự thu bằng điện thoại; giọng của chính bạn tạo bằng OmniVoice trên GPU miễn phí của Google Colab (công cụ dòng lệnh Colab chính chủ, dễ nhất cho người mới) hoặc ngay trên máy; file giọng có sẵn `cau-01.wav`...; hoặc Gemini (cần khoá Google AI Studio của dự án không gắn thanh toán).

**Cài một dòng (bản 9, khuyên dùng)**: tự lấy Python 3.12 và ffmpeg riêng vào `~/.edit-ai`, không cần quyền quản trị, mặc định chỉ cài cho Antigravity. Mã nguồn bộ cài ở [`install/`](install/).

| | Mac (Terminal) | Windows (PowerShell) |
|---|---|---|
| Tiếng Việt | `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos-vi.sh \| bash` | `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos-vi.ps1 \| iex` |
| English | `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos.sh \| bash` | `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos.ps1 \| iex` |

Cài thủ công (máy đã có Python 3.10+ và ffmpeg):

| Thư mục | Ngôn ngữ | Cài |
|---|---|---|
| [`video-pack-v3-vi/`](video-pack-v3-vi/) | Tiếng Việt | `python3 video-pack-v3-vi/cai-dat.py --chi claude` (Windows: `py -3 video-pack-v3-vi\cai-dat.py --chi claude`; bỏ `--chi ...` để cài cho mọi trợ lý tìm thấy) |
| [`video-pack-v3-en/`](video-pack-v3-en/) | English | `python3 video-pack-v3-en/cai-dat.py --only claude` |

Đọc `README.md` trong từng thư mục để biết mười skill và luồng làm việc.

### Skill làm video người que 3D (Antigravity, Claude Code, Codex)

Một skill, hai bản (Việt, Anh): AI viết lời và một file JSON kịch bản, máy dựng video dọc 1080x1920 kiểu người que trong bối cảnh 3D (lớp học, công viên, siêu thị, cắm trại ban đêm, phòng ngủ, văn phòng, bếp, đường phố) có giọng, phụ đề khớp từng từ, nhạc nền nhẹ. Chạy trên máy bạn bằng Chrome và ffmpeg: không tốn credit, không hình mờ, không gửi video đi đâu.

**Cài một dòng (bản 1.3.1)**: tự lấy Python 3.12, thư viện, ffmpeg riêng vào `~/.nguoi-que` (và một Chromium riêng nếu máy chưa có Chrome hoặc Edge), không cần quyền quản trị, mặc định chỉ cài cho Antigravity, KHÔNG đè skill cùng tên đã có (gặp thì dừng, in dòng lệnh để bạn tự quyết). Mã nguồn bộ cài ở [`install/`](install/). Đã có bản 1.1, 1.2 hoặc 1.3 trên máy: dán lại đúng dòng lệnh; skill 1.1, 1.2 hoặc 1.3 chưa sửa tay được nâng lên, cả trên Windows (bản cũ cất ở `~/.nguoi-que/sao-luu-skill/`), skill bạn đã sửa tay thì bộ cài dừng và hỏi.

| | Mac (Terminal) | Windows (PowerShell) |
|---|---|---|
| Tiếng Việt | `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/stickman-3d-vi.sh \| bash` | `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/stickman-3d-vi.ps1 \| iex` |
| English | `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/stickman-3d.sh \| bash` | `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/stickman-3d.ps1 \| iex` |

Cài thủ công (máy đã có Python 3.10+ và ffmpeg):

| Thư mục | Ngôn ngữ | Cài |
|---|---|---|
| [`stickman-3d-pack-vi/`](stickman-3d-pack-vi/) | Tiếng Việt | `python3 stickman-3d-pack-vi/cai-dat.py --chi claude` (Windows: `py -3 stickman-3d-pack-vi\cai-dat.py --chi claude`; bỏ `--chi ...` để cài cho Antigravity) |
| [`stickman-3d-pack-en/`](stickman-3d-pack-en/) | English | `python3 stickman-3d-pack-en/cai-dat.py --only claude` |

**Đã thử tới đâu (07/12/2026):** bộ cài `.sh` trên một Mac chip Apple, trong thư mục nhà tạm (cài mới, chạy lại, nâng cấp từ 1.1, gặp skill sửa tay thì dừng, dựng thử). Bộ cài Windows `.ps1` ĐÃ chạy thật trên một máy Windows 11 Pro (Windows PowerShell 5.1, Ryzen 5 3500, GTX 1660 SUPER, có Chrome): cài mới 28 giây, chạy lại 1 giây, bản tiếng Anh 2 giây, dựng thử 2 cảnh (13,7 giây video) hết 77 giây, mỗi số một lần đo. Bản 1.3 thử lại trên đúng máy đó (thư mục nhà tạm, hồ sơ Chrome mới mỗi lần dựng): nâng cấp từ 1.1 (Việt và Anh) và từ 1.2 không cần đặt biến thay, mã 0; skill sửa tay vẫn dừng mã 3; dựng 3 lần liên tiếp cả 3 ra video, 0 khung đen trong 60 khung đầu, nhưng ở 2 trong 3 lần Chrome mất ngữ cảnh WebGL ngay ở khung đầu và máy tự mở lại trình duyệt (1 lần và 6 lần, lần dài nhất hết 209 giây thay vì khoảng 87 giây); ở một đợt thử trước có 1 trong 3 lần dừng với LỖI mã 2, không xuất video, khi chưa nghỉ lâu giữa các lần mở lại. Hình dựng trên Windows giống nhau bằng mắt nhưng không chắc từng byte; trên Mac ba lần dựng ra cùng một tệp. Lần chạy 1.2 đó tìm ra hai lỗi, đã sửa ở bản 1.2: dòng `irm | iex` nay trả mã kết quả qua `$LASTEXITCODE`, và dòng "Máy:" ghi đúng Windows 11. Đo thêm sau đó (07/12/2026, bản vẫn là 1.3): Chrome mất WebGL chỉ thấy khi chạy trong tác vụ hẹn giờ của tài khoản SYSTEM (phiên 0). Cùng máy, cùng phép thử 2 cảnh, 3 lần dựng liên tiếp: chạy trong phiên màn hình của người đang đăng nhập thì 9 lần dựng, 0 lần mất, 73 đến 83 giây mỗi lần; chạy trong phiên 0 thì nhiều lần mất ngay khung đầu, có lần dừng với LỖI mã 2; các cờ Chrome thử trong phiên 0 (n=6 mỗi kiểu: mặc định 2 trong 6 lần có mất, `--use-angle=d3d11` 5 trong 6, `--disable-gpu-watchdog` 3 trong 6, `--in-process-gpu` 5 trong 6) không giảm được, vẽ bằng CPU chậm gấp khoảng 4 lần. Trên Windows hãy chạy từ cửa sổ dòng lệnh trên màn hình đăng nhập, đừng chạy từ dịch vụ, tác vụ hẹn giờ SYSTEM hay SSH (chưa đo riêng SSH; một máy Windows). Chưa thử: Windows 10 cũ, PowerShell 7, máy thiếu `curl.exe` hoặc `tar.exe`, máy chỉ có Edge hoặc không có Chrome/Edge (nhánh Chromium riêng), giọng OmniVoice/Gemini và whisper.cpp trên Windows, Mac Intel, cả luồng AI trong Antigravity.

Giọng đọc: tự thu giọng mình là cách an toàn nhất; OmniVoice miễn phí nhưng trọng số model là CC-BY-NC (chỉ phi thương mại). Đọc `README.md` trong từng thư mục.

### Skill làm video 3D bằng code (Antigravity, Claude Code, Codex)

Một skill, hai bản (Việt `video-3d-code-vi`, Anh `video-3d-code`): AI viết lời và một file JSON kịch bản, máy vẽ cảnh 3D thật bằng Three.js trong Chrome chạy ẩn trên máy bạn: nhân vật ghép từ khối cơ bản có khớp (robot, người khối, thú tròn), 16 hành động, 10 biểu cảm, phòng khách hoàng hôn và 8 bối cảnh khác, 5 phong cách chọn bằng một từ (low-poly, toon, đất sét, giấy cắt, tay vẽ). Ra MP4 dọc 1080x1920 hoặc ngang 1920x1080 có giọng, phụ đề khớp từng từ và nhạc tự tạo: không tốn credit, không hình mờ, không gửi video đi đâu, hình không phải ảnh AI.

**Cài kiểu dự án (tải về, đọc, rồi mới chạy)**: mọi thứ nằm trong MỘT thư mục bạn tạo (skill ở `.agents/skills/`, Python và ffmpeg riêng ở `.video-3d/`, kèm `AGENTS.md` là luật an toàn cho AI). Không ghi vào `~/.gemini`, `~/.claude`, `~/.codex`, không cần quyền quản trị, không đè skill hay `AGENTS.md` đã có. Mã nguồn bộ cài ở [`install/`](install/). Mac (Terminal), dán từng dòng một:

```
mkdir video-3d && cd video-3d
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-3d-code-vi.sh -o install-3d.sh
less install-3d.sh
bash install-3d.sh
```

Windows (PowerShell), dán từng dòng một:

```
mkdir video-3d; cd video-3d
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-3d-code-vi.ps1 -OutFile install-3d.ps1
notepad install-3d.ps1
powershell -ExecutionPolicy Bypass -File .\install-3d.ps1
```

Bản tiếng Anh: đổi `video-3d-code-vi` thành `video-3d-code` ở hai địa chỉ web. Cài xong, mở Antigravity, bấm Add Folder hoặc New Project rồi chọn thư mục `video-3d` (bước bấm tay duy nhất).

Cài tay (máy đã có Python 3.10+ và ffmpeg): trong thư mục dự án chạy `python3 <đường dẫn>/video-3d-code-pack-vi/install.py --vao-du-an .` (bản Anh: `video-3d-code-pack-en/install.py --in-project .`).

| Thư mục | Ngôn ngữ |
|---|---|
| [`video-3d-code-pack-vi/`](video-3d-code-pack-vi/) | Tiếng Việt |
| [`video-3d-code-pack-en/`](video-3d-code-pack-en/) | English |

**Đã thử tới đâu:** trên một Mac M1 Pro: 5 phong cách trên cảnh chuẩn, khổ ngang, truyện 8 cảnh có giọng tiếng Việt và tiếng Anh, demo 16 hành động; soát bằng số 0 lỗi ở các bản dựng cuối (riêng khổ ngang có một đỉnh giật). Bộ cài chạy trong thư mục nhà tạm trên Mac (mã thoát 0, khoảng 13 giây), không đụng thư mục skill thật. Điểm phong cách (toon 8,0, low-poly 7,5, giấy cắt 7,0, đất sét 6,5, tay vẽ 6,0 trên 10) do chính AI chấm trên một cảnh (n=1), chưa có người chấm thứ hai. Bộ cài Windows `.ps1` ĐÃ chạy thật trên một máy Windows 11 Pro (07/12/2026, thư mục nhà tạm, Windows PowerShell 5.1, GTX 1660 SUPER): cài bản 1.0 từ web rồi nâng cấp lên 1.1 mã 0, không còn dòng LƯU Ý thừa; dựng thử 3 lần với hồ sơ Chrome mới mỗi lần, 0 khung đen, máy soát cho cùng số đo như trên Mac; ở 2 trong 9 lần dựng (ba đợt, mỗi đợt 3 lần) Chrome mất ngữ cảnh WebGL (một lần giữa chừng, ở giây 1,77) và máy tự mở lại trình duyệt, video ra cùng md5 với các lần khác (những lần đó chạy trong tác vụ hẹn giờ SYSTEM, phiên 0). Bản 1.1.1 thử lại trên đúng máy đó: nâng cấp từ 1.1 (Việt và Anh) mã 0, skill sửa tay thì dừng mã 3; dựng cảnh chuẩn 3 lần trong phiên màn hình của người đang đăng nhập: 0 lần mất WebGL, 44 đến 48 giây mỗi lần, máy soát 0 mốc, ra hai kiểu tệp (hai lần giống hệt, một lần khác 177 byte); cả 7 ví dụ mẫu qua máy soát 0 mốc, ba cảnh cố ý cắt hoặc sát mép khung vẫn bị bắt (6, 6, 6 mốc); trên Mac ba lần dựng ra cùng một tệp. **Chưa thử:** Windows 10 cũ, PowerShell 7; Antigravity chưa chạy trọn quy trình (mới chạy từng script và bộ cài); Mac Intel; nghe nhạc và hiệu ứng bằng tai. Giọng: tự thu giọng mình là cách an toàn nhất; OmniVoice miễn phí nhưng trọng số model là CC-BY-NC (chỉ phi thương mại). Three.js MIT, phông Be Vietnam Pro OFL.

### Skill video theo phong cách bằng code (Antigravity, Claude Code, Codex)

Một skill, hai bản (Việt `video-styles-vi`, Anh `video-styles`): chọn đề và một trong **16 phong cách** (người que thế giới 3D, X-quang bóc lớp, bảng trắng bút dạ, bản vẽ kỹ thuật, tờ báo, sách tranh, rối bóng, ống cao su, truyện tranh liệt kê, thế giới khối, vật bóng, đất nặn stop-motion, thành phố đồ chơi, pixel retro, sơ đồ isometric, bài giảng hình phẳng). Mỗi phong cách có sẵn cảnh mẫu chạy được đã dựng và soát, AI chỉ sửa thay vì viết app (tốn ít hạn mức, đúng phong cách). Giọng, phụ đề khớp từ, nhạc tự tạo và MP4 1080x1920 hoặc 1920x1080 do một máy dựng tất định trên máy bạn làm: không tốn credit, không hình mờ, không khoá, không cần like hay bình luận. Cài kiểu dự án (tải về, đọc, rồi chạy):

```
mkdir video-styles-vi && cd video-styles-vi
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-styles-vi.sh -o install-styles.sh
less install-styles.sh
bash install-styles.sh
```
```
mkdir video-styles-vi; cd video-styles-vi
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-styles-vi.ps1 -OutFile install-styles.ps1
notepad install-styles.ps1
powershell -ExecutionPolicy Bypass -File .\install-styles.ps1
```
Bản tiếng Anh: đổi `video-styles-vi` thành `video-styles` ở hai địa chỉ web.

**Đã thử:** xem ghi chú phát hành (`RELEASE-NOTES.vi.md`): cài thử trên Mac chip Apple và máy Windows 11 trong thư mục nhà tạm, 16 video mẫu đã dựng và soát, điểm do AI tự chấm (n=1). Đo bằng Antigravity và Gemini 4 Hydrogen Medium trên tài khoản **Pro** (không phải gói miễn phí): 3 video tốn 3 điểm hạn mức tuần. **Chưa thử:** gói miễn phí, Mac Intel, Linux, máy 8 GB.

### Blender 1 prompt (Claude Code, Antigravity)

Dán MỘT prompt vào Claude Code hoặc Antigravity mở trong một thư mục trống: AI đọc rồi chạy bộ cài, bộ cài đặt **Blender 5.3.1 bản chính thức** (kiểm theo danh sách sha256 của Blender), Python 3.12 riêng có numpy, Pillow, OpenCV, ffmpeg và skill `blender-1-prompt` chỉ trong thư mục đó (`.blender-ai/`, `.claude/skills/`, `.agents/skills/`). Không cần mật khẩu quản trị, không ghi `~/.claude`, `~/.gemini`, `~/.codex`, không sửa cấu hình shell. Skill ghi sẵn 7 bẫy khi viết script cho Blender 5.x (mất màu tô Grease Pencil không báo lỗi, đèn trên lớp 2D, không gian màu, API compositor mới...), khoá một Blender mỗi lúc, render từng đoạn 60 khung, lưới khung để AI tự xem, ghép MP4 ngang + dọc bằng một ffmpeg, và hai mẫu chạy được (chim 2D Grease Pencil, cảnh 2,5D từ một bức tranh). Mac chip Apple hoặc Windows 10/11 64-bit; Blender 5.3 không có bản Mac Intel. Bắt đầu ở: [`blender-1-prompt-vi/`](blender-1-prompt-vi/) (bản tiếng Anh: [`blender-1-prompt-en/`](blender-1-prompt-en/)).

### Skill làm video hoạt hình kể chuyện (Antigravity, Claude Code, Codex)

Một skill, hai bản (Việt `story-cartoon-vi`, Anh `story-cartoon`): AI viết kịch bản cảnh và in câu lệnh ảnh, bạn tạo ảnh bằng ChatGPT rồi thả vào thư mục, máy thêm chuyển động nhẹ (đẩy vào, lùi ra, lia, rung nhẹ), giọng đọc, phụ đề khớp từng từ và nhạc nền của bạn rồi dựng MP4 dọc 1080x1920 (cũng dựng được khổ ngang 1920x1080). Dựng chạy trên máy bạn: không tốn credit Flow. Skill không tạo ảnh và không kèm ảnh, giọng, nhạc nào; ảnh ChatGPT không có hình mờ khi đo 06/12/2026 (ảnh Google Flow và Gemini ở Việt Nam có hình mờ sao; skill chỉ báo hình mờ, không xoá). Điều khoản dùng ảnh ChatGPT cho kênh kiếm tiền: tác giả chưa đọc kỹ, bạn tự đọc điều khoản hiện hành.

**Cài một dòng**: tự lấy Python 3.12, thư viện, ffmpeg riêng vào `~/.story-cartoon` (và một Chromium riêng nếu máy chưa có Chrome hoặc Edge), không cần quyền quản trị, mặc định chỉ cài cho Antigravity, KHÔNG đè skill cùng tên đã có (gặp thì dừng, in dòng lệnh để bạn tự quyết). Mã nguồn bộ cài ở [`install/`](install/).

| | Mac (Terminal) | Windows (PowerShell) |
|---|---|---|
| Tiếng Việt | `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon-vi.sh \| bash` | `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon-vi.ps1 \| iex` |
| English | `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon.sh \| bash` | `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon.ps1 \| iex` |

Cài tay (máy đã có Python 3.10+ và ffmpeg):

| Thư mục | Ngôn ngữ | Cài |
|---|---|---|
| [`story-cartoon-pack-vi/`](story-cartoon-pack-vi/) | Tiếng Việt | `python3 story-cartoon-pack-vi/cai-dat.py --chi claude` (Windows: `py -3 story-cartoon-pack-vi\cai-dat.py --chi claude`; bỏ `--chi ...` để cài cho Antigravity) |
| [`story-cartoon-pack-en/`](story-cartoon-pack-en/) | English | `python3 story-cartoon-pack-en/cai-dat.py --only claude` |

**Đã thử tới đâu:** video truyện 8 cảnh (47 giây) dựng trên một Mac M1 Pro (99,8 giây) và trên một máy Windows 11 (156 giây; dựng bằng script, cài tay), mỗi máy một lần đo; bộ cài `.sh` chạy trong thư mục nhà tạm trên Mac (cài mới, chạy lại, gặp skill sửa tay thì dừng, thay, ép đường Chromium riêng, dựng thử 3 cảnh). Bộ cài Windows `.ps1` ĐÃ chạy thật trên một máy Windows 11 Pro (07/12/2026, thư mục nhà tạm, Windows PowerShell 5.1, GTX 1660 SUPER): cài bản 1.0 từ web rồi nâng cấp lên 1.1 mã 0; dựng thử 3 lần với hồ sơ Chrome mới mỗi lần, 0 khung đen, soát bằng số 0 lỗi; độ sáng giữa các lần dựng trên máy đó có lệch nhẹ (hai kiểu kết quả luân phiên), chưa rõ nguyên nhân. **Chưa thử:** Windows 10 cũ, PowerShell 7; Antigravity chưa chạy trọn quy trình; Mac Intel; whisper.cpp trên Windows; giọng Gemini; khung ngang với ảnh 16:9 thật. Giọng: tự thu giọng mình là cách an toàn nhất; OmniVoice miễn phí nhưng trọng số model là CC-BY-NC (chỉ phi thương mại). Nhạc: bài tải từ thư viện âm thanh của YouTube, đọc điều kiện từng bài.

### SEO và website

| Skill | Tên | Làm gì | Cần thêm |
|---|---|---|---|
| [`search-console-analysis`](skills/search-console-analysis/) | Phân tích Google Search Console | Kéo 16 tháng dữ liệu Search Console của website bạn, tìm từ khoá hạng 4–20 sắp lên top, trang tụt hạng và ước trần traffic có thể đạt; ra bảng và báo cáo dễ đọc. Có báo cáo tuần, so hai kỳ nhiều site, gửi Telegram. | Python, quyền Search Console của chính bạn |
| [`keyword-volume`](skills/keyword-volume/) | Lấy lượt tìm từ khoá tiếng Việt | Lấy lượt tìm kiếm thật theo tháng của từ khoá tiếng Việt từ Google Keyword Planner (Google Ads API hoặc tải CSV), gộp các biến thể không dấu, sai dấu để không cộng trùng, phân nhóm theo ý định. Chạy được vài nghìn từ khoá theo lô, có sổ tiến độ. | Python, tài khoản Google Ads |
| [`page-speed-test`](skills/page-speed-test/) | Đo tốc độ trang web | Đo LCP, CLS, TTFB của một danh sách trang trên giả lập điện thoại 4G chậm bằng Chrome thật, lấy trung vị ba lần, ra bảng. | Python, Playwright, Chrome |
| [`website-uptime`](skills/website-uptime/) | Canh website còn sống | Cứ 5 phút kiểm vài trang quan trọng như khách thật; hỏng hai lần liền mới báo Telegram, sống lại báo một tin. Canh nhiều site trong một tệp cấu hình, có trang trạng thái HTML. | Python, bot Telegram, lịch chạy nền |

### Dữ liệu, AI và năng suất

| Skill | Tên | Làm gì | Cần thêm |
|---|---|---|---|
| [`bulk-ai-classify`](skills/bulk-ai-classify/) | Phân loại hàng loạt bằng AI | Phân loại hàng trăm, nghìn dòng (bình luận, câu hỏi khách, từ khoá, câu cần kiểm luật) bằng model nhỏ rẻ: chia lô, tắt 'nghĩ', thử 20–30 mẫu so với tự làm trước, chỉ đọc lại ca lưng chừng. Có báo cáo, chạy tiếp được khi dừng giữa chừng. | Python, khoá API hoặc gói Claude |
| [`ai-model-picker`](skills/ai-model-picker/) | Chọn model AI cho từng việc | Chọn model AI nhỏ, vừa hay lớn cho từng loại việc; cách thử 20 mẫu trước khi giao cả lô và cách ước tính chi phí. | Không cần gì thêm |
| [`session-recall`](skills/session-recall/) | Nhớ lại phiên làm việc cũ | Tìm lại các phiên Claude Code cũ (lệnh, file, câu trả lời) bằng từ khoá, kể cả gõ không dấu. Chỉ mục chỉ nằm trên máy bạn. | Python, Claude Code |
| [`safe-background-jobs`](skills/safe-background-jobs/) | Chạy việc nền không treo máy | Quy tắc và lệnh mẫu (Mac, Linux, Windows) để chạy việc nặng ở nền: hạn cứng, đo "đứng" bằng CPU, khoá hàng chờ, vòng chờ có hạn. | Python 3.10+; Mac dùng thêm `perl` (có sẵn), Windows dùng PowerShell |

### Ảnh và trình duyệt

| Skill | Tên | Làm gì | Cần thêm |
|---|---|---|---|
| [`chatgpt-images`](skills/chatgpt-images/) | Tạo ảnh hàng loạt bằng ChatGPT | Mở ChatGPT, gửi lần lượt từng câu lệnh vẽ ảnh, tải ảnh về đúng tên. Có thể trái điều khoản dịch vụ, xem cảnh báo. | Tài khoản ChatGPT, Playwright |
| [`chrome-control`](skills/chrome-control/) | Lái Chrome đang mở (chỉ Mac) | Làm việc trên Chrome đang mở của bạn: điền form, tải tệp, chạy một việc nhiều lần. Chỉ Mac. | Máy Mac, Chrome |
| [`kb-style-design`](skills/kb-style-design/) | Thiết kế ảnh theo phong cách | Icon, banner, ảnh minh hoạ, landing page theo một phong cách vẽ đã ghi thành luật; sửa theo màu của bạn. | Nên dùng cùng skill Tạo ảnh hàng loạt |
| [`image-bg-remove`](skills/image-bg-remove/) | Tách nền ảnh | Tách nền trắng của ảnh AI vẽ thành PNG hoặc WebP trong suốt, cắt sát, đệm vuông; chỉ xoá vùng trắng nối liền với mép ảnh nên mắt, răng trắng bên trong được giữ. | Python, Pillow, scipy |

### Tài liệu tập (không phải skill)

| Thư mục | Nội dung |
|---|---|
| [`practice-docs/sample-data/`](practice-docs/sample-data/) | Thư mục dữ liệu giả của một công ty nội thất, cố tình bừa bộn (file trùng, "FINAL-sửa-lần-2", ảnh hoá đơn, thư khiếu nại) để tập với các skill văn phòng. Mở `00-BAT-DAU-O-DAY.txt` trước. Mọi tên, số điện thoại, giá, hoá đơn đều là bịa. |
| [`practice-docs/guide-sheet/`](practice-docs/guide-sheet/) | Năm tờ hướng dẫn: 13 câu lệnh ăn liền, bật chế độ để AI tự làm, dữ liệu gọn, 7 ngày mỗi ngày 15 phút, lên nấc 3 và nấc 4. |

## Bài hướng dẫn liên quan

Các bài từng bước trên minhdigital.com đi kèm các skill này. Mỗi bài có bản tiếng Việt và bản tiếng Anh (English edition).

| Chủ đề | Skill liên quan | Bài viết |
|---|---|---|
| Dựng video ngắn bằng AI | [`video-pack-v3-vi/`](video-pack-v3-vi/) | [Edit video miễn phí bằng Antigravity](https://minhdigital.com/posts/edit-video-mien-phi-bang-antigravity/) ([English](https://minhdigital.com/en/posts/edit-videos-free-antigravity/)); [Dựng video bằng AI cho người mới hoàn toàn](https://minhdigital.com/posts/dung-video-bang-ai-cho-nguoi-moi/) ([English](https://minhdigital.com/en/posts/edit-videos-with-ai-for-complete-beginners/)) |
| Giọng của chính mình để đọc lời video | [`voice-clone`](skills/voice-clone/) | [Mình tạo giọng đọc cho video bằng chính giọng của mình](https://minhdigital.com/posts/tao-giong-doc-cho-video-bang-giong-cua-minh/) ([English](https://minhdigital.com/en/posts/clone-your-own-voice-for-video-narration/)) |
| Video 3D bằng AI | [`video-3d-code-pack-vi/`](video-3d-code-pack-vi/) | [Làm hoạt hình 3D bằng Claude và Blender](https://minhdigital.com/posts/lam-hoat-hinh-3d-bang-claude-va-blender/) ([English](https://minhdigital.com/en/posts/make-3d-animation-with-claude-and-blender/)); [Claude làm được 3D thật: 5 nấc dựng phim hoạt hình](https://minhdigital.com/posts/claude-lam-duoc-3d-5-nac-dung-phim-hoat-hinh/) ([English](https://minhdigital.com/en/posts/claude-can-do-real-3d-animated-film-five-rungs/)) |
| Cho AI làm việc với file, leo từ chat lên | [`practice-docs/`](practice-docs/) và các skill văn phòng | [Đừng chỉ chat với AI: làm từng bước trên bản sao](https://minhdigital.com/posts/cho-ai-lam-viec-tren-ban-sao-thu-muc/) ([English](https://minhdigital.com/en/posts/let-ai-work-on-a-copy-of-your-folder/)); [Leo trình dùng AI: 4 nấc từ Chat đến Quy trình](https://minhdigital.com/posts/leo-trinh-su-dung-ai/) ([English](https://minhdigital.com/en/posts/level-up-your-ai-use/)) |

## Thay đổi

- **25/12/2026, `video-transcribe` v5 và `auto-subtitles` v5**: (1) `video-transcribe` tìm được bộ nhận giọng cài trong `.venv` của dự án (mlx-whisper trên Mac chip Apple; máy khác là faster-whisper, lệnh tự chạy lại bằng python của `.venv`), không chỉ tìm trên PATH; (2) `auto-subtitles` chọn chỗ ngắt theo dấu câu, khoảng lặng trong tiếng và danh sách từ ghép thường gặp, không còn tách kiểu "công | việc"; (3) hướng dẫn nói rõ cài vào dự án (`.agents/skills`) khác cài chung bằng `cai-dat.sh` thế nào. Đường faster-whisper trong `.venv` và phần ngắt mới chưa chạy trên Windows.
- **22/12/2026, skill mới: Blender 1 prompt 1.0.0** (gói `blender-1-prompt-en|vi`; bộ cài `install/blender-1-prompt*.sh|ps1`; release `blender-1-prompt-v1.0.0`, `blender-1-prompt-vi-v1.0.0`). Cài kiểu dự án Blender 5.3.1 chính thức + Python riêng + ffmpeg + skill ghi sẵn bẫy Blender 5.x; đã thử trên Mac chip Apple và hai máy Windows (số đo trong README của gói).
- **17/12/2026, skill mới: video theo phong cách bằng code 1.0.0** (gói `video-styles-pack-vi|en`; bộ cài `install/video-styles*.sh|ps1`; release `video-styles-v1.0.0`, `video-styles-vi-v1.0.0`). 16 phong cách có tên, mỗi kiểu một cảnh mẫu chạy được; không khoá, không cần like hay bình luận. Điểm do AI tự chấm (n=1).
- **08/12/2026, bản vá: người que 3D 1.3.1** (các gói `stickman-3d-pack-vi|en`; bộ cài mới `install/stickman-3d*.sh|ps1`). 1.3.1: sửa lỗi kiểu đầu to vẽ thêm một vòng thứ hai bên trong viền đầu. Viền đầu trước đây vẽ theo đường của lớp bóng mặt nên mọi nhân vật đầu to có một vòng viền dày cộng một vòng nữa lệch vào trong; nay viền vẽ theo đúng hình tròn của đầu, lớp bóng mặt vẫn còn. Đã kiểm bằng cách dựng lại hai video người que: hình giống bản cũ trừ phần đầu (viền và bóng đầu đổ xuống sàn), âm thanh và độ dài không đổi, nhân vật quay trái cũng đã đúng, còn kiểu người que trắng cũ (`que-trang`) dựng ra giống từng byte. Bộ cài nâng cấp skill 1.3 chưa sửa tay tại chỗ (bản cũ cất ở `~/.nguoi-que/sao-luu-skill/`).
- **07/12/2026, bản vá: video 3D bằng code 1.1.1** (các gói `video-3d-code-pack-vi|en`; bộ cài mới `install/video-3d-code*.sh|ps1`). Cách vẽ hình không đổi (cùng đầu vào ra cùng một MP4 trên Mac). (1) Máy soát nhân vật cắt mép khung và phụ đề đè nhân vật báo oan, và chính cảnh chuẩn của skill bị báo 13 mốc: 6 mốc là thật (ảnh cận cắt robot ở mép khung; đã lùi ảnh cận từ 0,68 về 0,5 chiều cao khung), 7 mốc báo nhầm (nay hộp nhân vật tính theo hình khối thật, bỏ qua nhân vật có tâm ngoài khung, chỉ báo cắt mép khi kéo dài từ 1,5 giây, phụ đề chỉ tính khi đè lên đầu và thân). Kết quả: cả 7 ví dụ qua máy soát với 0 mốc, ba cảnh cố ý cắt hoặc sát mép khung vẫn bị bắt (6, 6, 6 mốc); phụ đề đè thân hoặc đầu thì báo, chỉ che chân thì không (thử bằng số đo dựng sẵn); ngưỡng chọn bằng số ca nhỏ. (2) Chrome mất WebGL trên máy Windows thử: không phải lỗi của skill, chỉ thấy khi chạy trong tác vụ hẹn giờ SYSTEM (phiên 0); trong phiên màn hình đăng nhập thì 0 lần mất (9 lần dựng người que và 3 lần dựng 3D); cờ Chrome và vẽ bằng CPU không giúp, nên máy dựng không đổi và README nay dặn chạy từ cửa sổ dòng lệnh trên màn hình đăng nhập. (3) Bộ cài nâng cấp được từ bản 1.1. Người que vẫn là 1.3 (thêm ghi chú về phiên Windows vào trang web và README này).
- **07/12/2026, bản vá: người que 3D 1.3, hoạt hình kể chuyện 1.1, video 3D bằng code 1.1** (các gói `stickman-3d-pack-vi|en`, `story-cartoon-pack-vi|en`, `video-3d-code-pack-vi|en`; bộ cài mới ở `install/`). Sửa sau khi ba skill chạy thật trên Windows 11: (1) nâng cấp skill cũ chưa sửa tay không còn dừng mã 3 oan trên Windows (dấu vân tay thư mục trước đây sắp theo đối tượng `Path`, Windows xếp khác Mac; nay sắp theo đường dẫn dạng chữ POSIX, dấu vân tay các bản cũ vẫn khớp ở cả hai hệ); bộ cài hoạt hình và 3D nay cũng nâng cấp được từ bản 1.0; (2) máy dựng nào cũng khởi động nóng trước khung 0, kiểm từng khung chụp có đen hoặc trống không, chụp lại (cả khi ảnh chụp báo lỗi), vẫn hỏng thì báo LỖI và thoát mã 2, không xuất video; máy dựng người que và 3D còn mở lại Chrome khi mất ngữ cảnh WebGL (tối đa 8 lần, nghỉ 6 đến 30 giây giữa các lần; trước đây video có thể ra tối hơn mà vẫn báo XONG); (3) bộ cài 3D không in dòng "LƯU Ý: --nha" thừa khi cài kiểu dự án, dòng "Thời gian" của cả ba bộ cài tính cả bước cuối; (4) video 3D bằng code: `qa.py` và `render.py` nay báo nhân vật chạm hoặc bị cắt mép khung và phụ đề đè nhân vật (trước đây báo 0 lỗi với những hình đó). Cùng đầu vào vẫn ra cùng một tệp MP4 trên Mac (ba skill, mỗi skill ba lần dựng, cùng md5 trước và sau).
- **07/12/2026, hai skill mới và người que 1.2**: (1) **video 3D bằng code** (`video-3d-code-pack-vi/`, `video-3d-code-pack-en/`; skill `video-3d-code-vi` / `video-3d-code`), cài kiểu dự án, cảnh 3D Three.js, 5 phong cách; (2) **video hoạt hình kể chuyện** (`story-cartoon-pack-vi/`, `story-cartoon-pack-en/`; skill `story-cartoon-vi` / `story-cartoon`), video từ ảnh ChatGPT có giọng, phụ đề, nhạc. Bộ cài Windows `.ps1` của hai skill này chưa chạy trên máy Windows nào, và Antigravity chưa chạy trọn quy trình của chúng. (3) **Skill người que 3D bản 1.2**: bộ cài Windows đã chạy thật trên Windows 11 (cài mới 28 giây, dựng thử 13,7 giây video hết 77 giây), hai lỗi tìm thấy đã sửa (dòng `irm | iex` trả mã kết quả qua `$LASTEXITCODE`; dòng "Máy:" ghi đúng Windows 11); bộ cài nay nâng cấp được skill bản 1.1 chưa sửa tay (bản cũ cất ở `~/.nguoi-que/sao-luu-skill/`). Hai bản sửa này cũng nằm trong các bộ cài mới. Skill hoạt hình kể chuyện dùng thư mục riêng `~/.story-cartoon`.
- **07/12/2026, đặt tên tiếng Anh cho mọi thứ**: mọi skill, bộ, thư mục bộ cài, thư mục tài liệu tập và địa chỉ minhdigital.com đều đổi sang tên tiếng Anh (địa chỉ cũ tự chuyển hướng 301). Skill giữ nguyên, chỉ đổi tên. Bảng tên cũ và mới ở mục "Đổi tên ngày 07/12/2026" bên dưới; lý do `~/.nguoi-que` và `~/.edit-ai` giữ tên cũ cũng nằm ở đó.
- **07/12/2026, thêm skill làm video người que 3D bản 1.1** (`stickman-3d-pack-vi/`, `stickman-3d-pack-en/`): một skill cho Antigravity, Claude Code, Codex; AI viết lời và một file JSON kịch bản, máy dựng video dọc 1080x1920 kiểu nhân vật đầu tròn to áo màu, tay chân que, trong 8 bối cảnh 3D, có giọng, phụ đề khớp từng từ và nhạc nền, chạy trên máy bạn bằng Chrome và ffmpeg. Cài bằng một dòng (Mac `curl ... | bash`, Windows `irm ... | iex`) vào `~/.nguoi-que`, không cần quyền quản trị, không đè skill cùng tên. Lúc đó bộ cài Windows mới kiểm cú pháp; cùng ngày nó đã chạy trên Windows 11 và ra bản 1.2 (xem trên). Giọng OmniVoice chỉ phi thương mại.
- **14/12/2026, bộ dựng video v3 lên bản 9 và mọi link tải về GitHub**: mọi link tải và cài trên minhdigital.com nay trỏ về kho này (zip ở GitHub Releases, bộ cài ở raw.githubusercontent.com); bộ cài ứng dụng giọng chuyển sang `voice-setup/`; bộ video đầu tiên giữ ở `legacy/`; xem [DOWNLOADS.vi.md](DOWNLOADS.vi.md).
- **04/12/2026, bộ dựng video v3 lên bản 8**: video thứ hai trong cùng dự án không còn lấy nhầm giọng của video trước (câu có lời đổi được cất sang `giong/cu-<giờ>/` rồi tạo lại, mỗi câu còn một bản theo lời ở `giong/theo-loi/`, thiếu giọng đúng thì dừng và báo); câu lệnh Flow bỏ chữ "9:16" (Flow từng vẽ chữ này lên hình); nói rõ hình mờ Flow (cả gói Pro vẫn có, chỉ gói Ultra 20x không); người dẫn tự động: ghi `"bo"` là tự chèn cảnh sản phẩm của bộ đó, chế độ ảnh tĩnh chỉ dùng ảnh nhân vật mới nhất.
- **03/12/2026, bộ dựng video v3 lên bản 7**: câu lệnh Google Flow cho người dẫn ảo (loại 3, 4) giữ miệng khép chắc hơn (im lặng suốt clip, môi khép nhẹ, không nói, không mở miệng); đăng nhập Colab không còn ngồi chờ gõ mã trong cửa sổ lệnh của AI: AI chỉ in link, người dùng dán mã vào chat; muốn tự gõ mã trong Terminal/PowerShell thì thêm `--hoi-ma` (bản Anh `--ask-code`).
- **02/12/2026, bộ dựng video v3 lên bản 6**: cài bằng đúng một dòng (Mac `curl ... | bash`, Windows `irm ... | iex`), tự lấy Python 3.12 (qua uv) và ffmpeg 9.1 bản tĩnh (kiểm sha256) vào `~/.edit-ai`, không cần quyền quản trị, chạy lại an toàn; mọi script dùng ffmpeg trong `~/.edit-ai/bin` trước; thêm giọng OmniVoice trên GPU Colab miễn phí bằng công cụ dòng lệnh Colab chính chủ (`--che-do colab`) và dùng file giọng có sẵn (`--che-do co-san`).
- **01/12/2026, bộ dựng video v3 lên bản 5** (`video-pack-v3-vi/`, `video-pack-v3-en/`): sửa ba lỗi lặp lại thấy khi chạy thật và dạy máy soát bắt được cả ba.
  - Dấu `*` thừa trên chữ in lên hình (như "RUN SLOWLY*,"): chữ được tách bằng bộ đọc ký hiệu riêng, markdown AI hay để lọt vào (`**đậm**`, `_nghiêng_`, `` `mã` ``, `#`) bị làm sạch ở mọi chữ in; soát video có mục C5 kiểm chữ máy thật sự vẽ.
  - Clip lạc chủ đề (clip chạy bộ lọt vào video sofa): clip có "bộ", mỗi video khai `"bo"`, máy từ chối clip ngoài bộ; soát video mục C7.
  - Cảnh lặp (cùng đoạn clip dùng hai lần gần nhau): giữ cách ít nhất 2 giây trong clip gốc, hết đoạn thì báo lỗi thay vì lặp ngầm; soát video mục C8 (theo dữ liệu cảnh) và C9 (so hình thật).
  - Chữ trắng đè nền sáng khó đọc: tự vẽ dải nền tối sau chữ khi hình phía sau sáng; soát video mục C6 đo tương phản từ 3:1.
  - Soát video nay có 18 mục (trước đây 13). Zip tải về: `-v5.zip`. Chi tiết trong mục "Thay đổi" của `README.md` mỗi bộ.
- **01/12/2026, bản 4**: giọng đọc có ba cách (tự thu, OmniVoice, Gemini), bỏ giọng máy tính; sửa mức âm lượng khi giọng có đỉnh cao.
- **30/11/2026**: mọi skill miễn phí, gộp bản đầy đủ thành một bản duy nhất, thêm bộ dựng video v3.

## Đổi tên ngày 07/12/2026: cũ sang mới

Ngày 07/12/2026 mọi thư mục công khai, skill và địa chỉ web đều được đặt tên tiếng Anh, để kho này và minhdigital.com đọc thống nhất với người dùng nước ngoài. Không xoá gì: nội dung từng skill giữ nguyên, chỉ tên skill và chỗ nhắc sang skill khác dùng tên mới.

Thư mục và bộ cài:

| Cũ | Mới |
|---|---|
| `bo-video-v3-vi` | `video-pack-v3-vi` |
| `bo-video-v3-en` | `video-pack-v3-en` |
| `bo-nguoi-que-vi` | `stickman-3d-pack-vi` |
| `bo-nguoi-que-en` | `stickman-3d-pack-en` |
| `cai/` | `install/` |
| `cai/dung-video.sh, .ps1` | `install/edit-videos-vi.sh, .ps1` |
| `cai/nguoi-que-3d.sh, .ps1` | `install/stickman-3d-vi.sh, .ps1` |
| `tai-lieu-tap/` | `practice-docs/` |
| `tai-lieu-tap/du-lieu-thu/` | `practice-docs/sample-data/` |
| `tai-lieu-tap/to-huong-dan/` | `practice-docs/guide-sheet/` |
| `colab/omnivoice-tao-giong.ipynb` | `colab/omnivoice-voice-clone-vi.ipynb` |

Skill (dòng `name:` trong từng `SKILL.md` đổi cùng thư mục; skill trong bộ tiếng Việt kết thúc bằng `-vi`, skill của bộ tiếng Anh vốn đã có tên tiếng Anh):

| Thư mục và `name:` cũ | Mới |
|---|---|
| `skills/chon-model-ai-cho-tung-viec` | `skills/ai-model-picker` |
| `skills/them-phu-de-tu-dong` | `skills/auto-subtitles` |
| `skills/phan-loai-hang-loat-bang-ai` | `skills/bulk-ai-classify` |
| `skills/bao-gia-hang-loat` | `skills/bulk-quotes` |
| `skills/soat-chu` | `skills/caption-proofread` |
| `skills/anh-chatgpt` | `skills/chatgpt-images` |
| `skills/dieu-khien-chrome` | `skills/chrome-control` |
| `skills/soat-hop-dong` | `skills/contract-review` |
| `skills/lam-excel` | `skills/excel-workbooks` |
| `skills/phan-tich-source` | `skills/footage-analysis` |
| `skills/quan-ly-source` | `skills/footage-manager` |
| `skills/tach-nen-anh` | `skills/image-bg-remove` |
| `skills/thiet-ke-kb` | `skills/kb-style-design` |
| `skills/lay-luot-tim-tu-khoa` | `skills/keyword-volume` |
| `skills/doc-chu-trong-anh-mac` | `skills/mac-image-ocr` |
| `skills/tron-nhac-nen-vua-giong` | `skills/music-mix-under-voice` |
| `skills/dung-tuong-thuat` | `skills/narrated-video` |
| `skills/do-toc-do-trang-web` | `skills/page-speed-test` |
| `skills/cau-lenh-mau` | `skills/prompt-library` |
| `skills/soi-clip-quay-tho` | `skills/raw-clip-inspect` |
| `skills/chay-viec-nen-khong-treo` | `skills/safe-background-jobs` |
| `skills/phan-tich-search-console` | `skills/search-console-analysis` |
| `skills/nho-lai-phien-cu` | `skills/session-recall` |
| `skills/lam-slide` | `skills/slide-decks` |
| `skills/soan-bai-noi` | `skills/talk-writer` |
| `skills/chinh-mau-video` | `skills/video-color-grade` |
| `skills/dung-video` | `skills/video-edit` |
| `skills/dung-dang-video` | `skills/video-edit-and-post` |
| `skills/doc-khung-hinh-video` | `skills/video-frame-reader` |
| `skills/soat-video` | `skills/video-quality-check` |
| `skills/tinh-chinh` | `skills/video-refine` |
| `skills/boc-loi-video` | `skills/video-transcribe` |
| `skills/tao-giong-clone` | `skills/voice-clone` |
| `skills/canh-website-song` | `skills/website-uptime` |
| `skills/lam-word` | `skills/word-docs` |
| `video-pack-v3-vi/skills/dung-video-antigravity` | `video-pack-v3-vi/skills/edit-videos-with-antigravity-vi` |
| `video-pack-v3-vi/skills/quan-ly-clip` | `video-pack-v3-vi/skills/manage-source-vi` |
| `video-pack-v3-vi/skills/doc-clip-tiet-kiem` | `video-pack-v3-vi/skills/analyse-source-vi` |
| `video-pack-v3-vi/skills/dung-video-the-chu` | `video-pack-v3-vi/skills/text-cards-vi` |
| `video-pack-v3-vi/skills/dung-video-long-tieng` | `video-pack-v3-vi/skills/voiceover-vi` |
| `video-pack-v3-vi/skills/dung-video-kol-ao` | `video-pack-v3-vi/skills/virtual-host-vi` |
| `video-pack-v3-vi/skills/dung-video-kol-tu-dong` | `video-pack-v3-vi/skills/auto-host-vi` |
| `video-pack-v3-vi/skills/soat-chu-tren-hinh` | `video-pack-v3-vi/skills/check-text-vi` |
| `video-pack-v3-vi/skills/soat-video-thanh-pham` | `video-pack-v3-vi/skills/check-video-vi` |
| `video-pack-v3-vi/skills/sua-video-mot-vong` | `video-pack-v3-vi/skills/fix-video-vi` |
| `bo-nguoi-que-vi/skills/nguoi-que-3d` | `stickman-3d-pack-vi/skills/stickman-3d-vi` |

Địa chỉ web:

| Địa chỉ cũ | Địa chỉ mới |
|---|---|
| `https://minhdigital.com/cai/...` | `https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/...` |
| `https://minhdigital.com/qua/<tên-cũ>/` | `https://minhdigital.com/gifts/<tên-mới>/` (trang tiếng Anh: `/en/gifts/...`) |
| `https://minhdigital.com/wp-content/uploads/qua/le/<tên-cũ>-vN.zip` | `https://minhdigital.com/wp-content/uploads/gifts/<tên-mới>-vN.zip` |

Mọi địa chỉ cũ đều tự chuyển hướng vĩnh viễn (301) sang địa chỉ mới, link đã lưu vẫn mở được.

**Nếu bạn đã cài skill bằng tên cũ:** bộ cài và `cai-dat.py` không bao giờ đụng hay xoá nó. Chúng cài tên mới bên cạnh và in một dòng báo bản cũ vẫn còn (tên cũ, tên mới, thư mục). Bạn tự xoá thư mục cũ khi không cần nữa.

**Thư mục trên máy bạn giữ nguyên tên cũ, có chủ ý.** `~/.nguoi-que` (công cụ người que 3D, Python, ffmpeg) và `~/.edit-ai` (công cụ bộ dựng video, cài đặt đã lưu, bản sao lưu skill) là thư mục làm việc đã chứa file của những người cài từ trước. Đổi tên sẽ làm cài lại phải tải lại từ đầu và có thể làm hỏng dự án đang làm dở, nên giữ nguyên. Chúng không nằm trong địa chỉ nào và không có gì liên kết tới.

**Chưa đổi (còn tiếng Việt, có chủ ý):** tên file và thư mục bên trong skill (`vi-du/`, `kich-ban.json`, `cai-dat.*`...) vì script và hướng dẫn gọi theo tên; tên file trong `practice-docs/` (chính là các file văn phòng giả); các file `cai-dat.py`, `cai-dat.sh`, `cai-dat.ps1`, `GIAY-PHEP.txt` trong các bộ.

## Nguyên tắc dùng

- **Kiểm lại kết quả của AI**: tiền, ngày tháng, tên người, điều khoản hợp đồng luôn phải tự đối chiếu với nguồn. Phần soát hợp đồng không phải tư vấn pháp lý và không thay luật sư.
- **Không đưa cho AI** dữ liệu khách thật, mật khẩu, khoá, tài liệu mật. Hãy thử trên dữ liệu giả trước.
- **Skill lái giao diện web** (ChatGPT, Zalo, Facebook, Chrome) có thể trái điều khoản dịch vụ và khiến tài khoản bị khoá; không dùng chạy hàng loạt trên tài khoản mạng xã hội.
- **Skill tải hay bóc lời video**: chỉ dùng video của bạn hoặc được phép. **Skill giọng clone**: chỉ clone giọng của chính bạn hoặc người đã đồng ý bằng văn bản.
- **Skill gọi API trả phí** sẽ ước tính chi phí trước khi chạy; hãy đọc con số đó.

## Đóng góp và liên hệ

Gặp lỗi hoặc có góp ý: mở issue trên GitHub, hoặc liên hệ qua [minhdigital.com](https://minhdigital.com).

## Giấy phép

Giấy phép: dùng và sửa cho mình, không được bán lại, xem [LICENSE](LICENSE) (bản tiếng Anh là bản chính; bản dịch tiếng Việt ở [LICENSE.vi.md](LICENSE.vi.md)). Bản quyền thuộc tác giả Quang Minh – minhdigital.com.

---

## English (short)

Vietnamese-language skills for AI coding agents (Claude Code and any agent that reads `SKILL.md`): office documents (Word, Excel, slides, quotations, contract comparison), short vertical video, SEO and website checks, and AI-assisted data work. Each skill is a self-contained folder with a `SKILL.md`, Python scripts (3.10+) and fake sample data.

Install: copy a folder from `skills/` into `~/.claude/skills/` (Windows: `%USERPROFILE%\.claude\skills\`) or into your agent's skill directory, then restart the agent. Each `SKILL.md` lists its dependencies, what has been tested, and its warnings. Skills that automate web UIs may violate a service's terms and can get an account restricted; use them at your own risk. Not legal advice. License: free to use and modify for your own work; no resale (see LICENSE). Contact: minhdigital.com.

Every skill in this repo is free and complete; there is no paid tier. The repo also holds two self-contained video packs (`video-pack-v3-vi/` in Vietnamese, `video-pack-v3-en/` in English). Each ships its own installer (`cai-dat.py`), fonts and ten skills for Antigravity, Claude Code and Codex; the easiest install is one line that brings its own Python and ffmpeg (Mac: `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos.sh | bash`; Windows PowerShell: `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/edit-videos.ps1 | iex`; source in `install/`), or by hand with `python3 video-pack-v3-en/cai-dat.py --only claude`. The voice-over: record it yourself, your own voice made with OmniVoice on a free Google Colab GPU (Google's official Colab CLI) or on your computer, ready-made voice files, or Gemini (needs a Google AI Studio key from a project with no billing).

Changelog (1 Dec 2026): video pack v3 is now version 5. It fixes three repeated faults and the checker catches them: a stray `*` burned into on-screen text, clips from the wrong topic (set) slipping into a video, and the same piece of a clip used twice; white text over a bright picture now gets a dark band. The checker has 18 checks (13 before).

Changelog (7 Dec 2026): new stickman 3D video skill, version 1.1 (`stickman-3d-pack-vi/` in Vietnamese, `stickman-3d-pack-en/` in English; the skill is called `stickman-3d` in the English pack). The AI writes the script and one JSON file, the machine renders a vertical 1080x1920 MP4 with voice, word-accurate subtitles and music on your own computer with Chrome and ffmpeg: no credits, no watermark. One-line install into `~/.nguoi-que` (Mac: `curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/stickman-3d.sh | bash`; Windows PowerShell: `irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/stickman-3d.ps1 | iex`; source in `install/`). The Windows installer was only syntax-checked, not run on a Windows computer. The OmniVoice voice is non-commercial only.

Changelog (7 Dec 2026, later): two new skills, 3D video with code (`video-3d-code-pack-vi/`, `video-3d-code-pack-en/`) and story cartoon video (`story-cartoon-pack-vi/`, `story-cartoon-pack-en/`), plus stickman 3D version 1.2: the Windows installer ran for real on Windows 11 and two small problems were fixed (result code of the `irm | iex` line; the Windows 11 name), and an unedited version 1.1 skill is now upgraded. The Windows `.ps1` installers of the two new skills have not been run on Windows, and Antigravity has not run their whole flow. See README.md (English) for the install commands.
Changelog (7 Dec 2026, patch release): stickman 3D 1.3, story cartoon 1.1, 3D video with code 1.1: upgrading an unedited older skill works on Windows now, every renderer checks each frame and stops with an error instead of writing a black or darker video, the 3D installer lost a stray line, and the 3D checker reports a character cut by the frame edge and a subtitle over the character. The Windows `.ps1` installers of the two newer skills have now run on Windows 11. See README.md (English) for the details.
Changelog (7 Dec 2026, patch release): 3D video with code 1.1.1: the checker no longer raises false alarms for a character cut by the frame edge or a subtitle over the character (the skill's own standard scene went from 13 marks to 0, three deliberately cut scenes are still caught), the installer upgrades from 1.1, and the Windows WebGL losses were traced to running inside a SYSTEM scheduled task (session 0), not to the skill. See README.md (English) for the details.

Changelog (8 Dec 2026, patch release): stickman 3D 1.3.1: fix the big-head style drawing a second ring inside the head outline (the outline was stroked along the face-shading path; it now follows the head circle). The two stickman videos re-rendered with the fix match the old ones except for the head; the old white stick figure is unchanged byte for byte; the installer upgrades an unedited 1.3 skill in place.
