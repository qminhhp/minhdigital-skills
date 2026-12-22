# Blender chỉ với 1 prompt (bản 1.0.0): AI tự cài Blender và làm hoạt hình cho bạn

Dán MỘT prompt vào Claude Code hoặc Antigravity đang mở trong một thư mục trống. AI sẽ tự cài **Blender 5.3.1 (bản chính thức)**, Python riêng, ffmpeg và một skill hiểu Blender 5.x, rồi làm cho bạn video hoạt hình: cảnh 2D bằng Grease Pencil, hoặc cảnh 2,5D có máy quay trôi từ một bức tranh. Mọi thứ được cài **gọn trong thư mục đó**: không cần mật khẩu quản trị, không đụng `~/.claude`, `~/.gemini`, `~/.codex`, không sửa cấu hình shell. Xoá thư mục là hết.

Đây là bản **tiếng Việt** (AI nói chuyện với bạn bằng tiếng Việt, skill viết bằng tiếng Việt). Bản tiếng Anh: [../blender-1-prompt-en/](../blender-1-prompt-en/).

## Prompt mẫu (chép, dán, bấm Enter)

Tạo một thư mục trống, mở Claude Code (hoặc Antigravity) trong thư mục đó, rồi dán:

```
Cài bộ "Blender 1 prompt" vào thư mục này theo hướng dẫn ở
https://github.com/qminhhp/minhdigital-skills/tree/main/blender-1-prompt-vi
(đọc bộ cài trước rồi mới chạy). Cài xong, làm cho tôi một cảnh hoạt hình 2D
dài 5 giây: một chú chim tròn đứng trên khúc gỗ giữa đồng hoa, ban ngày,
chớp mắt, thở, nhún nhảy một lần, cỏ đung đưa, máy quay trôi nhẹ.
Cho tôi xem 3 khung hình trước khi xuất video.
```

Bạn có thể đổi cảnh thành bất cứ gì ("một chiếc thuyền nhỏ trên hồ xanh yên bình, ban ngày, ..."). AI sẽ đọc [INSTALL-FOR-AI.md](INSTALL-FOR-AI.md), tải bộ cài về, đọc nó, chạy nó, rồi đọc skill và làm việc. Claude Code sẽ hỏi quyền chạy lệnh vài lần: bạn cứ đồng ý với các lệnh chỉ nằm trong thư mục này.

## Cài bằng tay (nếu bạn muốn tự làm)

Mac (Terminal):
```
mkdir my-animation && cd my-animation
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/blender-1-prompt-vi.sh -o install-blender.sh
less install-blender.sh      (đọc rồi bấm q)
bash install-blender.sh
```
Windows (PowerShell):
```
mkdir my-animation; cd my-animation
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/blender-1-prompt-vi.ps1 -OutFile install-blender.ps1
notepad install-blender.ps1   (đọc rồi đóng)
powershell -ExecutionPolicy Bypass -File .\install-blender.ps1
```
Khi thấy dòng **CÀI XONG / INSTALLED**, chạy lệnh thử (Mac: `.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/smoke_test.py`; Windows: `.blender-ai\venv\Scripts\python.exe .claude\skills\blender-1-prompt\tools\smoke_test.py`): sẽ có ảnh `ra/smoke_test.png` gồm nền cỏ xanh, quả bóng đỏ, khối lập phương xanh dương và hình nón vàng.

## Máy cần gì

- **Mac chip Apple (M1 trở lên).** Blender 5.3 **không có bản cho Mac Intel**, nên bộ cài sẽ dừng và giải thích. **Windows 10 hoặc 11, 64-bit.** Linux chưa hỗ trợ.
- Khoảng **3 GB trống** trong thư mục dự án. Dung lượng tải khoảng **450 MB trên Mac, 550 MB trên Windows** (phần lớn là Blender, phần còn lại là Python, thư viện và ffmpeg); mất 3 đến 10 phút tuỳ mạng.
- Không cần quyền quản trị. Không cần khoá API trả tiền. Không cần card đồ hoạ (EEVEE dựng cảnh 2D và 2,5D khoảng nửa giây đến một giây mỗi khung trên Apple M1 Max; máy yếu hơn thì chậm hơn: xem bảng bên dưới).

## Bộ cài làm gì, từng bước

1. Xem bạn dùng hệ nào (Mac chip Apple hay Windows 64-bit); gặp hệ khác thì dừng và giải thích.
2. Tải **Blender 5.3.1** chính thức từ download.blender.org và kiểm mã sha256. Mac: lấy `Blender.app` ra khỏi tệp `.dmg`; Windows: giải nén bản portable. Blender nằm ở `.blender-ai/blender/`.
3. Lấy **Python 3.12** riêng (qua `uv`) và một môi trường ảo có numpy, Pillow, OpenCV (bản không giao diện), cộng **ffmpeg** bản tĩnh: tất cả trong `.blender-ai/`.
4. Chép skill vào `.claude/skills/blender-1-prompt/` và `.agents/skills/blender-1-prompt/` của dự án (không bao giờ đè skill khác bản có cùng tên: gặp thì dừng và hỏi), viết `CLAUDE.md` và `AGENTS.md` (chỉ khi chưa có), viết `.blender-ai/env.json`, tạo thư mục xuất `ra/`.
5. In **CÀI XONG / INSTALLED** cùng lệnh thử. Tải dở vì đứt mạng thì chạy lại đúng lệnh cũ: phần đã tải được giữ lại.

## Đã thử trên máy nào

| Máy | Hệ điều hành | Kết quả | Thời gian cài | Render thử (1 khung, EEVEE, 1920x1080) |
|---|---|---|---|---|
| Apple M1 Max, GPU 32 nhân | macOS 15 | mã thoát 0, `.blender-ai` = 1,3 GB, `~/.claude` / `~/.gemini` thật không bị đụng | 1 phút 46 giây (tải 411 MB) | 6,0 giây kể cả lúc mở Blender (máy đang bận việc khác) |
| Ryzen 5 3500 + GTX 1660 SUPER | Windows 11 | mã thoát 0, 1,5 GB | 46 giây (tải 534 MB) | 4,6 giây kể cả lúc mở (riêng render 2,3 giây) |
| Xeon 36 luồng + GTX 750 (card cũ) | Windows 10 | mã thoát 0, 1,4 GB | 2 phút 12 giây (tải 534 MB) | 15 giây kể cả lúc mở (riêng render 9,3 giây) |

Chạy bộ cài lần hai không tải lại gì (1 đến 5 giây). Thử ngày 22/12/2026 trong thư mục thử; thời gian tải tuỳ mạng.

## Gỡ bỏ

Xoá các thư mục `.blender-ai`, `.claude/skills/blender-1-prompt` và `.agents/skills/blender-1-prompt` của dự án (và `CLAUDE.md`, `AGENTS.md`, `ra/` nếu muốn sạch hẳn). Không còn gì khác bị đụng tới.

## 7 bẫy của Blender 5.x mà skill đã xử lý sẵn

Hướng dẫn Blender cũ và câu trả lời của AI thường gãy trên Blender 5.x. Skill mang sẵn cách sửa, đo thật trên Blender 5.3.1:

1. Chạy Blender nền, mỗi lúc một cái, có khoá, có hạn thời gian cứng, tối đa 60 khung mỗi lệnh.
2. Dò API thật bằng một lệnh nhỏ trước khi viết tên (giá trị enum và tên ổ cắm node đã đổi).
3. Nét Grease Pencil chỉ được tô màu khi `stroke.fill_id > 0` (nếu không, màu tô biến mất mà không báo lỗi).
4. Đặt `layer.use_lights = False` cho từng lớp 2D (nếu không, hình xám tối).
5. Đổi màu sRGB sang tuyến tính và dùng view transform `Standard` (nếu không, màu tối và bệt).
6. Sau mỗi lần sửa, render vài khung, làm lưới khung và đọc ảnh (Defocus, glow, rim, màu tô, mặt nạ có thể sai mà không báo lỗi).
7. Render từng đoạn, rồi ghép MP4 bằng đúng một lệnh ffmpeg (bản ngang và bản dọc).

## Giấy phép

Mã và tài liệu của gói: xem [LICENSE.txt](LICENSE.txt) (dùng thoải mái cho việc và kênh của bạn; không bán lại). **Blender không nằm trong gói và không được phân phối lại:** bộ cài tải bản chính thức từ download.blender.org (Blender là phần mềm tự do theo GNU GPL). Python, uv, numpy, Pillow, OpenCV và ffmpeg được tải từ nguồn chính thức của từng cái, theo giấy phép riêng. Ba ảnh mẫu nhỏ trong ví dụ 2,5D chỉ là ảnh minh hoạ của gói, để thử ví dụ.

## Chưa thử

Mac Intel (không thể: không có bản Blender), Linux, máy 8 GB, driver đồ hoạ quá cũ, phần mềm diệt virus chặn tải. Hãy chạy lệnh thử trên máy của bạn trước khi bắt đầu việc dài.
