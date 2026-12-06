# Skill làm video người que 3D (bản 1.1)

> **English:** This is the Vietnamese edition of the stickman 3D video skill (version 1.1, skill name `stickman-3d-vi`) for Antigravity, Claude Code and Codex. The AI writes the narration and a JSON script, and the machine renders a vertical 1080x1920 video on your own computer with Chrome and ffmpeg. The skill's instructions and prompts are in Vietnamese; the English edition is in [`../stickman-3d-pack-en/`](../stickman-3d-pack-en/) (skill name `stickman-3d`). Vietnamese text follows below.

Một skill cho Antigravity (và Claude Code, Codex): AI viết lời, một file JSON kịch bản, máy dựng MP4 dọc 1080x1920 có giọng, phụ đề khớp từng từ, nhạc nền nhẹ. Chạy trên máy bạn, không tốn credit, không hình mờ.

## Cài một dòng

Mac (Terminal):
```
curl -fsSL https://minhdigital.com/install/stickman-3d-vi.sh | bash
```
Windows (PowerShell):
```
irm https://minhdigital.com/install/stickman-3d-vi.ps1 | iex
```
Bộ cài tự lấy Python 3.12, thư viện, ffmpeg và (nếu máy chưa có Chrome hoặc Edge) một Chromium riêng, tất cả nằm trong `~/.nguoi-que`; không cần mật khẩu quản trị; mặc định chỉ cài skill cho Antigravity; KHÔNG đè skill cùng tên đã có (gặp thì dừng, in dòng lệnh để bạn tự quyết). Mở lại Antigravity rồi gõ: "Dùng skill stickman-3d-vi, kiểm máy giúp tôi rồi làm video người que".

## Cài thủ công
Máy đã có Python 3.10+ và ffmpeg: `python3 cai-dat.py` (Windows: `py -3 cai-dat.py`). `--chi claude` để cài cho Claude Code, `--trinh-duyet` để tải Chromium riêng khi máy chưa có Chrome/Edge, `--help` xem hết.

## Giọng đọc và giấy phép
Tự thu giọng mình là cách an toàn nhất (nhất là kênh kiếm tiền). OmniVoice miễn phí nhưng trọng số model là CC-BY-NC: chỉ phi thương mại. Chi tiết trong `skills/stickman-3d-vi/README.md`.

Gỡ: xoá `~/.nguoi-que` và thư mục skill `stickman-3d-vi` trong thư mục skill của Antigravity.
