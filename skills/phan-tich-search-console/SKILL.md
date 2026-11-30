---
name: phan-tich-search-console
description: "Kéo dữ liệu Google Search Console của chính website bạn bằng API chính thức (OAuth tự tạo, có hướng dẫn từng bước), tìm từ khoá hạng 4 đến 20 sắp lên top, từ khoá có vị trí tốt nhưng ít người bấm, trang tụt hạng, từ khoá bị hai trang tranh nhau và ước trần traffic có thể đạt; ra bảng CSV và báo cáo Markdown. Có thêm ba việc cho người quản nhiều site: báo cáo hằng tuần gửi bản tóm tắt qua Telegram và đặt lịch tự chạy trên Mac và Windows; so hai kỳ cho nhiều site cùng lúc, mỗi site một dòng tổng và các thay đổi lớn, site thiếu dữ liệu một kỳ thì nói rõ; gợi ý viết lại tiêu đề (máy chọn trang vị trí tốt mà ít người bấm, trợ lý AI viết tiêu đề mới, máy kiểm độ dài và từ khoá) rồi lập bảng theo dõi 4 tuần (tiêu đề cũ, mới, ngày đổi, số liệu trước, từng tuần sau, kết luận hoặc nói rõ chưa đủ dữ liệu). Dùng khi người dùng nói \"phân tích Search Console của site này\", \"cho tôi 10 cơ hội SEO nhanh nhất\", \"trang nào đang tụt hạng\", \"từ khoá nào sắp lên top\", \"báo cáo Search Console mỗi tuần gửi Telegram\", \"so sánh tháng này với tháng trước cho các site\", \"so hai kỳ nhiều website\", \"viết lại tiêu đề cho trang vị trí tốt mà ít click\", \"theo dõi tiêu đề mới có tăng CTR không\"."
---

# Phân tích Google Search Console

SKILL_DIR là thư mục chứa file này. Nơi cài mặc định là `~/.claude/skills/phan-tich-search-console` (Windows: `%USERPROFILE%\.claude\skills\phan-tich-search-console`), nhưng skill có thể nằm ở `.claude/skills` của thư mục dự án: lấy đường dẫn thật từ danh sách skill của ứng dụng. Kết quả ghi vào thư mục làm việc của người dùng, không ghi vào thư mục skill. Mac gõ `python3`, Windows gõ `python` (hoặc `py -3`); nếu đã tạo `~/skill-venv` thì gõ `~/skill-venv/bin/python` (xem mục Cài đặt). Cửa sổ PowerShell thường có thể hiện chữ vỡ dấu: gõ `chcp 65001` hoặc đặt `$env:PYTHONIOENCODING='utf-8'` trước khi chạy; tệp ghi ra vẫn đúng.

## Luật bắt buộc
1. **Làm hết phần đã chắc rồi mới hỏi phần thiếu.** Chạy bước xem trước (`--khong-gui`, xem-cot) trước, dán kết quả, rồi hỏi người dùng những gì còn thiếu (token Telegram, trang nào đã đổi tiêu đề, ngày đổi, có đặt lịch không).
2. Sau mỗi lệnh, dòng cuối `Bước tiếp:` là lệnh nguyên văn (có đường dẫn đầy đủ) hoặc câu hỏi người dùng. Làm đúng dòng đó. Khi lệnh in CẢNH BÁO, CHẶN, DỪNG, LỖI hoặc THIẾU DỮ LIỆU, `Bước tiếp:` là câu hỏi hoặc lệnh sửa: KHÔNG tự bỏ, tự rút gọn, tự sửa dữ liệu của người dùng để chiều máy. Máy chặn thì hỏi lại người dùng.
3. Mọi con số báo người dùng chép từ khối `=== DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG ===` mà máy in; không tự tính lại, không làm tròn khác. Dán nguyên khối, kể cả dòng `Chưa xác nhận:`.
4. Cuối lượt, nhắc lại mục người dùng chưa xác nhận (ví dụ: Telegram chưa thử với bot thật của họ, tiêu đề mới chưa được họ duyệt, kết luận chưa đủ dữ liệu). Không viết "đúng 100%". Dữ liệu trông lạ (site ít số liệu) không phải lý do dừng giữa chừng: làm hết rồi nêu nhận xét ở cuối.
5. **Token Telegram, `client_secret.json`, `token.json` là bí mật.** Không đọc ra, không in, không ghi vào báo cáo hay nhật ký, không bảo người dùng dán vào cuộc trò chuyện. Hướng dẫn họ tự đặt biến môi trường trong cửa sổ lệnh rồi chạy `luu-telegram` (máy cất vào tệp ngoài thư mục skill).
6. Không đăng nhập Google hộ người dùng; không sửa website của họ (máy chỉ đọc số liệu và thẻ title). Việc đổi tiêu đề trên website là việc của người dùng.
7. Lệnh chạy lâu (kéo dữ liệu thật, lịch): đặt hạn giờ của công cụ chạy lệnh ở mức lớn nhất cho phép, KHÔNG kết thúc lượt trả lời khi lệnh còn chạy nền; bị cắt giữa chừng thì chạy lại đúng lệnh cũ (lệnh chỉ làm tiếp phần chưa xong).
8. Tên site, tên cột, từ khoá, tiêu đề: giữ nguyên chữ người dùng ghi (có dấu, hoa thường), không đổi.
9. **"Tuần này so với tuần trước" thì nói rõ báo cáo so theo 28 ngày.** Báo cáo tuần và bảng so hai kỳ so 28 ngày gần nhất với 28 ngày liền trước, không phải một tuần với một tuần. Lý do: số của một tuần (7 ngày) quá nhỏ và dao động mạnh theo ngày trong tuần, từ khoá hiếm càng không ổn định; 28 ngày gồm đủ bốn tuần nên so công bằng hơn. Khi người dùng hỏi "tuần này so với tuần trước", nói câu đó, đọc dòng `So sánh 28 ngày tới ... so với 28 ngày trước đó` ở đầu khối DÁN để nêu đúng khoảng ngày của hai kỳ, rồi đọc thêm dòng `7 ngày đến ... so với 7 ngày đến ...` nếu máy có in (chỉ in khi site có hai lần kéo 7 ngày cách nhau đúng 7 ngày; số 7 ngày là tổng các dòng từ khoá x trang nên thấp hơn tổng thật). Không có dòng 7 ngày thì nói thẳng là chưa có hai tuần liền nhau, không tự so.
10. **Cảnh báo `ctr lệch` và `THIẾU DỮ LIỆU ... không có lần kéo tuần kết thúc ...` luôn phải đọc cho người dùng**, kể cả khi bạn tóm tắt. Gặp cảnh báo ctr: máy đã tính lại ctr từ click và hiển thị nên số trong báo cáo đúng, nhưng tệp nguồn có thể sai (xem mục Định dạng tệp dữ liệu): hỏi người dùng tệp đó xuất từ đâu. Gặp thiếu lần kéo: hỏi người dùng có kéo hoặc xuất bổ sung tuần đó không; không tự điền số.

## Một site: kéo dữ liệu và phân tích

Hai bước tách bạch:

1. **Kéo dữ liệu** (`SKILL_DIR/scripts/gsc.py`): đăng nhập bằng OAuth của chính bạn, chỉ đọc, ghi ra các tệp CSV.
2. **Phân tích** (`SKILL_DIR/scripts/phan_tich.py`): chạy offline trên CSV, ra báo cáo. Có thể dùng riêng bước này với CSV xuất tay từ Search Console.

Tất cả dùng số liệu thật do Google cung cấp cho website bạn sở hữu, không cần công cụ trả phí nào khác. Cần Python 3.10 trở lên (Mac và Windows) và quyền truy cập website đó trong Search Console (chủ sở hữu hoặc người dùng đầy đủ). Chỉ bước phân tích thì không cần cài thư viện nào.

### Tạo OAuth client (làm một lần, khoảng 10 phút)

Giao diện Google Cloud đổi tên mục khá thường xuyên; nếu mục dưới đây có tên hơi khác, hãy tìm mục tương đương.

1. Vào `https://console.cloud.google.com`, đăng nhập bằng tài khoản Google có quyền trong Search Console.
2. Tạo project mới (menu chọn project ở thanh trên, "New project"), đặt tên tuỳ ý, ví dụ "gsc-cua-toi".
3. Bật API: menu "APIs & Services", chọn "Library", tìm **Google Search Console API**, bấm "Enable".
4. Màn hình đồng ý OAuth ("OAuth consent screen", nay có thể nằm trong "Google Auth platform"):
   - Loại người dùng (User type / Audience): **External**.
   - Điền tên ứng dụng (ví dụ "Phân tích GSC của tôi") và email hỗ trợ là email của bạn.
   - Phạm vi (Scopes / Data access): thêm `https://www.googleapis.com/auth/webmasters.readonly` (chỉ đọc).
   - Người dùng thử (Test users): **thêm chính email của bạn**.
   - Ứng dụng ở trạng thái "Testing" thì token đăng nhập hết hạn sau 7 ngày, phải đăng nhập lại. Muốn bền, bấm "Publish app" để chuyển sang "In production". Ứng dụng của riêng bạn không cần Google xác minh; khi đăng nhập sẽ có cảnh báo "Google hasn't verified this app", chọn Advanced rồi tiếp tục. Chỉ làm vậy với ứng dụng do chính bạn tạo.
5. Tạo thông tin xác thực: "Credentials", "Create credentials", "OAuth client ID", loại ứng dụng **Desktop app**, đặt tên, bấm Create.
6. Bấm "Download JSON", lưu thành `client_secret.json` ở một thư mục **ngoài kho mã** của bạn. Tệp này là bí mật: không đưa lên GitHub, không gửi cho ai.

### Đăng nhập (một lần)

```
python3 SKILL_DIR/scripts/gsc.py dang-nhap --client-secret client_secret.json
```

Trình duyệt mở ra, chọn tài khoản, cho phép quyền chỉ đọc. Token được lưu ở `~/.minhdigital-gsc/token.json` (trên Windows là thư mục cá nhân của bạn, đổi bằng biến `GSC_CONFIG_DIR`). Máy không mở được trình duyệt thì thêm `--khong-mo-trinh-duyet` rồi mở địa chỉ được in ra. Kiểm tra và lấy đúng tên website: `python3 SKILL_DIR/scripts/gsc.py liet-ke`, dùng nguyên văn giá trị cột đầu, ví dụ `sc-domain:example.com` hoặc `https://example.com/`.

### Cách dùng

```
python3 SKILL_DIR/scripts/gsc.py keo --site sc-domain:example.com --ra du-lieu
python3 SKILL_DIR/scripts/phan_tich.py --thu-muc du-lieu --ra bao-cao --top 10
```

Bước `keo` tạo trong thư mục `du-lieu`:

| Tệp | Nội dung |
|---|---|
| `theo-thang.csv` | tối đa 16 tháng, mỗi tháng click, hiển thị, CTR, vị trí |
| `truy-van-trang-90.csv` | 90 ngày, từ khoá x trang |
| `truy-van-90.csv`, `trang-90.csv` | 90 ngày, theo từ khoá và theo trang (để tính hệ số bù từ khoá ẩn) |
| `trang-ky-nay.csv`, `trang-ky-truoc.csv` | hai kỳ 28 ngày liền nhau (để tìm trang tụt) |

Tuỳ chọn của `keo`: `--ngay 90`, `--thang 16` (tối đa), `--loai web|image|...`, `--du-lieu-moi`. Bước `phan_tich` ghi vào `bao-cao/`: `bao-cao.md` (đọc trước), `co-hoi-nhanh.csv`, `sua-tieu-de.csv`, `trang-tut.csv`, `tranh-nhau-tu-khoa.csv`. Chỉnh ngưỡng bằng `--hien-thi-toi-thieu`, `--vi-tri-tu`, `--vi-tri-den`, `--ctr-thap`, `--giam-toi-thieu`, `--ty-le`.

Thử ngay, không cần đăng nhập: `python3 SKILL_DIR/vi-du/tao_du_lieu_mau.py` rồi `python3 SKILL_DIR/scripts/phan_tich.py --thu-muc SKILL_DIR/vi-du/du-lieu-mau --ra bao-cao-thu` (website giả `example.com`; báo cáo mẫu `vi-du/bao-cao-mau.md`).

### Cách báo cáo đọc dữ liệu
- **Cơ hội nhanh**: từ khoá hạng 4 đến 20 có hiển thị đủ lớn. Số click có thể thêm = hiển thị x (CTR top 3 trừ CTR hiện tại). CTR top 3 lấy từ chính website khi đủ dữ liệu; chưa đủ thì dùng giả định mặc định và báo cáo ghi rõ.
- **Sửa tiêu đề và mô tả**: từ khoá đã ở top 10 nhưng CTR dưới 2%.
- **Trang tụt hạng**: click giảm từ 30% trở lên giữa hai kỳ 28 ngày.
- **Hai trang tranh một từ khoá**: chọn một trang gánh, trang kia đổi từ khoá hoặc gộp. Chỉ gộp khi có trang rõ ràng tốt hơn; trước khi xoá hay gộp trang, kiểm bằng mắt lượng click và liên kết đến trang đó.
- **Ước trần traffic**: tổng click có thể thêm nếu mọi cơ hội lên top 3, nhân hệ số bù từ khoá ẩn. Ba kịch bản lấy 6, 15, 30 phần trăm của trần; là giả định xuất phát, chỉnh bằng `--ty-le`.

## Cách tổ chức thư mục dữ liệu cho nhiều site

Mỗi site một thư mục. Mỗi lần kéo nằm trong thư mục con tên là **ngày kết thúc của dữ liệu** (dạng `YYYY-MM-DD`; kéo bằng `gsc.py` thì ngày kết thúc là hôm nay trừ 3 ngày):

```
du-lieu/la-xanh/
    90-ngay/2026-10-04/   6 tệp CSV của một lần `gsc.py keo` (mặc định 90 ngày)
    90-ngay/2026-11-08/
    7-ngay/2026-10-18/    truy-van-trang-90.csv của `gsc.py keo --ngay 7` (tên tệp giữ nguyên, nhưng bên trong là 7 ngày)
```

Người dùng xuất tay từ giao diện Search Console (tệp CSV tiếng Anh hoặc tiếng Việt, dấu phẩy hoặc chấm phẩy) thì để các tệp thẳng trong thư mục site, đặt đúng tên `trang-ky-nay.csv`, `trang-ky-truoc.csv`... Khi đó ngày dữ liệu lấy theo giờ sửa tệp và các lệnh nói rõ điều đó. Tệp xuất tay chỉ có một chiều (trang hoặc từ khoá), không có từ khoá x trang, nên không tìm được cơ hội nhanh và không chọn được trang đổi tiêu đề.

### Định dạng tệp dữ liệu (đọc kỹ khi người dùng tự xuất tệp)

Máy đọc 6 loại tệp CSV (mã hoá UTF-8, có hoặc không có BOM; dấu phân cách dấu phẩy, chấm phẩy hoặc tab đều được; dòng đầu là tên cột). Mỗi loại cần các cột sau (tên chuẩn bên trái, tên tiếng Anh hoặc tiếng Việt thường gặp cũng được nhận, xem `xem-cot`):

| Tệp | Cột bắt buộc | Một dòng là |
|---|---|---|
| `truy-van-trang-90.csv` | `query, page, clicks, impressions, ctr, position` | một cặp từ khoá x trang |
| `truy-van-90.csv` | `query, clicks, impressions, ctr, position` | một từ khoá |
| `trang-90.csv`, `trang-ky-nay.csv`, `trang-ky-truoc.csv` | `page, clicks, impressions, ctr, position` | một trang (ky-nay: 28 ngày gần nhất; ky-truoc: 28 ngày liền trước) |
| `theo-thang.csv` | `thang, clicks, impressions, ctr, position` | một tháng, `thang` dạng `2026-10` |

Đơn vị từng cột (sai đơn vị là sai kết luận):
- `clicks`, `impressions`: số nguyên, tổng trong kỳ của dòng đó (không phải trung bình ngày).
- `ctr`: **PHẦN TRĂM**, tức `2.78` nghĩa là 2,78% (bằng `clicks / impressions x 100`). KHÔNG phải phân số `0.0278`. Giao diện Search Console hay xuất `2.78%` (có dấu %, đọc được); một số công cụ khác xuất `0.0278`: loại này phải nhân 100 trước, hoặc cứ để máy tự tính lại (xem dưới).
- `position`: vị trí trung bình, số thực (`4.3`), 1 là đầu trang.
- `query`, `page`: chữ nguyên văn; `page` là địa chỉ đầy đủ của trang.
- Số dạng `4.075`, `9,4%`, `2.5%` đều đọc được.

**Máy tự đối chiếu cột `ctr` với `clicks` và `impressions` ở MỌI lệnh đọc dữ liệu** (`phan_tich.py`, `bao_cao_tuan.py`, `so_hai_ky_nhieu_site.py`, `tieu_de.py chon` và `cap-nhat`). Dòng nào `ctr` lệch quá 0,1 điểm phần trăm cộng 2% giá trị đúng thì máy tính lại `ctr = clicks / impressions x 100` cho dòng đó và in cảnh báo `cột ctr lệch click/hiển thị ở N/M dòng ... ctr phải là PHẦN TRĂM` (trong khối DÁN, và trong tin Telegram của báo cáo tuần). Số đã tính lại nên kết quả đúng, nhưng vẫn phải báo người dùng để họ sửa tệp nguồn. Làm tròn của Search Console không bị coi là lệch.

Bố cục thư mục (đã nói ở trên): mỗi site một thư mục; `90-ngay/<ngày kết thúc>/` chứa đủ 6 tệp của một lần kéo; `7-ngay/<ngày kết thúc>/` chỉ có `truy-van-trang-90.csv`. Ngày trong tên thư mục là ngày KẾT THÚC của dữ liệu. Báo cáo cần ít nhất `trang-ky-nay.csv` và `trang-ky-truoc.csv`; `truy-van-trang-90.csv` cần thêm nếu muốn cơ hội nhanh hoặc đổi tiêu đề; `theo-thang.csv` chỉ cần cho `--kieu thang`.

Bước xem trước cột (làm trước khi chạy báo cáo với tệp của người dùng):
`python3 SKILL_DIR/scripts/bao_cao_tuan.py xem-cot du-lieu/la-xanh` in mỗi cột của tệp được nhận là gì. Tên cột được nhận sẵn: tiếng Anh (`Top pages`, `Clicks`, `Impressions`, `CTR`, `Position`...) và tiếng Việt thường gặp (`Số lượt nhấp`, `Tỷ lệ nhấp (CTR)`, `Vị trí`...). Tên quy ước là danh sách đoán, chưa phải mọi giao diện đã kiểm. Cột lạ thì máy DỪNG và nêu đúng tên cột đó (không bỏ qua lặng lẽ): hỏi người dùng cột đó là gì rồi thêm `--cot "clicks=Lượt bấm"` (tên chuẩn: `query, page, clicks, impressions, ctr, position, thang`), hoặc nếu họ nói bỏ được thì `--bo-qua-cot "Quốc gia"`. Cấu hình tệp JSON có trường `cot` và `bo_qua_cot` (chung hoặc riêng từng site). Số dạng `4.075`, `9,4%`, `2.5%` đều đọc được; dòng số hỏng bị bỏ và được báo (nếu quá 20% dòng hỏng thì dừng).

## P1. Báo cáo hằng tuần, gửi Telegram, đặt lịch

Khi nào dùng: người dùng muốn nhận bản tóm tắt Search Console của một hoặc nhiều site mỗi tuần.

1. Hỏi (nếu chưa biết): tên hiển thị của từng site, tên site trong Search Console (đúng như `liet-ke`), thư mục dữ liệu của từng site, có muốn tự kéo dữ liệu mới trước khi làm báo cáo không (cần đã đăng nhập OAuth), có gửi Telegram không.
2. **Người chỉ có thư mục CSV (chưa nối Search Console) hoặc đã có sẵn các thư mục site**: tạo cấu hình bằng một lệnh, KHÔNG tự viết JSON và KHÔNG bỏ qua bước xem cột: `python3 SKILL_DIR/scripts/bao_cao_tuan.py tao-cau-hinh du-lieu --khong-telegram` (thêm `--cau-hinh <tệp>` nếu muốn đặt chỗ khác; mặc định tạo `du-lieu/cau-hinh.json`). Máy dò mọi thư mục con là một site (có `90-ngay/` hoặc `7-ngay/` hoặc các tệp CSV đúng tên), lấy tên thư mục làm tên site, để trống trường `site` (báo cáo chạy từ tệp có sẵn, không kéo từ Search Console), rồi in từng site: số lần kéo, ngày mới nhất, số tệp nhận được và CỘT LẠ nếu có (mã thoát 1 khi có cột lạ: hỏi người dùng rồi thêm `--cot` hoặc `--bo-qua-cot` và tạo lại với `--ghi-de`). Đã có cấu hình thì không ghi đè. Tên hiển thị muốn đẹp hơn thì sửa trường `ten` trong JSON. Có kết nối Search Console thì dùng cách dưới:
   Lưu cấu hình (một lần), mỗi site một `--site "Tên hiển thị|tên site trong Search Console|thư mục dữ liệu"` (thêm trường thứ tư là tệp bảng theo dõi tiêu đề nếu có):
   `python3 SKILL_DIR/scripts/bao_cao_tuan.py luu cau-hinh.json --site "Cửa hàng A|sc-domain:cua-hang-a.example|du-lieu/cua-hang-a" --site "Quán B|https://quan-b.example/|du-lieu/quan-b" --keo-truoc`
   Bỏ `--keo-truoc` nếu chỉ làm từ dữ liệu có sẵn; thêm `--khong-telegram` nếu không gửi. Tệp JSON sửa tay được; đường dẫn tương đối tính từ thư mục chứa tệp JSON.
3. Xem trước, không gửi gì: `python3 SKILL_DIR/scripts/bao_cao_tuan.py chay cau-hinh.json --khong-gui`. Máy ghi `ket-qua/bao-cao-tuan-<ngày>.md` (đầy đủ) và `.csv` (mỗi site một dòng), in khối DÁN NGUYÊN KHỐI. Đầu khối có dòng `So sánh 28 ngày tới <ngày> so với 28 ngày trước đó (không phải tuần với tuần)` kèm khoảng ngày của hai kỳ (cũng ở đầu tệp `.md` và đầu tin Telegram). Mỗi site: 28 ngày so với 28 ngày trước (click, hiển thị, CTR, vị trí), dòng `7 ngày đến ... so với 7 ngày đến ...` khi site có hai lần kéo 7 ngày cách nhau đúng 7 ngày (nếu không có thì không in, máy không đoán), trang tụt và tăng mạnh (đổi từ 10 click và từ 30% trở lên), cơ hội nhanh, xu hướng click qua các lần kéo gần nhất, ngày dữ liệu (ghi "CŨ" nếu cũ hơn 10 ngày so với ngày chạy). Site thiếu tệp một kỳ hoặc kỳ toàn số 0 thì ghi `THIẾU DỮ LIỆU: kỳ trước...` và vẫn nằm trong báo cáo. **Site mất một lần kéo hằng tuần** (hai lần kéo liền nhau cách nhau quá 10 ngày, hoặc ít nhất một nửa số site khác có lần kéo ở ngày đó mà site này không có trong vòng 3 ngày) thì mỗi tuần mất ghi một dòng `THIẾU DỮ LIỆU: <site> không có lần kéo tuần kết thúc <ngày>` ở khối DÁN, tệp `.md`, `.csv` và cả tin Telegram rút gọn (chỉ xét 28 ngày gần nhất tính từ lần kéo mới nhất của cả cấu hình; site mới thêm không bị đòi dữ liệu trước ngày nó có lần kéo đầu; các site trong một cấu hình nên kéo cùng ngày trong tuần, lệch hơn 3 ngày bị coi là khác tuần); site không có dữ liệu hoặc cột lạ ghi `LỖI`, các site khác vẫn chạy. Mã thoát 1 khi có site lỗi hoặc Telegram chưa gửi được; thiếu một kỳ chỉ là cảnh báo (mã 0).
4. Telegram. Người dùng tự tạo bot bằng @BotFather trên Telegram và thêm bot vào nhóm nhận tin (cách lấy mã nhóm: nhắn một tin vào nhóm rồi mở địa chỉ `getUpdates` của bot trong trình duyệt; phần này chưa thử với Telegram thật). KHÔNG bảo họ dán token vào cuộc trò chuyện. Bảo họ đặt biến trong cửa sổ lệnh của chính họ (Mac: `export TELEGRAM_BOT_TOKEN=...` và `export TELEGRAM_CHAT_ID=...`; PowerShell: `$env:TELEGRAM_BOT_TOKEN='...'`), rồi gõ `python3 SKILL_DIR/scripts/bao_cao_tuan.py luu-telegram`: máy cất cả hai vào `telegram.json` trong thư mục cấu hình (mặc định `~/.minhdigital-gsc`, ngoài thư mục skill, Mac đặt quyền chỉ chủ đọc được). Rồi `python3 SKILL_DIR/scripts/bao_cao_tuan.py thu-telegram` gửi một tin thử. Thứ tự tìm token: biến môi trường, rồi tệp.
5. Gửi thật: `python3 SKILL_DIR/scripts/bao_cao_tuan.py chay cau-hinh.json`. Một tin, tối đa 3.800 ký tự (Telegram cho 4.096); dài hơn thì máy rút gọn theo bậc, đặt site có vấn đề lên trước và ghi rõ đã bỏ bao nhiêu site. Lỗi tạm (mất mạng, 429, 5xx) thử lại tối đa 3 lần; lỗi 4xx không thử lại. Chạy lại cùng tuần (tuần tính từ Chủ Nhật) không gửi trùng; thêm `--gui-lai` để gửi nữa. Gửi lỗi thì không ghi "đã gửi": chạy lại đúng lệnh cũ là gửi phần chưa gửi. Token được che trong mọi thông báo lỗi.
6. Đặt lịch hằng tuần (mặc định CHỈ IN việc sẽ làm): `python3 SKILL_DIR/scripts/bao_cao_tuan.py dat-lich cau-hinh.json --thu cn --gio 08:00`. `--thu` nhận đúng một trong: `t2` (Thứ Hai), `t3` (Thứ Ba), `t4` (Thứ Tư), `t5` (Thứ Năm), `t6` (Thứ Sáu), `t7` (Thứ Bảy), `cn` (Chủ Nhật); viết hoa cũng được, gõ sai thì máy in lại danh sách này và dừng. `--gio` dạng `HH:MM` (24 giờ). Cho người dùng xem bản in, được đồng ý rồi mới thêm `--xac-nhan`. Bản in nêu trình Python lịch sẽ dùng, thư mục cấu hình, nhắc máy phải bật và đã đăng nhập vào giờ đó, CẢNH BÁO nếu cấu hình nằm trong thư mục tạm (gặp thì chuyển sang thư mục thường như Documents rồi đặt lại), và CHẶN nếu chưa có token trong tệp `telegram.json` (lịch chạy nền không nhận biến môi trường của cửa sổ đang gõ): gặp CHẶN thì hỏi người dùng rồi chạy `luu-telegram`. Mac dùng launchd (nhãn `com.phantichgsc.<tên>`, tệp trong `~/Library/LaunchAgents`), Windows dùng Task Scheduler (tên `phan-tich-gsc-<tên>`, kèm tệp `.cmd` trong `nhat-ky-lich/`). Xem lịch: `... ds-lich`. Gỡ: `... go-lich --ten <tên>` (in trước), thêm `--xac-nhan` để gỡ thật, rồi chạy `ds-lich` xác nhận đã hết. Lịch không chứa token. Đường dẫn tệp `.cmd` tối đa 261 ký tự trên Windows.
7. Kéo trước bằng OAuth (`--keo-truoc`): chỉ khi có `token.json`; mỗi lần kéo ghi vào `90-ngay/<ngày>/` (và `7-ngay/<ngày>/` nếu site có bảng theo dõi tiêu đề), bị cắt giữa chừng thì không để lại thư mục dở. Kéo lỗi thì báo cáo vẫn chạy bằng dữ liệu cũ và nói rõ. Phần kéo thật dùng đúng `gsc.py` ở mục trên, chưa thử lại với tài khoản Google thật.

## P2. So hai kỳ nhiều site

Khi nào dùng: người dùng có nhiều site và muốn một bảng "kỳ này so với kỳ trước", mỗi site một dòng. Dùng chung tệp cấu hình của P1.
`python3 SKILL_DIR/scripts/so_hai_ky_nhieu_site.py chay cau-hinh.json --ra so-sanh`
- Mặc định `--kieu 28-ngay`: lần kéo mới nhất của mỗi site, 28 ngày gần nhất so với 28 ngày liền trước (từ `trang-ky-nay.csv` và `trang-ky-truoc.csv`). Có khoảng ngày cụ thể của hai kỳ. `--kieu thang`: hai tháng nguyên vẹn gần nhất trong `theo-thang.csv` (tháng cuối chưa đủ ngày thì bỏ và ghi rõ), chỉ có số tổng.
- Ra `so-hai-ky-<kiểu>-<ngày>.md`, `.csv` (một dòng mỗi site: click, hiển thị, CTR, vị trí của hai kỳ, % đổi) và `thay-doi-lon-<kiểu>-<ngày>.csv` (trang đổi từ 10 click và từ 30% trở lên, trang mới hoặc mất hẳn tính theo số click). Dán khối DÁN NGUYÊN KHỐI.
- Site thiếu dữ liệu một kỳ: dòng của site ghi `THIẾU DỮ LIỆU` kèm kỳ nào thiếu (không có tệp, tệp rỗng hoặc toàn số 0), mã thoát vẫn 0. Site không có lần kéo nào hoặc cột lạ: `KHÔNG CÓ DỮ LIỆU` hoặc `LỖI CỘT`, mã thoát 1. Site mất một lần kéo hằng tuần cũng được ghi `THIẾU DỮ LIỆU: <site> không có lần kéo tuần kết thúc <ngày>` (khối DÁN, md, ghi chú trong csv; cả hai kiểu 28 ngày và tháng) theo cùng luật như P1; phép so hai kỳ của lần kéo mới nhất vẫn đúng, chỉ đường xu hướng thiếu một điểm. Mọi site luôn có mặt trong kết quả. Gặp THIẾU hoặc LỖI thì hỏi người dùng có muốn kéo hoặc xuất bổ sung không; các site còn lại vẫn so được.

## P3. Gợi ý viết lại tiêu đề và bảng theo dõi 4 tuần

Khi nào dùng: người dùng muốn tăng click cho trang đã ở top 10 nhưng ít người bấm. Phân công: **máy chọn trang, lấy tiêu đề cũ, kiểm độ dài và từ khoá, lập và cập nhật bảng theo dõi. Trợ lý AI (bạn) viết câu chữ tiêu đề mới.** Máy không tự viết gì.
1. Chọn trang (cần `truy-van-trang-90.csv`, tức là lần kéo bằng `gsc.py`):
   `python3 SKILL_DIR/scripts/tieu_de.py chon du-lieu/la-xanh/90-ngay/2026-10-04 --ra de-xuat`
   Luật chọn ghi trong đầu ra: vị trí không quá 10,49, hiển thị từ 100 trong 90 ngày, CTR dưới 60% CTR kỳ vọng của ĐÚNG vị trí trung bình của dòng đó, gộp theo trang, xếp theo số click có thể thêm (ước lượng nếu CTR đạt mốc kỳ vọng, không phải dự báo). **Mốc CTR kỳ vọng tính theo TỪNG vị trí** (1, 2, 3 ... 10; vị trí lẻ như 3,4 được nội suy giữa hai mốc liền nhau), không gộp "1 đến 3": vị trí 3 mà CTR 9 đến 10% là bình thường nên không bị chọn. Mỗi vị trí dùng số đo của chính site khi có từ 20 dòng từ khoá x trang và 2.000 hiển thị ở vị trí đó; chưa đủ thì dùng mốc ước lệ trong `ctr-ky-vong.json` (cạnh `SKILL.md`, sửa được, hoặc `--muc-ctr <tệp>`). Mốc ước lệ chỉ để xếp thứ tự, KHÔNG phải số của Google; đầu ra in từng vị trí dùng số đo hay mốc ước lệ và, với vị trí chưa đủ, cần gì thì đủ cùng số dòng và hiển thị hiện có. Nói đúng như vậy với người dùng, đừng gọi mốc ước lệ là "CTR trung bình của site". Ra `de-xuat/de-xuat-tieu-de.csv`: mỗi trang một dòng với từ khoá chính, số liệu của cặp từ khoá x trang đó, cột `tieu_de_cu`, `tieu_de_moi` (để trống), `nguoi_viet`. Đã có tệp thì không ghi đè (thêm `--ghi-de` nếu muốn chọn lại). Chạy lại với thư mục site (không chỉ một lần kéo) thì lấy lần kéo mới nhất.
2. Lấy tiêu đề hiện tại: `python3 SKILL_DIR/scripts/tieu_de.py lay-tieu-de de-xuat/de-xuat-tieu-de.csv`. Máy mở từng trang (chỉ http hoặc https, nghỉ 1 giây giữa hai trang, tối đa 50) và đọc thẻ `<title>`. Trang không lấy được (404, không có thẻ, tiêu đề do JavaScript tạo) thì ghi lý do vào `ghi_chu`. **ĐỪNG dừng lại hỏi ngay**: VẪN làm tiếp bước 3 và 4 (viết tiêu đề mới, chạy `kiem`; máy sẽ ghi `chưa kiểm khác tiêu đề cũ` cho dòng thiếu), rồi hỏi người dùng tiêu đề hiện tại của các dòng còn thiếu trong cùng một lượt hỏi cuối (cùng các câu cần xác nhận khác). **CẤM tự điền tiêu đề cũ "giả định" hay đoán** vào cột `tieu_de_cu`; chỉ điền khi người dùng đưa. Nên mở từng trang đọc nội dung thật trước khi viết, để tiêu đề đúng với nội dung.
3. **Bạn viết cột `tieu_de_moi`** cho từng dòng và để nguyên cột `nguoi_viet` là `trợ lý AI` (ghi rõ ai viết). Luật: chứa nguyên cụm từ khoá chính, từ 20 đến 60 ký tự (con số ước chừng: Google cắt theo độ rộng chữ, không theo số ký tự), khác tiêu đề cũ, mỗi trang một tiêu đề riêng, giữ tên thương hiệu ở cuối nếu tiêu đề cũ có, đúng với nội dung trang, không nhồi từ khoá, không hứa điều trang không có.
4. Kiểm: `python3 SKILL_DIR/scripts/tieu_de.py kiem de-xuat/de-xuat-tieu-de.csv`. Máy báo từng dòng ĐẠT, ĐẠT có lưu ý (đủ từ khoá nhưng khác thứ tự), CẦN SỬA (quá dài, quá ngắn, thiếu từ khoá, giống tiêu đề cũ, trùng dòng khác) hoặc CHƯA CÓ. Mã thoát 1 khi còn dòng chưa đạt: sửa rồi chạy lại, tối đa 3 vòng, còn vướng thì hỏi người dùng. Dán khối cho người dùng DUYỆT. Máy chỉ kiểm độ dài và từ khoá, không đánh giá tiêu đề hay hay dở. Dòng nào chưa có `tieu_de_cu` thì máy KHÔNG kiểm được "khác tiêu đề cũ": dòng đó in `chưa kiểm khác tiêu đề cũ (chưa có tiêu đề cũ: chạy lay-tieu-de hoặc hỏi người dùng)` và dòng `TỔNG` ghi rõ có bao nhiêu trang chưa kiểm được điều này. Gặp vậy thì chạy `lay-tieu-de` hoặc hỏi người dùng tiêu đề hiện tại (trong lượt hỏi cuối), điền `tieu_de_cu` rồi kiểm lại; không báo người dùng là "đã khác tiêu đề cũ".
   **Dò lời hứa (máy làm được phần chắc, không hiểu nội dung trang).** `kiem` so tiêu đề mới với tiêu đề cũ và các truy vấn của trang (cột `cac_truy_van`, 15 truy vấn nhiều hiển thị nhất). Cụm nào của tiêu đề mới thuộc danh sách lời hứa trong `loi-hua.json` (giao hàng, giao tận nơi, trong ngày, miễn phí, giảm giá, giá rẻ, bảo hành, trả góp, chính hãng, số 1, tốt nhất, 24/7, đặc sản...; cộng con số cụ thể như 100%, 12 tháng, và cụm `tại <Tên Riêng viết hoa hoặc số nhà>`, còn `tại nhà`, `tại chỗ`, `tại sao` thì không bắt; sửa danh sách được, hoặc `--loi-hua <tệp>`) mà tiêu đề cũ lẫn truy vấn không có, thì dòng đó ghi `CẦN NGƯỜI DÙNG XÁC NHẬN: tiêu đề hứa '<cụm>', máy không thấy trong tiêu đề cũ hay truy vấn; chỉ dùng nếu trang thật có điều này`, và dòng `TỔNG` đếm số tiêu đề cần xác nhận. Máy còn liệt kê "cụm mới" của từng dòng. Lời hứa mà truy vấn người tìm có nhưng tiêu đề cũ không có (hoặc chưa có tiêu đề cũ) thì máy in riêng dòng `lời hứa lấy theo truy vấn: '<cụm>'`: người tìm có gõ không có nghĩa là trang đáp ứng, người dùng tự xem. **Bạn phải chuyển NGUYÊN danh sách các dòng cần xác nhận và các dòng `lời hứa lấy theo truy vấn` cho người dùng** (kể cả khi dòng vẫn ĐẠT), không tự coi là đạt, không tự quyết giữ hay bỏ lời hứa; viết tiêu đề mới thì đừng tự thêm lời hứa mà trang chưa có trong dữ liệu. Nói rõ với người dùng đây là dò theo danh sách cụm: danh sách có thể thiếu, cụm bị báo có thể vô hại.
5. Người dùng tự đổi tiêu đề trên website của họ. Đổi xong, HỎI họ trang nào đã đổi và ngày đổi (không đoán), rồi:
   `python3 SKILL_DIR/scripts/tieu_de.py bat-dau theo-doi-tieu-de.csv --tu de-xuat/de-xuat-tieu-de.csv --ngay-doi 2026-10-11 --tat-ca`
   (hoặc `--trang <địa chỉ>` lặp cho từng trang đã đổi). Máy kiểm lại tiêu đề, chặn nếu dòng chưa đạt, ngày đổi ở tương lai, hoặc số liệu "trước" kết thúc sau ngày đổi. Bảng `theo-doi-tieu-de.csv` (và bản `.md` đọc dễ) có: tiêu đề cũ, tiêu đề mới, người viết, ngày đổi, số liệu trước (hiển thị, click, CTR, vị trí; tính trên 90 ngày), và 4 tuần sau (mỗi tuần 7 ngày: hiển thị, click, CTR, vị trí), kết luận. Chạy lại không nhân đôi dòng.
6. Mỗi tuần kéo thêm dữ liệu 7 ngày của site vào `7-ngay/<ngày kết thúc>/` (ngày kết thúc = hôm nay trừ 3): `python3 SKILL_DIR/scripts/gsc.py keo --site <tên site> --ngay 7 --ra du-lieu/la-xanh/7-ngay/2026-10-18` (hoặc để báo cáo tuần tự kéo khi đã đặt `--keo-truoc` và site có tệp theo dõi), rồi cập nhật:
   `python3 SKILL_DIR/scripts/tieu_de.py cap-nhat theo-doi-tieu-de.csv --thu-muc-tuan du-lieu/la-xanh`
   Tuần k nhận tệp có ngày kết thúc từ (ngày đổi + 7k) đến (ngày đổi + 7k + 2); tệp lệch hơn thì không nhận, tuần đó để trống (không điền số 0). Cập nhật nhiều lần cho cùng kết quả.
7. Kết luận chỉ đưa ra khi đủ 4 tuần và mỗi bên (trước, sau) có ít nhất 200 lượt hiển thị (chỉnh bằng `--toi-thieu-hien-thi`). Khi đó so CTR trước với CTR sau bằng kiểm định hai tỉ lệ (ngưỡng khoảng 95%): `CTR tăng rõ`, `CTR giảm rõ` hoặc `chưa thấy khác biệt rõ`; nếu vị trí đổi từ 1,5 bậc trở lên thì ghi thêm rằng CTR đổi có thể do vị trí. Chưa đủ thì ghi `chưa đủ dữ liệu` kèm lý do (mới có k/4 tuần, hiển thị quá ít, chưa có tệp nào) và KHÔNG kết luận; số tạm chỉ để tham khảo. Báo người dùng đúng như vậy, không nói "tiêu đề mới hiệu quả" khi máy chưa kết luận. Kể cả khi kết luận, nhắc: so trước và sau không chứng minh nguyên nhân (mùa vụ, đối thủ, Google tự đổi tiêu đề hiển thị).
8. Báo cáo tuần (P1) có thêm một dòng tóm bảng theo dõi nếu site khai tệp theo dõi.

## Bộ kiểm của skill
`python3 SKILL_DIR/kiem/kiem.py` chạy thật mọi tính năng trên dữ liệu giả trong `vi-du/` với máy chủ Telegram giả và website giả chạy trên chính máy này (không gọi Google, không gửi tin thật), in ĐẠT, CHƯA ĐẠT hoặc BỎ QUA từng mã. Thêm `--lich-that` để thử tạo, kích chạy rồi gỡ một lịch thật (chỉ khi người dùng đồng ý; trên Windows thêm `--thu-muc-thu <thư mục thường>` để không ghi thẳng vào thư mục cá nhân). Máy mới dùng, chạy bộ kiểm một lần để biết máy đủ điều kiện.

## Cài đặt
- Python 3.10 trở lên. Mac gõ `python3`, Windows gõ `python` hoặc `py -3` (máy có hai bản Python thì dùng `py -3` hoặc đường dẫn đầy đủ).
- Phần phân tích, báo cáo tuần, so hai kỳ, tiêu đề, Telegram và lịch chỉ dùng thư viện chuẩn. Phần kéo dữ liệu qua OAuth cần `google-api-python-client` và `google-auth-oauthlib`: cài bằng `pip install -r yeu-cau.txt` (hoặc `pip install google-api-python-client google-auth-oauthlib`).
- Mac: nếu Python không cho cài gói thẳng (báo "externally-managed-environment"), tạo môi trường riêng `python3 -m venv ~/skill-venv` rồi cài `yeu-cau.txt` vào đó bằng `~/skill-venv/bin/pip install -r yeu-cau.txt`. Khi đó MỌI lệnh trong tài liệu này chạy bằng `~/skill-venv/bin/python` thay cho `python3`. `~/skill-venv` có sẵn từ skill khác thì vẫn phải cài thêm gói của skill này vào đó. Lệnh `dat-lich` ghi vào lịch đúng trình Python đang chạy nó (`sys.executable`), nên phải gõ `dat-lich` bằng đúng trình Python đó.
- Các lệnh trong skill không sinh thư mục `__pycache__`.

## Giới hạn
- Search Console chỉ giữ 16 tháng dữ liệu, chậm vài ngày, và giấu một phần từ khoá hiếm. Vị trí trung bình chỉ là ước lượng. Số "thêm click nếu lên top 3" là trần lý thuyết, không phải dự báo.
- `truy-van-trang-90.csv` có thể bị cắt ở 100.000 dòng (chỉnh bằng `--toi-da-dong` của `gsc.py keo`).
- Bảng theo dõi tiêu đề so CTR của một cặp từ khoá x trang; số hiển thị theo tuần của một cặp có thể nhỏ, nên máy đòi tối thiểu 200 lượt mỗi bên mới kết luận.
- `lay-tieu-de` chỉ đọc thẻ title trong HTML trả về, không chạy JavaScript.

## Lưu ý
- Chỉ đọc: quyền xin là `webmasters.readonly`, không sửa được gì trong Search Console. `client_secret.json`, `token.json` và `telegram.json` là thông tin đăng nhập: không đưa lên GitHub, không gửi cho ai; lỡ lộ thì xoá client và tạo lại (Google), hoặc đổi token bot bằng @BotFather (Telegram).
- Chỉ phân tích website bạn sở hữu hoặc được chủ sở hữu cho phép.
- Đã thử (bộ kiểm `kiem/kiem.py`, mã L1 đến L3, P1, P1C, P1T, P1R, P1G, P1K, P1S, P1D, P1L, P1X, P1H, P1N, P1Q, P2, P2E, P3, P3V, P3F, P3K, P3H, P3B, P3T, P3N, P3P, E1 đến E13, H1) trên cả Mac và Windows, bằng CSV giả, máy chủ Telegram giả, website giả và một `gsc.py` giả (chỉ để kiểm logic kéo trước) chạy trên máy: báo cáo nhiều site, đọc cột tiếng Anh và tiếng Việt, gửi tin và thử lại, che token, rút gọn tin dài, đặt lịch thật rồi kích chạy và gỡ sạch, so hai kỳ, site thiếu dữ liệu, ctr dạng phân số (đối chiếu và tính lại), tuần kéo bị mất, dòng so 7 ngày, chọn trang (mốc CTR theo từng vị trí), lấy tiêu đề, kiểm tiêu đề (có dò lời hứa), tạo cấu hình từ thư mục số liệu, bảng theo dõi 4 tuần, chạy song song, và việc phép kiểm có bắt được bản lỗi.
- CHƯA thử: phần kéo dữ liệu thật qua OAuth với tài khoản Google (chỉ thử bằng đối tượng giả lập); gửi tin tới Telegram thật bằng bot của bạn; cột xuất tay từ giao diện Search Console thật (tên cột tiếng Việt và tiếng Anh là danh sách đoán, đã thử với tệp tự dựng); đọc thẻ title của website thật; lịch chạy khi máy tắt, đang khoá hoặc chưa đăng nhập; số site hơn vài chục, dữ liệu hơn vài chục nghìn dòng.
