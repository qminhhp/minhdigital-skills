---
name: voiceover-vi
description: Dựng video nội thất (hoặc sản phẩm, bài giới thiệu bất kỳ) có giọng đọc: AI viết lời ngắn người dùng duyệt, giọng lấy từ bản tự thu (khuyên dùng), giọng của chính bạn tạo bằng OmniVoice trên máy GPU miễn phí của Google Colab (dễ nhất cho người mới) hoặc ngay trên máy, file giọng có sẵn cau-01.wav..., hoặc Gemini (nếu có khoá AI Studio), rồi cảnh theo từng câu, phụ đề theo cụm, nhạc tự nhỏ khi có tiếng, xuất cả dọc 9:16 và ngang 16:9. Dùng khi người dùng nói "dựng video có giọng đọc", "làm video giới thiệu sản phẩm có lời", "video nội thất có thuyết minh", sau khi đã quản lý và đọc clip.
---

# Dựng video có giọng đọc (loại 2: nội thất)

Từ một tệp lời (mỗi dòng một câu) ra video: giọng đọc, cảnh khớp từng câu, phụ đề theo cụm 4-5 từ, nhạc nền tự hạ khi có tiếng nói, âm lượng -14 LUFS, cả hai khổ trong một lần dựng. Lời do bạn viết, **người dùng duyệt trước khi tạo giọng**.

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

1. **Cần có**: `source/` đã quét và `phan-tich/` đã đọc, một bản nhạc có quyền dùng trong `nhac/`. Hỏi người dùng: sản phẩm gì, 6-8 ý muốn nói (chất liệu, cảm giác khi dùng, hợp phòng nào...), và cách lấy giọng (tự thu / Colab / có sẵn / OmniVoice trên máy / Gemini, đọc mục "Giọng" bên dưới và nói thật ưu nhược từng cách).
2. **Viết lời** vào `ke-hoach/loi.txt`: 6-8 câu, mỗi dòng một câu, mỗi câu 8-16 từ, văn nói tự nhiên. Sau dấu `|` có thể ghi nhãn cảnh (`chat-lieu`, `toan-canh`, `tay-vin`...) lấy từ `ban-text-source.md`. `*từ*` tô vàng từ khoá trong phụ đề. Chép mẫu `vi-du/loi-noi-that-mau.txt`.
   - **Chỉ viết điều người dùng đã nói hoặc nhìn thấy trong clip.** Không bịa thông số (kích thước, xuất xứ, độ bền).
   - Video nội thất: không giá, không %, không "miễn phí", không trả góp, không phong thuỷ, không đồ thờ. Tránh từ khó đọc với giọng tạo bằng máy (tên tiếng nước ngoài, ký hiệu), viết số bằng chữ nếu muốn chắc.
3. **DỪNG: cho người dùng đọc lại lời.** Nói rõ "AI có thể bịa thông số, bạn đọc từng câu". Chỉ đi tiếp khi họ đồng ý (có thể họ sửa tay trong `loi.txt`).
4. **Tạo giọng** trước (độ dài giọng thật quyết định độ dài từng cảnh), chọn MỘT dòng theo cách người dùng chọn (đọc kỹ mục "Giọng" bên dưới):
```
<PY> "<S>/scripts/giong.py" ke-hoach/loi.txt --ngon-ngu vi --che-do own --du-an "<DA>"
<PY> "<S>/scripts/giong.py" ke-hoach/loi.txt --ngon-ngu vi --che-do colab --du-an "<DA>"
<PY> "<S>/scripts/giong.py" ke-hoach/loi.txt --ngon-ngu vi --che-do co-san --du-an "<DA>"
<PY> "<S>/scripts/giong.py" ke-hoach/loi.txt --ngon-ngu vi --che-do omnivoice --du-an "<DA>"
<PY> "<S>/scripts/giong.py" ke-hoach/loi.txt --ngon-ngu vi --che-do gemini --du-an "<DA>"
```
   Ra `giong/cau-01.wav`... Bảo người dùng nghe thử file đầu (nghe bằng tai, không nhờ AI nghe).
5. **Tạo kế hoạch nháp** (máy tự chia cảnh theo độ dài giọng và nhãn, không tốn lượt):
```
<PY> "<S>/scripts/dung.py" draft --du-an "<DA>" --name noi-that --type long-tieng --lang vi --lines ke-hoach/loi.txt --bo <tên-bộ> --music nhac/<tên-nhạc> --rules noi-that
```
6. **Kiểm rồi dựng.** Kiểm in danh sách "CẦN XÁC NHẬN" (số liệu, từ lạ: hỏi người dùng) và dừng nếu có từ cấm:
```
<PY> "<S>/scripts/dung.py" check "<DA>/ke-hoach/noi-that.json" --du-an "<DA>"
<PY> "<S>/scripts/dung.py" build "<DA>/ke-hoach/noi-that.json" --du-an "<DA>"
```
   Ra `xuat/noi-that-9x16.mp4` và `xuat/noi-that-16x9.mp4`. Có thể chạy vài phút: nhìn như đứng nhưng đang chạy, đừng chạy lệnh thứ hai chồng lên. Sửa lời sau khi đã tạo giọng: chạy lại `giong.py ... --lam-lai` cho các câu đã đổi.
7. Báo người dùng đường dẫn; nhắc mở cuộc trò chuyện mới và dùng skill **check-video-vi**.

## Giọng
Thứ tự gợi ý: (1) tự thu, (2) Colab (giọng của chính bạn, tạo trên máy GPU miễn phí của Google: dễ nhất cho người mới), (3) có sẵn, (4) OmniVoice trên máy, (5) Gemini. Hỏi người dùng muốn cách nào và nói thật ưu nhược.

**(1) own (tự thu), khuyên dùng**: người dùng thu bằng điện thoại, mỗi câu cách nhau khoảng nửa giây im lặng, chép MỘT file vào `giong/` (máy tự cắt theo chỗ nghỉ và báo nếu số đoạn khác số câu), hoặc mỗi câu một file `cau-01.wav`, `cau-02.wav`... Thu chỗ yên tĩnh, đọc đúng thứ tự lời. Thật nhất, không tốn gì, không gửi dữ liệu đi đâu.

**(2) colab (giọng của CHÍNH BẠN, tạo bằng OmniVoice trên máy GPU T4 miễn phí của Google Colab), dễ nhất cho người mới**: máy dùng công cụ dòng lệnh Colab chính chủ của Google, tự xin máy ảo, tạo giọng, tải `cau-01.wav`... về `giong/` rồi TỰ TẮT máy ảo. Máy người dùng không phải tải bộ giọng 7 GB.
- Cần: một tài khoản Google (Gmail) và giọng mẫu y như cách (4) bên dưới: `giong/mau/mau.wav` (hoặc tệp `giong/giong-mau.wav` ngay trong `giong/`), kèm lời mẫu `mau.txt` / `giong-mau.txt` cùng chỗ (nên có; không có thì máy ảo tự nghe, lâu hơn khoảng 1 phút).
- **Đăng nhập Colab MỘT lần** (không bao giờ xin mật khẩu Gmail):
```
<PY> "<S>/scripts/giong.py" --dang-nhap-colab --du-an "<DA>"
```
  Lệnh in một link. Đưa NGUYÊN link cho người dùng và nói: "Mở link này, chọn Gmail của bạn, bấm Tiếp tục / Cho phép. Google hiện một dãy mã: bấm nút chép rồi dán vào ô chat cho tôi." Khi họ dán mã, chạy:
```
<PY> "<S>/scripts/giong.py" --ma-colab "<MÃ>" --du-an "<DA>"
```
  Thấy "ĐÃ ĐĂNG NHẬP COLAB" là xong. Mã chỉ dùng một lần, hết hạn sau vài phút, và vô dụng ở máy khác. Báo "Google không nhận mã": chạy lại lệnh đăng nhập để lấy link mới. Người dùng muốn tự làm trong Terminal/PowerShell: dán lệnh đăng nhập ở trên kèm `--hoi-ma` vào đó, lệnh hỏi mã ngay tại chỗ. AI chạy lệnh đăng nhập thì KHÔNG thêm `--hoi-ma` (lệnh sẽ ngồi chờ, mã dán vào chat bị xếp hàng). Lần đầu lệnh tự cài công cụ Colab vào `~/.edit-ai` (khoảng 1 phút), không cài gì toàn máy. Đăng xuất: xoá tệp `~/.edit-ai/colab/token.json`.
- **Tạo giọng**: dòng `--che-do colab` ở bước 4. Lệnh chạy vài phút và in tiến độ ("xin máy ảo", "cài OmniVoice", "câu 1/7"...), đừng chạy lệnh thứ hai chồng lên. Đo thật 03/12/2026 (Colab miễn phí, máy T4): cả lệnh 7 câu mất khoảng 7 phút, trong đó chờ Google cấp máy GPU 4,5 phút (lúc đông có thể tới 10 phút), cài OmniVoice gần 1 phút, tải và nạp bộ giọng 36 giây, 7 câu chỉ 15 giây; máy ảo chạy tổng khoảng 2,5 phút rồi tự tắt. Tài khoản miễn phí không bị trừ đơn vị tính toán (vẫn 0,00).
- Nói thật: giọng mẫu và lời đọc được gửi lên máy ảo Colab trong tài khoản Google của người dùng. GPU miễn phí có giới hạn theo ngày, Google không công bố con số; hết thì máy báo "Colab miễn phí đang hết máy có GPU": thử lại sau 30-60 phút, hoặc chuyển sang cách (4). **Mỗi tài khoản chỉ chạy một phiên một lúc; không tạo thêm tài khoản để lách giới hạn.** Đang mở một tab Colab khác trên trình duyệt thì lệnh dừng và báo, bảo người dùng ngắt tab đó trước. Chỉ dùng giọng của chính họ hoặc người đã đồng ý.

**(3) co-san (đã có sẵn file giọng)**: người dùng đã có `cau-01.wav`, `cau-02.wav`... (ví dụ tạo bằng sổ tay Colab trên trình duyệt, đường dự phòng khi lệnh Colab không chạy được; hoặc thu sẵn từng câu). Bảo họ chép các file đó **thẳng vào `giong/`** (không để trong thư mục con, không đổi tên), mỗi câu của `loi.txt` một file, đúng thứ tự. Dòng `--che-do co-san` chỉ kiểm đủ file, đổi về 48 kHz, cắt lặng thừa, chỉnh mức to; **không tạo giọng mới, không gửi gì đi đâu**. Thiếu file thì máy báo đúng tên file thiếu. Lời đã sửa sau khi tạo giọng thì phải tạo lại đúng câu đó ở chỗ đã tạo.

**(4) omnivoice (giọng của CHÍNH BẠN, tạo ngay trên máy, miễn phí)**: bạn thu MỘT đoạn mẫu 10-20 giây rồi máy đọc cả lời bằng giọng đó (dùng bộ giọng OmniVoice, giấy phép Apache-2.0, trong ứng dụng "Tạo giọng" của minhdigital).
- Thu mẫu: nói liền, tự nhiên, chỗ yên tĩnh, không nhạc nền, đầu và cuối có khoảng nửa giây im lặng. Chép vào `giong/mau/mau.wav` (m4a, mp3 cũng được). Nên gõ đúng lời đã nói vào `giong/mau/mau.txt` (một dòng); không có thì máy tự nghe mẫu, tải thêm khoảng 1,6 GB.
- Mẫu phải cắt đúng ranh giới từ: bắt đầu trong khoảng lặng trước từ đầu, kết thúc sau khi từ cuối đã tắt hẳn. Cắt giữa chữ thì câu nào tạo ra cũng bị đệm tiếng "ế" ở đầu. Máy tự cắt ở chỗ nghỉ và làm mờ hai đầu; mẫu dài quá 22 giây mà không có `mau.txt` thì máy tự chọn đoạn 8-14 giây; có `mau.txt` thì mẫu phải đúng đoạn 10-20 giây đã ghi lời.
- Chưa cài thì lệnh tự in lệnh cài một dòng (Mac: `cai-v3.sh`, Windows: `cai-win-v3b.ps1`, từ kho GitHub qminhhp/minhdigital-skills, cài vào `~/TaoGiong`, không cần quyền quản trị). Báo người dùng tải khoảng 7 GB, cần 15 GB ổ trống, đọc file cài trước khi chạy. Đã cài chỗ khác: đặt biến `OMNIVOICE_PYTHON` trỏ tới python của nó.
- Nói thật: miễn phí; chạy hoàn toàn trên máy, không gửi chữ hay giọng ra ngoài; không cần card đồ hoạ; chỉ dùng giọng của chính bạn hoặc người đã đồng ý. Tốc độ (đo 01/12/2026): Mac chip Apple khoảng 8 giây một câu (bộ giọng đã tải sẵn); máy Windows chỉ có CPU (Xeon 36 luồng, dùng 24 luồng) khoảng 85 giây một câu, một video 8 câu mất cỡ 12 phút, lần đầu thêm thời gian tải bộ giọng; máy RAM 16 GB đã chạy được, thấp hơn chưa thử. Giọng tạo bằng máy đôi khi đọc sai dấu hoặc từ lạ (đo 3 đến 7 câu tiếng Việt: máy nghe lại khớp chữ 0,88 đến 0,97, có câu sai dấu như "sồi" thành "sổi"): bảo người dùng nghe từng câu bằng tai và tạo lại câu chưa ưng. Một lệnh mỗi lúc, đừng chạy chồng.
- Câu nào chưa ưng: `--lam-lai` (tạo lại cả bộ bằng giọng mới), hoặc xoá đúng các file `cau-NN.wav` cần làm lại rồi chạy lại lệnh.

**(5) gemini (chỉ khi bạn đã có khoá AI Studio; miễn phí có điều kiện)**:
- Khoá Google AI Studio của chính người dùng, lấy ở aistudio.google.com: trang Projects, tạo dự án MỚI, rồi Create API key trong dự án đó. **Dự án KHÔNG được gắn tài khoản thanh toán**; kiểm trên trang API Keys phải ghi "Free tier". Đừng dùng khoá của dự án đã có thanh toán. **Tự lưu khoá vào file `~/.edit-ai/aistudio-key.txt`** (một dòng; Windows: `%USERPROFILE%\.edit-ai\aistudio-key.txt`). **Đừng bao giờ bảo người dùng dán khoá vào cuộc trò chuyện, đừng in khoá, đừng ghi khoá vào dự án.**
- Gắn thanh toán là bị tính tiền từ lần gọi đầu: 0,0135 USD mỗi phút giọng (Flash TTS; Flash-Lite 0,009 USD/phút) tới hết 2026, gấp đôi từ 01/01/2027.
- Bậc miễn phí: Google có thể dùng chữ gửi lên để cải thiện sản phẩm, đừng đưa nội dung riêng tư. Giới hạn đo 01/12/2026: khoảng 10 lượt mỗi ngày mỗi model (thông báo "limit: 10 requests per day on Free Tier"); đủ cho một video 8 câu mỗi ngày. Hết lượt thì đợi hoặc dùng `--model lite` (model khác, hạn mức riêng); câu đã tạo được giữ lại.
- Chọn giọng bằng `--giong Kore` (mặc định), kiểu đọc bằng `--kieu "ấm áp, chậm rãi"`, model bằng `--model flash` (mặc định, `gemini-3.8-flash-tts`) hoặc `--model lite`. Đo thử 10 câu tiếng Việt, 10 câu tiếng Anh: máy nghe lại khớp chữ khoảng 0,95 (Việt) và 0,99 (Anh), mỗi câu 5-10 giây.

## Ra file
- `giong/cau-NN.wav`, `ke-hoach/<tên>.json`, `xuat/<tên>-9x16.mp4`, `xuat/<tên>-16x9.mp4`, `xuat/<tên>-<khổ>.dung.json`.

## Dừng và hỏi người dùng khi

- Script báo lỗi mà bạn không hiểu sau một lần sửa.
- Cảnh trong lưới ảnh có mặt người lạ, biển số, số điện thoại, tem giá, logo, màn hình hiện thông tin cá nhân.
- Người dùng bảo "đạt rồi" khi máy báo chưa đạt: ghi lại lời họ, không đổi kết quả đo.
- Máy báo "THIẾU khoá" khi chọn gemini: hướng dẫn người dùng tự lưu khoá, không xin họ gửi khoá cho bạn.
- Máy báo thiếu OmniVoice hoặc thiếu giọng mẫu: làm theo đúng lời nhắn trong báo lỗi, không tự đi cài khi người dùng chưa đồng ý tải khoảng 7 GB.
- Máy báo "CHƯA ĐĂNG NHẬP COLAB": làm đúng hai bước đăng nhập ở mục (2); không xin mật khẩu, không tự mở trình duyệt thay người dùng.
- Máy báo "chưa cho máy GPU" hoặc "đang có một phiên máy ảo khác": dừng, đọc nguyên câu đó cho người dùng, không thử lại liên tục.
