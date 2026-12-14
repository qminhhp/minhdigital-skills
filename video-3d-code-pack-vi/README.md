# Skill làm video 3D bằng code (bản 1.1.1)

Một skill cho Antigravity (và Claude Code, Codex): AI viết kịch bản JSON, máy vẽ cảnh 3D bằng Three.js (nhân vật ghép từ khối, 16 hành động, 10 biểu cảm, 5 phong cách: low-poly, toon, đất sét, giấy cắt, tay vẽ), thêm giọng đọc, phụ đề khớp từng từ, nhạc tự tạo và dựng MP4 dọc 1080x1920 hoặc ngang 1920x1080. Chạy trên máy bạn, không tốn credit, không hình mờ.

## Cài một dòng (kiểu dự án: mọi thứ nằm trong một thư mục)

Mac (Terminal): tạo một thư mục riêng rồi dán dòng lệnh vào trong đó.
```
mkdir video-3d && cd video-3d
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-3d-code-vi.sh -o install-3d.sh
less install-3d.sh      (đọc rồi bấm q; muốn chạy thì bước kế)
bash install-3d.sh
```
Windows (PowerShell):
```
mkdir video-3d; cd video-3d
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/video-3d-code-vi.ps1 -OutFile install-3d.ps1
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

## Bài liên quan
- [Làm hoạt hình 3D bằng Claude và Blender](https://minhdigital.com/posts/lam-hoat-hinh-3d-bang-claude-va-blender/) ([English](https://minhdigital.com/en/posts/make-3d-animation-with-claude-and-blender/))
- [Claude làm được 3D thật: 5 nấc dựng phim hoạt hình](https://minhdigital.com/posts/claude-lam-duoc-3d-5-nac-dung-phim-hoat-hinh/) ([English](https://minhdigital.com/en/posts/claude-can-do-real-3d-animated-film-five-rungs/))

## Nâng cấp từ bản 1.0 hoặc 1.1
Chạy lại đúng bộ cài trong thư mục dự án cũ: skill bản 1.0 hoặc 1.1 chưa sửa tay được nâng lên (bản cũ cất ở `.video-3d/sao-luu-skill/<giờ>/`); skill đã sửa tay thì bộ cài dừng (mã thoát 3), không đè.

## Đã thử gì, chưa thử gì
- Mac chip Apple có Chrome (07/12/2026, thư mục nhà tạm): cài mới, chạy lại, nâng cấp từ bản 1.1, gặp skill sửa tay thì dừng (mã thoát 3); dựng cảnh chuẩn ba lần ra cùng một tệp (cùng md5) và máy soát 0 mốc; cả 7 ví dụ mẫu qua máy soát với 0 mốc; ba cảnh cố ý cắt hoặc sát mép khung vẫn bị bắt (6, 6 và 6 mốc).
- Windows 11 Pro (Windows PowerShell 5.1, Ryzen 5 3500, GTX 1660 SUPER, có Chrome, 07/12/2026, thư mục nhà tạm): bộ cài `.ps1` chạy thật: cài bản 1.1 từ web rồi nâng cấp lên 1.1.1 mã 0 (bản Việt và bản Anh), skill sửa tay thì dừng mã 3, cài mới và chạy lại mã 0; dựng cảnh chuẩn 3 lần trong phiên màn hình của người đang đăng nhập: 0 khung đen, 0 lần mất WebGL, 44 đến 48 giây mỗi lần, máy soát 0 mốc, ba lần ra hai kiểu tệp (hai lần giống hệt, một lần khác 177 byte), nên trên Windows có GPU đừng kỳ vọng giống từng byte; cảnh cố ý cắt mép bị bắt (6 mốc). Chrome mất WebGL chỉ gặp khi chạy trong tác vụ hẹn giờ của tài khoản SYSTEM (phiên 0): xem mục Thay đổi trong README của skill.
- Chưa thử: Windows 10 cũ, PowerShell 7, Mac Intel, Antigravity thật làm trọn một video, nghe nhạc và hiệu ứng bằng tai.
