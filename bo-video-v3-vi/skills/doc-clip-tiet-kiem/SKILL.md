---
name: doc-clip-tiet-kiem
description: Đọc clip và ảnh theo kiểu tiết kiệm hạn mức. Script tự đo độ sáng, độ rung, cảnh trùng, loại đoạn xấu rồi chỉ làm lưới ảnh THƯA (một khung mỗi 2 giây) của các đoạn còn lại; AI chỉ nhìn lưới và điền mô tả ngắn. Dùng khi người dùng nói "phân tích clip", "đọc clip", "xem clip giúp tôi", "lập bản chữ cho clip", sau bước quản lý clip.
---

# Đọc clip tiết kiệm hạn mức

Việc nặng nhất trong cả quy trình là bắt AI đọc hình, nên skill này đẩy hầu hết cho script: script chia clip thành đoạn 2 giây, đo độ sáng, độ rung, tìm cảnh trùng giữa các clip, **loại sẵn đoạn tối, rung mạnh, trùng**, rồi gom các đoạn còn lại thành tấm lưới nhỏ (12 ô mỗi tấm, một khung mỗi 2 giây). Bạn chỉ **nhìn lưới và điền vài chữ**. Không bóc lời nói (không chạy nhận dạng giọng) trừ khi người dùng đòi. Ảnh cũng được nhận: mỗi ảnh một ô.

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

1. Tạo lưới (một lệnh; đo bằng máy, không tốn hạn mức):
```
<PY> "<S>/scripts/luoi.py" --du-an "<DA>"
```
   Nhiều clip quá (hơn khoảng 6 tấm lưới): hỏi người dùng chọn clip cần dùng rồi chạy lại với `--chi chay-01,chay-03`. Chỉ khi người dùng đòi xem kỹ mới thêm `--day` (một khung mỗi giây, tốn hơn).
2. **Mở xem từng tấm lưới** `phan-tich/luoi-NN.jpg` (và `luoi-anh-NN.jpg` nếu có ảnh). Mỗi ô ghi `mã @giây`. Đừng mở clip nào khác.
3. Với MỖI file `phan-tich/<mã>.json`, sửa ĐÚNG các trường sau, không đụng số đo:
   - `"mo-ta"`: một câu cho cả clip (cảnh gì, góc nào), ít nhất 8 ký tự.
   - `"nhan"` của từng đoạn: 1-3 nhãn ngắn không dấu (`chay`, `duong`, `sofa`, `go`, `can-chan`, `toan-canh`...) để bước dựng chọn cảnh hợp lời.
   - Đoạn xấu mắt thấy mà máy chưa loại (logo, tem giá, biển số, số điện thoại, mặt người lạ, tay chỉ thẳng vào máy, mờ, nhoè): đặt `"dung-duoc": false` và ghi lý do vào `"mo-ta"` của đoạn.
   - Đoạn máy đã loại (`"tu-dong"` khác `ok`) để nguyên.
4. Gộp và kiểm:
```
<PY> "<S>/scripts/gop.py" --du-an "<DA>"
```
   Báo lỗi từng dòng (thiếu mô tả...) thì sửa đúng dòng đó rồi chạy lại. Thành công ghi `ban-text-source.md`.
5. Báo người dùng bằng một câu: "N đoạn dùng được, tổng M giây." Nhắc mở cuộc trò chuyện mới cho bước dựng.

## Ra file
- `phan-tich/<mã>.json` (số đo + mô tả), `phan-tich/luoi-*.jpg`, `ban-text-source.md` (bảng đoạn dùng được).

## Dừng và hỏi người dùng khi

- Script báo lỗi mà bạn không hiểu sau một lần sửa.
- Cảnh trong lưới ảnh có mặt người lạ, biển số, số điện thoại, tem giá, logo, màn hình hiện thông tin cá nhân.
- Người dùng bảo "đạt rồi" khi máy báo chưa đạt: ghi lại lời họ, không đổi kết quả đo.
