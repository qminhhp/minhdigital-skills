---
name: dieu-khien-chrome
description: Lái Chrome đang mở của người dùng bằng Apple Event (chỉ chạy trên Mac) để làm việc trên trang web đã đăng nhập — sinh ảnh/video bằng công cụ AI, điền biểu mẫu, tải tệp cần cookie, chạy hàng loạt. Dùng khi người dùng nói "điều khiển chrome", "làm hộ trên trang", "chạy hàng loạt trên web", hoặc khi cần thao tác một dịch vụ web mà chỉ trình duyệt của họ mới đăng nhập được.
---

# Lái Chrome đang sống của người dùng

> **CHỈ CHẠY TRÊN MAC.** Skill dùng `osascript` (AppleScript) để nói chuyện với Google Chrome.
> Windows và Linux không có Apple Event; trên các máy đó hãy dùng Playwright với một hồ sơ Chrome riêng.
>
> **Cần có:** macOS, Google Chrome, Python 3.8 trở lên (không phải cài thêm thư viện).
> **Một lần duy nhất:** trong Chrome bật *View › Developer › Allow JavaScript from Apple Events*
> (bản Chrome tiếng Việt: *Xem › Nhà phát triển › Cho phép JavaScript từ Apple Events*).
> Lần đầu chạy, macOS hỏi quyền "Terminal muốn điều khiển Google Chrome" thì bấm Cho phép
> (*System Settings › Privacy & Security › Automation*).

Thư viện nhỏ nằm ngay cạnh file này: `chrome.py` (một lớp `Tab`, khoảng 250 dòng, không phụ thuộc gì).
Đặt cả thư mục skill ở đâu cũng được; chỉ cần `sys.path.insert` trỏ tới thư mục chứa `chrome.py`.

## Cài đặt

Chép thư mục skill này vào `~/.claude/skills/`. Điều kiện (macOS, Chrome, bật *Allow JavaScript from Apple Events* một lần) ở khung đầu file. Không phải cài thư viện nào.

## Ví dụ câu gõ

- "Trên tab Chrome đang mở, điền giúp tôi form này từ file Excel."
- "Mở trang quản lý của tôi trên Chrome đang đăng nhập và tải báo cáo hôm qua về."

## Trước hết: ĐỪNG dùng cổng gỡ lỗi từ xa

Chrome từ bản 136 **cấm `--remote-debugging-port` trên hồ sơ mặc định**. Muốn dùng giao thức gỡ lỗi
từ xa (remote debugging) phải nhân bản cả hồ sơ (~1,8 GB) sang thư mục khác, hoặc bắt người dùng đăng nhập
lại. **Apple Event nói thẳng với cửa sổ họ đang mở** — không đụng hồ sơ, không cần
cookie, không phải khởi động lại gì.

**Điều kiện duy nhất:** Chrome bật *Allow JavaScript from Apple Events* (xem khung ở đầu file).
Chưa bật thì mọi lệnh JS trả lỗi. Bảo người dùng bật, một lần cho mãi mãi.

## Dùng

```python
import sys; sys.path.insert(0, "/duong/dan/toi/thu-muc-dieu-khien-chrome")   # thư mục chứa chrome.py
from chrome import Tab

t = Tab.mo("https://trang-can-lam.com/")        # mở tab MỚI, giữ id
t.js("document.title")                          # chạy JS, trả chuỗi
t.go_vao("textarea", "câu lệnh tiếng Việt")     # gõ vào ô nhập
t.bam('[data-testid="send"]')                   # bấm nút
t.cho_den("document.querySelectorAll('video').length",
          lambda v: v and int(v) > 0, 600)      # chờ tới khi xong
t.tai_ve("https://.../file.mp4", "/duong/dan/ra.mp4")
```

Các hàm của `Tab`: `mo(url)` · `tim("chuoi-url")` · `con_song()` · `js(code)` · `url()` / `url(dich)` ·
`hien_len()` · `go_vao(selector, chu)` · `bam(selector)` · `cho_den(js, dieu_kien, giay)` · `tai_ve(url, file_ra)`.

`Tab.tim("chuoi-url")` bám vào tab người dùng đang mở sẵn — chỉ dùng khi buộc phải
mượn phiên đăng nhập, và **lấy id xong thì giữ id**, đừng tìm lại theo URL.

## Mười bốn cái bẫy — đọc trước khi viết dòng nào

1. **JS phải đi qua FILE, không nhét thẳng vào `osascript`.** Nhét thẳng phải
   thoát dấu nháy hai tầng (shell + AppleScript) và hỏng ngay khi nội dung có
   tiếng Việt. Hàm `js()` đã làm sẵn.

2. **Gọi tab theo `id`, không theo chuỗi URL.** Khớp theo URL là chui nhầm vào
   tab người dùng đang mở — đã có lần gõ câu lệnh vào hội thoại của họ. id không
   đổi khi trang chuyển hướng.

3. **Gõ chữ phải `focus()` rồi `execCommand('insertText')`.** Gán `.value` thẳng
   thì React không nhận sự kiện, nút gửi vẫn mờ.

4. **"Thấy kết quả" ≠ "xong".** Nhiều trang hiện bản thô rồi chạy tiếp vài phút.
   Mốc XONG phải là dấu hiệu dứt khoát trong DOM — nút tải xuất hiện, thuộc tính
   đổi trạng thái. Đừng lấy "có thẻ video/img" làm mốc.

5. **Tab chạy nền bị hoãn việc.** Chrome hoãn giải mã ảnh và giảm nhịp hẹn giờ ở
   tab không hiện: `naturalWidth` vẫn 0 dù ảnh đã tải xong. Lọc theo kích thước
   là đếm ra 0 rồi chờ hết giờ oan. Hoặc gọi `hien_len()`, hoặc nhận cả phần tử
   chưa giải mã (`!i.complete`).

6. **Tải tệp cùng nguồn phải `fetch` TRONG TRANG rồi đọc data URL.** `curl` ngoài
   không có cookie. Thẻ `<a download>` bật hộp thoại "lưu ở đâu" chặn cả máy.
   Hàm `tai_ve()` đã làm sẵn.

7. **Chrome tắt hẳn hoặc đóng hết cửa sổ** thì `tell application` trả `-600` /
   `-609` và cả loạt trượt. Phải `pgrep -x "Google Chrome"`, chưa chạy thì
   `open -a` rồi chờ 8 giây; không còn cửa sổ thì `make new window`. Tab chết
   giữa chừng (gập máy qua đêm) thì dựng lại **mỗi vòng**, đừng chỉ dựng một lần.

8. **Nhiều tiến trình Chrome thì AppleScript bám nhầm cái.** Một Chrome chạy
   `--headless` hay `--user-data-dir` khác sẽ cướp địa chỉ "Google Chrome", mọi lệnh
   rơi vào cửa sổ trống của nó. Dấu hiệu: liệt kê tab ra chỉ thấy `about:blank`, và
   JS báo "đã bị tắt" dù người dùng đã bật. **Kiểm trước khi kết luận gì:**

   ```bash
   ps -Ao pid,comm | grep -i "Google Chrome$"          # phải chỉ có MỘT
   ps -o args= -p <pid> | tr ' ' '\n' | grep '^--'     # xem cờ khởi chạy
   ```

   Có cái lạ thì `kill` nó rồi thử lại. Bẫy con: `--user-data-dir` không bọc nháy
   thì đứt ở dấu cách (`/duong/dan/Thu muc/Ho so` thành `/duong/dan/Thu`) và Chrome
   lặng lẽ dựng hồ sơ trắng ở đó.

9. **Thiết lập "Allow JavaScript from Apple Events" theo TỪNG HỒ SƠ**, không phải
   theo ứng dụng. Bật ở hồ sơ này không có tác dụng với hồ sơ kia. Tra thẳng thay
   vì hỏi người dùng:

   ```bash
   cd ~/Library/Application\ Support/Google/Chrome
   for p in Default Profile*; do
     grep -l allow_javascript_apple_events "$p/Preferences" 2>/dev/null
   done
   ```

10. **Trang có thể chặn ở HỘP XÁC NHẬN, không phải ở nút gửi.** Có trang bấm gửi xong
   mới bung hộp "Consume credits?" đòi bấm Confirm. Đo ô nhập và số dư mà thấy "không
   có gì xảy ra" là kết luận sai — phải quét cả hộp thoại đang mở:

   ```js
   document.querySelectorAll('[class*=modal],[class*=dialog],[role=dialog]')
   ```

   Có ô "Don't ask again" thì tích nó trước khi chạy loạt, không thì mỗi lần sinh đều tắc.

11. **id tab lớn bị AppleScript in ra dạng khoa học.** `989115225` thành `9.89115225E+8`
   rồi báo `Chỉ mục không hợp lệ (-1719)`. Luôn ép `str(int(float(id)))` trước khi nhét
   vào AppleScript. (Lớp `Tab` đã làm sẵn.) Đừng viết `whose id is N` — cũng dính lỗi này;
   duyệt tay từng cửa sổ, từng tab và so id dạng chữ.

12. **Đừng chỉ soi DOM — CHỤP MÀN HÌNH mà nhìn.** Mò DOM cả tiếng không ra, chụp một
   tấm là thấy ngay hộp thoại đang chờ. `screencapture -x` rồi đọc ảnh.

13. **Ảnh đính kèm chèn tại chỗ con trỏ, không phải khu riêng.** Nhiều ô nhập kiểu
   ProseMirror để ảnh tham chiếu thành thẻ NẰM LẪN trong dòng chữ. Gõ bằng
   `insertText` xong con trỏ đứng giữa đoạn, người dùng bấm tải ảnh là thẻ rơi vào
   giữa chữ, cắt đôi từ. Gõ xong luôn đưa con trỏ về cuối:

   ```js
   var r=document.createRange(); r.selectNodeContents(ed); r.collapse(false);
   var s=getSelection(); s.removeAllRanges(); s.addRange(r);
   ```

14. **Nút mở hộp thoại tải tệp cũng chặn JS như nút gửi.** Bấm bằng JS không mở menu,
   không sinh ra `input[type=file]` nào. Và JS vốn không được phép gán tệp vào ô tải
   lên. Phần này phải để người dùng bấm, hoặc dựng máy chủ cục bộ rồi nhét File qua
   `DataTransfer`.

## Chạy hàng loạt

- **Ghi sổ từng ô** ra JSON, ô nào xong thì bỏ qua khi chạy lại.
- **Chỉ nghỉ sau ô THẬT SỰ gọi dịch vụ.** Nghỉ cả ở ô đã có kết quả là ngồi không:
  60 ô bỏ qua × 25 giây = 25 phút trước khi tới việc thật.
- **Một ô hỏng không được giết cả loạt.** Chỉ lỗi cấp tài khoản (chặn nhịp gọi,
  hết lượt trong ngày) mới đáng dừng. Lỗi vặt thì ghi sổ rồi đi tiếp.
- **Phân loại lỗi trước khi xử.** Mỗi kiểu một cách: lỗi vặt máy chủ thì gửi lại
  sau 20 giây; treo một lượt thì gửi lại ngay, lần hai mới nghỉ dài; chặn nhịp
  gọi thì nghỉ 10 phút; hết lượt thì dừng hẳn. Không tách thì ca nào cũng ngồi
  đủ 900 giây rồi dừng cả loạt.
- **Muốn làm lại một ô thì xoá kết quả cũ trước**, không thì máy báo "có rồi" và
  đi tiếp, tưởng đã sửa.

## Lưu ý

- **Không dùng để chạy hàng loạt trên tài khoản mạng xã hội** (Facebook, TikTok, Zalo, Instagram...): dễ vi phạm điều khoản và bị khoá tài khoản.
- Đây là công cụ lái chính trình duyệt của bạn, với các tài khoản bạn đã đăng nhập. Chỉ dùng cho
  tài khoản của bạn, và tôn trọng điều khoản sử dụng của từng trang web (giới hạn số lần gọi,
  quy định về tự động hoá).
- Không gõ mật khẩu, mã xác thực hai lớp vào câu lệnh gửi cho AI; để người dùng tự đăng nhập, rồi mới giao việc.
- Chạy hàng loạt thì giữ nhịp chậm như người dùng thật; bị trang chặn (captcha, "quá nhiều yêu cầu")
  thì dừng, đừng cố vượt.
- Chỉ chạy trên Mac. Chưa thử thật trong kho này: việc lái Chrome (cần bạn bật quyền Apple Events). Đã kiểm: `chrome.py` biên dịch và nạp được. Không có bản Windows.
