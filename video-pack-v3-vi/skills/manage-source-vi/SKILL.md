---
name: manage-source-vi
description: Quét thư mục clip và ảnh quay thô của người dùng, đặt tên trung tính (bản sao, không đụng bản gốc), lập sổ clip và làm bản xem nhẹ để các bước sau nhanh. Dùng khi người dùng nói "quản lý clip", "quét clip", "đặt tên lại clip", "lập sổ clip", sau khi đã chép clip vào thư mục clip-goc của dự án.
---

# Quản lý clip và ảnh quay thô

Việc: biến thư mục `clip-goc/` thành `source/` (tên chuẩn `clip-01`, `clip-02`... hoặc tiền tố bạn đặt), `so-source.csv` (sổ) và `xem-nhe/` (bản 640 điểm ảnh để các bước sau đọc nhanh). Nhận cả clip lẫn ảnh. **Không xoá, không đổi tên, không di chuyển file gốc**: skill chỉ tạo bản sao (hoặc liên kết cứng nếu cùng ổ).

Quy ước: `<S>` = thư mục chứa SKILL.md này; `<DA>` = thư mục dự án. `<PY>` = Python riêng của bộ skill: Mac `~/.edit-ai/venv/bin/python`, Windows `~\.edit-ai\venv\Scripts\python.exe` (gõ đúng như vậy, không để trong dấu ngoặc kép; máy cài kiểu cũ chưa có thư mục này thì dùng `python3` trên Mac, `python` trên Windows). Đừng dùng `python3` có sẵn của Mac: nó là bản 3.9, quá cũ. Đường dẫn `<S>` lấy nguyên văn từ danh sách skill; trước lệnh đầu chạy `ls "<S>/scripts"`.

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

1. Kiểm thư mục dự án có `clip-goc/` và trong đó có file thật (không phải đường dẫn tắt trỏ ra ổ ngoài).
2. Quét, đặt tiền tố theo nội dung (`chay`, `sofa`, `ban-an`, `clip`...). Tên mới hiện trên màn hình và trong sổ nên phải sạch: không tên công ty, khách, mã sản phẩm.
```
<PY> "<S>/scripts/quet.py" --du-an "<DA>" --tien-to chay
```
   **Nhiều chủ đề trong một dự án** (ví dụ clip sofa lẫn clip chạy bộ): bỏ mỗi chủ đề vào MỘT thư mục con của `clip-goc/` (`clip-goc/sofa/`, `clip-goc/chay/`). Tên mới lấy theo thư mục con (`sofa-01`, `chay-01`...) và sổ ghi cột `bo` (bộ). Mỗi video về sau chỉ dùng clip của MỘT bộ; máy dựng từ chối clip ngoài bộ.
3. Đọc kết cục in ra: bao nhiêu clip, bao nhiêu ảnh, cột cảnh báo (clip quá ngắn dưới 1,5 giây, độ phân giải thấp).
4. Báo người dùng bằng một câu: "Đã có N clip và M ảnh trong source/, sổ ở so-source.csv." Nhắc mở cuộc trò chuyện mới cho bước **analyse-source-vi**.

Nếu muốn bỏ bản xem nhẹ (clip rất nhiều, máy chậm) thêm `--khong-xem-nhe`; bước sau sẽ đọc thẳng clip gốc, chậm hơn.

## Ra file
- `source/` bản sao tên chuẩn; `so-source.csv` sổ (mã, tên gốc, loại, độ dài, kích thước, fps, giờ quay, cảnh báo); `xem-nhe/` bản xem nhẹ.

## Dừng và hỏi người dùng khi

- Script báo lỗi mà bạn không hiểu sau một lần sửa.
- Cảnh trong lưới ảnh có mặt người lạ, biển số, số điện thoại, tem giá, logo, màn hình hiện thông tin cá nhân.
- Người dùng bảo "đạt rồi" khi máy báo chưa đạt: ghi lại lời họ, không đổi kết quả đo.
- Thư mục `clip-goc/` trống, hoặc toàn đường dẫn tắt.
- Có file bị báo "không đọc được": hỏi người dùng có muốn bỏ qua không.
