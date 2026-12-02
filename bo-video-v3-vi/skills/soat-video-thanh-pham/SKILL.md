---
name: soat-video-thanh-pham
description: Soát video đã dựng bằng số đo của máy (kích thước, 30 khung hình, âm lượng -14 LUFS, đỉnh âm, hình đứng, khung đen, im lặng, chữ trong vùng an toàn bản dọc, chính tả và luật nội dung của chữ in trên hình, ký hiệu thừa như dấu * trên hình, độ tương phản của chữ với nền, clip đúng bộ chủ đề, cảnh lặp) cộng một vài tấm lưới ảnh để AI nhìn những gì máy không thấy. Dùng khi người dùng nói "soát video", "kiểm tra video trước khi đăng", "video này đạt chưa", hoặc ngay sau khi dựng xong.
---

# Soát video thành phẩm

Máy đo những gì đo được và in kết quả từng mục. **Không có điểm AI tự chấm**: điểm AI tự cho thường cao hơn điểm thật gần một điểm, nên bạn chỉ nhìn lưới ảnh để tìm lỗi mà máy không thấy và ghi lỗi theo giây.

Quy ước: `<S>` = thư mục chứa SKILL.md này; `<DA>` = thư mục dự án. `<PY>` = Python riêng của bộ skill: Mac `~/.edit-ai/venv/bin/python`, Windows `~\.edit-ai\venv\Scripts\python.exe` (gõ đúng như vậy, không để trong dấu ngoặc kép; máy cài kiểu cũ chưa có thư mục này thì dùng `python3` trên Mac, `python` trên Windows). Đừng dùng `python3` có sẵn của Mac: nó là bản 3.9, quá cũ. Trước lệnh đầu chạy `ls "<S>/scripts"`.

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

1. Đo (một lệnh cho mỗi file; cả hai khổ thì chạy hai lần, từng lần một):
```
<PY> "<S>/scripts/soat-video.py" "<DA>/xuat/<tên>-9x16.mp4" --du-an "<DA>"
```
   Máy kiểm: K1 kích thước, K2 30 fps, K3 h264/yuv420p/có tiếng, K4 độ dài khớp kế hoạch, K5 hình đứng trên 1,6 giây, K6 khung đen, A1 âm lượng -14 LUFS (±1), A2 đỉnh âm, A3 im lặng quá 2 giây, C1 chữ trong vùng an toàn (chỉ khổ dọc: tránh thanh trên, nút bên phải, vùng mô tả phía dưới), C2 cỡ chữ đọc được, C3 chữ không phạm luật nội dung, C4 chính tả, **C5 không có ký hiệu thừa (`*`, `_`, `` ` ``, `#`) trong chữ thật sự in lên hình**, **C6 chữ đủ tương phản (từ 3:1) với hình phía sau, tức có dải nền tối khi nền sáng**, **C7 mọi clip thuộc đúng bộ (chủ đề) của video**, **C8 không dùng lại cùng đoạn clip (trùng hoặc cách dưới 2 giây trong clip gốc)**, **C9 không có hai cảnh trông giống hệt nhau**. Video dựng bằng bản cũ (không có dữ liệu cảnh) báo [ ] ở C5/C7/C8: dựng lại bằng bản mới. Kết quả ghi `soat/<tên>-<khổ>/bao-cao.md` và `ket-qua.json`.
2. **Mở xem** tấm lưới in ở cuối (`soat/<tên>-<khổ>/luoi-01.jpg`, mỗi ô 1,5 giây). Chỉ cần xem các tấm này, đừng mở video. Tìm: chữ đè mặt người, chữ khó đọc trên nền sáng, chữ sai hoặc mất dấu, logo/tem giá/biển số lọt vào hình, tay chỉ thẳng vào máy, cảnh lặp, nhảy cảnh giật.
3. Báo cho người dùng đúng hai phần: (a) kết quả máy đo, mục nào [ ] không đạt kèm số; (b) lỗi bạn thấy trên lưới, mỗi lỗi một dòng có giây ("giây 12: chữ đè lên mặt"). Không chấm điểm.
4. Đạt hết thì xong. Có lỗi: hỏi người dùng có sửa không, rồi chuyển sang skill **sua-video-mot-vong** (một vòng).

Mã thoát 0 = máy đo đạt, 1 = có mục chưa đạt.

## Dừng và hỏi người dùng khi

- Script báo lỗi mà bạn không hiểu sau một lần sửa.
- Cảnh trong lưới ảnh có mặt người lạ, biển số, số điện thoại, tem giá, logo, màn hình hiện thông tin cá nhân.
- Người dùng bảo "đạt rồi" khi máy báo chưa đạt: ghi lại lời họ, không đổi kết quả đo.
- Video ngắn dưới 5 giây hoặc dài trên 3 phút bất thường.
- Hai mục máy cùng báo không đọc được số đo.
