# Skill làm video người que 3D (bản 1.3.1)

Một skill cho Antigravity (và Claude Code, Codex): AI viết lời, một file JSON kịch bản, máy dựng MP4 dọc 1080x1920 có giọng, phụ đề khớp từng từ, nhạc nền nhẹ. Chạy trên máy bạn, không tốn credit, không hình mờ.

## Cài một dòng

Mac (Terminal):
```
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/stickman-3d-vi.sh | bash
```
Windows (PowerShell):
```
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/stickman-3d-vi.ps1 | iex
```
Bộ cài tự lấy Python 3.12, thư viện, ffmpeg và (nếu máy chưa có Chrome hoặc Edge) một Chromium riêng, tất cả nằm trong `~/.nguoi-que`; không cần mật khẩu quản trị; mặc định chỉ cài skill cho Antigravity; KHÔNG đè skill cùng tên đã có (gặp thì dừng, in dòng lệnh để bạn tự quyết). Mở lại Antigravity rồi gõ: "Dùng skill stickman-3d-vi, kiểm máy giúp tôi rồi làm video người que".

## Cài thủ công
Máy đã có Python 3.10+ và ffmpeg: `python3 cai-dat.py` (Windows: `py -3 cai-dat.py`). `--chi claude` để cài cho Claude Code, `--trinh-duyet` để tải Chromium riêng khi máy chưa có Chrome/Edge, `--help` xem hết.

## Nâng cấp từ bản 1.1 hoặc 1.2
Dán lại đúng dòng lệnh cài. Skill bản 1.1 hoặc 1.2 chưa sửa tay được nâng lên (cả trên Windows, không cần đặt `NGUOI_QUE_THAY=1`; lỗi đó có ở bản 1.2 và đã sửa ở 1.3), bản cũ cất ở `~/.nguoi-que/sao-luu-skill/<giờ>/`; skill bạn đã sửa tay thì bộ cài dừng (mã thoát 3), in dòng lệnh để bạn tự quyết, không đè.

## Đã thử gì, chưa thử gì
- Mac chip Apple có Chrome: cài mới, chạy lại, nâng cấp từ 1.1 và 1.2, gặp skill sửa tay thì dừng, dựng thử video (ba lần dựng cùng một tệp, cùng md5), tất cả trong thư mục nhà tạm (07/12/2026).
- Windows 11 Pro (Windows PowerShell 5.1, Ryzen 5 3500, GTX 1660 SUPER, có Chrome): bộ cài `.ps1` cài mới 28 giây, chạy lại 1 giây, dựng thử 13,7 giây video hết 77 giây (07/12/2026, một lần đo). Bản 1.2 sửa hai lỗi tìm thấy ở lần thử này: dòng lệnh `irm | iex` nay trả mã kết quả qua `$LASTEXITCODE`; dòng "Máy:" ghi đúng Windows 11 (build từ 22000). Bản 1.3 thử lại trên đúng máy đó (thư mục nhà tạm, hồ sơ Chrome mới mỗi lần): nâng cấp từ 1.1 (bản Việt và bản Anh) không cần `NGUOI_QUE_THAY`, mã 0; dựng thử 3 lần liên tiếp: cả 3 ra video, 0 khung đen trong 60 khung đầu; ở 2 trong 3 lần Chrome mất ngữ cảnh WebGL ngay ở khung đầu và máy tự mở lại trình duyệt (1 lần và 6 lần), lần dài nhất hết 209 giây thay vì khoảng 87 giây (trước đây loại sự cố này cho ra video tối mà vẫn báo XONG). Ở một đợt thử trước, khi chưa nghỉ lâu giữa các lần mở lại, có 1 trong 3 lần dừng với LỖI mã 2 và không xuất video. Hình dựng trên Windows giống nhau bằng mắt nhưng không chắc từng byte.
- Chưa thử: Windows 10 cũ, PowerShell 7, máy thiếu `curl.exe` hoặc `tar.exe`, máy chỉ có Edge hoặc không có Chrome/Edge (nhánh tải Chromium riêng chạy được trên Mac, chưa chạy trên Windows), giọng OmniVoice/Gemini và whisper.cpp trên Windows, Mac Intel, cả luồng AI trong Antigravity làm trọn một video.

## Giọng đọc và giấy phép
Tự thu giọng mình là cách an toàn nhất (nhất là kênh kiếm tiền). OmniVoice miễn phí nhưng trọng số model là CC-BY-NC: chỉ phi thương mại. Chi tiết trong `skills/stickman-3d-vi/README.md`.

Gỡ: xoá `~/.nguoi-que` và thư mục skill `stickman-3d-vi` trong thư mục skill của Antigravity.
