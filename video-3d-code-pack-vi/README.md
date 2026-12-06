# Skill làm video 3D bằng code (bản 1)

Một skill cho Antigravity (và Claude Code, Codex): AI viết kịch bản JSON, máy vẽ cảnh 3D bằng Three.js (nhân vật ghép từ khối, 16 hành động, 10 biểu cảm, 5 phong cách: low-poly, toon, đất sét, giấy cắt, tay vẽ), thêm giọng đọc, phụ đề khớp từng từ, nhạc tự tạo và dựng MP4 dọc 1080x1920 hoặc ngang 1920x1080. Chạy trên máy bạn, không tốn credit, không hình mờ.

## Cài một dòng (kiểu dự án: mọi thứ nằm trong một thư mục)

Mac (Terminal): tạo một thư mục riêng rồi dán dòng lệnh vào trong đó.
```
mkdir video-3d && cd video-3d
curl -fsSL https://minhdigital.com/install/video-3d-code-vi.sh -o install-3d.sh
less install-3d.sh      (đọc rồi bấm q; muốn chạy thì bước kế)
bash install-3d.sh
```
Windows (PowerShell):
```
mkdir video-3d; cd video-3d
irm https://minhdigital.com/install/video-3d-code-vi.ps1 -OutFile install-3d.ps1
notepad install-3d.ps1   (đọc rồi đóng; muốn chạy thì bước kế)
powershell -ExecutionPolicy Bypass -File .\install-3d.ps1
```
Bộ cài tự lấy Python 3.12, thư viện, ffmpeg và (nếu máy chưa có Chrome hoặc Edge) một Chromium riêng, tất cả nằm trong `.video-3d` của thư mục dự án; skill nằm ở `.agents/skills/video-3d-code-vi`; có kèm `AGENTS.md` (luật an toàn cho AI). KHÔNG ghi vào `~/.gemini`, `~/.claude`, `~/.codex`; KHÔNG cần mật khẩu quản trị; KHÔNG đè skill cùng tên hay AGENTS.md đã có. Mac: lần đầu nạp numpy/Pillow macOS có thể kiểm chữ ký vài phút, đừng tắt cửa sổ.

Sau khi cài: mở Antigravity, bấm Add Folder / New Project và chọn thư mục `video-3d` này (bước này phải bấm tay, không tự động được), rồi gõ: "Dùng skill video-3d-code-vi, kiểm máy giúp tôi rồi làm video 3D bằng code".

## Cài thủ công
Máy đã có Python 3.10+ và ffmpeg: trong thư mục dự án chạy `python3 install.py --vao-du-an .` (Windows: `py -3 install.py --vao-du-an .`). `--chi claude` (cài toàn máy cho Claude Code) vẫn có, `--help` xem hết.

## Giọng đọc và giấy phép
Skill KHÔNG kèm ảnh, giọng hay nhạc nào: hình do code vẽ, nhạc do máy tự tạo. Giọng: tự thu giọng mình là cách an toàn nhất (nhất là kênh kiếm tiền); OmniVoice miễn phí nhưng trọng số model là CC-BY-NC: chỉ phi thương mại. Three.js MIT, phông Be Vietnam Pro OFL. Chi tiết trong `.agents/skills/video-3d-code-vi/README.md`.

Gỡ: xoá thư mục `.video-3d` và `.agents/skills/video-3d-code-vi` trong dự án.
