---
name: soat-chu-tren-hinh
description: Soát chữ sẽ in lên video trước khi dựng: chặn từ vi phạm luật nội dung (giá, phần trăm, miễn phí, trả góp, phong thuỷ, số điện thoại, email...), bắt âm tiết tiếng Việt lạ và lỗi gõ tiếng Anh, liệt kê số liệu và tên riêng để hỏi người dùng. Dùng khi người dùng nói "soát chữ", "kiểm chính tả phụ đề", "chữ trên hình có đúng không".
---

# Soát chữ trên hình

Soát bằng máy, không tốn hạn mức. Việc này **chạy tự động** mỗi lần dựng (từ cấm làm lệnh dựng dừng), skill này để chạy riêng khi người dùng muốn xem trước, hoặc soát chữ **thật sự đã in lên** video đã xuất.

Quy ước: `<S>` = thư mục chứa SKILL.md này; `<DA>` = thư mục dự án. `<PY>` = Python riêng của bộ skill: Mac `~/.edit-ai/venv/bin/python`, Windows `~\.edit-ai\venv\Scripts\python.exe` (gõ đúng như vậy, không để trong dấu ngoặc kép; máy cài kiểu cũ chưa có thư mục này thì dùng `python3` trên Mac, `python` trên Windows). Đừng dùng `python3` có sẵn của Mac: nó là bản 3.9, quá cũ. Trước lệnh đầu chạy `ls "<S>/scripts"`.

## Quyền chạy lệnh: hỏi bình thường, đừng bảo người dùng tắt

Ứng dụng sẽ hiện hộp xin quyền ("Allow ...?") khi chạy lệnh. Đó là cái phanh an toàn của người dùng. Luật cho bạn:

- **Cứ chạy lệnh bình thường và chờ người dùng bấm cho phép** ("Yes, allow this time" / cho phép lần này). Đừng chọn dòng "cho phép mãi mãi ở mọi dự án".
- **KHÔNG bảo người dùng tắt hỏi quyền**, bật chế độ Turbo/Auto, hay đổi cài đặt quyền cho nhanh. **KHÔNG dùng cờ bỏ qua quyền** của bất kỳ công cụ AI nào (ví dụ `--dangerously-skip-permissions`).
- Mỗi lệnh chỉ làm một việc, dùng đường dẫn đầy đủ trong thư mục dự án; nhờ vậy hộp hỏi ngắn, dễ đọc, và cả một video chỉ cần khoảng 10 lệnh.
- Lệnh bị từ chối: nói cho người dùng biết lệnh định làm gì, rồi hỏi. Đừng thử đường vòng.
- Hộp hiện đường dẫn ngoài thư mục dự án, hoặc có `rm`, `sudo`: giải thích rõ và khuyên người dùng chọn "No".

## Các bước

1. Soát kế hoạch (chữ thẻ và lời đọc), hoặc chữ trong video đã xuất:
```
<PY> "<S>/scripts/soat-chu.py" "<DA>/ke-hoach/<tên>.json" --du-an "<DA>"
<PY> "<S>/scripts/soat-chu.py" "<DA>/xuat/<tên>-9x16.dung.json" --du-an "<DA>"
```
2. Đọc ba nhóm kết quả:
   - **CẤM (phải sửa)**: vi phạm luật nội dung; sửa trong kế hoạch rồi chạy lại. Mã thoát 2.
   - **NGHI SAI**: âm tiết tiếng Việt lạ, lỗi gõ; sửa nếu đúng là lỗi (tên riêng, từ mượn như "sofa" thì bỏ qua).
   - **HỎI NGƯỜI DÙNG**: số liệu, đơn vị, tên riêng; **hỏi người dùng xác nhận từng cái**, đừng tự quyết.
3. Luật riêng của người dùng: tạo `luat-noi-dung.txt` trong thư mục dự án, mỗi dòng một biểu thức chính quy (có thể ghi chú sau `#`).
4. Báo kết quả bằng vài dòng; không sửa gì khi người dùng chưa trả lời mục HỎI.

Các bộ luật: `mac-dinh` (luôn bật: số điện thoại, email, đường dẫn web), `noi-that` (giá, %, miễn phí, trả góp, phong thuỷ, đồ thờ), `kol` (chữ AI trên hình; tự bật cho video người dẫn ảo), `kenh-ai` (mua bán tài khoản, nâng cấp rẻ). Bật trong kế hoạch bằng `"luat": ["noi-that"]`.

## Dừng và hỏi người dùng khi

- Script báo lỗi mà bạn không hiểu sau một lần sửa.
- Cảnh trong lưới ảnh có mặt người lạ, biển số, số điện thoại, tem giá, logo, màn hình hiện thông tin cá nhân.
- Người dùng bảo "đạt rồi" khi máy báo chưa đạt: ghi lại lời họ, không đổi kết quả đo.
