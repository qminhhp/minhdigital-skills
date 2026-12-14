# Dựng video chạy bộ bằng Antigravity (Gemini Flash)

Bộ 8 skill nhỏ để Antigravity dựng video dọc 9:16 từ clip quay thô: quản lý source, phân tích source, dựng thẻ chữ, dựng tường thuật, dựng chill tua chậm, soát chữ, soát video, tinh chỉnh.

Cần có: Python 3.10 trở lên (Windows: tick "Add Python to PATH"); Antigravity đã đăng nhập; ffmpeg (nếu thiếu, cai-dat.py chỉ cách cài). Không cài gì toàn máy: thư viện nằm trong thư mục riêng ~/.edit-ai.

## Cài
- Mac: mở Terminal trong thư mục này, gõ: `bash cai-dat.sh`
- Windows: mở thư mục này, bấm vào thanh địa chỉ, gõ `powershell` rồi Enter, dán:
  `powershell -ExecutionPolicy Bypass -File cai-dat.ps1`

Cài xong mở lại Antigravity, mở thư mục clip của bạn rồi dán câu trong README.md (mục "Câu dán vào Antigravity").

## Dùng bằng gì
- App Antigravity bản thường là đường dễ nhất (tải ở antigravity.google/download, mục "Antigravity App").
- Máy đã cài bản cũ phải cập nhật app thì mới có Gemini 3.8 Flash. Chọn model: bấm tên model ngay dưới ô gõ. Trên Mac app để sẵn Claude Sonnet 4.6, không đổi thì không phải bản miễn phí.
- Clip phải là file thật nằm trong thư mục dự án, không phải đường dẫn tắt trỏ ra ổ ngoài.

## Quyền chạy lệnh
- Mac có bốn mức: Request Review, Default, Auto, Turbo. Windows 10 chỉ có hai: Request Review và Turbo.
- Đã đo cho một video thẻ chữ: Mac ở Default khoảng 16 hộp xin quyền, Windows 10 khoảng 38 hộp. Bấm chuột vào dòng "Yes, allow this time" rồi bấm "Submit".
- Turbo không hỏi nhưng KHÔNG có hộp cát: lệnh đọc và tạo file ngoài thư mục dự án vẫn chạy. Chỉ bật trong một thư mục dự án riêng cho video, clip gốc có bản sao ở chỗ khác, xong thì về mức mặc định.
- Chi tiết ở README.md, mục "Quyền chạy lệnh".

## Đã thử thật tới đâu
- Bản dòng lệnh của Antigravity trên Mac và trên Windows 10 dựng đủ ba loại video. Điểm trên Windows 10 (chấm lại bằng số đo máy và ảnh lưới): thẻ chữ 8,95, chill 8,86, tường thuật 8,63 sau một vòng sửa.
- App bản thường ra video thẻ chữ 15 giây trên Mac và trên Windows 10. Tường thuật và chill chưa thử trong app.
- Chưa thử Windows 11, chưa thử máy sạch.
- Mọi lần thử chạy trên tài khoản gói Google AI Pro. Trần lượt dùng của gói miễn phí chưa đo.

## Lưu ý
- Nhạc: bộ này không kèm nhạc. Chép nhạc bạn có quyền dùng vào thư mục nhac của dự án.
- Phải duyệt chữ trước khi dựng: model miễn phí vẫn nghe sai một số từ ("chúc mừng" ra "chúc mời"). Skill caption-proofread sẽ dừng và hỏi bạn.
- Không đưa cho AI dữ liệu khách thật, mật khẩu, tài liệu mật.
