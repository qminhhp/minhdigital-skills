---
name: sua-video-mot-vong
description: Sửa video chưa đạt bằng đúng MỘT vòng: đọc luật người dùng đã ghi và báo cáo soát, sửa đúng các thẻ có lỗi trong tệp kế hoạch, dựng lại (thẻ không đổi được dùng lại nên nhanh), soát lại và ghi mỗi bài học thành một luật có ngày. Dùng khi người dùng nói "sửa video này", "chỉnh lại theo bản soát", "sửa đúng mấy chỗ này", hoặc khi soát video báo chưa đạt.
---

# Sửa video đúng một vòng

Mỗi vòng sửa tốn cả một lượt dựng cộng soát, nên trên bản miễn phí **chỉ sửa MỘT vòng**. Cách tiết kiệm: sửa **đúng các thẻ có lỗi** trong tệp kế hoạch, không viết lại cả kế hoạch; script dựng lại và dùng lại mọi cảnh không đổi.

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

1. Lấy danh sách lỗi từ người dùng, mỗi lỗi một dòng có giây và mô tả thật ("giây 12: chữ đè mặt"), cộng các mục [ ] trong `soat/.../bao-cao.md`. Người dùng tự xem video và ghi lỗi tốt hơn AI tự đoán.
2. Bắt đầu vòng sửa (đọc `luat-cua-toi.md` và báo cáo soát, sao lưu kế hoạch cũ; lần thứ hai sẽ bị từ chối nếu không thêm `--them`):
```
python3 "<S>/scripts/sua.py" begin "<DA>/ke-hoach/<tên>.json" --du-an "<DA>"
```
   **Đọc kỹ luật in ra và đừng phạm lại.**
3. Sửa tệp kế hoạch: đổi `"chu"`, `"canh"` (`"tu"`, `"den"`, `"clip"`), `"vi-tri"` (`"tren"`, `"giua"`, `"duoi"`) chỉ ở các thẻ có lỗi. Đừng đụng thẻ khác.
4. Dựng lại, soát lại và ghi luật (mỗi bài học một `--luat`, ngắn, cụ thể):
```
python3 "<S>/scripts/sua.py" finish "<DA>/ke-hoach/<tên>.json" --du-an "<DA>" --luat "Không đặt chữ đè lên mặt người ở cảnh selfie"
```
5. Báo người dùng thẻ nào đã đổi, kết quả soát mới. **Dừng**: không sửa thêm vòng nữa nếu họ chưa yêu cầu.

Muốn thêm một vòng: chạy lại bước 2 với `--them`, hỏi người dùng trước vì tốn thêm hạn mức.

## Ra file
- `ke-hoach/<tên>.v1.json` (bản cũ), `luat-cua-toi.md` (luật có ngày, bộ skill đọc lại ở lần sửa sau), video mới trong `xuat/`.

## Dừng và hỏi người dùng khi

- Script báo lỗi mà bạn không hiểu sau một lần sửa.
- Cảnh trong lưới ảnh có mặt người lạ, biển số, số điện thoại, tem giá, logo, màn hình hiện thông tin cá nhân.
- Người dùng bảo "đạt rồi" khi máy báo chưa đạt: ghi lại lời họ, không đổi kết quả đo.
