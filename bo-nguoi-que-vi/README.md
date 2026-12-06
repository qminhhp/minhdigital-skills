# Skill làm video người que 3D (bản 1.1)

Một skill cho Antigravity (và Claude Code, Codex): AI viết lời, một file JSON kịch bản, máy dựng MP4 dọc 1080x1920 có giọng, phụ đề khớp từng từ, nhạc nền nhẹ. Chạy trên máy bạn, không tốn credit, không hình mờ.

## Cài một dòng

Mac (Terminal):
```
curl -fsSL https://minhdigital.com/cai/nguoi-que-3d.sh | bash
```
Windows (PowerShell):
```
irm https://minhdigital.com/cai/nguoi-que-3d.ps1 | iex
```
Bộ cài tự lấy Python 3.12, thư viện, ffmpeg và (nếu máy chưa có Chrome hoặc Edge) một Chromium riêng, tất cả nằm trong `~/.nguoi-que`; không cần mật khẩu quản trị; mặc định chỉ cài skill cho Antigravity; KHÔNG đè skill cùng tên đã có (gặp thì dừng, in dòng lệnh để bạn tự quyết). Mở lại Antigravity rồi gõ: "Dùng skill nguoi-que-3d, kiểm máy giúp tôi rồi làm video người que".

## Cài thủ công
Máy đã có Python 3.10+ và ffmpeg: `python3 cai-dat.py` (Windows: `py -3 cai-dat.py`). `--chi claude` để cài cho Claude Code, `--trinh-duyet` để tải Chromium riêng khi máy chưa có Chrome/Edge, `--help` xem hết.

## Giọng đọc và giấy phép
Tự thu giọng mình là cách an toàn nhất (nhất là kênh kiếm tiền). OmniVoice miễn phí nhưng trọng số model là CC-BY-NC: chỉ phi thương mại. Chi tiết trong `skills/nguoi-que-3d/README.md`.

Gỡ: xoá `~/.nguoi-que` và thư mục skill `nguoi-que-3d` trong thư mục skill của Antigravity.
