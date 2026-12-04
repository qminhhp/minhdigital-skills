---
name: dung-video-kol-ao
description: Dựng video nội thất có người dẫn ảo: viết câu lệnh Google Flow cho nhân vật (giữ một khuôn mặt, không chỉ tay vào máy, mặc kín, không chữ trong cảnh), người dùng tự tạo clip trên Flow, rồi ghép người dẫn 2 giây đầu, 1,5 giây giữa, 2 giây cuối với cảnh sản phẩm thật và giọng đọc liền. Dùng khi người dùng nói "làm video có người dẫn ảo", "KOL ảo", "viết câu lệnh Flow cho nhân vật", "ghép clip nhân vật vào video nội thất".
---

# Dựng video có người dẫn ảo (loại 3)

Video sản phẩm với một người dẫn ảo xuất hiện **ba lần rất ngắn** (đầu, giữa, cuối), còn lại là cảnh sản phẩm thật và một giọng đọc liền mạch. Clip người dẫn do **người dùng tự tạo trên Google Flow**: bộ skill chỉ viết câu lệnh và ghép, **KHÔNG bao giờ tự bấm Flow** (dễ bị Google chặn tài khoản).

Nói thật với người dùng trước khi bắt đầu: Flow bản miễn phí có khoảng 50 credit mỗi ngày (khoảng 5 clip Veo 3.1 Lite 8 giây), không cộng dồn; **ở Việt Nam clip có hình mờ nhỏ** (dấu ngôi sao góc dưới phải), cả gói Pro cũng có; giờ cao điểm 21h-24h người dùng miễn phí có thể không tạo được; trang trợ giúp Flow không nêu quyền dùng thương mại. Trang trợ giúp Flow chỉ ghi gói Ultra 20x là không bị gắn hình mờ; gói Pro thêm 1.000 credit mỗi tháng nhưng vẫn có hình mờ. Số liệu đọc ngày 30/11 và 02/12/2026, có thể đổi.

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

## Phần A: viết câu lệnh Flow rồi DỪNG

1. Hỏi người dùng nhân vật: tuổi, tóc, nét mặt, trang phục (kín đáo), nền cảnh. Nhân vật tự tạo, **không dùng mặt người thật khi chưa được phép**.
2. Viết `kol/canh-kol.json` (chép `vi-du/canh-kol-mau.json`): `"nhan-vat"` có `"mo-ta"` (tiếng Anh, 1-2 câu) và `"trang-phuc"`; `"canh"` gồm 3 cảnh `mo`, `giua`, `ket`, mỗi cảnh một `"hanh-dong"` ngắn bằng tiếng Anh, ví dụ: đứng cạnh bàn ăn, xoè lòng bàn tay về phía bàn, mỉm cười. **Chỉ viết hành động**; máy tự thêm luật an toàn.
3. Chạy:
```
<PY> "<S>/scripts/kol-lenh.py" prompts kol/canh-kol.json --du-an "<DA>"
```
   Máy chặn hành động có: chỉ tay, nói, chữ/biển/logo, đồ gợi cảm. Báo lỗi thì viết lại hành động.
4. Ra `kol/cau-lenh-flow.txt` (một câu lệnh ảnh + từng câu lệnh clip) và `kol/huong-dan-flow.txt` (các bước bấm trên Flow). Đưa cho người dùng.
5. **DỪNG.** Nói: "Bạn tự tạo ảnh nhân vật và 3 clip trên Flow theo hướng dẫn, tải về đặt tên kol-1.mp4, kol-2.mp4, kol-3.mp4 vào thư mục kol/, rồi nhắn 'đã tải'." Nhắc mở cuộc trò chuyện mới cho phần B.

## Phần B: ghép (sau khi người dùng nói "đã tải")

1. Kiểm clip: máy tìm chỗ bắt đầu thật sự chuyển động, cắt hiệu ứng lật trang cuối clip Veo hay thêm vào, làm ảnh kiểm:
```
<PY> "<S>/scripts/kol-kiem.py" --du-an "<DA>"
```
2. **Mở xem** `kol/kiem-kol-1.jpg`... (mỗi tấm một ô mỗi nửa giây) và soát: tay chỉ thẳng vào máy, chữ hoặc logo lạ trong cảnh, ngón tay thừa, mặt biến dạng. Clip lỗi thì loại khỏi bước sau (hoặc nhờ người dùng tạo lại).
3. Viết lời theo skill **dung-video-long-tieng** (bước 2, 3 và 4 của skill đó: lời 6-8 câu, người dùng duyệt, tạo giọng). Tạo nháp video sản phẩm:
```
<PY> "<S>/scripts/dung.py" draft --du-an "<DA>" --name noi-that-kol --type kol --lang vi --lines ke-hoach/loi.txt --bo <tên-bộ> --music nhac/<tên-nhạc> --rules noi-that
```
4. Chèn người dẫn (đầu 2 giây, giữa 1,5 giây, cuối 2 giây; hình người dẫn dài thế nào thì giọng đọc vẫn chạy liền):
```
<PY> "<S>/scripts/kol-lenh.py" insert ke-hoach/noi-that-kol.json --kol kol-1,kol-2,kol-3 --du-an "<DA>"
```
5. Dựng cả hai khổ:
```
<PY> "<S>/scripts/dung.py" build "<DA>/ke-hoach/noi-that-kol.json" --du-an "<DA>"
```
   Clip dọc đưa sang khổ ngang được đặt giữa, nền mờ cùng cảnh. Người dẫn không được chiếm quá khoảng một nửa thời lượng (máy nhắc nếu quá).
6. Báo đường dẫn, nhắc mở cuộc mới và dùng skill **soat-video-thanh-pham**.

## Luật hình
Không chữ "AI" hay "do AI tạo" trên hình. Không chỉ tay vào máy, mặc kín. Nhân vật hư cấu hoặc được cho phép.

## Ra file
- `kol/cau-lenh-flow.txt`, `kol/huong-dan-flow.txt`, `kol/kiem.json`, `kol/kiem-*.jpg`, `ke-hoach/<tên>.json`, `xuat/<tên>-9x16.mp4`, `xuat/<tên>-16x9.mp4`.

## Dừng và hỏi người dùng khi

- Script báo lỗi mà bạn không hiểu sau một lần sửa.
- Cảnh trong lưới ảnh có mặt người lạ, biển số, số điện thoại, tem giá, logo, màn hình hiện thông tin cá nhân.
- Người dùng bảo "đạt rồi" khi máy báo chưa đạt: ghi lại lời họ, không đổi kết quả đo.
- Người dùng chưa có clip Flow: đừng làm tiếp, chỉ đường dự phòng 0 đồng của skill **dung-video-kol-tu-dong** (ảnh nhân vật có chuyển động).
