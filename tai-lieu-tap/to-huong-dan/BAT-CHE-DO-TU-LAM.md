# Cho AI tự làm, không hỏi từng bước

Chỉ bật khi đang mở thư mục BẢN SAO. Tên mục ghi đúng như trong phần mềm (Antigravity IDE 2.6).

## Bốn nấc dùng AI

- Nấc 1: Trò chuyện + vài file. Hỏi đáp, viết đoạn văn, đọc vài file đính kèm. Chép qua chép lại. (ChatGPT, Gemini, Claude trên web)
- Nấc 2: Cả thư mục trên máy. Đọc các file trong thư mục, tự tạo Word, Excel, slide, đổi tên, sắp xếp. (Antigravity, Claude Code, Codex (phần mềm cài trên máy tính))
- Nấc 3: Tự dùng trình duyệt. Tự mở web, tìm, điền biểu mẫu, chụp màn hình, bấm thay mình. (Phần mềm có sẵn tính năng điều khiển trình duyệt)
- Nấc 4: Quy trình tự chạy. Dạy một lần, nói một câu là chạy đúng quy trình, mỗi ngày. (Công thức đã lưu, hẹn giờ)

## Cài Antigravity (1/2): tải và cài

Cài một lần, dùng mãi. Chưa cài kịp thì ngồi cùng người bên cạnh đã cài.

- Tải Windows (hầu hết máy): https://edgedl.me.gvt1.com/edgedl/release2/j0qc3/antigravity/stable/2.6.0-5526304964083712/windows-x64/Antigravity%20IDE.exe
- Tải Mac chip Apple (M1, M2, M3, M4): https://edgedl.me.gvt1.com/edgedl/release2/j0qc3/antigravity/stable/2.6.0-5526304964083712/darwin-arm/Antigravity%20IDE.dmg
- Tải Mac chip Intel (máy trước 2020): https://edgedl.me.gvt1.com/edgedl/release2/j0qc3/antigravity/stable/2.6.0-5526304964083712/darwin-x64/Antigravity%20IDE.dmg

- Bước 1: Mở trình duyệt, gõ minhdigital.com, tìm hướng dẫn cài Antigravity, hoặc tải thẳng từ trang chính thức của Antigravity
- Bước 2: Bấm nút tải đúng máy. Phải là Antigravity IDE, không phải Antigravity App
- Bước 3: Mở thư mục Tải về (Downloads): file vừa tải nằm ở đó
- Windows: Bấm đúp file để cài. Máy hỏi có chắc mở không: bấm Có (Yes)
- Mac: Mở file .dmg, kéo Antigravity IDE vào Applications. Máy hỏi có chắc mở không: bấm Mở (Open)

## Cài Antigravity (2/2): mở lần đầu

Làm một lần, ngay sau khi cài xong.

- Bước 4: Mở Antigravity IDE, bấm Continue with Google, đăng nhập Gmail. Có nút Get started thì bấm
- Chọn chế độ: Máy hỏi chế độ làm việc: để nguyên Review-driven development (AI xin phép trước khi làm), bấm Next
- Bước 5: Bấm File, rồi Open Folder (mở thư mục)
- Bước 6: Chọn bản sao du-lieu-thu, bấm Select Folder (Mac: Open)
- Nếu máy hỏi: Hỏi có tin thư mục không: bấm Yes, I trust the authors

## Antigravity: cho AI tự làm (khi đã quen)

Chưa cần mục này khi mới làm quen. Cần cho câu 11; bật khi đã quen.

- Người mới: Để nguyên mức có sẵn (tên Default) và chỉ làm trên bản sao: lệnh thường AI tự chạy, việc ra ngoài thư mục nó mới hỏi.
- Đã quen: Cài đặt AI (Agent Settings), mức an toàn (Security Preset): chọn Turbo mode = AI tự làm, không hỏi.
- Chỉnh từng mục: Chế độ chặt (Strict Mode): tắt · Tự chạy lệnh (Terminal Command Auto Execution): Always Proceed · Cách duyệt (Review Policy): Always Proceed
- Cho dùng trình duyệt: Bật Enable Browser Tools · Browser Javascript Execution Policy: Always Proceed
- Giữ an toàn: Chỉ mở thư mục bản sao · Deny List Terminal Commands: thêm rm, del, format

## Claude Code (gói trả phí): bỏ hỏi quyền

Mục này chỉ cho người đã quen dòng lệnh, trong thư mục bản sao. Mac: Terminal. Windows: PowerShell.

- Một lần: `claude --dangerously-skip-permissions`
- Đang chạy: Bấm Shift+Tab để đổi chế độ
- Lâu dài: `Trong ~/.claude/settings.json: "permissions": {"defaultMode": "bypassPermissions"}`
- Giữ an toàn: Chỉ chạy trong thư mục bản sao, không chạy ở thư mục nhà

## Thêm Playwright MCP (AI lái trình duyệt)

Mục này chỉ cho người đã quen dòng lệnh. Cần Node.js (Mac: tải ở nodejs.org).

- Antigravity: Khung Agent, menu ba chấm: Manage MCP Servers, View raw config, dán đoạn dưới, lưu, mở lại
- Đoạn dán: `{"mcpServers": {"playwright": {"command": "npx", "args": ["@playwright/mcp@latest"]}}}`
- Claude Code: `claude mcp add playwright -- npx @playwright/mcp@latest`
- Thử: "Dùng Playwright mở minhdigital.com, chụp màn hình trang chủ"
