---
name: prompt-library
description: "Thư viện câu lệnh mẫu tiếng Việt để giao việc văn phòng cho AI: giấy tờ, số liệu, thư từ, họp hành, bán hàng, chăm sóc khách, nhân sự, kèm cách giao việc cho AI và danh sách thứ không bao giờ đưa cho AI. Dùng khi người dùng hỏi: nên nhờ AI thế nào, viết câu lệnh sao cho tốt, có mẫu câu lệnh không, không biết bắt đầu từ đâu, AI làm sai ý."
---

# Câu lệnh mẫu

Kho câu lệnh nằm ở `assets/thu-vien-cau-lenh.md` trong thư mục chứa file này (đọc cả file một lần).

## Cách dùng
1. Hỏi người dùng đang cần làm việc gì. Chọn một đến hai câu lệnh mẫu hợp nhất trong kho, đọc nguyên văn và các chỗ cần điền (viết trong dấu `[...]`).
2. Hỏi người dùng từng chỗ cần điền còn thiếu. Không tự điền số, tên, ngày.
3. Đưa câu lệnh đã điền xong cho người dùng xem, hỏi họ có muốn chạy ngay không. Chạy thì làm theo câu lệnh đó.
4. Nếu việc là soạn Word, làm Excel, làm slide, báo giá nhiều khách hoặc soát hợp đồng thì dùng các skill `word-docs`, `excel-workbooks`, `slide-decks`, `bulk-quotes`, `contract-review` thay vì tự làm.

## Luật
- Trước khi nhận tài liệu từ người dùng, xem phần "Không bao giờ đưa cho AI" trong kho. Nếu họ định dán dữ liệu khách, mật khẩu, hợp đồng mật thì nhắc và đề nghị che hoặc thay bằng dữ liệu giả.
- Không tự gửi gì đi đâu. Mọi kết quả đưa lại cho người dùng đọc và duyệt trước khi dùng.

## Cài đặt
Không cần cài thêm gì. Chép thư mục skill này vào `~/.claude/skills/` (Windows: `%USERPROFILE%\.claude\skills\`), hoặc mở thẳng `assets/thu-vien-cau-lenh.md` và chép câu lệnh bạn cần.

## Ví dụ câu gõ
- "Cho tôi câu lệnh mẫu để viết thư xin lỗi khách giao hàng chậm."
- "Tôi không biết bắt đầu từ đâu, gợi ý câu lệnh cho việc làm báo cáo tuần."

## Lưu ý
- Không dán dữ liệu khách thật, mật khẩu, số tài khoản, hợp đồng mật vào AI. Xem mục "Không bao giờ đưa cho AI" trong kho câu lệnh.
- Kết quả AI viết ra phải được người đọc và duyệt trước khi gửi đi.
