---
name: do-toc-do-trang-web
description: Đo LCP, CLS, TTFB của một danh sách trang web trên giả lập điện thoại 4G chậm bằng Chrome thật, tải mỗi trang nhiều lần lấy trung vị, ra bảng CSV kèm xếp loại tốt, cần cải thiện, kém theo ngưỡng Google. Dùng khi người dùng nói "đo tốc độ web", "kiểm tra LCP", "web tôi chậm không", "đo 20 trang này trên điện thoại 4G chậm", "Core Web Vitals".
---

# Đo tốc độ trang web

Một lệnh, một bảng kết quả. Chỉ mở trang công khai như một khách bình thường, không ghi gì lên website.

## Cài đặt

Cần Python 3.10 trở lên và Chrome cài trên máy (Mac và Windows).

```
pip install playwright
```

Không cần tải thêm trình duyệt nếu máy đã có Chrome. Nếu không có Chrome, cài Chromium của Playwright bằng `python -m playwright install chromium` rồi thêm `--kenh chromium` khi chạy.

## Cách dùng

```
python scripts/do_toc_do.py https://example.com/ https://example.com/gioi-thieu/
python scripts/do_toc_do.py --danh-sach urls.txt --lan 3 --ra ket-qua
```

| Tuỳ chọn | Ý nghĩa |
|---|---|
| `--danh-sach urls.txt` | tệp văn bản, mỗi dòng một URL, dòng bắt đầu bằng `#` là chú thích |
| `--lan 3` | số lần tải mỗi URL, lấy trung vị (mặc định 3) |
| `--toi-da 50` | số URL tối đa mỗi lần chạy |
| `--ra thu-muc` | nơi ghi CSV và JSON |
| `--kenh chromium` | dùng Chromium của Playwright thay cho Chrome cài sẵn |

Mỗi lần chạy ghi `toc-do-<ngày giờ>.csv` và `.json` vào thư mục kết quả. Mẫu kết quả: `vi-du/ket-qua-mau.csv` (đo trang example.com).

## Cách đo

- Chrome thật chạy ẩn, mỗi lần tải mở một ngữ cảnh mới: không bộ nhớ đệm, không lưu phiên đăng nhập.
- Màn hình điện thoại 390x844, có cảm ứng, user-agent Chrome Android.
- Mạng giả lập 1,6 Mbps xuống, 750 Kbps lên, trễ 150 ms. CPU chậm gấp 4 lần.
- Đo LCP (phần tử lớn nhất hiện ra), CLS (cửa sổ dịch chuyển bố cục lớn nhất) và TTFB (thời gian chờ byte đầu tiên, đã gồm trễ mạng giả lập).
- Mỗi URL tải nhiều lần, lấy trung vị để bớt nhiễu. Mỗi lần chỉ tải một trang, nghỉ 2 giây giữa các lần.

Ngưỡng xếp loại theo Google:

| Chỉ số | Tốt | Cần cải thiện | Kém |
|---|---|---|---|
| LCP | không quá 2500 ms | không quá 4000 ms | trên 4000 ms |
| CLS | không quá 0,1 | không quá 0,25 | trên 0,25 |
| TTFB | không quá 800 ms | không quá 1800 ms | trên 1800 ms |

Cột `phan_tu_LCP` cho biết phần tử nào là LCP (thường là ảnh banner hay tiêu đề), chỗ đầu tiên nên tối ưu.

## Ví dụ câu gõ với Claude

- "Đo tốc độ 20 trang trong tệp urls.txt trên điện thoại 4G chậm."
- "Đo trang chủ và 5 trang sản phẩm này, cho tôi biết trang nào kém nhất và vì sao."
- "Chạy đo lại sau khi tôi nén ảnh, so với kết quả lần trước."

## Giới hạn

- Đây là số đo giả lập trong phòng thí nghiệm, không phải dữ liệu người dùng thật (khác với báo cáo Core Web Vitals của Search Console).
- Trang bắt xác minh bot (kiểu "Just a moment") sẽ được ghi lỗi `trang_hien_xac_minh_bot`, không có số.
- Chạy trên máy đang bận (dựng video, tải nặng) sẽ cho số chậm hơn thật. Đo lúc máy rảnh.
- Mạng nhà thay đổi ảnh hưởng TTFB. So sánh các lần đo cùng một máy, cùng một mạng.

## Lưu ý

- Chỉ đo website của bạn hoặc trang công khai; giữ tốc độ nhẹ nhàng (một trang mỗi lúc), đừng đo dày đặc website của người khác.
- Đã chạy thử trên Mac với trang example.com. Chưa thử trên Windows.
