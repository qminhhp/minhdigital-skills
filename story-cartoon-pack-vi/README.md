# Skill làm video hoạt hình kể chuyện từ ảnh (bản 1.1)

Một skill cho Antigravity (và Claude Code, Codex): AI viết kịch bản cảnh và in câu lệnh ảnh, bạn tạo ảnh bằng ChatGPT rồi thả vào thư mục, máy thêm chuyển động nhẹ, giọng, phụ đề khớp từng từ, nhạc nền của bạn và dựng MP4 dọc 1080x1920. Chạy trên máy bạn, không tốn credit Flow.

## Cài một dòng

Mac (Terminal):
```
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon-vi.sh | bash
```
Windows (PowerShell):
```
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/story-cartoon-vi.ps1 | iex
```
Bộ cài tự lấy Python 3.12, thư viện, ffmpeg và (nếu máy chưa có Chrome hoặc Edge) một Chromium riêng, tất cả nằm trong `~/.story-cartoon`; không cần mật khẩu quản trị; mặc định chỉ cài skill cho Antigravity; KHÔNG đè skill cùng tên đã có (gặp thì dừng, in dòng lệnh để bạn tự quyết). Mac: lần đầu nạp numpy/Pillow macOS có thể kiểm chữ ký vài phút, đừng tắt cửa sổ. Mở lại Antigravity rồi gõ: "Dùng skill story-cartoon-vi, kiểm máy giúp tôi rồi làm video hoạt hình kể chuyện".

## Cài thủ công
Máy đã có Python 3.10+ và ffmpeg: `python3 cai-dat.py` (Windows: `py -3 cai-dat.py`). `--chi claude` để cài cho Claude Code, `--trinh-duyet` để tải Chromium riêng khi máy chưa có Chrome/Edge, `--help` xem hết.

## Đã thử gì, chưa thử gì
- Mac chip Apple có Chrome (07/12/2026): bộ cài chạy trong thư mục nhà tạm (cài mới, chạy lại, gặp skill sửa tay thì dừng, thay bằng `STORY_CARTOON_THAY=1`, ép đường Chromium riêng), dựng thử 3 cảnh 19,1 giây có giọng hết 46,7 giây (một lần đo); khung ngang 16:9 dựng thử bằng ảnh cắt từ ảnh dọc, chưa có ảnh 16:9 thật.
- Windows 11 Pro (Windows PowerShell 5.1, Ryzen 5 3500, GTX 1660 SUPER, có Chrome, 07/12/2026, thư mục nhà tạm): bộ cài `.ps1` đã chạy thật: cài bản 1.0 từ web rồi nâng cấp lên 1.1 không cần đặt biến thay, mã 0, bản cũ cất ở `~/.story-cartoon/sao-luu-skill`; dựng thử 3 lần với hồ sơ Chrome mới mỗi lần, 0 khung đen, soát bằng số 0 lỗi. Độ sáng giữa các lần dựng trên máy đó có lệch nhẹ (hai kiểu kết quả luân phiên), chưa rõ nguyên nhân.
- Chưa thử: Windows 10 cũ, PowerShell 7, Antigravity thật đọc SKILL.md và làm trọn một video, Mac Intel, Mac chưa có Chrome thật, whisper.cpp trên Windows (không tự cài), giọng Gemini, nghe giọng tiếng Anh.

## Ảnh, giọng đọc và giấy phép
Skill KHÔNG tạo ảnh và không kèm ảnh, giọng, nhạc nào. Ảnh bạn tạo ở ChatGPT (không hình mờ khi đo 06/12/2026; Google Flow và Gemini ở Việt Nam có hình mờ sao 4 cánh, skill chỉ báo, không xoá). Tự thu giọng mình là cách an toàn nhất (nhất là kênh kiếm tiền); OmniVoice miễn phí nhưng trọng số model là CC-BY-NC: chỉ phi thương mại. Nhạc tải từ thư viện âm thanh của YouTube và đọc điều kiện từng bài. Chi tiết trong `skills/story-cartoon-vi/README.md`.

Gỡ: xoá `~/.story-cartoon` và thư mục skill `story-cartoon-vi` trong thư mục skill của Antigravity.
