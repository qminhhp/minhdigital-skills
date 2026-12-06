---
name: word-docs
description: "Soạn file Word (.docx) cho công việc văn phòng: công văn, tờ trình, báo cáo, thông báo theo thể thức hành chính, báo cáo dài có mục lục và bảng, điền nội dung vào file Word mẫu của công ty giữ nguyên logo và đầu trang; thêm 10 loại văn bản khác (biên bản họp, quyết định, đơn, thư mời, báo cáo tuần, báo cáo tháng, giấy đề nghị thanh toán, biên bản bàn giao, kế hoạch công việc, giấy xác nhận); điền hàng loạt từ CSV, mỗi dòng một file Word; soát khớp văn bản với ghi chú gốc để bắt số, ngày, tên bị thêm hoặc gõ sai; xuất PDF bằng LibreOffice. Dùng khi người dùng nói: soạn công văn, viết tờ trình, làm biên bản họp, soạn quyết định, viết đơn xin nghỉ phép, làm thư mời, báo cáo tuần, báo cáo tháng, giấy đề nghị thanh toán, biên bản bàn giao, lập kế hoạch, giấy xác nhận, làm file Word, đưa ghi chú lộn xộn thành văn bản, điền vào mẫu, gửi thư mời cho nhiều đối tác từ file Excel/CSV, tạo hàng loạt file Word, kiểm tra văn bản có khớp ghi chú không, xuất PDF."
---

# Làm file Word

Thư mục chứa file này gọi là SKILL_DIR. Script nằm ở SKILL_DIR/scripts/. File kết quả luôn ghi vào thư mục `ket-qua/` trong thư mục làm việc của người dùng, không ghi vào SKILL_DIR. Lệnh `python` không chạy được thì thử `py -3` hoặc `python3`.

## Luật bắt buộc
1. Thiếu thông tin thì hỏi người dùng. Không tự nghĩ ra số văn bản, tên, chức vụ, ngày, số liệu, số tiền. Máy cũng không tự điền: thiếu trường bắt buộc thì báo lỗi kèm tên trường, bạn hỏi người dùng rồi sửa JSON.
2. Không được báo "xong" khi chưa chạy `kiem_tra.py`. Dán NGUYÊN VĂN báo cáo của nó cho người dùng, không tóm tắt. Dòng cuối `KET QUA: KHONG DAT` thì sửa JSON, tạo lại, chạy kiểm tra lại (tối đa 3 vòng, vẫn không đạt thì nói rõ chỗ chưa được).
3. Không gửi file đi đâu, không xóa hay sửa file gốc của người dùng.
4. Có ghi chú gốc của người dùng thì chạy thêm `soat_ghi_chu.py` (mục P3) và dán nguyên văn báo cáo.

## Phần cơ bản (4 thể thức hành chính, báo cáo dài, điền mẫu)
1. Loại có sẵn: `cong-van`, `to-trinh`, `bao-cao`, `thong-bao` (đủ thể thức hành chính), `bao-cao-tu-do` (báo cáo dài, có thể có mục lục), hoặc file Word mẫu riêng.
2. Loại hành chính cần: `co_quan`, `so` (chưa có thì ""), `ky_hieu`, `dia_danh`, `ngay` (dạng 2026-11-05), `trich_yeu`, `noi_dung`, `noi_nhan`, `chuc_vu_ky`, `nguoi_ky`. Công văn thêm `kinh_gui`.
3. Ghi chú lộn xộn: giữ nguyên ý và số liệu của người dùng, chỉ sắp xếp và viết gọn. Không thêm số liệu mới.
4. Viết JSON UTF-8 vào `ket-qua/noi-dung.json`. `noi_dung` là danh sách; mỗi phần tử là một đoạn chữ hoặc một khối: `{"loai": "tieu-de", "cap": 1, "text": "..."}`, `{"loai": "gach", "muc": [...]}`, `{"loai": "so", "muc": [...]}`, `{"loai": "bang", "cot": [...], "hang": [[...]]}`, `{"loai": "ngat-trang"}`. Báo cáo dài thêm `"muc_luc": true`. Ví dụ đủ trong `vi-du/` (`cong-van.json`, `to-trinh.json`, `bao-cao-dai.json`).
5. Tạo: `python SKILL_DIR/scripts/tao_van_ban.py --noi-dung ket-qua/noi-dung.json --ra ket-qua/ten-file.docx`. Mẫu riêng của công ty: thêm `--mau-file mau.docx`; trong mẫu, chỗ đặt nội dung ghi `{{NOI_DUNG}}` một mình một dòng, chỗ khác ghi `{{ten_truong}}` và khai giá trị trong mục `"truong"` của JSON (xem `vi-du/dien-mau.json`).
6. Kiểm: `python SKILL_DIR/scripts/kiem_tra.py ket-qua/ten-file.docx --spec ket-qua/noi-dung.json` (có mục lục thì thêm `--can-muc-luc`). Dán nguyên báo cáo. Mục lục cần mở Word, bấm chuột phải vào mục lục, chọn Update Field để hiện số trang.

## P1. Mười loại văn bản thêm
Khi nào dùng: người dùng cần một trong các loại dưới đây. Trong JSON ghi `"mau": "<tên loại>"` (ghi `"loai"` cũng được); lệnh tạo và lệnh kiểm y hệt phần cơ bản.

| `mau` | Văn bản | Điểm riêng |
|---|---|---|
| `bien-ban-hop` | Biên bản họp | thành phần dự (bảng), vắng mặt, diễn biến, kết luận, phân công; chữ ký thư ký và chủ tọa |
| `quyet-dinh` | Quyết định | thẩm quyền, căn cứ, các Điều tự đánh số "Điều 1.", nơi nhận |
| `don` | Đơn (xin nghỉ phép...) | không có tên cơ quan ở đầu, kính gửi, người làm đơn, ý kiến cấp trên (tùy chọn), chữ ký |
| `thu-moi` | Thư mời | nội dung, thời gian, địa điểm, chương trình (bảng), hạn xác nhận, liên hệ |
| `bao-cao-tuan` | Báo cáo tuần | tuần, từ ngày đến ngày, bảng công việc, khó khăn, kế hoạch tuần tới |
| `bao-cao-thang` | Báo cáo tháng | tình hình chung, bảng chỉ tiêu kế hoạch và thực hiện, kế hoạch tháng sau |
| `giay-de-nghi-thanh-toan` | Giấy đề nghị thanh toán | bảng khoản chi, tổng tiền (máy kiểm khớp tổng), bằng chữ, tài khoản nhận, 4 chữ ký |
| `bien-ban-ban-giao` | Biên bản bàn giao | bên giao, bên nhận, danh mục bàn giao (bảng), chữ ký hai bên và người chứng kiến |
| `ke-hoach` | Kế hoạch công việc | căn cứ, mục tiêu, bảng tiến độ có ngày bắt đầu và kết thúc, kinh phí, tổ chức thực hiện |
| `giay-xac-nhan` | Giấy xác nhận | người được xác nhận, bảng thông tin, mục đích, hạn giá trị |

- Xem trường của một loại: `python SKILL_DIR/scripts/tao_van_ban.py --cac-loai thu-moi` (không ghi tên loại thì liệt kê cả 10). Mỗi loại có ví dụ cùng tên trong `vi-du/` (ví dụ `vi-du/thu-moi.json`): chép ra, sửa lại cho đúng thông tin của người dùng.
- Ngày viết dạng nào cũng được (`2026-12-05` hay `05/12/2026`), máy tự trình bày: dòng địa danh ở đầu luôn "ngày 05 tháng 12 năm 2026", các ngày còn lại trong cùng một văn bản theo một kiểu thống nhất (loại viết thành câu như thư mời dùng kiểu dài, loại có bảng ngày như báo cáo tuần và kế hoạch dùng kiểu 05/12/2026).
- Trường bắt buộc: thiếu thì lệnh dừng, mã thoát 2, in từng trường thiếu (ví dụ `Thiếu trường bắt buộc: chu_toa.ten`). Ngày phải thật (2026-11-05 hoặc 05/11/2026).
- `kiem_tra.py` tự nhận ra file của 10 loại này và kiểm đúng thể thức của loại đó (quốc hiệu, tiêu ngữ, số ký hiệu, nhãn riêng từng loại như "Thư ký", "Căn cứ", "Điều", "Bằng chữ"). Có `--spec` thì đối chiếu mọi giá trị trong JSON đều có mặt trong file.
- Đầu ra: file `.docx` ở nơi `--ra` chỉ.

## P2. Điền hàng loạt từ CSV
Khi nào dùng: người dùng có danh sách (đối tác, nhân viên, khách) và muốn mỗi dòng một file Word.

```
python SKILL_DIR/scripts/dien_csv.py khach.csv --loai thu-moi --chung chung.json \
    --ghep "kinh_gui={Người nhận} - {Chức vụ?} {Tên công ty}" --cot-ten "Tên công ty" --tien-to-ten "Thư mời - " --ra ket-qua/thu-moi
python SKILL_DIR/scripts/dien_csv.py khach.csv --mau-file mau.docx --cot-ten ten_file --ra ket-qua/thu
```
Tên file ra có hai lựa chọn, quyết ngay khi chạy lệnh mẫu: mặc định BỎ DẤU (`Thu-moi-Cong-ty-...docx`, dễ gửi qua hệ thống cũ); người dùng muốn tên file tiếng Việt có dấu (`Thư mời - Công ty ....docx`) thì thêm `--giu-dau`.

Luật cho trợ lý (bắt buộc):
0. Người dùng nêu tên file bằng chữ có dấu (ví dụ "tên file có chữ Thư mời") thì chạy ngay với `--giu-dau`, đừng chạy bản không dấu rồi chạy lại. Khi dùng `--giu-dau` thì `--tien-to-ten` cũng viết đúng chữ có dấu như người dùng nói (`"Thư mời - "`, không viết `"Thu moi - "`).
1. KHÔNG tự viết lại CSV của người dùng. Cột của họ không trùng tên trường thì dùng `--anh-xa` hoặc `--ghep`.
2. KHÔNG đặt giá trị giữ chỗ cho trường bắt buộc vào `--chung` (ví dụ `"kinh_gui": "x"`). `--chung` chỉ chứa giá trị thật dùng chung cho mọi dòng (tên cơ quan, ngày, địa điểm...). Người nhận, kính gửi và mọi thứ khác nhau theo từng dòng phải lấy từ cột CSV.
3. Một dòng thiếu người nhận hoặc giá trị bắt buộc: dòng đó báo lỗi và không ra file. Không điền thay. ĐỪNG bỏ dở phần đã chắc: các dòng đủ dữ liệu đã ra file thì làm tiếp ngay mọi việc người dùng đã nhờ cho các file đó (ví dụ xuất PDF ở P4), rồi mới báo dòng lỗi và hỏi giá trị còn thiếu. Có giá trị thì sửa CSV của họ (hoặc họ tự sửa) và chạy lại kèm `--ghi-de` để file đã có được ghi đè, không sinh thêm bản `-2`.
4. Lệnh dừng vì cột lạ thì đọc gợi ý máy in ra rồi chọn `--anh-xa`, `--ghep` hoặc `--bo-cot`; `--bo-cot` chỉ dùng khi người dùng xác nhận cột đó cố ý không dùng.
5. Trước khi báo xong, đọc bảng "Trường lấy từ đâu" máy in ra: trường nào mà `--chung` đang cho một giá trị chung cho mọi dòng thì phải đúng ý người dùng (đặc biệt `kinh_gui`). Dòng `[CẢNH BÁO]` nghĩa là mọi file gửi cùng một người.

Tham số:
- Tên cột CSV khớp tên trường không phân biệt hoa thường, dấu cách thừa, có dấu hay không dấu. CSV dấu phẩy, chấm phẩy hay tab đều đọc được, UTF-8 có hoặc không BOM.
- `--anh-xa "Người nhận=kinh_gui"`: cột nào thành trường nào. Lặp lại tham số hoặc ngăn bằng `;` (`"Người nhận=kinh_gui;SĐT=lien_he.dien_thoai"`).
- `--ghep "kinh_gui={Người nhận} - {Chức vụ?} {Tên công ty}"`: ghép nhiều cột thành một trường. `{Cột}` bắt buộc: dòng nào thiếu giá trị cột đó thì dòng đó LỖI và nêu tên cột (không ghép ra chuỗi cụt). `{Cột?}` không bắt buộc: thiếu thì bỏ, phần nối thừa (dấu gạch, dấu phẩy, khoảng trắng) tự được bỏ cho gọn.
- `--bo-cot "Ghi chú;Cột thừa"`: cột cố ý không dùng. Cột lạ (không phải trường, không ánh xạ, ghép, đặt tên file hay bỏ) thì lệnh DỪNG, mã thoát 2, không tạo file nào, và in gợi ý.
- `--cot-ten "Tên công ty"` kèm `--tien-to-ten "Thư mời - "`: tên file lấy từ cột gốc của người dùng. Bỏ dấu (thêm `--giu-dau` để giữ), ký tự cấm bị thay, tên trùng thêm `-2`, `-3`; `--ghi-de` để ghi đè file cũ.
- `--chung chung.json`: giá trị dùng chung. Trường danh sách trong CSV ngăn các mục bằng `|`; trường con viết `lien_he.ten`. Với `--mau-file`: cột trùng `{{ten_truong}}`, cột `noi_dung` là các đoạn ngăn bằng `|`.
- Đầu ra ở thư mục `--ra`: các file `.docx`; `doi-chieu.csv` (mở được bằng Excel): mỗi dòng CSV ra file nào, `DAT` hay `LOI`, lý do, và cột `nhan_dien` (người nhận/kính gửi của dòng) để soát nhanh có gửi nhầm không; `truong-lay-tu-dau.csv`: trường nào lấy từ cột nào, ghép từ đâu hay giá trị chung. Máy cũng in bảng đó ra màn hình trước khi tạo file.
- Dòng lỗi không dừng cả lệnh. Mã thoát 1 nếu còn dòng lỗi. Dòng lỗi vì thiếu cột ghép ghi `nhan_dien` là `(thiếu Người nhận)` (tên cột thiếu), không ghi chuỗi ghép cụt.
- Mỗi file ra đã được kiểm bằng `kiem_tra.py` ngay lúc tạo: xem cột `trang_thai` và `kiem_tra` trong `doi-chieu.csv`. Muốn kiểm lại một file thì chạy `python SKILL_DIR/scripts/kiem_tra.py <file>` KHÔNG kèm `--spec` (tệp `--chung` không phải spec của từng file, kèm vào sẽ báo thiếu trường).
- Bước kiểm: dán bảng "Trường lấy từ đâu", dòng `Tổng:` và dòng `KET QUA:`; nêu dòng lỗi và tên trường hoặc cột thiếu.
- Ví dụ: `vi-du/khach-moi-hop.csv` (cột tiếng Việt thường `Tên công ty, Người nhận, Chức vụ`; 5 dòng, dòng 5 thiếu người nhận) với `vi-du/thu-moi-chung.json` và lệnh ở trên; `vi-du/doi-tac-thu-moi.csv` (cột đã đúng tên trường, cần `--cot-ten ten_file`) với `vi-du/thu-moi.json`; `vi-du/dien-mau.csv` với `vi-du/mau-cong-van.docx`.

## P3. Soát khớp với ghi chú gốc
Khi nào dùng: văn bản làm từ ghi chú của người dùng (nhất là khi AI viết lại), cần chắc không có số, ngày, tên nào bị thêm hoặc gõ sai.

```
python SKILL_DIR/scripts/soat_ghi_chu.py ket-qua/van-ban.docx ghi-chu-goc.txt [--ra ket-qua/soat.txt] [--cho-phep "cụm chữ"]
```
- Trích mọi con số, ngày, cụm tên riêng trong văn bản (thân và bảng, không gồm đầu/chân trang, bỏ cột STT), so với ghi chú gốc sau khi chuẩn hóa: `1.250.000` = `1250000`; `17,5 tr` = `17.500.000`; `05/11/2026` = `ngày 5 tháng 11 năm 2026` = `5-11-2026`. Tên riêng so có dấu: gõ sai dấu (Hưng/Hùng) cũng bị báo.
- Văn bản làm từ ghi chú cộng danh sách (ví dụ thư mời hàng loạt, tên khách nằm trong CSV chứ không có trong ghi chú chung): đưa thêm tệp nguồn, `python SKILL_DIR/scripts/soat_ghi_chu.py ket-qua/thu-moi.docx thong-tin.txt --nguon-them khach.csv` (hoặc ghi nhiều tệp sau tệp Word). Tệp `.csv` và `.json` đọc như văn bản (mỗi ô một dòng, chỉ lấy giá trị). Không có nguồn thêm thì tên khách bị báo thừa; có thì không, còn số hay ngày bịa vẫn bị bắt. Ví dụ: `vi-du/thong-tin-thu-moi.txt` và `vi-du/khach-moi-hop.csv`.
- Đầu ra: in ra màn hình và ghi tệp (mặc định `<tên file Word>.soat.txt` cạnh file Word). Mỗi mục không có trong ghi chú đi kèm đoạn văn chứa nó. Dòng cuối `KET QUA: DAT` hoặc `KET QUA: KHONG DAT - n mục ...`; mã thoát 0 hoặc 1.
- Dán nguyên báo cáo. Mục báo mà đúng ý người dùng (ví dụ tên cơ quan có sẵn trong mẫu) thì hỏi người dùng, rồi thêm vào ghi chú hoặc dùng `--cho-phep`. Mục báo mà sai thật thì sửa JSON, tạo lại, soát lại.
- Giới hạn, nói thật với người dùng: máy chỉ so được thứ trích được. Số và ngày viết bằng chữ ("mười hai", "mồng năm tháng mười một") không trích được nên có thể báo thừa. Tên riêng nhận theo chữ viết hoa nên có thể sót (tên một từ, tên viết thường) hoặc báo thừa (tiêu đề viết hoa, từ viết hoa đầu câu). Phân số như 6/6 bị đọc thành ngày. Số và tên có trong ghi chú nhưng đặt sai chỗ thì máy không biết. Báo `DAT` không có nghĩa văn bản đúng; người ký vẫn phải đọc lại.
- Ví dụ: `vi-du/ghi-chu-goc.txt` với văn bản khớp `vi-du/bien-ban-hop.json` và văn bản cố ý sai `vi-du/bien-ban-hop-sai.json` (sai 1 số tiền, 1 ngày, 1 tên). Tạo file Word từ hai JSON đó rồi soát để xem máy bắt.

## P4. Xuất PDF
Khi nào dùng: người dùng cần bản PDF của file Word, một file hoặc cả thư mục (dùng ngay sau P2).

```
python SKILL_DIR/scripts/xuat_pdf.py ket-qua/cong-van.docx
python SKILL_DIR/scripts/xuat_pdf.py ket-qua/thu-moi --ra ket-qua/thu-moi-pdf
```
- Cần LibreOffice (miễn phí). Máy chạy không cửa sổ, hồ sơ riêng, hạn 120 giây mỗi file (`--han-giay`), các file chạy lần lượt. Tìm `soffice` trong PATH, thư mục cài mặc định của Mac và Windows, hoặc theo `--soffice` hay biến môi trường `SOFFICE`.
- Không có LibreOffice: lệnh in cách cài và dừng với mã thoát 3, không tạo PDF giả. Nói người dùng cách cài rồi chạy lại.
- Đầu ra: thư mục `pdf` cạnh file Word (hoặc `--ra`). Mỗi PDF được kiểm: có tệp, mở đầu `%PDF`, số trang lớn hơn 0. Dòng cuối `KET QUA: DAT` hoặc `KET QUA: KHONG DAT`. Dán kết quả.
- Không có nhánh xuất PDF bằng Microsoft Word.
- Máy chỉ kiểm PDF có tệp, đúng định dạng và có số trang. Máy KHÔNG kiểm nội dung PDF (chữ, bố cục). Bảo người dùng mở xem vài tệp trước khi gửi.

## Bộ kiểm
`python kiem/kiem.py` (Mac `python3`) chạy thật từng tính năng trên dữ liệu trong `vi-du/` và in từng dòng ĐẠT, CHƯA ĐẠT hoặc BỎ QUA. Chạy khi nghi skill bị hỏng, và dán kết quả cho người dùng.

## Cài đặt
- Python 3.10 trở lên. Mac gõ `python3`, Windows gõ `python` (hoặc `py -3`).
- Thư viện duy nhất: `python-docx` (`pip install python-docx`; Windows: `python -m pip install python-docx`). Cài cả thư viện trong `yeu-cau.txt` bằng `pip install -r yeu-cau.txt`.
- Mac: nếu Python không cho cài gói thẳng (báo `externally-managed-environment`), hãy tạo `~/skill-venv` và cài `yeu-cau.txt` vào đó: `python3 -m venv ~/skill-venv` rồi `~/skill-venv/bin/pip install -r yeu-cau.txt`. Khi ấy MỌI lệnh trong skill này chạy bằng `~/skill-venv/bin/python` thay cho `python3`. Nếu `~/skill-venv` đã có sẵn thì vẫn phải cài thêm gói của skill này vào đó. Chỉ dùng đúng tên `skill-venv`.
- P4 cần LibreOffice (xem trên). Các tính năng khác không cần gì thêm.

## Ví dụ câu gõ
- "Soạn biên bản họp từ ghi chú này, rồi soát xem có số hay tên nào không có trong ghi chú."
- "Làm thư mời họp gửi cho các đối tác trong file CSV này, mỗi người một file Word, rồi xuất PDF."
- "Viết đơn xin nghỉ phép từ 18 đến 20 tháng 11."
- "Soạn giấy đề nghị thanh toán cho 3 khoản chi này."

## Lưu ý
- Skill chỉ ghép chữ và định dạng; số liệu, tên, chức vụ, ngày tháng bạn phải tự đối chiếu với nguồn trước khi gửi. Mẫu 10 loại là bố cục văn phòng thông dụng, không phải mẫu bắt buộc của một cơ quan nhà nước nào; cơ quan có mẫu riêng thì dùng `--mau-file`.
- Mục lục chỉ hiện số trang sau khi mở bằng Word và cập nhật trường.
- Đã chạy thật trên Mac: bộ kiểm `kiem/kiem.py` đạt cả P1, P2, P3, P4 và hai phép hồi quy phần cơ bản. Đã xuất PDF các loại có bảng và khối chữ ký rồi xem từng trang bằng mắt: cột STT không gãy chữ, họ tên người ký thẳng hàng, dòng nhãn dài thụt đều.
- Đã chạy thật trên Windows 10 (Python 3.14): bộ kiểm đạt cả P1, P2, P3, P4 và hai phép hồi quy. P4 trên Windows đã thử: một file, cả thư mục có tên tệp tiếng Việt có dấu và dấu cách, LibreOffice chạy lỗi (báo lỗi, không tạo PDF giả), LibreOffice treo (bị dừng đúng hạn). LibreOffice được chỉ bằng biến `SOFFICE`.
- Chưa thử trên Windows: việc `xuat_pdf.py` tự tìm `C:\Program Files\LibreOffice\program\soffice.exe` khi không chỉ đường dẫn. Mục này chỉ đọc mã, chưa chạy.
- Chưa thử: Word bản tiếng Anh; mở file bằng Microsoft Word (chỉ mở bằng python-docx và LibreOffice); nhánh xuất PDF bằng Microsoft Word (không có trong gói).
