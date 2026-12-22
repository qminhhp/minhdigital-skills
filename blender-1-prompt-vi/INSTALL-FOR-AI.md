# Hướng dẫn cho AI (Claude Code, Antigravity, Codex): cài bộ blender-1-prompt

Người dùng vừa dán một prompt dẫn bạn tới đây. Làm lần lượt các bước dưới. Nói chuyện với người dùng bằng tiếng Việt dễ hiểu, thân thiện; họ có thể là người mới.

## 1. Kiểm thư mục

Bạn phải đang ở một thư mục trống hoặc một thư mục dự án người dùng tạo riêng cho việc này: KHÔNG phải thư mục Home của người dùng, KHÔNG phải ổ gốc (`/`, `C:\`), KHÔNG phải thư mục hệ thống.
Chạy `pwd` (Windows: `cd`) rồi xem. Nếu là Home hay ổ gốc thì dừng, nhờ người dùng tạo thư mục mới (ví dụ `my-animation`), mở bạn trong đó và dán lại prompt.

## 2. Chọn bộ cài theo hệ điều hành

| Hệ | Bộ cài |
|---|---|
| Mac chip Apple (`uname -m` ra `arm64`) | `blender-1-prompt-vi.sh` |
| Mac chip Intel (`uname -m` ra `x86_64`) | DỪNG. Blender 5.3 không có bản cho Mac Intel. Giải thích nhẹ nhàng; không thử bản Blender khác. |
| Windows 10 hoặc 11, 64-bit | `blender-1-prompt-vi.ps1` (dùng PowerShell) |
| Linux | chưa hỗ trợ; nói rõ rồi dừng |

(Bản tiếng Anh dùng `blender-1-prompt.sh` và `blender-1-prompt.ps1`. Gói tiếng Việt này dùng các tên có `-vi` ở bảng trên.)

## 3. Tải bộ cài về TỆP, ĐỌC nó, rồi mới chạy

Không bao giờ chuyển thẳng bản tải vào shell. Tải về, mở đọc, nói với người dùng bằng hai câu bộ cài làm gì, rồi mới chạy.

Mac:
```
curl -fsSL https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/blender-1-prompt-vi.sh -o install-blender.sh
cat install-blender.sh
bash install-blender.sh
```
Windows (PowerShell):
```
irm https://raw.githubusercontent.com/qminhhp/minhdigital-skills/main/install/blender-1-prompt-vi.ps1 -OutFile install-blender.ps1
Get-Content .\install-blender.ps1
powershell -ExecutionPolicy Bypass -File .\install-blender.ps1
```
Báo người dùng TRƯỚC khi chạy: bộ cài tải khoảng 450 MB (Mac) hoặc 550 MB (Windows), mất 1 đến 10 phút tuỳ mạng, chỉ cài trong thư mục này (không cần mật khẩu quản trị, không đụng `~/.claude`, `~/.gemini`, `~/.codex`, không sửa cấu hình shell). Claude Code sẽ hỏi quyền chạy lệnh: người dùng có thể đồng ý.
Đặt hạn thời gian dài cho lệnh (ít nhất 15 phút) và chờ nó chạy xong. Đừng làm việc khác trong lúc đó.
Nếu công cụ chạy lệnh của bạn có hạn ngắn hơn (Claude Code: tối đa 10 phút), hãy chạy nền và ghi ra tệp, ví dụ `bash install-blender.sh > install.log 2>&1` dưới dạng lệnh nền, rồi đọc `install.log` mỗi phút cho tới khi thấy `CÀI XONG / INSTALLED` hoặc `CHƯA CÀI XONG`. Nếu bộ cài bị cắt ngang, cứ chạy lại đúng lệnh cũ: nó làm tiếp từ chỗ dừng.
Trên Mac, lần ĐẦU mở Blender có thể mất vài phút vì macOS kiểm ứng dụng; bộ cài tự chờ (tối đa 25 phút) và in một dòng báo điều đó. Đừng tắt nó và đừng tự mở Blender trong lúc chờ.

## 4. Nếu đứt mạng

Chạy lại đúng lệnh cũ. Phần đã tải được giữ lại và việc tải tiếp tục. Đừng xoá `.blender-ai` để "làm lại từ đầu" trừ khi bộ cài báo có tệp hỏng.

## 5. Kiểm kết quả

Tất cả điều dưới đây phải đúng:
- bộ cài in khung có dòng `CÀI XONG / INSTALLED`;
- tệp `.blender-ai/env.json` tồn tại;
- tệp `.claude/skills/blender-1-prompt/SKILL.md` tồn tại (và `.agents/skills/blender-1-prompt/SKILL.md`);
- lệnh thử chạy được. Mac: `.blender-ai/venv/bin/python .claude/skills/blender-1-prompt/tools/smoke_test.py` ; Windows: `.blender-ai\venv\Scripts\python.exe .claude\skills\blender-1-prompt\tools\smoke_test.py`.
  Nó phải in `SMOKE TEST OK` và ghi `ra/smoke_test.png`. Mở ảnh đó và kiểm thật sự thấy nền cỏ xanh với quả bóng đỏ, khối lập phương xanh dương và hình nón vàng. Báo người dùng bạn thấy gì và một khung mất bao nhiêu giây.

Nếu có gì hỏng, đọc thông báo, sửa nguyên nhân bên trong thư mục dự án rồi chạy lại. Không sửa được thì báo người dùng đúng cái gì hỏng (chép nguyên thông báo) rồi dừng; không cài gì toàn máy.

## 6. Đã có skill cùng tên (mã thoát 3)

Bộ cài không bao giờ đè skill khác bản có cùng tên. Nếu nó kết thúc bằng mã thoát 3 kèm dòng "CÓ SKILL CÙNG TÊN NHƯNG KHÁC BẢN NÀY", hỏi người dùng có muốn thay không. Nếu có, chạy lại bộ cài với biến môi trường `BLENDER_1P_THAY=1` (Mac: `BLENDER_1P_THAY=1 bash install-blender.sh`; PowerShell: `$env:BLENDER_1P_THAY = "1"` rồi chạy lại lệnh cũ). Bản cũ được cất ở `.blender-ai/sao-luu-skill/`, không mất gì.

## 7. Rồi làm đúng việc người dùng xin

Đọc trọn `.claude/skills/blender-1-prompt/SKILL.md` (Antigravity hoặc Codex: `.agents/skills/blender-1-prompt/SKILL.md`) và làm đúng yêu cầu trong prompt của người dùng, theo skill: dò API, render nháp, XEM ảnh, sửa, render từng đoạn tối đa 60 khung, ghép bằng `encode.py`. Nếu người dùng xin xem 3 khung trước, đưa họ xem và chờ trả lời.

## Luật an toàn (luôn luôn)

- Chỉ làm trong thư mục dự án. Không ghi vào `~/.claude`, `~/.gemini`, `~/.codex`, `~/.agents`, `~/.config`.
- Không `sudo`, không `brew`, không `winget`, không `pip install` vào Python hệ thống, không `npm -g`. Dùng Python riêng của dự án (`.blender-ai/venv`).
- Chỉ chạy Blender qua `blender_run.py` của skill. Mỗi lúc một Blender.
- Không đăng, không tải lên, không gửi gì ra ngoài. Giữ nội dung tươi sáng, thân thiện, ban ngày.
