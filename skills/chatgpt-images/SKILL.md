---
name: chatgpt-images
description: Tạo ảnh (một hay hàng loạt) bằng ChatGPT rồi kéo file về đúng tên, dùng cho mọi dự án. Dùng khi cần sinh ảnh bìa, ảnh minh hoạ, ảnh sản phẩm, sửa/thay nền ảnh có sẵn, ảnh slide từ danh sách câu lệnh; khi người dùng nói "tạo ảnh bằng ChatGPT", "chạy ảnh", "vẽ bằng GPT", "làm nốt ảnh"; hoặc khi máy tạo ảnh báo lỗi (treo, Too many requests, hết lượt, chặn nội dung, chưa đăng nhập).
---

# Tạo ảnh bằng ChatGPT, một ảnh hay cả trăm ảnh

Skill này dạy AI chạy một script Playwright (`scripts/gpt_ve.py`) để gửi câu lệnh vẽ ảnh vào chatgpt.com
bằng chính tài khoản của bạn, chờ vẽ xong và lưu file về đúng tên. Điểm giá trị nằm ở phần **bẫy** và
**cách xử từng kiểu lỗi** bên dưới — đó là những thứ chỉ chạy thật vài trăm ảnh mới biết.

## Cài đặt (một lần)

- Python 3.10 trở lên, Google Chrome đã cài.
- `pip install playwright` (không cần `playwright install`, script dùng luôn Chrome thật của máy).
- Tài khoản ChatGPT có quyền tạo ảnh (gói miễn phí giới hạn rất ít lượt mỗi ngày; gói trả phí thoáng hơn).
- Đăng nhập một lần: `python3 scripts/gpt_ve.py --dang-nhap`. Cửa sổ Chrome mở ra, bạn tự đăng nhập
  (kể cả mã xác thực hai lớp), thấy khung chat thì quay lại terminal bấm Enter. Phiên được lưu trong thư mục hồ sơ
  riêng, mặc định `~/.chatgpt-ho-so`. Đổi chỗ bằng biến môi trường `CHATGPT_HO_SO`.

Mật khẩu và mã xác thực **không bao giờ** ghi vào file, câu lệnh hay script. Tự gõ trong cửa sổ đăng nhập.

## Luật tài khoản — đọc trước tiên

ChatGPT đếm số thiết bị đăng nhập; quá nhiều thiết bị thì tài khoản có thể bị khoá.

- **1 hồ sơ Chrome = 1 tài khoản, dùng đi dùng lại.** Đừng tạo hồ sơ mới mỗi lần chạy, đừng đăng nhập
  cùng tài khoản vào nhiều hồ sơ tạm hay cửa sổ ẩn danh.
- **Không mở hồ sơ này bằng ứng dụng Chrome thường** (`--user-data-dir`). Cookie Playwright mã hoá kiểu khác,
  Chrome thường mở rồi ghi đè là mất phiên. Cần xem bằng mắt thì chạy Playwright có cửa sổ (`--dang-nhap`).
- Một hồ sơ chỉ mở được bởi **một** tiến trình tại một thời điểm. Nhiều lô ảnh thì **chạy nối tiếp**, không song song.
- Đang có cửa sổ đăng nhập mở thì đóng nó trước khi chạy lô.

## Ví dụ câu gõ

- "Tạo 5 ảnh minh hoạ theo danh sách này bằng ChatGPT."
- "Thay nền cho ảnh sản phẩm này, giữ nguyên sản phẩm."
- "Làm nốt các ảnh còn thiếu trong lô, bỏ qua ảnh đã có."

## Chạy hàng loạt

```bash
python3 scripts/gpt_ve.py <danh-sach.json> <thu-muc-ra>
```

`danh-sach.json`:

```json
[{"ten": "bia-sofa-01", "lenh": "Generate an image: ...", "anh": "/duong/dan/anh-tham-chieu.jpg", "so_ban": 1}]
```

- `anh` tuỳ chọn: đính kèm ảnh để ChatGPT sửa / vẽ lại (thay nền, xoá chữ, giữ mặt + sản phẩm).
- Ra `<thu-muc-ra>/<ten>-gpt-<k>.png` (so đôi thì ảnh thứ hai thêm đuôi `-b`).
  Có file rồi thì bỏ qua — **muốn làm lại thì xoá file cũ trước**, không thì script báo "bỏ qua" và tưởng đã xong.
- Khoảng 1–2 phút một ảnh. Mã thoát 2 = chưa đăng nhập / trang không lên / hết lượt → dừng cả loạt.
- Cửa sổ Chrome được đặt ngoài màn hình (`--window-position=-4000,0`) nên không làm phiền bạn.
  `GPT_HEADLESS=1` để chạy không cửa sổ — thử 1 ảnh trước; thấy bị đăng xuất hay hiện Cloudflare thì dừng,
  chạy lại có cửa sổ.
- Câu lệnh nên mở bằng `Generate an image:`; ghi rõ tỉ lệ, và "no text" nếu không cần chữ.
- Một câu lệnh một ảnh. Muốn 4 biến thể thì viết 4 ô khác nhau hoặc `so_ban: 4`.

### Khi bạn không muốn dùng Playwright

Có thể lái chính Chrome đang mở của bạn bằng skill `chrome-control` (chỉ Mac). Bộ dò trạng thái trong
`scripts/gpt_ve.py` (hằng `DO`, `LIET`, `XIN`, `BO_QUA`) chép sang được, vì đó là phần khó nhất.

## Bẫy chung của ChatGPT

1. **Ảnh hiện ra ≠ vẽ xong.** Có bản thô rồi còn vẽ chi tiết thêm vài phút. Mốc xong: gallery có, loading hết.
2. **So đôi** ("Image 1 is better / Image 2 / Skip"): lấy **cả hai** tấm (tấm sau đuôi `-b`), bấm `Skip`.
   Không bấm "Image N is better" — đó là quyết định của bạn, không phải của máy.
3. **Chặn nội dung** với chữ "học sinh", "cậu bé", "teen"… dù cảnh lành. Chỉ đổi chữ chỉ tuổi sang người trưởng
   thành, không viết lại nội dung.
4. **Khung dẹt hơn 3:1** thì ChatGPT bỏ tỉ lệ, trả 16:9, hoặc treo hẳn. Xin khoảng 3:1, dặn dồn nội dung vào dải
   giữa, rồi tự cắt. Lệnh `sips -c` của macOS: nếu đảo hai nhánh thì thành ĐỆM nền chứ không cắt — rộng hơn khung
   thì xén hai bên, cao hơn thì xén trên dưới.
5. **Nạp lại trang mỗi ảnh** → "Too many requests" sau ~60 lần/giờ. Lô lớn: nghỉ ~25 s giữa hai ảnh thật
   (không nghỉ ở ô bỏ qua), hoặc bấm nút "chat mới" thay vì nạp lại.
6. **Tab chạy nền**: ảnh xong mà `naturalWidth` = 0 (Chrome hoãn giải mã). Nhận cả `!i.complete`; đo kích thước
   thật bằng `sips -g pixelWidth` trên file đã lưu, đừng tin số trang báo.
7. **Ảnh đính kèm** cũng hiện thành blob và đứng đầu danh sách — bỏ tấm đầu, chờ ≥2 tấm mới là có kết quả.
8. **Lấy file**: ảnh cần cookie, `curl` ngoài không lấy được; `<a download>` bật hộp thoại chặn máy.
   Cách chạy được: `fetch` trong trang → data URL → đọc ra (script đã làm sẵn).
9. **Một ô hỏng không giết cả loạt.** Chỉ "Too many requests" lặp lại và "hết lượt" mới dừng.
10. **Giao diện ChatGPT đổi thường xuyên.** Bộ dò dựa vào `data-testid` có thể hỏng sau một đợt cập nhật.
    Dấu hiệu: ảnh đã ra mà script báo `treo` hoặc `khong_ra_anh`. Cách sửa: mở DevTools, xem lại tên testid của
    vùng đang vẽ và vùng kết quả, rồi chỉnh hằng `DO` và `LIET` ở đầu script.

## Năm kiểu hỏng, mỗi kiểu xử một cách

| Dấu hiệu | Nghĩa | Xử |
|---|---|---|
| `may violate our guardrails` / `Image generation failed` | chặn nội dung | đổi chữ chỉ tuổi, thử lại |
| `Something went wrong` | lỗi vặt máy chủ | gửi lại sau 20 giây |
| đứng im 3–4 phút | treo một lượt | gửi lại ngay; lần hai mới nghỉ 10 phút |
| `Too many requests` | chặn nhịp | nghỉ 10 phút, tối đa 3 lần rồi dừng loạt |
| `out of image creations` / `Upgrade your plan` | hết lượt ngày | **dừng hẳn**, mai chạy lại |

Bị đăng xuất giữa chừng (script thoát mã 2, kết quả `chua_dang_nhap`) thì chạy lại `--dang-nhap`.
Nếu đã hai lần "mã không chính xác" khi nhập xác thực hai lớp mà đồng hồ máy đúng thì **dừng**: thử tiếp
dễ bị khoá tài khoản.

## Soi ảnh trước khi dùng

- Ghép bảng 4–6 tấm (PIL) kèm **chữ / ý cần minh hoạ** ngay cạnh rồi đọc bằng mắt — máy không biết ảnh có
  đúng ý không. Hay bắt được: lạc chủ đề, nói ngược ý, chữ/logo lạ trong ảnh, tay/mặt méo.
- Ảnh đẹp riêng có thể hỏng khi vào khung hẹp: dán vào chỗ dùng thật (bìa, slide, web) rồi chụp mới chấm.
- Đừng nhờ AI vẽ chữ tiếng Việt trong ảnh (hay sai dấu). Cần chữ thì ghép sau bằng Pillow hoặc phần mềm thiết kế.
- Nội dung nên sạch: không gợi dục, không bạo lực, không logo hay nhân vật có bản quyền của người khác.

## Gợi ý làm slide bằng ảnh AI

- Đặt tên file theo **mã ô** (không theo số slide, vì số slide đổi khi sửa bài). Một tên file bị hai ô dùng chung
  thì ô thứ hai lưu `<mã-ô>-moi`.
- Trước khi gắn ảnh vào slide, đối chiếu câu lệnh với chữ thật đang có trên slide, đừng tin số trong tên file.

## Lưu ý
- **Tự động hoá giao diện ChatGPT có thể trái điều khoản dịch vụ của OpenAI và có thể khiến tài khoản bị khoá hoặc hạn chế.** Skill điều khiển trình duyệt thay bạn; chỉ dùng với tài khoản của chính bạn, tự chịu rủi ro, và không dùng cho tài khoản bạn không muốn mất.
- **Mỗi tài khoản chỉ dùng một hồ sơ trình duyệt**, dùng đi dùng lại. Không tạo hồ sơ mới mỗi lần chạy, không đăng nhập cùng tài khoản vào nhiều hồ sơ, không chạy hai lô song song.
- Giữ nhịp chậm, gặp "Too many requests" hoặc hết lượt thì dừng, không cố vượt.
- Chưa có cách chạy chính thức cho số lượng lớn: cần nhiều ảnh, hãy xem dịch vụ vẽ ảnh qua API của nhà cung cấp (trả phí, ước tính chi phí trước khi chạy).
- Không đưa mật khẩu, mã xác thực vào file hay câu lệnh.
- Đã kiểm trên Mac: script biên dịch được và in hướng dẫn. Việc vẽ thật qua ChatGPT phụ thuộc giao diện ChatGPT tại thời điểm bạn chạy (giao diện đổi thường xuyên) và chưa thử lại ở bản kho này. Chưa thử thật trên Windows.
