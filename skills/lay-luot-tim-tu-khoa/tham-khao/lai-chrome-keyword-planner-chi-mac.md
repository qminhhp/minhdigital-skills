# Lấy lượt tìm bằng cách lái Chrome (Chỉ Mac)

**Chỉ Mac.** Cách này dùng Apple Event để điều khiển Chrome đang mở và đã đăng nhập tài khoản Google Ads của bạn, nên không chạy trên Windows. Nếu bạn không có quyền dùng Google Ads API, đây là đường thay thế. Nếu có API, hãy dùng `scripts/kwp_api.py` cho ổn định.

**Chưa thử thật trong bản phát hành này.** Phần dưới là các bẫy đã gặp khi làm tay và khi tự động hoá giao diện Keyword Planner; giao diện Google đổi thường xuyên nên tên phần tử có thể đã khác.

Kỹ thuật điều khiển Chrome bằng Apple Event nằm ở skill `dieu-khien-chrome` của cùng bộ skill này. Cần bật "Cho phép JavaScript từ Apple Events" trong menu Xem, Nhà phát triển của Chrome.

## Điều kiện

- Đã đăng nhập Chrome vào tài khoản Google Ads có chi tiêu (không chi tiêu thì chỉ ra khoảng làm tròn).
- Mở Keyword Planner, chọn "Khám phá các từ khoá mới" hoặc "Nhận số liệu về lượt tìm kiếm và dự báo", đặt vị trí Việt Nam, ngôn ngữ tiếng Việt.

## Ba chỗ hay vấp

1. **Ô nhập từ khoá bắt buộc có dấu phẩy.** Gõ một từ đơn lẻ rồi bấm "Nhận kết quả" thì trang báo chưa có ý tưởng nào. Giao diện chỉ tách từ khoá khi gặp dấu phẩy, từ cuối cùng phải có dấu phẩy chốt. Chuỗi gõ vào phải dạng `từ 1, từ 2, từ 3,` (có phẩy cuối). Giả lập phím Enter bằng sự kiện bàn phím không ăn; chỉ dấu phẩy nằm trong chuỗi mới ăn.
2. **Thẻ "Khám phá các từ khoá mới" hay biến mất giữa chừng** vì trang vẽ lại. Phải bấm lại trong một vòng lặp cho tới khi ô nhập hiện ra, đừng bấm một lần rồi tin. Phần tử bấm được thường là thẻ có `role="button"`, không phải khung bọc ngoài.
3. **Không vào thẳng được các địa chỉ con.** Mở thẳng trang ý tưởng thường bị đá về trang chủ của công cụ. Phải đi đúng đường: trang chủ Keyword Planner, bấm thẻ, gõ từ khoá, bấm "Nhận kết quả".

## Lấy dữ liệu

- Bảng kết quả bị ảo hoá (chỉ vài dòng nằm trong trang cùng lúc) nên cào chữ trên trang là vô ích.
- Bấm "Tải ý tưởng từ khoá xuống", chọn định dạng CSV. File về thư mục Tải xuống, tên dạng `Keyword Stats YYYY-MM-DD at HH_MM_SS.csv`.
- Định dạng file: **UTF-16, phân cách bằng TAB**, có hai dòng rác ở đầu trước dòng tiêu đề (dòng tiêu đề bắt đầu bằng `Keyword`). Có sẵn lượt tìm từng tháng trong 12 tháng.
- Nếu Chrome đang bật "hỏi nơi lưu từng tệp" thì cả loạt sẽ treo: tắt ở `chrome://settings/downloads`.
- Chỉ gộp các tệp CSV nằm trong một thư mục riêng của lần chạy này; thư mục Tải xuống thường còn nhiều CSV cũ của việc khác sẽ lẫn vào làm sai bảng.

## Sau khi có tệp

Đưa thẳng tệp vào bước gộp biến thể, không cần chuyển mã hay sửa tay:

```
python3 scripts/gop_bien_the.py "Keyword Stats 2026-01-01 at 10_00_00.csv" --ra nhom.csv
```
