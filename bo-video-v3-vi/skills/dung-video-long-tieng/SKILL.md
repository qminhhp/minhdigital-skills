---
name: dung-video-long-tieng
description: Dựng video nội thất (hoặc sản phẩm, bài giới thiệu bất kỳ) có giọng đọc: AI viết lời ngắn người dùng duyệt, giọng lấy từ bản tự thu, Gemini miễn phí hoặc giọng máy tính, rồi cảnh theo từng câu, phụ đề theo cụm, nhạc tự nhỏ khi có tiếng, xuất cả dọc 9:16 và ngang 16:9. Dùng khi người dùng nói "dựng video có giọng đọc", "làm video giới thiệu sản phẩm có lời", "video nội thất có thuyết minh", sau khi đã quản lý và đọc clip.
---

# Dựng video có giọng đọc (loại 2: nội thất)

Từ một tệp lời (mỗi dòng một câu) ra video: giọng đọc, cảnh khớp từng câu, phụ đề theo cụm 4-5 từ, nhạc nền tự hạ khi có tiếng nói, âm lượng -14 LUFS, cả hai khổ trong một lần dựng. Lời do bạn viết, **người dùng duyệt trước khi tạo giọng**.

Quy ước: `<S>` = thư mục chứa SKILL.md này; `<DA>` = thư mục dự án. Mac gõ `python3`, Windows gõ `python`. Trước lệnh đầu chạy `ls "<S>/scripts"`.

## Quyền chạy lệnh: hỏi bình thường, đừng bảo người dùng tắt

Ứng dụng sẽ hiện hộp xin quyền ("Allow ...?") khi chạy lệnh. Đó là cái phanh an toàn của người dùng. Luật cho bạn:

- **Cứ chạy lệnh bình thường và chờ người dùng bấm cho phép** ("Yes, allow this time" / cho phép lần này). Đừng chọn dòng "cho phép mãi mãi ở mọi dự án".
- **KHÔNG bảo người dùng tắt hỏi quyền**, bật chế độ Turbo/Auto, hay đổi cài đặt quyền cho nhanh. **KHÔNG dùng cờ bỏ qua quyền** của bất kỳ công cụ AI nào (ví dụ `--dangerously-skip-permissions`).
- Mỗi lệnh chỉ làm một việc, dùng đường dẫn đầy đủ trong thư mục dự án; nhờ vậy hộp hỏi ngắn, dễ đọc, và cả một video chỉ cần khoảng 10 lệnh.
- Lệnh bị từ chối: nói cho người dùng biết lệnh định làm gì, rồi hỏi. Đừng thử đường vòng.
- Hộp hiện đường dẫn ngoài thư mục dự án, hoặc có `rm`, `sudo`: giải thích rõ và khuyên người dùng chọn "No".

## Tiết kiệm hạn mức (bản miễn phí tính theo lượng việc AI làm)

- **Không nghiên cứu.** Không tải video về xem, không tìm tài liệu trên mạng, không đọc file ngoài danh sách của skill này.
- **Không tự mở clip.** Chỉ mở các tấm lưới ảnh do script tạo (`phan-tich/luoi-*.jpg`, `soat/.../luoi-*.jpg`, `kol/kiem-*.jpg`). Mỗi tấm chỉ mở một lần.
- **Chỉ viết cái script yêu cầu**: một tệp chữ ngắn hoặc một tệp kế hoạch nhỏ. Chép mẫu trong `vi-du/` rồi sửa, đừng viết từ trắng.
- **Mỗi bước một cuộc trò chuyện mới**; xong bước thì nhắc người dùng mở cuộc mới.
- Chọn mức suy nghĩ thấp ("Low") cho việc điền kế hoạch nếu ứng dụng cho chọn.
- **Sửa tối đa một vòng.** Thấy mình tự thử lệnh quá ba lần: dừng, đọc lỗi cuối, sửa đúng một dòng, chạy một lần.

## Các bước

1. **Cần có**: `source/` đã quét và `phan-tich/` đã đọc, một bản nhạc có quyền dùng trong `nhac/`. Hỏi người dùng: sản phẩm gì, 6-8 ý muốn nói (chất liệu, cảm giác khi dùng, hợp phòng nào...), và cách lấy giọng (tự thu / Gemini / giọng máy).
2. **Viết lời** vào `ke-hoach/loi.txt`: 6-8 câu, mỗi dòng một câu, mỗi câu 8-16 từ, văn nói tự nhiên. Sau dấu `|` có thể ghi nhãn cảnh (`chat-lieu`, `toan-canh`, `tay-vin`...) lấy từ `ban-text-source.md`. `*từ*` tô vàng từ khoá trong phụ đề. Chép mẫu `vi-du/loi-noi-that-mau.txt`.
   - **Chỉ viết điều người dùng đã nói hoặc nhìn thấy trong clip.** Không bịa thông số (kích thước, xuất xứ, độ bền).
   - Video nội thất: không giá, không %, không "miễn phí", không trả góp, không phong thuỷ, không đồ thờ. Tránh từ khó đọc với giọng máy (tên tiếng nước ngoài, ký hiệu).
3. **DỪNG: cho người dùng đọc lại lời.** Nói rõ "AI có thể bịa thông số, bạn đọc từng câu". Chỉ đi tiếp khi họ đồng ý (có thể họ sửa tay trong `loi.txt`).
4. **Tạo giọng** trước (độ dài giọng thật quyết định độ dài từng cảnh), chọn một trong ba (đọc kỹ mục "Giọng" bên dưới):
```
python3 "<S>/scripts/giong.py" ke-hoach/loi.txt --ngon-ngu vi --che-do own --du-an "<DA>"
python3 "<S>/scripts/giong.py" ke-hoach/loi.txt --ngon-ngu vi --che-do gemini --du-an "<DA>"
python3 "<S>/scripts/giong.py" ke-hoach/loi.txt --ngon-ngu vi --che-do system --du-an "<DA>"
```
   Ra `giong/cau-01.wav`... Bảo người dùng nghe thử file đầu (nghe bằng tai, không nhờ AI nghe).
5. **Tạo kế hoạch nháp** (máy tự chia cảnh theo độ dài giọng và nhãn, không tốn lượt):
```
python3 "<S>/scripts/dung.py" draft --du-an "<DA>" --name noi-that --type long-tieng --lang vi --lines ke-hoach/loi.txt --music nhac/<tên-nhạc> --rules noi-that
```
6. **Kiểm rồi dựng.** Kiểm in danh sách "CẦN XÁC NHẬN" (số liệu, từ lạ: hỏi người dùng) và dừng nếu có từ cấm:
```
python3 "<S>/scripts/dung.py" check "<DA>/ke-hoach/noi-that.json" --du-an "<DA>"
python3 "<S>/scripts/dung.py" build "<DA>/ke-hoach/noi-that.json" --du-an "<DA>"
```
   Ra `xuat/noi-that-9x16.mp4` và `xuat/noi-that-16x9.mp4`. Có thể chạy vài phút: nhìn như đứng nhưng đang chạy, đừng chạy lệnh thứ hai chồng lên. Sửa lời sau khi đã tạo giọng: chạy lại `giong.py ... --lam-lai` cho các câu đã đổi.
7. Báo người dùng đường dẫn; nhắc mở cuộc trò chuyện mới và dùng skill **soat-video-thanh-pham**.

## Giọng
- **own (tự thu), khuyên dùng**: người dùng thu bằng điện thoại, mỗi câu cách nhau khoảng nửa giây im lặng, chép MỘT file vào `giong/` (máy tự cắt theo chỗ nghỉ và báo nếu số đoạn khác số câu), hoặc mỗi câu một file `cau-01.wav`, `cau-02.wav`... Thu chỗ yên tĩnh, đọc đúng thứ tự lời.
- **gemini (miễn phí, có tiếng Việt và tiếng Anh)**: cần khoá Google AI Studio của chính người dùng. Họ lấy khoá ở aistudio.google.com (mục Get API key) rồi **tự lưu vào file `~/.edit-ai/aistudio-key.txt`** (một dòng; Windows: `%USERPROFILE%\.edit-ai\aistudio-key.txt`). **Đừng bao giờ bảo người dùng dán khoá vào cuộc trò chuyện, đừng in khoá, đừng ghi khoá vào dự án.** Nói thật: bậc miễn phí Google có thể dùng chữ gửi lên để cải thiện sản phẩm; đừng đưa nội dung riêng tư. Số lượt miễn phí mỗi ngày Google không công bố; hết lượt thì đợi rồi chạy lại (câu đã tạo được giữ). Chọn giọng bằng `--giong Kore` (mặc định), kiểu đọc bằng `--kieu "ấm áp, chậm rãi"`.
- **system (giọng máy tính)**: Mac dùng giọng có sẵn, Windows dùng giọng đã cài; nghe máy móc, chỉ để thử. Windows chưa có giọng tiếng Việt thì báo lỗi, dùng own hoặc gemini.

## Ra file
- `giong/cau-NN.wav`, `ke-hoach/<tên>.json`, `xuat/<tên>-9x16.mp4`, `xuat/<tên>-16x9.mp4`, `xuat/<tên>-<khổ>.dung.json`.

## Dừng và hỏi người dùng khi

- Script báo lỗi mà bạn không hiểu sau một lần sửa.
- Cảnh trong lưới ảnh có mặt người lạ, biển số, số điện thoại, tem giá, logo, màn hình hiện thông tin cá nhân.
- Người dùng bảo "đạt rồi" khi máy báo chưa đạt: ghi lại lời họ, không đổi kết quả đo.
- Máy báo "THIẾU khoá" khi chọn gemini: hướng dẫn người dùng tự lưu khoá, không xin họ gửi khoá cho bạn.
