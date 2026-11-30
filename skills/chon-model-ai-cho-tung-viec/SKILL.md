---
name: chon-model-ai-cho-tung-viec
description: Chọn model AI nhỏ, vừa hay lớn cho từng loại việc để vừa rẻ vừa đúng, kèm cách thử 20 mẫu trước khi giao cả lô và cách ước tính chi phí. Dùng khi người dùng hỏi "việc này nên dùng model nào", "làm sao cho rẻ mà vẫn đúng", "giao việc hàng loạt cho agent con thì chọn model nào", hoặc trước khi chạy một lô lớn qua API trả phí.
---

# Chọn model AI cho từng việc

Nguyên tắc: **dùng model nhỏ nhất mà kết quả vẫn đạt, và chứng minh bằng một phép thử nhỏ chứ không đoán.** Model lớn đắt và chậm hơn nhiều lần, nhưng dùng model nhỏ cho việc cần phán đoán thì rẻ trước mắt mà tốn công sửa về sau.

Hầu hết nhà cung cấp có ba bậc: nhỏ (nhanh, rẻ), vừa (mặc định cho đa số việc), lớn (mạnh nhất, đắt nhất). Trang này nói theo bậc, không gắn với tên model cụ thể, vì tên và giá đổi liên tục.

## Cài đặt

Không cần cài gì để đọc. Nếu muốn dùng hai công cụ phụ (so mẫu và ước tính chi phí): Python 3.10+, không cần thư viện ngoài. Mac gõ `python3`, Windows gõ `python`. Chép thư mục này vào `~/.claude/skills/` (Windows: `%USERPROFILE%\.claude\skills\`).

## Ba bậc, ba loại việc

| Bậc | Loại việc | Dấu hiệu nhận ra |
|---|---|---|
| **Nhỏ** | Việc máy móc mà **máy tự đối chiếu được kết quả**: quét, đếm, trích xuất trường có sẵn, đổi định dạng (CSV sang JSON), kiểm tra trạng thái (trang còn sống không, file có tồn tại không) | Có đáp án đúng duy nhất, một đoạn code đơn giản kiểm được đúng sai |
| **Vừa** | Việc **có phán đoán**: phân loại mà kết quả được dùng tiếp về sau, gán nhãn ảnh hoặc video, chấm chất lượng, đọc hiểu nội dung, viết nháp, soạn kịch bản, tóm tắt có chọn lọc | Hai người giỏi có thể làm hơi khác nhau; sai một mục thì ảnh hưởng bước sau |
| **Lớn** | Việc **khó thật sự**: phán đoán nhập nhằng, phân tích sâu, thiết kế kiến trúc, soát lỗi tinh vi, và những việc bậc vừa đã làm mà chưa đạt | Bậc vừa thử rồi mà lệch nhiều, hoặc sai một chỗ là tốn kém lớn |

Quy tắc chọn nhanh:
1. Tự hỏi: "Máy có tự kiểm được đúng sai không?" Có thì bậc nhỏ. Không thì tối thiểu bậc vừa.
2. Đừng giao bậc nhỏ những việc cần nhìn hiểu (ảnh, video) hoặc cần hiểu ngữ cảnh. Nhìn thì nhanh nhưng dễ nhầm âm thầm.
3. Việc nào bậc vừa làm chưa đạt sau khi đã sửa đề bài rõ hơn thì mới lên bậc lớn. Đừng mặc định bậc lớn "cho chắc".
4. Khâu điều phối (lên kế hoạch, giao việc, soát kết quả cuối) dùng bậc lớn; khâu làm hàng loạt giao xuống bậc thấp hơn. Ghi rõ trong đề bài giao việc: agent con **không được tự gọi thêm agent con ở bậc lớn**, nếu không chi phí sẽ nhân lên mà bạn không hay.

## Phép thử 20 mẫu trước khi giao cả lô

Áp dụng khi lô từ vài trăm mục trở lên, hoặc khi bạn muốn đổi từ bậc cao xuống bậc thấp.

1. **Chọn 20 mẫu đại diện**: lấy ngẫu nhiên và thêm vài ca khó, ca lạ. Đừng chỉ lấy 20 ca đầu danh sách.
2. **Làm đáp án chuẩn**: tự làm tay, hoặc giao bậc lớn làm rồi bạn đọc lại. Ghi vào `chuan.csv` (cột `id,ket_qua`).
3. **Chạy bậc muốn thử** trên đúng 20 mẫu đó, cùng đề bài. Ghi vào `thu.csv`.
4. **So**: `python3 scripts/so_mau.py so --chuan chuan.csv --thu thu.csv`. Công cụ in tỉ lệ trùng và danh sách ca lệch. Có sẵn dữ liệu mẫu giả ở `vi-du/`.
5. **Đọc từng ca lệch bằng mắt.** Lệch rải rác, ca nào cũng là chỗ nhập nhằng thật thì có thể chấp nhận. Lệch có hệ thống (cùng một loại nhầm lặp lại) hay lệch ở loại việc nghiêm trọng thì **lên một bậc**, hoặc sửa đề bài rồi thử lại.
6. Quyết định: trùng đủ cao (thường từ 90 đến 95% trở lên với việc phân loại) và ca lệch không nghiêm trọng thì giao cả lô cho bậc đó. Mẫu 20 mục chỉ là phép thử thô; việc quan trọng thì thử 50 đến 100 mục.
7. Khi chạy cả lô vẫn **lấy mẫu kiểm tra ngẫu nhiên** (ví dụ 20 mục cuối lô) và so lại với đáp án tay.

## Ước tính chi phí

Chi phí ≈ số mục × (token vào × giá vào + token ra × giá ra) ÷ 1.000.000. Giá lấy từ bảng giá hiện hành của nhà cung cấp (đơn vị: USD cho một triệu token).

```bash
python3 scripts/so_mau.py chi-phi --so-muc 5000 --vao 400 --ra 60 --gia-vao 1 --gia-ra 5 --gia-vao2 3 --gia-ra2 15
```
(Các giá trong lệnh trên là số giả để minh hoạ.) Lấy `--vao` và `--ra` bằng cách đo thật trên 20 mẫu ở phép thử, đừng đoán. Cộng thêm chi phí các lần chạy lại và các lần thử. **Trước khi chạy một lô trả phí, hãy báo ước tính cho người dùng và chờ họ đồng ý.**

Mẹo giảm chi phí không đổi chất lượng:
- Việc ít chữ vào và ra (đặt tiêu đề, phân loại, tóm số liệu): gọi API trực tiếp, đừng mở cả một phiên agent dài.
- Cắt đầu vào: chỉ gửi phần cần đọc, không gửi cả tài liệu.
- Đòi đầu ra ngắn và có cấu trúc (một nhãn, một số, JSON gọn).
- Gom nhiều mục vào một lần gọi khi mục ngắn và độc lập, nhưng thử trước vì gom quá nhiều làm tăng lỗi.
- Đừng cho bậc nhỏ chạy lại nhiều vòng để "sửa" một việc nó không làm nổi: lên bậc.

## Ví dụ câu gõ

- "Tôi có 3.000 bình luận cần gán nhãn hỏi giá, khiếu nại, khen. Nên dùng model nào?"
- "Giao agent con trích mã đơn hàng từ 500 file PDF thì chọn model nào cho rẻ?"
- "Thử bậc nhỏ trên 20 mẫu này và cho tôi tỉ lệ trùng với đáp án của tôi."

## Lưu ý

- Bảng trên là nguyên tắc chung, không phải kết quả đo của bạn. Chỉ phép thử trên dữ liệu thật của bạn mới trả lời được "bậc này có đủ không".
- Đừng gửi dữ liệu khách, số điện thoại, khoá, mật khẩu cho một dịch vụ bên ngoài chỉ để tiết kiệm; che hoặc thay bằng dữ liệu giả khi thử.
- Giá và tên model thay đổi: luôn đối chiếu bảng giá hiện hành.
- Skill này chỉ là hướng dẫn và hai công cụ nhỏ. Công cụ `so_mau.py` đã chạy thật trên Mac với dữ liệu mẫu; chưa thử thật trên Windows. Chưa thử thật việc gọi API của bất kỳ nhà cung cấp nào từ skill này.
