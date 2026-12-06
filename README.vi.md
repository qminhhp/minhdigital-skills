English: [README.md](README.md)

# minhdigital-skills

Bộ skill tiếng Việt cho trợ lý AI lập trình (Claude Code và các agent đọc được `SKILL.md`): làm việc văn phòng, dựng video ngắn, SEO và website, xử lý dữ liệu bằng AI. Mỗi skill là một thư mục tự chứa: một file `SKILL.md` hướng dẫn cho AI, kèm script Python và dữ liệu mẫu giả nếu cần.

Kho này do Quang Minh (minhdigital.com) biên soạn từ các việc đã làm thật hằng ngày, rồi làm sạch để chia sẻ. Mọi skill đều miễn phí, một bản duy nhất, đầy đủ tính năng. Dùng cho việc của riêng bạn; không được bán lại (xem LICENSE).

## Kho này là gì

- `skills/<tên>/SKILL.md`: hướng dẫn cho AI (khi nào dùng, các bước, luật bắt buộc, lưu ý), theo chuẩn Agent Skills.
- `skills/<tên>/scripts/`: script Python chạy được trên Python 3.10 trở lên. Lệnh nào chỉ chạy trên Mac đều ghi rõ "chỉ Mac".
- `skills/<tên>/vi-du/`: dữ liệu mẫu tự tạo để thử trước khi dùng dữ liệu thật.
- `tai-lieu-tap/`: tài liệu để tập, không phải skill (xem bên dưới).

Mỗi `SKILL.md` có mục **Lưu ý** ghi rõ phần đã chạy thật, phần chưa thử thật, và các cảnh báo (điều khoản dịch vụ, bản quyền, quyền riêng tư).

## Cài một skill

### Vào Claude Code

Chép thư mục skill vào `~/.claude/skills/` (cho mọi dự án) hoặc `.claude/skills/` trong dự án (chỉ dự án đó), rồi mở lại Claude Code.

Mac hoặc Linux:
```bash
git clone https://github.com/qminhhp/minhdigital-skills.git
mkdir -p ~/.claude/skills
cp -R minhdigital-skills/skills/lam-word ~/.claude/skills/
```

Windows (PowerShell):
```powershell
git clone https://github.com/qminhhp/minhdigital-skills.git
New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse minhdigital-skills\skills\lam-word "$env:USERPROFILE\.claude\skills\"
```

Cài tất cả: chép mọi thư mục con của `skills/`. Một số skill gọi skill khác (ví dụ `thiet-ke-kb` dùng `anh-chatgpt`), nên để chúng cạnh nhau trong cùng thư mục skill.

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
| [`lam-word`](skills/lam-word/) | Làm Word | Soạn công văn, tờ trình, báo cáo dài có mục lục và bảng, hoặc điền vào file Word mẫu của công ty mà giữ nguyên logo và đầu trang. Có 14 loại văn bản (biên bản họp, quyết định, thư mời, báo cáo tuần/tháng…), điền hàng loạt từ CSV, soát khớp ghi chú gốc, xuất PDF. | Python |
| [`lam-excel`](skills/lam-excel/) | Làm Excel | Biến danh sách thô (CSV hoặc Excel) thành sổ có công thức thật, bảng tổng hợp theo nhóm và biểu đồ thật. Có so sánh hai kỳ, báo cáo lặp một lệnh, tám mẫu báo cáo dựng sẵn. | Python |
| [`lam-slide`](skills/lam-slide/) | Làm slide | Bộ slide PowerPoint gọn chữ, không tràn khung, có ghi chú cho người nói, dùng được file slide mẫu của công ty. | Python |
| [`bao-gia-hang-loat`](skills/bao-gia-hang-loat/) | Báo giá hàng loạt | Mỗi khách một file Word từ một mẫu và một danh sách khách. Tiền do code tính: thành tiền, VAT, tổng, số tiền bằng chữ. Có mẫu theo ngành, chạy lại chỉ khách lỗi hoặc mới, kiểm từng khách. | Python |
| [`soat-hop-dong`](skills/soat-hop-dong/) | Soát hợp đồng | So bản mình gửi với bản khách sửa để thấy chỗ thêm, bớt, đổi, rồi soát rủi ro theo 8 nhóm điều khoản. Không phải tư vấn pháp lý. Có checklist cho 6 loại hợp đồng, so ba bản, đọc hợp đồng scan. | Python |
| [`cau-lenh-mau`](skills/cau-lenh-mau/) | Câu lệnh mẫu | Thư viện câu lệnh tiếng Việt cho giấy tờ, số liệu, thư từ, họp hành, bán hàng, chăm sóc khách, nhân sự; cách giao việc cho AI và danh sách thứ không đưa cho AI. | Không cần gì thêm |
| [`soan-bai-noi`](skills/soan-bai-noi/) | Soạn bài thuyết trình | Soạn bài nói, workshop, bài giảng bằng hộp đồ nghề kỹ thuật nói; có máy chấm bài và xuất trang đọc. Có xuất slide thành ảnh và dựng video tập nói. | Python |
| [`doc-chu-trong-anh-mac`](skills/doc-chu-trong-anh-mac/) | Đọc chữ trong ảnh (Mac) | Đọc chữ trong ảnh chụp, ảnh scan, hoá đơn, bảng giá bằng bộ đọc chữ có sẵn của máy Mac (hỗ trợ tiếng Việt), ra văn bản. Ảnh không gửi lên mạng. | Máy Mac, công cụ lập trình của Apple (swift) |

### Video

| Skill | Tên | Làm gì | Cần thêm |
|---|---|---|---|
| [`dung-video`](skills/dung-video/) | Dựng video ngắn (bản gọn) | Từ clip quay thô ra video dọc 9:16: cắt, ghép, chữ lên hình, phụ đề, nhạc nền, chỉnh màu, xuất MP4 cho TikTok/Reels/Shorts; chạy cả chuỗi bảy bước bằng một lệnh. Phần đăng nằm ở `dung-dang-video`. | ffmpeg, Python |
| [`dung-dang-video`](skills/dung-dang-video/) | Tự dựng và đăng video | Thả clip quay thô, AI dựng video dọc 9:16, bạn duyệt xong nói 'đăng đi' thì AI đăng lên YouTube Shorts, Facebook Reels và gửi vào nhóm Zalo. Có hẹn lịch đăng 7 ngày và kiểm tệp trước khi hẹn. | ffmpeg, Python, Playwright, tài khoản các nền tảng |
| [`boc-loi-video`](skills/boc-loi-video/) | Bóc lời video thành chữ | Bóc lời nói thành chữ có mốc giây cho clip trong thư mục hoặc link YouTube; tự chọn nguồn lời tốt hơn giữa phụ đề có sẵn và nhận giọng; bắt lỗi 'ảo giác' (model bịa câu trên nền nhạc). Có hàng chờ nhiều clip chạy tiếp được khi bị đứt, soát lại bằng model lớn hơn. | Python, ffmpeg, Whisper (mlx trên Mac hoặc faster-whisper) |
| [`them-phu-de-tu-dong`](skills/them-phu-de-tu-dong/) | Thêm phụ đề tiếng Việt | Từ lời đã bóc tạo phụ đề tiếng Việt in thẳng vào video 9:16 (chia dòng đúng nhịp, font hỗ trợ dấu, vùng an toàn của TikTok/Reels) hoặc xuất file .srt. Có 5 kiểu phụ đề (viền, hộp, nền màu, bóng, karaoke) và nhấn từ khoá. | ffmpeg, Pillow, Python |
| [`chinh-mau-video`](skills/chinh-mau-video/) | Chỉnh màu video | Chỉnh màu bằng ffmpeg theo 4 kiểu có sẵn (nhẹ, điện ảnh, mạnh, sáng), tự đẩy sáng cảnh tối không nhấp nháy, giữ màu da; xem ảnh thử và đoạn so trái/phải trước khi xuất cả video. Không đụng file gốc. | ffmpeg |
| [`tron-nhac-nen-vua-giong`](skills/tron-nhac-nen-vua-giong/) | Trộn nhạc nền không át giọng | Đặt nhạc nền vào video ở mức không lấn giọng nói (đo độ lớn theo LUFS, hạ nhạc khi có lời) và kiểm file thành phẩm xem nhạc có át giọng không. | ffmpeg, Python, file nhạc người dùng có bản quyền |
| [`tao-giong-clone`](skills/tao-giong-clone/) | Tạo giọng đọc bằng giọng của mình | Tạo giọng đọc từ chính giọng của bạn để lồng tiếng video theo từng câu; sửa một câu chỉ tạo lại câu đó; có bảng sửa từ cho chữ tiếng Việt đọc sai. Có bảng sửa từ nhiều định dạng, tự đọc số, ngày, tiền thành chữ. | Python, Mac Apple Silicon hoặc Windows, mẫu giọng 10–15 giây của chính mình |
| [`soi-clip-quay-tho`](skills/soi-clip-quay-tho/) | Soi clip quay thô trước khi dựng | Đo clip mờ, rung, tối, cháy sáng, che ống kính, quá ngắn, không có tiếng; ghép ảnh lưới có nhãn giây để AI hoặc bạn nhìn nhanh clip nào bỏ, clip nào xoay sai chiều. | ffmpeg, Python, Pillow |
| [`doc-khung-hinh-video`](skills/doc-khung-hinh-video/) | Đọc khung hình video | Mỗi giây lấy ít nhất một khung, đo điểm cắt cảnh, cú máy, chữ trên hình (OCR), có người hay không; AI mô tả từng đoạn; ra bảng nhãn. Dùng để 'xem' video thay người hoặc kiểm chất lượng. Mô tả cảnh bằng AI cho nhiều video một lệnh. | Python, ffmpeg, khoá API Claude hoặc gói Claude |

### Chuỗi dựng video có máy soát (sáu skill đi cùng nhau)

| Skill | Tên | Làm gì | Cần thêm |
|---|---|---|---|
| [`quan-ly-source`](skills/quan-ly-source/) | Quản lý clip quay thô | Quét thư mục clip, đặt tên theo giờ quay, lập sổ `so-source.csv`, tạo bản xem nhẹ 540p, tuỳ chọn đẩy lên Google Drive qua rclone. | ffmpeg, Python |
| [`phan-tich-source`](skills/phan-tich-source/) | Phân tích clip quay thô | Bóc lời có mốc giây từng từ (bắt câu "bịa" trên nền gió, nhạc), lưới ảnh 1 khung/giây để AI xem, phân tích từng đoạn rồi gộp thành một bản text. | ffmpeg, Python, Whisper |
| [`dung-tuong-thuat`](skills/dung-tuong-thuat/) | Dựng video tường thuật | Cắt theo câu đã bóc lời, phụ đề theo cụm có nhấn từ khoá, cảnh phụ, nhạc nền tự hạ khi có tiếng, -14 LUFS; từ chối dựng khi chưa soát chữ. | ffmpeg, Python, Whisper |
| [`soat-chu`](skills/soat-chu/) | Soát chữ trước khi dựng | Nghe lại từng câu bằng model lớn hơn, đối chiếu chữ sẽ in, liệt kê mã số, số liệu, từ lạ để hỏi người dùng; bắt chữ sai âm tiết cho video thẻ chữ. | Python, Whisper |
| [`soat-video`](skills/soat-video/) | Soát video thành phẩm | Số đo của máy (đứng hình, giật, âm lượng, nháy sáng, vùng an toàn của chữ) cộng lưới ảnh; chấm 0–10 theo tiêu chí, ghi lỗi theo giây. | ffmpeg, Python |
| [`tinh-chinh`](skills/tinh-chinh/) | Sửa video cho đạt | Sửa đúng chỗ lỗi trong kế hoạch, dựng lại, soát lại, tối đa 3 vòng, có nhật ký từng vòng. | ffmpeg, Python |

### Bộ dựng video v3 (Antigravity, Claude Code, Codex)

Hai bộ tự chứa, mỗi bộ có bộ cài riêng (`cai-dat.py`), font và mười skill; làm 4 loại video, mỗi loại ra khổ dọc 9:16 và ngang 16:9, tiết kiệm hạn mức gói miễn phí (script làm phần nặng, AI chỉ điền kế hoạch nhỏ). Giọng đọc: tự thu bằng điện thoại; giọng của chính bạn tạo bằng OmniVoice trên GPU miễn phí của Google Colab (công cụ dòng lệnh Colab chính chủ, dễ nhất cho người mới) hoặc ngay trên máy; file giọng có sẵn `cau-01.wav`...; hoặc Gemini (cần khoá Google AI Studio của dự án không gắn thanh toán).

**Cài một dòng (bản 8, khuyên dùng)**: tự lấy Python 3.12 và ffmpeg riêng vào `~/.edit-ai`, không cần quyền quản trị, mặc định chỉ cài cho Antigravity. Mã nguồn bộ cài ở [`cai/`](cai/).

| | Mac (Terminal) | Windows (PowerShell) |
|---|---|---|
| Tiếng Việt | `curl -fsSL https://minhdigital.com/cai/dung-video.sh \| bash` | `irm https://minhdigital.com/cai/dung-video.ps1 \| iex` |
| English | `curl -fsSL https://minhdigital.com/cai/edit-videos.sh \| bash` | `irm https://minhdigital.com/cai/edit-videos.ps1 \| iex` |

Cài thủ công (máy đã có Python 3.10+ và ffmpeg):

| Thư mục | Ngôn ngữ | Cài |
|---|---|---|
| [`bo-video-v3-vi/`](bo-video-v3-vi/) | Tiếng Việt | `python3 bo-video-v3-vi/cai-dat.py --chi claude` (Windows: `py -3 bo-video-v3-vi\cai-dat.py --chi claude`; bỏ `--chi ...` để cài cho mọi trợ lý tìm thấy) |
| [`bo-video-v3-en/`](bo-video-v3-en/) | English | `python3 bo-video-v3-en/cai-dat.py --only claude` |

Đọc `README.md` trong từng thư mục để biết mười skill và luồng làm việc.

### Skill làm video người que 3D (Antigravity, Claude Code, Codex)

Một skill, hai bản (Việt, Anh): AI viết lời và một file JSON kịch bản, máy dựng video dọc 1080x1920 kiểu người que trong bối cảnh 3D (lớp học, công viên, siêu thị, cắm trại ban đêm, phòng ngủ, văn phòng, bếp, đường phố) có giọng, phụ đề khớp từng từ, nhạc nền nhẹ. Chạy trên máy bạn bằng Chrome và ffmpeg: không tốn credit, không hình mờ, không gửi video đi đâu.

**Cài một dòng (bản 1)**: tự lấy Python 3.12, thư viện, ffmpeg riêng vào `~/.nguoi-que` (và một Chromium riêng nếu máy chưa có Chrome hoặc Edge), không cần quyền quản trị, mặc định chỉ cài cho Antigravity, KHÔNG đè skill cùng tên đã có (gặp thì dừng, in dòng lệnh để bạn tự quyết). Mã nguồn bộ cài ở [`cai/`](cai/).

| | Mac (Terminal) | Windows (PowerShell) |
|---|---|---|
| Tiếng Việt | `curl -fsSL https://minhdigital.com/cai/nguoi-que-3d.sh \| bash` | `irm https://minhdigital.com/cai/nguoi-que-3d.ps1 \| iex` |
| English | `curl -fsSL https://minhdigital.com/cai/stickman-3d.sh \| bash` | `irm https://minhdigital.com/cai/stickman-3d.ps1 \| iex` |

Cài thủ công (máy đã có Python 3.10+ và ffmpeg):

| Thư mục | Ngôn ngữ | Cài |
|---|---|---|
| [`bo-nguoi-que-vi/`](bo-nguoi-que-vi/) | Tiếng Việt | `python3 bo-nguoi-que-vi/cai-dat.py --chi claude` (Windows: `py -3 bo-nguoi-que-vi\cai-dat.py --chi claude`; bỏ `--chi ...` để cài cho Antigravity) |
| [`bo-nguoi-que-en/`](bo-nguoi-que-en/) | English | `python3 bo-nguoi-que-en/cai-dat.py --only claude` |

Giọng đọc: tự thu giọng mình là cách an toàn nhất; OmniVoice miễn phí nhưng trọng số model là CC-BY-NC (chỉ phi thương mại). Đọc `README.md` trong từng thư mục.

### SEO và website

| Skill | Tên | Làm gì | Cần thêm |
|---|---|---|---|
| [`phan-tich-search-console`](skills/phan-tich-search-console/) | Phân tích Google Search Console | Kéo 16 tháng dữ liệu Search Console của website bạn, tìm từ khoá hạng 4–20 sắp lên top, trang tụt hạng và ước trần traffic có thể đạt; ra bảng và báo cáo dễ đọc. Có báo cáo tuần, so hai kỳ nhiều site, gửi Telegram. | Python, quyền Search Console của chính bạn |
| [`lay-luot-tim-tu-khoa`](skills/lay-luot-tim-tu-khoa/) | Lấy lượt tìm từ khoá tiếng Việt | Lấy lượt tìm kiếm thật theo tháng của từ khoá tiếng Việt từ Google Keyword Planner (Google Ads API hoặc tải CSV), gộp các biến thể không dấu, sai dấu để không cộng trùng, phân nhóm theo ý định. Chạy được vài nghìn từ khoá theo lô, có sổ tiến độ. | Python, tài khoản Google Ads |
| [`do-toc-do-trang-web`](skills/do-toc-do-trang-web/) | Đo tốc độ trang web | Đo LCP, CLS, TTFB của một danh sách trang trên giả lập điện thoại 4G chậm bằng Chrome thật, lấy trung vị ba lần, ra bảng. | Python, Playwright, Chrome |
| [`canh-website-song`](skills/canh-website-song/) | Canh website còn sống | Cứ 5 phút kiểm vài trang quan trọng như khách thật; hỏng hai lần liền mới báo Telegram, sống lại báo một tin. Canh nhiều site trong một tệp cấu hình, có trang trạng thái HTML. | Python, bot Telegram, lịch chạy nền |

### Dữ liệu, AI và năng suất

| Skill | Tên | Làm gì | Cần thêm |
|---|---|---|---|
| [`phan-loai-hang-loat-bang-ai`](skills/phan-loai-hang-loat-bang-ai/) | Phân loại hàng loạt bằng AI | Phân loại hàng trăm, nghìn dòng (bình luận, câu hỏi khách, từ khoá, câu cần kiểm luật) bằng model nhỏ rẻ: chia lô, tắt 'nghĩ', thử 20–30 mẫu so với tự làm trước, chỉ đọc lại ca lưng chừng. Có báo cáo, chạy tiếp được khi dừng giữa chừng. | Python, khoá API hoặc gói Claude |
| [`chon-model-ai-cho-tung-viec`](skills/chon-model-ai-cho-tung-viec/) | Chọn model AI cho từng việc | Chọn model AI nhỏ, vừa hay lớn cho từng loại việc; cách thử 20 mẫu trước khi giao cả lô và cách ước tính chi phí. | Không cần gì thêm |
| [`nho-lai-phien-cu`](skills/nho-lai-phien-cu/) | Nhớ lại phiên làm việc cũ | Tìm lại các phiên Claude Code cũ (lệnh, file, câu trả lời) bằng từ khoá, kể cả gõ không dấu. Chỉ mục chỉ nằm trên máy bạn. | Python, Claude Code |
| [`chay-viec-nen-khong-treo`](skills/chay-viec-nen-khong-treo/) | Chạy việc nền không treo máy | Quy tắc và lệnh mẫu (Mac, Linux, Windows) để chạy việc nặng ở nền: hạn cứng, đo "đứng" bằng CPU, khoá hàng chờ, vòng chờ có hạn. | Python 3.10+; Mac dùng thêm `perl` (có sẵn), Windows dùng PowerShell |

### Ảnh và trình duyệt

| Skill | Tên | Làm gì | Cần thêm |
|---|---|---|---|
| [`anh-chatgpt`](skills/anh-chatgpt/) | Tạo ảnh hàng loạt bằng ChatGPT | Mở ChatGPT, gửi lần lượt từng câu lệnh vẽ ảnh, tải ảnh về đúng tên. Có thể trái điều khoản dịch vụ, xem cảnh báo. | Tài khoản ChatGPT, Playwright |
| [`dieu-khien-chrome`](skills/dieu-khien-chrome/) | Lái Chrome đang mở (chỉ Mac) | Làm việc trên Chrome đang mở của bạn: điền form, tải tệp, chạy một việc nhiều lần. Chỉ Mac. | Máy Mac, Chrome |
| [`thiet-ke-kb`](skills/thiet-ke-kb/) | Thiết kế ảnh theo phong cách | Icon, banner, ảnh minh hoạ, landing page theo một phong cách vẽ đã ghi thành luật; sửa theo màu của bạn. | Nên dùng cùng skill Tạo ảnh hàng loạt |
| [`tach-nen-anh`](skills/tach-nen-anh/) | Tách nền ảnh | Tách nền trắng của ảnh AI vẽ thành PNG hoặc WebP trong suốt, cắt sát, đệm vuông; chỉ xoá vùng trắng nối liền với mép ảnh nên mắt, răng trắng bên trong được giữ. | Python, Pillow, scipy |

### Tài liệu tập (không phải skill)

| Thư mục | Nội dung |
|---|---|
| [`tai-lieu-tap/du-lieu-thu/`](tai-lieu-tap/du-lieu-thu/) | Thư mục dữ liệu giả của một công ty nội thất, cố tình bừa bộn (file trùng, "FINAL-sửa-lần-2", ảnh hoá đơn, thư khiếu nại) để tập với các skill văn phòng. Mở `00-BAT-DAU-O-DAY.txt` trước. Mọi tên, số điện thoại, giá, hoá đơn đều là bịa. |
| [`tai-lieu-tap/to-huong-dan/`](tai-lieu-tap/to-huong-dan/) | Năm tờ hướng dẫn: 13 câu lệnh ăn liền, bật chế độ để AI tự làm, dữ liệu gọn, 7 ngày mỗi ngày 15 phút, lên nấc 3 và nấc 4. |

## Thay đổi

- **07/12/2026, thêm skill làm video người que 3D bản 1.1** (`bo-nguoi-que-vi/`, `bo-nguoi-que-en/`): một skill cho Antigravity, Claude Code, Codex; AI viết lời và một file JSON kịch bản, máy dựng video dọc 1080x1920 kiểu nhân vật đầu tròn to áo màu, tay chân que, trong 8 bối cảnh 3D, có giọng, phụ đề khớp từng từ và nhạc nền, chạy trên máy bạn bằng Chrome và ffmpeg. Cài bằng một dòng (Mac `curl ... | bash`, Windows `irm ... | iex`) vào `~/.nguoi-que`, không cần quyền quản trị, không đè skill cùng tên. Bộ cài Windows mới kiểm cú pháp, chưa chạy trên máy Windows nào. Giọng OmniVoice chỉ phi thương mại.
- **04/12/2026, bộ dựng video v3 lên bản 8**: video thứ hai trong cùng dự án không còn lấy nhầm giọng của video trước (câu có lời đổi được cất sang `giong/cu-<giờ>/` rồi tạo lại, mỗi câu còn một bản theo lời ở `giong/theo-loi/`, thiếu giọng đúng thì dừng và báo); câu lệnh Flow bỏ chữ "9:16" (Flow từng vẽ chữ này lên hình); nói rõ hình mờ Flow (cả gói Pro vẫn có, chỉ gói Ultra 20x không); người dẫn tự động: ghi `"bo"` là tự chèn cảnh sản phẩm của bộ đó, chế độ ảnh tĩnh chỉ dùng ảnh nhân vật mới nhất.
- **03/12/2026, bộ dựng video v3 lên bản 7**: câu lệnh Google Flow cho người dẫn ảo (loại 3, 4) giữ miệng khép chắc hơn (im lặng suốt clip, môi khép nhẹ, không nói, không mở miệng); đăng nhập Colab không còn ngồi chờ gõ mã trong cửa sổ lệnh của AI: AI chỉ in link, người dùng dán mã vào chat; muốn tự gõ mã trong Terminal/PowerShell thì thêm `--hoi-ma` (bản Anh `--ask-code`).
- **02/12/2026, bộ dựng video v3 lên bản 6**: cài bằng đúng một dòng (Mac `curl ... | bash`, Windows `irm ... | iex`), tự lấy Python 3.12 (qua uv) và ffmpeg 9.1 bản tĩnh (kiểm sha256) vào `~/.edit-ai`, không cần quyền quản trị, chạy lại an toàn; mọi script dùng ffmpeg trong `~/.edit-ai/bin` trước; thêm giọng OmniVoice trên GPU Colab miễn phí bằng công cụ dòng lệnh Colab chính chủ (`--che-do colab`) và dùng file giọng có sẵn (`--che-do co-san`).
- **01/12/2026, bộ dựng video v3 lên bản 5** (`bo-video-v3-vi/`, `bo-video-v3-en/`): sửa ba lỗi lặp lại thấy khi chạy thật và dạy máy soát bắt được cả ba.
  - Dấu `*` thừa trên chữ in lên hình (như "RUN SLOWLY*,"): chữ được tách bằng bộ đọc ký hiệu riêng, markdown AI hay để lọt vào (`**đậm**`, `_nghiêng_`, `` `mã` ``, `#`) bị làm sạch ở mọi chữ in; soát video có mục C5 kiểm chữ máy thật sự vẽ.
  - Clip lạc chủ đề (clip chạy bộ lọt vào video sofa): clip có "bộ", mỗi video khai `"bo"`, máy từ chối clip ngoài bộ; soát video mục C7.
  - Cảnh lặp (cùng đoạn clip dùng hai lần gần nhau): giữ cách ít nhất 2 giây trong clip gốc, hết đoạn thì báo lỗi thay vì lặp ngầm; soát video mục C8 (theo dữ liệu cảnh) và C9 (so hình thật).
  - Chữ trắng đè nền sáng khó đọc: tự vẽ dải nền tối sau chữ khi hình phía sau sáng; soát video mục C6 đo tương phản từ 3:1.
  - Soát video nay có 18 mục (trước đây 13). Zip tải về: `-v5.zip`. Chi tiết trong mục "Thay đổi" của `README.md` mỗi bộ.
- **01/12/2026, bản 4**: giọng đọc có ba cách (tự thu, OmniVoice, Gemini), bỏ giọng máy tính; sửa mức âm lượng khi giọng có đỉnh cao.
- **30/11/2026**: mọi skill miễn phí, gộp bản đầy đủ thành một bản duy nhất, thêm bộ dựng video v3.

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

Every skill in this repo is free and complete; there is no paid tier. The repo also holds two self-contained video packs (`bo-video-v3-vi/` in Vietnamese, `bo-video-v3-en/` in English). Each ships its own installer (`cai-dat.py`), fonts and ten skills for Antigravity, Claude Code and Codex; the easiest install is one line that brings its own Python and ffmpeg (Mac: `curl -fsSL https://minhdigital.com/cai/edit-videos.sh | bash`; Windows PowerShell: `irm https://minhdigital.com/cai/edit-videos.ps1 | iex`; source in `cai/`), or by hand with `python3 bo-video-v3-en/cai-dat.py --only claude`. The voice-over: record it yourself, your own voice made with OmniVoice on a free Google Colab GPU (Google's official Colab CLI) or on your computer, ready-made voice files, or Gemini (needs a Google AI Studio key from a project with no billing).

Changelog (1 Dec 2026): video pack v3 is now version 5. It fixes three repeated faults and the checker catches them: a stray `*` burned into on-screen text, clips from the wrong topic (set) slipping into a video, and the same piece of a clip used twice; white text over a bright picture now gets a dark band. The checker has 18 checks (13 before).

Changelog (7 Dec 2026): new stickman 3D video skill, version 1.1 (`bo-nguoi-que-vi/` in Vietnamese, `bo-nguoi-que-en/` in English; the skill is called `stickman-3d` in the English pack). The AI writes the script and one JSON file, the machine renders a vertical 1080x1920 MP4 with voice, word-accurate subtitles and music on your own computer with Chrome and ffmpeg: no credits, no watermark. One-line install into `~/.nguoi-que` (Mac: `curl -fsSL https://minhdigital.com/cai/stickman-3d.sh | bash`; Windows PowerShell: `irm https://minhdigital.com/cai/stickman-3d.ps1 | iex`; source in `cai/`). The Windows installer was only syntax-checked, not run on a Windows computer. The OmniVoice voice is non-commercial only.
