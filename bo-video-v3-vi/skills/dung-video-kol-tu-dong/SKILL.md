---
name: dung-video-kol-tu-dong
description: Làm video người dẫn ảo gần như tự động từ MỘT câu chủ đề: AI viết lời 6-8 câu và hành động của nhân vật, script tạo giọng đọc và câu lệnh Flow rồi DỪNG đúng một lần để người dùng tự tạo clip trên Flow, sau đó ghép và xuất cả dọc lẫn ngang. Có chế độ 0 đồng dùng ảnh nhân vật chuyển động chậm thay clip. Dùng khi người dùng nói "làm video KOL ảo tự động", "chỉ đưa chủ đề, làm cả video", "làm hàng loạt video người dẫn ảo".
---

# Người dẫn ảo tự động từ một câu chủ đề (loại 4)

Một câu chủ đề vào, một video ra: lời, câu lệnh Flow, giọng đọc, ghép, phụ đề, nhạc, hai khổ. **Chỉ MỘT chỗ không tự động được**: tạo clip trên Google Flow, vì bản miễn phí không có cổng gọi bằng mã và để máy tự bấm thì dễ bị chặn. Người dùng bấm vài lần, phần còn lại máy làm. 50 credit mỗi ngày nghĩa là khoảng 1-2 video người dẫn mỗi ngày (mỗi video 2-4 clip), ở Việt Nam clip có hình mờ nhỏ, cả gói Pro cũng vậy (nói thật điều này).

**Chế độ 0 đồng**: không có credit hoặc không muốn hình mờ thì dùng `"che-do": "anh-tinh"`: ảnh nhân vật (làm bằng Nano Banana trong Flow, ảnh không tốn credit, hoặc ảnh người dùng có quyền dùng) chuyển động chậm, có giọng đọc và phụ đề. Nói thẳng với người xem: đó không phải người nói thật.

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

## Phần A: chuẩn bị rồi DỪNG đúng một lần

1. Hỏi người dùng: chủ đề, nhân vật (mô tả tiếng Anh 1-2 câu, trang phục kín đáo), cách lấy giọng (xem skill **dung-video-long-tieng**), chế độ `flow` hay `anh-tinh`, có clip cảnh phụ trong `source/` không.
2. Viết `kol/tu-dong.json` (chép `vi-du/tu-dong-mau.json`): `"ten"`, `"chu-de"`, `"ngon-ngu"`, `"loi"` (6-8 câu, mỗi câu 8-16 từ, **người dùng duyệt**), `"nhan-vat"` + `"canh"` (3 hành động ngắn bằng tiếng Anh) nếu chế độ flow, `"nhac"`, `"luat"`, `"bo"` (tên bộ clip cảnh sản phẩm trong `source/`, ví dụ `"ban-an"`: máy tự chèn cảnh của bộ đó cứ ba câu một lần; muốn chọn tay thì thêm `"canh-phu": ["ban-an-01", ...]`). Lời chỉ nói điều người dùng đã cung cấp; không bịa số liệu.
3. Chạy:
```
<PY> "<S>/scripts/kol-tu-dong.py" prepare kol/tu-dong.json --du-an "<DA>" --voice-mode own
```
   (`--voice-mode own`, `colab`, `co-san`, `omnivoice` hoặc `gemini` tuỳ cách lấy giọng; `colab` cần đăng nhập một lần như skill dung-video-long-tieng mục (2)). Máy kiểm lời (chặn từ cấm), tạo giọng, viết `kol/cau-lenh-flow.txt` và `kol/huong-dan-flow.txt`, rồi in "ĐÃ DỪNG".
4. **DỪNG.** Nói người dùng: "Tạo clip trên Flow theo kol/huong-dan-flow.txt, tải về kol-1.mp4, kol-2.mp4, kol-3.mp4 vào thư mục kol/, rồi nhắn 'đã tải'." Chế độ anh-tinh: không cần Flow, chỉ cần ảnh nhân vật trong `kol/`.

## Phần B: ghép (người dùng nói "đã tải")

```
<PY> "<S>/scripts/kol-tu-dong.py" assemble kol/tu-dong.json --du-an "<DA>"
```
Máy kiểm clip, dựng kế hoạch (dùng lại clip NGƯỜI DẪN bằng khung cắt khác khi hết; cảnh phụ cứ ba câu một lần, chỉ lấy clip của MỘT bộ ghi ở `"bo"` và không lặp đoạn), dựng cả hai khổ. Sau đó **mở xem** `kol/kiem-*.jpg` (tay chỉ vào máy, chữ/logo lạ) và dùng skill **soat-video-thanh-pham** trong cuộc trò chuyện mới.

Làm hàng loạt: đổi `"ten"`, `"chu-de"` và `"loi"` trong một tệp `tu-dong.json` mới, giữ nguyên nhân vật; mỗi video mới cần clip Flow mới (hoặc dùng chế độ anh-tinh, không tốn credit).

## Luật hình
Không chỉ tay vào máy, mặc kín, không chữ "AI" trên hình, không nói trong clip (giọng đọc ghép sau), nhân vật hư cấu hoặc được cho phép.

## Ra file
- `kol/tu-dong.json`, `giong/cau-NN.wav`, `kol/cau-lenh-flow.txt`, `ke-hoach/<tên>.json`, `xuat/<tên>-9x16.mp4`, `xuat/<tên>-16x9.mp4`.

## Dừng và hỏi người dùng khi

- Script báo lỗi mà bạn không hiểu sau một lần sửa.
- Cảnh trong lưới ảnh có mặt người lạ, biển số, số điện thoại, tem giá, logo, màn hình hiện thông tin cá nhân.
- Người dùng bảo "đạt rồi" khi máy báo chưa đạt: ghi lại lời họ, không đổi kết quả đo.
- Người dùng chưa tải clip mà đã nói "đã tải": máy báo "chưa có clip đã kiểm"; đừng tự đoán, hỏi họ.
