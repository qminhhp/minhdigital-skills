# Lên nấc 3, nấc 4: làm được gì?

Buổi học dừng ở nấc 2: AI đọc và làm file ngay trên máy anh chị. Khi đã quen (thường sau 1–2 tuần dùng thật), có thể leo tiếp. Dưới đây là những việc làm được ở mỗi nấc. Câu lệnh nào cũng chỉ là mẫu, anh chị sửa chữ trong [ngoặc] cho hợp việc của mình.

Luật không đổi ở mọi nấc: làm trên bản sao, bắt AI nêu kế hoạch trước, có tiền, ngày tháng hay điều khoản thì bấm máy tính lại.

---

## Nấc 3: AI tự dùng công cụ, tự mở trình duyệt

Ở nấc 2, AI chỉ làm với file trong thư mục. Sang nấc 3, AI được mở trình duyệt, vào trang web, bấm, gõ, tải về thay anh chị. Cách bật nằm trong file BAT-CHE-DO-TU-LAM.md.

**Việc làm được:**

1. **Tra giá đối thủ ra bảng.** "Mở trình duyệt, tìm giá bán [SẢN PHẨM] ở 5 cửa hàng khác nhau. Lập bảng: cửa hàng, giá, ngày xem, link. Trang nào không xem được thì ghi ra, không đoán."
2. **Gom bình luận hỏi giá trên trang của chính bạn.** "Mở bài [LINK BÀI ĐĂNG CỦA TÔI], đọc hết bình luận, lọc những người hỏi giá hoặc hỏi mua. Lập bảng: tên, nội dung, thời gian. Không trả lời ai cả." (Chỉ làm một lần, có người xem; không chạy lặp hàng loạt trên tài khoản mạng xã hội.)
3. **Tải báo cáo mỗi sáng.** "Vào [TRANG QUẢN LÝ], tải báo cáo hôm qua về thư mục này, rồi tóm 3 con số chính so với hôm kia." (Trang cần đăng nhập thì anh chị đăng nhập trước, AI chỉ dùng tiếp.)
4. **Điền form lặp lại.** "Mỗi dòng trong [FILE].csv là một hồ sơ. Điền lần lượt vào form ở [LINK], dừng ở nút Gửi để tôi xem rồi tự bấm."
5. **Soát website của mình.** "Mở [WEBSITE], bấm thử mọi link ở menu và chân trang. Liệt kê link hỏng, trang lỗi, ảnh không hiện."
6. **Làm ảnh hàng loạt.** Skill **anh-chatgpt** (có trong kho này) cho AI mở ChatGPT trên trình duyệt của anh chị, gửi lần lượt từng câu lệnh vẽ ảnh rồi tải ảnh về đúng tên.
7. **Lái trình duyệt đã đăng nhập.** Skill **dieu-khien-chrome** (có trong kho này, chỉ chạy trên Mac) cho AI làm việc trên Chrome đang mở của anh chị: điền form, tải tệp, chạy một việc nhiều lần.

**Cẩn thận ở nấc 3:**
- Không để AI bấm nút trả tiền, chuyển khoản, gửi tin cho khách. Dặn nó dừng trước nút đó.
- Không đưa mật khẩu vào câu lệnh. Cần đăng nhập thì anh chị tự đăng nhập.
- Trang đổi giao diện là AI có thể bấm nhầm. Xem lại kết quả mấy lần đầu.
- Tự động hoá giao diện web (ChatGPT, Zalo, Facebook, Chrome...) có thể trái điều khoản dịch vụ và khiến tài khoản bị khoá. Không dùng để chạy hàng loạt trên tài khoản mạng xã hội.

---

## Nấc 4: dạy một lần, thành kỹ năng dùng mãi

### Skill là gì?

Skill là một **tờ hướng dẫn viết sẵn cho AI**, nằm trong một thư mục. Trong đó ghi: việc này làm theo những bước nào, mẫu nào, kiểm những gì, chỗ nào hay sai. Khi anh chị nhờ đúng việc đó, AI tự đọc tờ hướng dẫn rồi làm theo, khỏi phải dặn lại từ đầu.

Ví dụ: không có skill, mỗi lần làm báo giá anh chị phải dặn "giữ đúng mẫu, chiết khấu thế này, VAT thế kia, phí giao thế nọ". Có skill **bao-gia-hang-loat**, anh chị chỉ cần nói "làm báo giá cho danh sách này", AI đã biết hết.

Kho này có sẵn các skill trong thư mục `skills/`. Cài một skill bằng cách chép thư mục của nó vào `~/.claude/skills/` (Windows: `%USERPROFILE%\.claude\skills\`); xem README ở thư mục gốc của kho.

### Tự làm skill của mình

Việc nào anh chị làm từ 3 lần trở lên, mỗi lần lại dặn AI y như lần trước, thì nên biến thành skill. Cách dễ nhất là làm xong một lần cho thật chuẩn, rồi nói:

> "Việc vừa rồi tôi sẽ làm lại nhiều lần. Hãy viết thành một skill tên [ten-viec]: ghi lại các bước, mẫu, cách tính, những chỗ tôi đã sửa bạn trong lần này, và cách tự kiểm trước khi giao. Nêu bản nháp để tôi đọc trước."

**Việc nên làm thành skill:**

1. **Báo giá theo mẫu riêng của công ty:** đúng logo, cách tính chiết khấu, VAT, phí giao.
2. **Soát hợp đồng theo checklist riêng:** những điều khoản anh chị luôn phải xem (phạt, thanh toán, bảo hành, ngày giao).
3. **Báo cáo tuần:** lấy số từ file nào, tính gì, trình bày ra sao, gửi ai.
4. **Viết đúng giọng của mình:** đưa cho AI 5–10 bài anh chị đã viết, bảo nó rút ra giọng văn, từ hay dùng, từ không bao giờ dùng.
5. **Soạn bài nói, bài thuyết trình:** skill **soan-bai-noi** (có trong kho này).
6. **Ảnh và banner theo bộ nhận diện:** skill **thiet-ke-kb** (có trong kho này) là ví dụ một phong cách vẽ được ghi thành luật: màu, nét, bố cục, linh vật. Anh chị chép nó ra rồi sửa theo màu và phong cách của mình.
7. **Dựng video ngắn từ clip quay thô:** skill **dung-video** (có trong kho này) ghi lại cách cắt, ghép, thêm phụ đề. Skill này cần cài thêm ffmpeg, hợp với người đã quen máy.

**Mẹo:** skill nào làm ra kết quả sai thì đừng xoá, bảo AI "sửa skill [tên]: lần này sai chỗ [X], thêm luật để lần sau không sai nữa". Skill tốt lên sau mỗi lần sửa.

---

Câu hỏi, góp ý: minhdigital.com
