---
name: dung-video-the-chu
description: Dựng video thẻ chữ: các cảnh nối nhau, chữ vàng hiện từng câu ngắn, nhạc nền, xuất cả dọc 9:16 và ngang 16:9, âm lượng -14 LUFS. Dùng cho clip chạy bộ nhưng chủ đề nào cũng được, nhận cả cảnh không người và ảnh. Dùng khi người dùng nói "dựng video thẻ chữ", "video chạy bộ có chữ và nhạc", "làm video 15 giây có câu nói ngắn", sau khi đã quản lý và đọc clip.
---

# Dựng video thẻ chữ (loại 1: chạy bộ)

Video 8-25 giây gồm 4-8 thẻ: mỗi thẻ là một cảnh và một dòng chữ ngắn (tối đa 9 từ), có nhạc nền. Máy tự đặt chữ **tránh mặt người** (nếu máy có OpenCV), tự cắt cảnh, trộn nhạc, đo -14 LUFS. Bạn chỉ viết các dòng chữ.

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

1. Cần có: `source/` đã quét, `phan-tich/` đã đọc (nếu chưa đọc, máy dùng cả clip trừ 0,4 giây mỗi đầu), một bản nhạc người dùng có quyền dùng trong `nhac/`. Hỏi người dùng chủ đề và tên bản nhạc nếu chưa biết.
2. Viết tệp `ke-hoach/loi.txt`: **mỗi dòng một thẻ chữ**, 4-8 dòng, mỗi dòng tối đa 9 từ, `*từ*` để tô vàng từ khoá, sau dấu `|` là nhãn gợi ý cảnh (tuỳ chọn). Chép mẫu `vi-du/loi-the-chu-mau.txt` rồi sửa. Chữ không dùng số liệu bịa; số liệu chỉ lấy từ người dùng.
3. Tạo kế hoạch nháp (máy tự chia cảnh từ các đoạn dùng được, mỗi thẻ 2,5 giây):
```
<PY> "<S>/scripts/dung.py" draft --du-an "<DA>" --name chay-sang --type the-chu --lang vi --lines ke-hoach/loi.txt --bo <tên-bộ> --music nhac/<tên-nhạc> --card-dur 2.5
```
   Video nội thất hoặc có luật nội dung riêng: thêm `--rules noi-that`.
4. Mở `ke-hoach/chay-sang.json` và nhìn lướt: chỉ sửa chữ hoặc đổi cảnh thẻ nào chưa ổn (sửa `"clip"`, `"tu"`, `"den"`). Muốn một khổ thì sửa `"kho"`. Kiểm không dựng:
```
<PY> "<S>/scripts/dung.py" check "<DA>/ke-hoach/chay-sang.json" --du-an "<DA>"
```
   Báo lỗi từng dòng thì sửa tệp kế hoạch theo dòng đó, không sửa script. Mục "CẦN XÁC NHẬN" (số liệu, từ lạ) hỏi người dùng.
5. Dựng (cả hai khổ; muốn một khổ thêm `--kho doc` hoặc `--kho ngang`):
```
<PY> "<S>/scripts/dung.py" build "<DA>/ke-hoach/chay-sang.json" --du-an "<DA>"
```
   Ra `xuat/chay-sang-9x16.mp4` và `xuat/chay-sang-16x9.mp4`, mỗi khổ khoảng 1-2 phút trên máy thường. Lệnh có thể chạy lâu: nhìn như đứng nhưng đang chạy; đừng chạy lệnh thứ hai chồng lên.
6. Báo người dùng đường dẫn hai file. Dừng. Nhắc mở cuộc trò chuyện mới và dùng skill **soat-video-thanh-pham**.

## Luật hình (cho video chạy bộ)
Không chân đất, không áo rộng phồng, không biển số, không số điện thoại. Cảnh phải là file người dùng có quyền dùng.

## Ra file
- `ke-hoach/<tên>.json`, `xuat/<tên>-9x16.mp4`, `xuat/<tên>-16x9.mp4`, `xuat/<tên>-<khổ>.dung.json` (ghi lại chữ và vị trí để soát).

## Dừng và hỏi người dùng khi

- Script báo lỗi mà bạn không hiểu sau một lần sửa.
- Cảnh trong lưới ảnh có mặt người lạ, biển số, số điện thoại, tem giá, logo, màn hình hiện thông tin cá nhân.
- Người dùng bảo "đạt rồi" khi máy báo chưa đạt: ghi lại lời họ, không đổi kết quả đo.
