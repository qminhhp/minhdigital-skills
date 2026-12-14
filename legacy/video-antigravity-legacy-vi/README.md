# Bộ 8 skill dựng video chạy bộ cho Antigravity (Gemini Flash miễn phí)

Một bộ nhỏ để model miễn phí dựng được video dọc 9:16 sạch sẽ. Cách làm: script làm việc nặng và tự kiểm; mô hình chỉ điền một file kế hoạch JSON theo mẫu, nhận lỗi từng dòng rồi sửa. Chạy trên Mac và Windows, chỉ cần Python 3.10+ và ffmpeg. Gói miễn phí của Antigravity có giới hạn lượt dùng theo tuần.

## 8 skill, nối nhau qua file trong thư mục dự án

| # | Skill | Việc | Ra file |
|---|---|---|---|
| 1 | `footage-manager` | Quét clip thô, đặt tên theo giờ quay, lập sổ, bản xem nhẹ 540p, đẩy Drive (tuỳ chọn) | `source/`, `so-source.csv`, `xem-nhe/` |
| 2 | `footage-analysis` | Bóc lời có mốc từng từ, lưới ảnh 1 khung/giây, mô hình viết phân tích từng đoạn giây | `phan-tich/*.json`, `ban-text-source.md` |
| 3 | `text-card-video` | Video 8–25 giây: cảnh chạy + thẻ chữ + nhạc | `xuat/<tên>.mp4` |
| 4 | `narrated-video` | Video giọng thật: cắt theo câu, phụ đề theo cụm, cảnh phụ | `xuat/<tên>.mp4` |
| 5 | `chill-slowmo-video` | Video chill: tua chậm 0,25–0,5 lần (0,1 lần nếu nguồn ≥ 100 fps), nhạc êm | `xuat/<tên>.mp4` |
| 5b | `caption-proofread` | Nghe lại lời bằng model lớn, soát chính tả chữ trước khi dựng, hỏi người dùng chỗ chưa chắc | `ke-hoach/<tên>.soat-chu.json` |
| 6 | `video-quality-check` | Đo bằng máy, mô hình xem ảnh lưới và chấm điểm có lỗi theo giây | `soat/<tên>/ket-qua-soat.json` |
| 7 | `video-refine` | Sửa kế hoạch theo lỗi, dựng lại, soát lại, tối đa 3 vòng | `video-refine/<tên>/nhat-ky.json` |

Luồng: 1 → 2 → một trong 3, 4, 5 → 6 → (chưa đạt thì 7 rồi quay lại 6).

## Thư mục dự án

```
<dự-án>/
  source/            clip đã đặt tên chuẩn
  so-source.csv      sổ clip
  xem-nhe/           bản 540p
  phan-tich/         lời nói, lưới ảnh, phân tích từng clip
  ban-text-source.md bản chữ của toàn bộ source (các skill dựng đọc file này)
  nhac/              nhạc người dùng tự chép vào (có quyền dùng)
  ke-hoach/          file kế hoạch JSON do mô hình điền
  xuat/              video thành phẩm
  soat/  video-refine/ kết quả soát và nhật ký sửa
```

## Cài đặt

1. Cài Python 3.10+ (Windows: tick "Add Python to PATH").
2. Trong thư mục này chạy `python cai-dat.py` (Mac: `python3 cai-dat.py`). Script kiểm máy, tạo venv riêng, cài thư viện, tải font Be Vietnam Pro, rồi chép 8 skill vào thư mục skill của Antigravity (và Claude Code, Codex nếu máy có). Không cài gì toàn máy.
3. Thiếu ffmpeg: `python cai-dat.py --cai-ffmpeg`. Cần đẩy Drive: `python cai-dat.py --cai-rclone`. Cài lại đè bản cũ: thêm `--thay`. Tải model nhận dạng giọng bị đứng: `python cai-dat.py --chi-tai-model medium` (tự chuyển sang tải bằng curl sau 4 phút không có tiến độ).
4. Chỉ kiểm máy, chưa cài: `python cai-dat.py --chi-kiem`.
5. Không có sẵn nhạc trong bộ này. Chép nhạc bạn có quyền dùng vào `<dự-án>/nhac/`.

## Dùng bằng app Antigravity

- **App Antigravity bản thường (đường dễ nhất).** Tải ở trang antigravity.google/download, mục "Antigravity App" (không phải "Antigravity IDE"). Mở thư mục dự án: bấm tên dự án ngay trên ô gõ, chọn "New Project", chọn thư mục. Cài xong bộ skill, app tự nhận 8 skill.
- **Máy đã cài bản cũ phải cập nhật app** (nút "Restart to Update" ở góc phải trên) thì mới có Gemini 3.8 Flash; bản 2.4.2 không có. Đã thử bản 2.32.x.
- **Chọn model:** bấm tên model ngay dưới ô gõ, chọn "Gemini 3.8 Flash". Trên Mac app để sẵn Claude Sonnet 4.6; không đổi thì không phải bản miễn phí.
- **Clip phải là file thật nằm trong thư mục dự án**, không phải đường dẫn tắt trỏ ra ổ ngoài. App chỉ đọc được trong thư mục dự án; clip ở ổ ngoài làm lệnh quét đứng 120 giây rồi báo lỗi.
- **Lượt chạy có vẻ đứng:** ở bước dựng, model hay tự viết lệnh thử, có lần mất 10 phút, nhìn như đứng nhưng đang chạy. Đứng thật thì bấm nút vuông đỏ cuối ô gõ để dừng, rồi nhắn "Tiếp tục nhé."

## Câu dán vào Antigravity để cài và dùng

```
Hãy cài bộ 8 skill dựng video trong thư mục này: mở README.md rồi chạy đúng lệnh cài ở mục "Cài đặt"
(python cai-dat.py; Mac dùng python3). Đọc kết quả, nếu thiếu ffmpeg hoặc Python thì báo tôi cách
cài, đừng tự đoán. Khi cài xong, đọc SKILL.md của skill footage-manager và làm theo từng bước để quét
thư mục clip của tôi. Mỗi bước chỉ chạy một lệnh, đợi xong mới chạy lệnh kế tiếp. Gặp mục "Dừng và
hỏi người dùng khi" thì dừng lại và hỏi tôi. Không xoá hay đổi tên file gốc của tôi.
```

Câu dán để dựng một video sau khi cài:

```
Dùng skill footage-analysis cho dự án <đường-dẫn-dự-án>, xong thì dùng skill text-card-video dựng một
video 15 giây chủ đề "buổi chạy sáng sớm". Chỉ in số liệu tôi đã đưa. Dựng xong dùng skill video-quality-check
chấm điểm; chưa đạt 8 thì dùng skill video-refine, tối đa 3 vòng, rồi báo tôi kết quả.
```

## Quyền chạy lệnh (đã thử thật trên app 2.32.x)

Antigravity chạy lệnh thật trên máy bạn: đọc file, ghi file, cài thư viện, xoá được file. Hộp "Allow ...?" là cái phanh.

- **Đọc hộp hỏi:** hộp có 4 dòng. Bấm chuột vào dòng 1 "Yes, allow this time" rồi bấm "Submit" (bấm phím số không ăn). Đừng chọn dòng 3: đó là cho phép vĩnh viễn ở mọi dự án. Thấy `rm`, `sudo` hoặc đường dẫn ngoài thư mục dự án thì chọn "No".
- **Mac có bốn mức** (bấm chip hình ổ khoá dưới ô gõ): Request Review (lệnh nào cũng hỏi), Default (lệnh chỉ đọc chạy luôn, lệnh nhạy cảm mới hỏi), Auto (app tự quyết; vẫn còn hỏi lệnh python của bộ skill), Turbo (chạy mọi lệnh, không hỏi). Số hộp đo cho một video thẻ chữ, từ quản lý source tới soát video: Default khoảng 16 hộp, Turbo 0 hộp.
- **Windows 10 chỉ có hai mức:** Request Review và Turbo. App ghi: "Default and Auto need the terminal sandbox, which isn't available on this host." Request Review hỏi cả lệnh chỉ xem thư mục: khoảng 38 hộp cho một video thẻ chữ. Nhật ký của Antigravity ghi hộp cát cần Windows 11 bản 24H2 trở lên; chưa thử trên Windows 11.
- **Turbo không hỏi nhưng KHÔNG có hộp cát.** Đã thử: lệnh đọc thư mục ngoài dự án và lệnh tạo file ngoài dự án đều chạy, không hỏi, không cảnh báo. Trên Windows 10, Turbo chạy thẳng trên máy thật. Chỉ bật khi đủ ba điều kiện:
  1. Chỉ trong một thư mục dự án riêng cho video, không mở thư mục chứa giấy tờ, ảnh gia đình, mã nguồn công ty.
  2. Clip gốc còn một bản ở chỗ khác. Bộ skill dặn AI không xoá, không đổi tên file gốc, nhưng đó là lời dặn, không phải khoá cứng.
  3. Xong thì về mức mặc định (Mac: Default; Windows 10: Request Review).
- **Mức đặt theo từng cuộc trò chuyện:** bấm "New Conversation" là về mức mặc định, phải chọn lại.
- Model từng tự chạy `cai-dat.py --cai-rclone`, kéo theo winget cài rclone và sửa PATH. Skill `footage-manager` giờ cấm tự cài rclone, winget, brew: cần thì bạn tự cài.
- Cài xong, `cai-dat.py` còn chép skill vào `.claude\skills` và `.codex\skills` nếu hai thư mục đó có sẵn.
- Soát chữ video tường thuật cần model nhận dạng giọng "medium" (1,5 GB). Skill tự tải trước khi soát; muốn tải sẵn: `python cai-dat.py --chi-tai-model medium` (đứng 4 phút không thêm byte thì tự chuyển sang curl). Trên mạng chậm mất khoảng 20 phút.

## Đã thử thật tới đâu

- **Bản dòng lệnh của Antigravity, Gemini 3.8 Flash:** trên Mac và trên Windows 10 đều dựng đủ ba loại (thẻ chữ, tường thuật, chill) có soát chữ, soát video, tinh chỉnh. Điểm trên Windows 10: thẻ chữ 8,95, chill 8,86, tường thuật 8,63 sau một vòng sửa (bản đầu 8,45). Đó là điểm chấm lại bằng số đo máy cộng xem ảnh lưới, không phải điểm model tự chấm. Ba video mất khoảng 131 phút, chưa tính khoảng 22 phút tải model nhận dạng giọng. Các lần Windows chạy không người bấm.
- **App Antigravity bản thường:** ra video thẻ chữ 15 giây, 1080x1920, trên Mac (khoảng 42 phút ở mức Default, khoảng 19 phút ở Turbo) và trên Windows 10 (khoảng 31 phút, 38 hộp xin quyền). Tường thuật và chill chưa thử trong app.
- **Chưa thử:** Windows 11, máy sạch (chưa có Antigravity, chưa đăng nhập lần đầu).
- **Gói dùng để thử:** mọi lần thử chạy trên tài khoản gói Google AI Pro. Trần lượt dùng của gói miễn phí chưa đo.
- Model tự chấm điểm cao hơn điểm chấm lại từ 0,1 đến 0,95 điểm trên Windows: đừng tin điểm tự chấm, hãy xem ảnh lưới và số đo.

## Cách mỗi skill làm việc (để biết khi nó báo lỗi)

- Mỗi skill có `SKILL.md` là danh sách bước đánh số, mỗi bước một lệnh, và mục "Dừng và hỏi người dùng khi".
- `vi-du/` có file mẫu đầy đủ. Mô hình chép mẫu rồi sửa, không viết từ trắng.
- Script kiểm mọi file mô hình viết và báo lỗi bằng tiếng Việt, mỗi lỗi một dòng có số thẻ hoặc số câu. Mã thoát 2 nghĩa là sai kế hoạch; sửa kế hoạch, không sửa script.
- Không script nào xoá file gốc. Xoá bản trên máy sau khi đã lên Drive chỉ chạy khi người dùng đồng ý.

## Giấy phép

Bộ này dùng giấy phép chung ghi trong `GIAY-PHEP.txt`: dùng cho công việc của bạn hoặc công ty bạn, được sửa cho hợp cách làm việc của bạn, không được bán lại hay đem đăng bán. Font Be Vietnam Pro theo OFL, được tải riêng khi cài.
