---
name: sua-video-mot-vong
description: Sửa video chưa đạt bằng đúng MỘT vòng: đọc luật người dùng đã ghi và báo cáo soát, sửa đúng các thẻ có lỗi trong tệp kế hoạch, dựng lại (thẻ không đổi được dùng lại nên nhanh), soát lại và ghi mỗi bài học thành một luật có ngày. Dùng khi người dùng nói "sửa video này", "chỉnh lại theo bản soát", "sửa đúng mấy chỗ này", hoặc khi soát video báo chưa đạt.
---

# Sửa video đúng một vòng

Mỗi vòng sửa tốn cả một lượt dựng cộng soát, nên trên bản miễn phí **chỉ sửa MỘT vòng**. Cách tiết kiệm: sửa **đúng các thẻ có lỗi** trong tệp kế hoạch, không viết lại cả kế hoạch; script dựng lại và dùng lại mọi cảnh không đổi.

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

## Ba luật của máy dựng: một bộ clip, không lặp cảnh, chữ sạch

- **Mỗi video chỉ dùng clip của MỘT bộ (chủ đề).** Bộ = nhóm clip cùng chủ đề: tiền tố tên (`sofa-01`, `chay-03`) hoặc thư mục con của `clip-goc/` (`clip-goc/sofa/` thành `sofa-01`...); sổ `so-source.csv` có cột `bo`. Nếu `source/` có nhiều bộ, **hỏi người dùng video này nói về bộ nào** rồi ghi `"bo": "sofa"` vào kế hoạch (hoặc `--bo sofa` khi tạo nháp). Máy từ chối clip ngoài bộ (ví dụ clip chạy bộ lọt vào video sofa). Chỉ khi người dùng muốn thật mới đặt `"cho-phep-ngoai-bo": true`.
- **Không lặp cảnh.** Hai cảnh không được dùng cùng một clip nếu hai đoạn chồng giây hoặc cách nhau dưới 2 giây trong clip gốc (cảnh quay chậm trông y hệt dù cách vài giây). Máy báo "Cảnh lặp" và dừng; sửa bằng cách đổi sang clip hoặc đoạn khác của bộ. Hết đoạn chưa dùng thì báo người dùng (thêm clip vào bộ, rút bớt lời); chỉ khi họ đồng ý mới đặt `"cho-phep-lap": true`. Một cảnh dài cắt đôi liền nhau thì không tính là lặp.
- **Chữ lên hình chỉ dùng `*từ*` để tô vàng.** Không markdown khác (`**đậm**`, `_nghiêng_`, `` `mã` ``, `#`, gạch đầu dòng). Máy tự làm sạch và báo CHÚ Ý, nhưng viết sạch ngay từ đầu.
- **Chữ tự có dải nền tối khi hình phía sau sáng** (chữ trắng trên bàn trắng khó đọc); soát video đo tương phản chữ so với hình phía sau.

## Các bước

1. Lấy danh sách lỗi từ người dùng, mỗi lỗi một dòng có giây và mô tả thật ("giây 12: chữ đè mặt"), cộng các mục [ ] trong `soat/.../bao-cao.md`. Người dùng tự xem video và ghi lỗi tốt hơn AI tự đoán.
2. Bắt đầu vòng sửa (đọc `luat-cua-toi.md` và báo cáo soát, sao lưu kế hoạch cũ; lần thứ hai sẽ bị từ chối nếu không thêm `--them`):
```
<PY> "<S>/scripts/sua.py" begin "<DA>/ke-hoach/<tên>.json" --du-an "<DA>"
```
   **Đọc kỹ luật in ra và đừng phạm lại.**
3. Sửa tệp kế hoạch: đổi `"chu"`, `"canh"` (`"tu"`, `"den"`, `"clip"`), `"vi-tri"` (`"tren"`, `"giua"`, `"duoi"`) chỉ ở các thẻ có lỗi. Đừng đụng thẻ khác. Lỗi C7 (clip ngoài bộ) hoặc C8/C9 (cảnh lặp): đổi `"clip"` sang clip CÙNG BỘ chưa dùng ở chỗ khác (hoặc đoạn cách xa ít nhất 2 giây trong clip gốc). Lỗi C5: sửa `"chu"` (chỉ còn `*từ*`). Lỗi C6: không cần sửa tay, dựng lại là máy tự thêm dải nền tối sau chữ.
4. Dựng lại, soát lại và ghi luật (mỗi bài học một `--luat`, ngắn, cụ thể):
```
<PY> "<S>/scripts/sua.py" finish "<DA>/ke-hoach/<tên>.json" --du-an "<DA>" --luat "Không đặt chữ đè lên mặt người ở cảnh selfie"
```
5. Báo người dùng thẻ nào đã đổi, kết quả soát mới. **Dừng**: không sửa thêm vòng nữa nếu họ chưa yêu cầu.

Muốn thêm một vòng: chạy lại bước 2 với `--them`, hỏi người dùng trước vì tốn thêm hạn mức.

## Ra file
- `ke-hoach/<tên>.v1.json` (bản cũ), `luat-cua-toi.md` (luật có ngày, bộ skill đọc lại ở lần sửa sau), video mới trong `xuat/`.

## Dừng và hỏi người dùng khi

- Script báo lỗi mà bạn không hiểu sau một lần sửa.
- Cảnh trong lưới ảnh có mặt người lạ, biển số, số điện thoại, tem giá, logo, màn hình hiện thông tin cá nhân.
- Người dùng bảo "đạt rồi" khi máy báo chưa đạt: ghi lại lời họ, không đổi kết quả đo.
