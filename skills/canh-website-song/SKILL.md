---
name: canh-website-song
description: "Canh website còn sống. Cứ 5 phút kiểm vài trang quan trọng như khách thật (mã 200, không quá chậm, có đúng chữ cần có), hỏng hai lần liền mới báo Telegram, sống lại báo một tin. Canh được nhiều site trong một tệp cấu hình (mỗi site trạng thái riêng, site hỏng không làm chậm hay che site khác), có trang trạng thái HTML tự cập nhật xem được trên điện thoại, báo trước khi chứng chỉ SSL và tên miền sắp hết hạn, báo thêm qua email (SMTP của bạn), token và mật khẩu để trong tệp bí mật, đặt lịch chạy nền trên Mac và Windows bằng một lệnh. Dùng khi người dùng nói: canh giúp tôi website, canh nhiều website một lúc, web sập thì báo tôi, báo Telegram hoặc email khi web hỏng, theo dõi web còn sống không, trang tình trạng website, báo khi SSL sắp hết hạn, báo khi tên miền sắp hết hạn, đặt lịch canh web 5 phút một lần."
---

# Canh website còn sống

Skill gồm `scripts/canh_web.py` (một nhóm URL, báo Telegram) và `scripts/canh_nhieu.py` (nhiều site, trang trạng thái, hạn SSL và tên miền, email, đặt lịch). Chỉ dùng thư viện chuẩn của Python 3.10 trở lên, không cần cài thêm gói nào.

`SKILL_DIR` là thư mục chứa tệp SKILL.md này. Nơi cài mặc định chỉ là mặc định: Mac `~/.claude/skills/canh-website-song`, Windows `%USERPROFILE%\.claude\skills\canh-website-song`, nhưng skill cũng có thể nằm trong `.claude/skills` của một thư mục dự án. Lấy đường dẫn thật từ danh sách skill của bạn, đừng đoán. Mac gõ `python3`, Windows gõ `python` (hoặc `py -3`). Sau mỗi lệnh, máy in dòng `Bước tiếp:` kèm lệnh đầy đủ có đường dẫn thật: chép đúng dòng đó.

## Luật bắt buộc

1. Làm hết phần đã chắc, rồi mới hỏi phần còn thiếu. Dữ liệu trông lạ (site thử, ít trang) không phải lý do dừng giữa chừng.
2. Token Telegram và mật khẩu SMTP là bí mật. KHÔNG xin người dùng gõ hay dán chúng vào khung chat. Dùng lệnh `bi-mat` để tạo tệp rồi bảo người dùng TỰ mở tệp và dán. Không in, không ghi chúng vào cấu hình, nhật ký hay báo cáo. Không đưa chúng vào tham số lệnh.
3. Mọi con số báo cho người dùng chép từ khối `DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG` do máy in, không tự tính lại.
4. Máy chặn hoặc cảnh báo thì hỏi lại người dùng. KHÔNG tự bỏ site, tự bớt trang, tự đổi chữ cần có, tự nới hạn giờ để máy báo "sống". Site hỏng là thông tin thật cần báo, không phải lỗi của skill.
5. Chỉ canh website của người dùng hoặc website họ được phép theo dõi.
6. Báo cáo cuối lượt nhắc lại mọi dòng `Chưa xác nhận` và `CẢNH BÁO` trong khối. Khối nói "chưa gửi được cho ai: chưa cấu hình kênh báo" thì phải nói thẳng với người dùng là CHƯA AI NHẬN TIN, rồi hướng dẫn làm kênh báo (bước 4). Chưa thử Telegram hoặc email thật tới tay người dùng thì nói "chưa xác nhận đã nhận tin". Không viết "đúng 100%", không nói "đã canh xong" khi chưa đặt lịch.
7. Lệnh `chay` có thể mất tới `han_tong_giay` (mặc định 180 giây) khi nhiều site hỏng: đặt hạn giờ của công cụ chạy lệnh lớn hơn (ít nhất 300 giây), đừng kết thúc lượt khi lệnh còn chạy nền. Bị cắt thì chạy lại ĐÚNG lệnh cũ: lệnh an toàn khi chạy lại, trạng thái chỉ ghi lúc cuối nên không để dở nửa chừng.

## Cách nó quyết định "hỏng"

Một trang hỏng khi: không trả mã 200, hoặc chậm quá `han_giay` (mặc định 20 giây), hoặc thiếu chữ cần có (ví dụ tên cửa hàng, để bắt trang trắng hoặc trang lỗi giả mã 200). Trang hỏng lần đầu thì chờ `cho_lan_2_giay` (mặc định 20 giây) rồi kiểm lại đúng trang đó, NGAY TRONG CÙNG MỘT LẦN CHẠY LỆNH. Vẫn hỏng mới tính là hỏng và mới báo. Vì vậy ngay lần `chay` đầu tiên, trang hỏng hai lần cách nhau 20 giây đã được báo "CÓ THỂ ĐANG SẬP"; đó là đúng luật, không phải báo sớm. Khi giải thích cho người dùng: "máy đã kiểm hai lần cách nhau 20 giây, cả hai đều hỏng". Một tin cho mỗi sự cố, nhắc lại sau `nhac_lai_phut` (mặc định 60) nếu vẫn hỏng, sống lại thì đúng một tin kèm số phút. Mỗi site có trạng thái riêng.

## Quy trình đầy đủ

1. Hỏi người dùng: các site nào cần canh; mỗi site 3 trang (trang chủ, một trang danh mục, một trang tạo ra tiền) kèm chữ phải có (ví dụ tên cửa hàng); có muốn canh hạn tên miền không (cần tên miền); báo qua Telegram, email hay cả hai. Chưa có câu trả lời thì làm bước 2 với site mẫu rồi hỏi.
2. Tạo cấu hình mẫu rồi sửa theo câu trả lời:
   `python3 SKILL_DIR/scripts/canh_nhieu.py mau --ra "<thư mục của người dùng>/canh-website/cau-hinh.json"`
   Đặt cấu hình trong thư mục thường của người dùng (ví dụ Documents), KHÔNG đặt trong thư mục tạm (`/tmp`, `%TEMP%`): lịch sẽ không chạy. Khoá bắt đầu bằng dấu gạch dưới là ghi chú.
3. Soát cấu hình (chưa kiểm site nào): `python3 SKILL_DIR/scripts/canh_nhieu.py xem "<tệp cấu hình>"`. Sai khoá nào thì lệnh dừng, nêu đúng khoá đó, mã thoát 2: sửa tệp, chạy lại.
4. Kênh báo (làm một hoặc cả hai):
   - Telegram: người dùng mở Telegram, tìm `@BotFather`, gõ `/newbot`, đặt tên. BotFather trả một chuỗi dạng `123456789:AAxxxxxxxx` (đó là token). Người dùng bấm Start với bot, gõ một tin bất kỳ, rồi mở `https://api.telegram.org/bot<TOKEN>/getUpdates` trong trình duyệt của họ, tìm `"chat":{"id":...}` (chat id; nhóm thì thường là số âm). Hướng dẫn này không nhờ người dùng đưa token cho bạn.
   - Email: khai khối `email` trong cấu hình (đổi tên khoá `_email_mau` trong tệp mẫu thành `email`): `may_chu`, `cong` (587 với `starttls`, 465 với `ssl`), `bao_mat` (`starttls`, `ssl` hoặc `khong`), `tai_khoan`, `tu`, `den`, `mat_khau_env` (TÊN biến chứa mật khẩu, không phải mật khẩu).
   - Tạo tệp bí mật: `python3 SKILL_DIR/scripts/canh_nhieu.py bi-mat --tep "~/.canh-website-song/bi-mat.env" --cau-hinh "<tệp cấu hình>"`. Người dùng tự mở tệp, điền `TELEGRAM_BOT_TOKEN=`, `TELEGRAM_CHAT_ID=` và (nếu dùng email) `CANH_SMTP_MAT_KHAU=`, lưu lại. Cấu hình trỏ tới tệp này bằng khoá `tep_bi_mat`. Biến môi trường cùng tên vẫn dùng được và được ưu tiên, nhưng lịch chạy nền KHÔNG thấy biến môi trường của cửa sổ đang mở: muốn lịch gửi được tin thì khoá phải nằm trong tệp bí mật.
   - Chạy lại `xem`: dòng Telegram và Email phải báo "có đủ".
5. Gửi tin thử: `python3 SKILL_DIR/scripts/canh_nhieu.py thu "<tệp cấu hình>"`. Tin có chữ `[THU]`, web không sập. Hỏi người dùng đã thấy tin chưa. Chưa thấy thì dòng LỖI nói lý do (token sai, chưa bấm Start, sai mật khẩu SMTP).
6. Kiểm thật: `python3 SKILL_DIR/scripts/canh_nhieu.py chay "<tệp cấu hình>"`. Dán nguyên khối `DÁN NGUYÊN KHỐI NÀY CHO NGƯỜI DÙNG`. Mã thoát: 0 mọi site sống, 1 có site hỏng, 2 cấu hình sai, 3 có tin báo chưa gửi được (lần chạy sau tự thử lại), 5 lần chạy khác giữ khoá quá lâu. Thêm `--khong-gui` thì tin chỉ in ra màn hình, không gửi và không đánh dấu đã báo (dùng để xem thử). Địa chỉ có chữ có dấu tiếng Việt (đường dẫn, tên miền có dấu) được máy tự mã hoá trước khi gọi. Site hỏng thì báo người dùng site nào và vì sao; không sửa cấu hình để che.
7. Đặt lịch (mục "Lịch chạy nền" dưới đây): luôn xem trước, cho người dùng xem bản in, được đồng ý mới thêm `--xac-nhan`.

## P1 và P2. Nhiều site, mỗi site một trạng thái

Cấu hình (`cau-hinh.json`) có khối `sites`; mỗi site có `ten` (duy nhất), `trang` (danh sách địa chỉ, mỗi phần tử là chuỗi hoặc `{"url": ..., "chu": ...}`), `chu` (chữ phải có, dùng chung cho các trang không ghi riêng), và tuỳ chọn `ssl`, `ca`, `ten_mien`, `ssl_canh_bao_ngay`, `ten_mien_canh_bao_ngay`. Khoá cấp ngoài: `ten`, `han_giay`, `cho_lan_2_giay`, `nhac_lai_phut`, `han_tong_giay`, `ssl_moi_phut`, `ten_mien_moi_gio`, `du_lieu`, `trang_html`, `tep_bi_mat`, `telegram` (false để tắt), `email`, `lich_su_toi_da`. Khoá lạ thì máy dừng và nêu rõ: người dùng gõ sai chữ nào thì hiện đúng chữ đó. Tệp lưu bằng Notepad hay PowerShell có BOM vẫn đọc được. Dữ liệu ghi vào `du_lieu` (mặc định `du-lieu-canh` cạnh tệp cấu hình): `trang-thai.json`, trang trạng thái HTML, `lich.log` khi chạy theo lịch.

Khối kết quả và trang trạng thái luôn có hai dòng SSL và Tên miền cho mỗi site. Không áp dụng thì ghi lý do: "SSL: không có (mọi địa chỉ của site là http...)", "SSL: không kiểm (cấu hình khai "ssl": false)", "Tên miền: không tra (địa chỉ là số IP...)", "Tên miền: không tra (chưa khai "ten_mien"...)".

Các site được kiểm song song, mỗi site một luồng: site treo, DNS chậm hay đóng cổng không làm chậm site khác, không che kết quả site khác. Quá `han_tong_giay` mà site chưa kiểm xong thì ghi `QuaHanTong` kèm lý do. Tin báo nêu tên site hỏng, mỗi site một tin.

Người dùng đang có danh sách URL kiểu `canh_web.py` (`vi-du/trang.txt`, mỗi dòng `URL | chữ`) thì chuyển từng dòng thành một phần tử `trang` trong một site.

## P3. Trang trạng thái

Mỗi lần `chay` ghi một tệp HTML tĩnh (mặc định `<du_lieu>/trang-trang-thai.html`, đổi bằng khoá `trang_html`): trạng thái hiện tại từng site và từng trang, thời gian trả lời, tỉ lệ sống 24 giờ, 7 ngày và từ khi bắt đầu, dải 60 lần kiểm gần nhất, sự cố gần đây, hạn SSL và tên miền. Không có JavaScript, không tải gì từ bên ngoài, chữ co giãn theo màn hình điện thoại, có chế độ tối. Trang chỉ ghi những gì trong trạng thái đã lưu: không chứa token, mật khẩu, và địa chỉ trang được rút gọn (bỏ phần sau dấu `?` và tên người dùng trong địa chỉ). Trang liệt kê tên site và địa chỉ trang: chỉ đưa lên web công khai khi người dùng chủ ý. Skill không tự đăng trang đi đâu cả. Tỉ lệ sống chỉ tính trên các lần máy đã chạy, không tính lúc máy canh tắt.

## P4. Hạn chứng chỉ SSL

Với mỗi trang `https://`, máy kết nối TLS và đọc hạn chứng chỉ máy chủ gửi về (kể cả chứng chỉ tự ký hoặc đã hết hạn), tối đa mỗi `ssl_moi_phut` phút (mặc định 60). Báo một tin khi chạm mỗi mức `ssl_canh_bao_ngay` (mặc định 30, 14, 7, 3, 1 ngày và đã hết hạn); chứng chỉ được gia hạn thì đặt lại từ đầu. Máy nội bộ dùng chứng chỉ tự ký: khai `ca` (tệp .pem của chứng chỉ đó) để trang kiểm được. Không khai `ca` thì trang báo lỗi chứng chỉ (`LoiChungChiSSL`), đúng như khách thật sẽ thấy. Tắt đọc hạn cho một site: `"ssl": false`.

## P5. Hạn tên miền (RDAP)

Chỉ tra khi site có khoá `ten_mien` (ví dụ `"ten_mien": "vi-du.example"`, không kèm `http://`). Máy hỏi RDAP qua HTTPS (danh sách máy chủ RDAP lấy từ IANA), mỗi tên miền tối đa mỗi `ten_mien_moi_gio` giờ (mặc định 24). Gặp lỗi tạm (ngắt kết nối, hết giờ, 429, 5xx) máy thử lại tối đa 2 lần cách nhau vài giây (theo `Retry-After` nếu có) rồi mới ghi "không tra được" kèm lý do và "đã thử 3 lần"; lỗi tạm thì lần chạy sau 15 phút tra lại, và hạn đã tra được trước đó vẫn được giữ. Lỗi dứt khoát (404, đuôi không có RDAP) không thử lại, 6 giờ sau mới tra lại. Báo ở mức `ten_mien_canh_bao_ngay` (mặc định 60, 30, 14, 7, 1 ngày). Không tra được thì ghi đúng "không tra được" kèm lý do thật và KHÔNG báo gì, không đoán ngày. Giới hạn cần nói với người dùng: lúc thử (16/11/2026) danh sách RDAP của IANA không có đuôi `.vn`, nên tên miền `.vn` sẽ ra "không tra được"; đuôi `.com` tra được. Nhiều nhà đăng ký ẩn ngày hết hạn trong RDAP thì cũng ra "không tra được". Tên miền `.vn` thì người dùng xem hạn ở nơi đăng ký tên miền của họ.

## P7. Báo thêm qua email

Khối `email` như bước 4 ở trên. Máy gửi bằng SMTP của người dùng (thư văn bản thường, UTF-8): tiêu đề `[Canh web] <tên site>: ...`, nội dung giống tin Telegram, tới mọi địa chỉ trong `den`. Mật khẩu chỉ đọc từ biến môi trường (tên ghi ở `mat_khau_env`) hoặc tệp bí mật, không bao giờ in ra. Máy chủ thư dùng chứng chỉ tự ký thì khai `ca` trong khối `email`. Hộp thư của nhà cung cấp lớn thường yêu cầu mật khẩu ứng dụng riêng: hỏi người dùng, không tự đoán cấu hình. Tin nào không gửi được qua BẤT KỲ kênh nào thì lần chạy sau gửi lại (mã thoát 3), không mất tin. Chỉ cần một kênh tới là coi như đã báo.

## P8 và P9. Telegram, chạy nhiều lệnh cùng lúc

Telegram: biến `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (hoặc tệp bí mật). Tin dài quá 4000 ký tự bị cắt bớt kèm ghi chú (Telegram giới hạn 4096). Trợ lý hay phát nhiều lệnh cùng lúc: máy dùng khoá tệp và ghi trạng thái qua tệp tạm rồi đổi tên, nên chạy song song vẫn chỉ một tin, không mất lần ghi. Chưa có kênh nào (hoặc mọi kênh đều lỗi) thì tin chỉ in ra màn hình, khối kết quả ghi "chưa gửi được cho ai: chưa cấu hình kênh báo", và sự cố đang diễn ra vẫn tính là CHƯA báo. Khi người dùng thêm kênh, lần `chay` sau gửi ngay một tin cho mỗi site đang hỏng (tin ghi giờ PHÁT HIỆN lấy từ sổ trạng thái, không phải giờ gửi, kèm dòng "Báo trễ vì lúc đó chưa có kênh báo nào hoặc tin chưa gửi được"), không lặp ở các lần sau. Nên cứ chạy `chay` thử trước khi có token: không mất sự cố nào. Chạy `chay` nhiều lần khi chưa có kênh thì mỗi lần in lại các tin chưa gửi.

## Lịch chạy nền (Mac, Windows)

Xem trước (chưa tạo gì): `python3 SKILL_DIR/scripts/canh_nhieu.py dat-lich "<tệp cấu hình>" --moi-phut 5`
Bản in nói rõ lịch dùng trình Python nào, tệp lịch, kênh nào dùng được khi chạy theo lịch, CẢNH BÁO nếu cấu hình hoặc dữ liệu nằm trong thư mục tạm (gặp thì chuyển sang thư mục thường rồi đặt lại, đừng tạo lịch), CẢNH BÁO nếu cửa sổ này có biến Telegram mà tệp bí mật không có (lịch không thấy biến môi trường của cửa sổ). Nhắc máy phải bật, đã đăng nhập và có mạng vào các lúc đó: máy tắt, ngủ hay mất mạng thì không ai canh. Cho người dùng xem bản in, được đồng ý mới chạy lại kèm `--xac-nhan`.
- Mac: launchd, nhãn `com.canhwebsitesong.<tên>`, tệp trong `~/Library/LaunchAgents`, chạy lần đầu ngay khi tạo.
- Windows: Trình lên lịch tác vụ, tên `canh-website-song-<tên>`, dùng `pythonw.exe` nên không hiện cửa sổ đen; chạy lần đầu sau `--moi-phut` phút (muốn kiểm ngay thì chạy lệnh `chay` bằng tay). Đường dẫn dài hơn 261 ký tự thì chép cấu hình về chỗ ngắn hơn. Tác vụ chạy khi người dùng đang đăng nhập.
- Liệt kê: `... ds-lich`. Gỡ: `... go-lich --ten <tên>` (xem trước), thêm `--xac-nhan` để gỡ thật, sau đó chạy `ds-lich` xác nhận đã hết. Lần chạy theo lịch ghi mọi dòng in ra vào `lich.log` cạnh trạng thái.
- Lịch chỉ gọi lệnh `chay`; không chứa token hay mật khẩu.

## Cách dùng đơn giản: một nhóm URL (`canh_web.py`)

```
python3 SKILL_DIR/scripts/canh_web.py --url https://example.com/ --chu "Example Domain"
python3 SKILL_DIR/scripts/canh_web.py --danh-sach SKILL_DIR/vi-du/trang.txt --chu "Tên cửa hàng" --ten "WEB CỬA HÀNG"
python3 SKILL_DIR/scripts/canh_web.py --url https://example.com/ --thu-loi
```
`canh_web.py` chỉ canh một nhóm URL và một trạng thái. Người dùng cần nhiều site, trang trạng thái, hạn SSL hay email thì dùng `canh_nhieu.py`. Hai chương trình không dùng chung tệp trạng thái.

## Biến chỉ để thử

`TELEGRAM_API_BASE` (trỏ Telegram sang máy chủ thử trên máy), `CANH_RDAP_BOOTSTRAP` (danh sách RDAP thử), `CANH_RDAP_NGHI_GIAY` (giây nghỉ giữa các lần tra RDAP lại, mặc định 3). Dùng thật thì không đặt. Lệnh `xem` cảnh báo khi hai biến đầu đang được đặt. Email không có biến thử: trỏ `may_chu` và `cong` trong cấu hình tới SMTP thử.

## Bộ kiểm của skill

`python3 SKILL_DIR/kiem/kiem.py` chạy thật mọi tính năng với website, Telegram, SMTP, RDAP và chứng chỉ SSL giả ngay trên máy (không gửi gì ra ngoài), in ĐẠT hoặc CHƯA ĐẠT từng mã. Phép P6 mở một lần `https://example.com` (trang, chứng chỉ, tra RDAP). Không có mạng, hoặc example.com hay dịch vụ tra tên miền không trả lời lúc đó, thì P6 in BỎ QUA kèm lý do (miễn là máy đã ghi "không tra được" đúng cách); chỉ CHƯA ĐẠT khi máy xử lý sai. Thêm `--lich-that` để thử tạo, chạy, gỡ một lịch thật (chỉ khi người dùng đồng ý; thêm `--thu-muc-thu <thư mục thường>` nếu thư mục nhà không dùng được).

## Lưu ý

- Đã thử và đạt trên cả Mac và Windows bằng bộ kiểm (mã P1 đến P16, L1, L2, P0, H1): nhiều site và luật hai lần liền, kiểm song song, trang trạng thái, hạn SSL (website giả có chứng chỉ tự ký hạn 5 ngày, 300 ngày, đã hết hạn 3 ngày), hạn tên miền với máy chủ RDAP giả, example.com thật, email qua SMTP giả (thường, STARTTLS, SSL), Telegram qua máy chủ giả, chạy song song, khoá giả không lọt ra, cấu hình sai, xem trước lịch, lịch thật tạo, chạy và gỡ.
- CHƯA thử với dịch vụ thật: Telegram thật, hộp thư SMTP thật, tên miền `.vn`, tên miền thật nào ngoài `example.com`. Cách dùng Telegram và email dựa trên giao thức chuẩn, người dùng cần gửi tin thử (`thu`) để xác nhận.
- Đường dẫn có dấu tiếng Việt đã thử với website giả. Tên miền có dấu (đổi sang dạng punycode) chưa thử với website thật.
- Chưa thử: lịch khi máy tắt, ngủ hoặc chưa đăng nhập; Windows với đường dẫn cấu hình có chữ có dấu trong lệnh lịch; hơn vài chục site; mở trang trạng thái trên điện thoại thật (chỉ kiểm cấu trúc HTML).
- Chỉ kiểm từ một vị trí mạng: web sập riêng ở một vùng sẽ không thấy. Chỉ đọc 400 KB đầu của trang để tìm chữ cần có. Web có tường chặn bot có thể bị báo hỏng nhầm: nới tường cho địa chỉ máy canh.
- Tỉ lệ sống tính trên các lần máy đã chạy. Máy canh tắt hoặc mất mạng thì lần đó không được ghi (không bị tính là web sập).
- Lệnh chạy lại bất cứ lúc nào, không làm hỏng trạng thái. Lỡ lộ token thì vào BotFather gõ `/revoke` để đổi.
